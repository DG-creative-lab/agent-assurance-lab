"""Controlled storefront responses and a disposable local project. No provider access."""

import json
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from assurance_lab.bootstrap import local_dispatch
from assurance_lab.commerce.adapters import shopify
from assurance_lab.projects.adapters.directory import Directory
from assurance_lab.projects.domain.history import ContentError
from assurance_lab.workspace.domain import VerifiedIdentity
from tests.test_shopper_outcomes import observation

PATH = "/api/p/Commerce/"
DOMAIN = "example.myshopify.com"


def product():
    variant = {
        "id": "gid://shopify/ProductVariant/12",
        "sku": "A",
        "availableForSale": True,
        "selectedOptions": [{"name": "Blend", "value": "Decaf"}],
        "price": {"amount": "13.00", "currencyCode": "GBP"},
    }
    return {
        "data": {
            "localization": {"country": {"isoCode": "GB"}},
            "product": {"handle": "pods", "title": "Harbour", "variants": {"nodes": [variant]}},
        }
    }


def answer():
    data = observation()
    del data["shopify"]
    data["comparison"]["expected_variant"] = "12"
    data["acquisition"] = {"id": "initial", "origin": "research_probe", "permission": "public"}
    return data


class AcquisitionTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.connection = self.enterContext(patch.object(shopify, "HTTPSConnection"))
        self.http = self.connection.return_value
        self.response = self.http.getresponse.return_value
        self.response.status = 200
        self.response.read.return_value = json.dumps(product()).encode()
        self.app = local_dispatch(self.root)

    def state(self):
        return self.app(PATH + "open", {})["state"]

    def save(self, data=None):
        self.item = self.app(
            PATH + "observe",
            {
                "revision": self.state()["revision"],
                "chat": None,
                "parent": None,
                "observation": data or answer(),
            },
        )["artefact"]

    def plan(self, goal="current", **details):
        return self.app(
            PATH + "plan-acquisition",
            {
                "revision": self.state()["revision"],
                "goal": goal,
                "artefact": self.item,
                "details": details,
            },
        )

    def approve(self, plan, revision=2, **overrides):
        return self.app(
            PATH + "approve-acquisition",
            {"revision": revision, "id": plan["id"], "approve": True, **overrides},
        )

    def test_historical_gap_clarification_approval_and_restart(self):
        self.save()
        before = self.state()
        request = self.plan("original")
        self.assertEqual(request["action"], "request")
        self.assertTrue(request["allow_current"])
        self.assertEqual(self.plan()["missing"], ["handle"])
        preview = self.plan(handle="pods")
        self.assertEqual(
            (preview["action"], preview["max_requests"], preview["max_paid_cents"]), ("read", 1, 0)
        )
        self.assertEqual(self.state(), before)
        self.connection.assert_not_called()
        result = self.approve(preview)
        self.connection.assert_called_once_with(DOMAIN, timeout=20)
        self.http.request.assert_called_once()
        body = json.loads(self.http.request.call_args.kwargs["body"])
        self.assertEqual(body["variables"], {"country": "GB", "handle": "pods"})
        self.assertNotIn("Decaf", str(body))
        self.assertNotIn("authorization", str(self.http.request.call_args).lower())
        receipt = result["receipt"]
        self.assertEqual(receipt["status"], "observed")
        self.assertEqual(receipt["offer"]["sku"], "A")
        self.assertFalse(receipt["check"]["same_day"])
        self.assertIsNone(receipt["check"]["meets"])
        self.assertEqual(len(receipt["source_revision"]), 64)
        self.assertEqual(result["state"]["revision"], 4)
        self.app = local_dispatch(self.root)
        after = self.state()
        self.assertEqual(before["artefacts"], after["artefacts"])
        self.assertEqual(before["observations"], after["observations"])
        self.assertEqual(after["collections"], [receipt])
        self.assertTrue(self.approve(preview)["duplicate"])
        self.assertEqual(self.plan()["action"], "reuse")
        self.http.request.assert_called_once()

    def test_permission_gate_reuse_and_disabled_sources(self):
        data = answer()
        data["acquisition"]["permission"] = "unknown"
        self.save(data)
        self.assertEqual(self.plan()["action"], "hold")
        data = observation()
        data["comparison"]["expected_variant"] = "12"
        data["acquisition"] = {
            "id": "other",
            "permission": "public",
            "merchant_permission": "authorised",
        }
        self.save(data)
        self.assertEqual(self.plan("original")["action"], "reuse")
        self.app = local_dispatch(self.root, demo=True)
        self.assertEqual(self.plan()["action"], "preview")
        with self.assertRaises(PermissionError):
            self.approve({"id": "no"}, revision=3)
        with self.assertRaises(PermissionError):
            self.app("/api/chats/plan-acquisition", {})
        with patch("assurance_lab.bootstrap.INSTALLED", ()), self.assertRaises(PermissionError):
            self.app(
                PATH + "plan-acquisition",
                {"artefact": self.item, "goal": "original", "details": {}, "revision": 3},
            )
        self.connection.assert_not_called()

    def test_bounded_target_authority_and_expiry(self):
        data = answer()
        data["comparison"]["seller"] = ""
        self.save(data)
        for domain in (
            "mock.shop",
            "localhost",
            "foo.myshopify.com:8000",
            "https://example.org",
            "foo.myshopify.com/path",
            "foo.myshopify.com.evil.com",
        ):
            with self.assertRaises(ValueError):
                self.plan(store=domain, handle="pods")
        for extra in (
            {"handle": "../query"},
            {"variant_id": "13"},
            {"sku": "changed"},
            {"url": "other"},
            {"max_requests": 4},
        ):
            with self.assertRaises(ValueError):
                self.plan(store=DOMAIN, **extra)
        preview = self.plan(store=DOMAIN, handle="pods")
        for extra in (
            {"approve": 1},
            {"approve": False},
            {"store": "elsewhere.myshopify.com"},
            {"goal": "original"},
        ):
            with self.assertRaises((ValueError, PermissionError)):
                self.approve(preview, **extra)
        other = self.app("/api/new-project", {"name": "Second", "instructions": ""})["id"]
        with self.assertRaises(ValueError):
            self.app(
                f"/api/p/{other}/approve-acquisition",
                {"id": preview["id"], "revision": 1, "approve": True},
            )
        with (
            patch("assurance_lab.projects.application.monotonic", return_value=float("inf")),
            self.assertRaises(ValueError),
        ):
            self.approve(preview)
        self.app(PATH + "settings", {"name": "Updated", "instructions": "", "revision": 2})
        with self.assertRaises(ValueError):
            self.approve(preview)
        self.connection.assert_not_called()

    def test_one_missing_receipt_per_attempt_and_no_raw_error(self):
        for status, expected in [
            (401, "denied"),
            (403, "denied"),
            (404, "unavailable"),
            (302, "failed"),
            (500, "failed"),
            (200, "timed_out"),
        ]:
            data = answer()
            data["acquisition"]["id"] = str(status)
            self.save(data)
            self.response.status = status
            if status == 200:
                self.http.getresponse.side_effect = TimeoutError("private provider message")
            result = self.approve(self.plan(handle="pods"), self.state()["revision"])
            self.assertEqual(result["receipt"]["status"], expected)
            if expected == "denied":
                self.assertEqual(self.plan()["action"], "hold")
            self.assertNotIn("offer", result["receipt"])
            self.assertNotIn("private provider message", json.dumps(result))
        self.assertEqual(self.http.request.call_count, 6)
        self.assertEqual(len(self.state()["observations"]), 6)

    def test_mismatched_or_unusable_results_never_attach(self):
        self.save()
        for change in (
            {"id": "gid://shopify/ProductVariant/13"},
            {"sku": "B"},
            {"price": {"amount": "15", "currencyCode": "USD"}},
        ):
            payload = product()
            payload["data"]["product"]["variants"]["nodes"][0].update(change)
            self.response.read.return_value = json.dumps(payload).encode()
            result = self.approve(self.plan(handle="pods"), self.state()["revision"])
            self.assertNotIn("offer", result["receipt"])
        for bad in (b"{", b"x" * 2_000_001):
            self.response.read.return_value = bad
            result = self.approve(self.plan(handle="pods"), self.state()["revision"])
            self.assertEqual(result["receipt"]["status"], "failed")

    def test_reservation_precedes_io_and_correction_during_request_discards_result(self):
        self.save()
        plan = self.plan(handle="pods")

        def correcting(*args, **kwargs):
            self.assertEqual(self.state()["collections"][0]["status"], "pending")
            self.assertTrue(self.approve(plan)["duplicate"])
            self.assertEqual(self.plan()["action"], "hold")
            with self.assertRaises(ValueError):
                self.app(PATH + "close-acquisition", {"id": plan["id"], "revision": 3})
            data = answer()
            data["acquisition"].update(id="corrected", correction_of="initial")
            self.save(data)

        self.http.request.side_effect = correcting
        result = self.approve(plan)
        self.assertEqual(result["receipt"]["status"], "discarded")
        self.assertEqual(result["receipt"]["usage"], {"requests": 1})
        self.assertNotIn("offer", result["receipt"])
        self.assertEqual(len(self.state()["observations"]), 2)
        self.http.request.assert_called_once()

    def test_changed_artefact_closes_merchant_receipt_without_attaching_an_offer(self):
        self.save()
        plan = self.plan(handle="pods")
        path = self.root / "local/Commerce/artefacts" / (self.item + ".json")
        original = path.read_bytes()

        def corrupt(size):
            path.write_bytes(b"{}")
            return self.response.read.return_value

        self.response.read.side_effect = corrupt
        with self.assertRaises(ContentError):
            self.approve(plan)
        path.write_bytes(original)
        result = self.approve(plan)
        self.assertTrue(result["duplicate"])
        row = result["receipt"]
        self.assertEqual(row["status"], "discarded")
        self.assertEqual(row["usage"], {"requests": 1})
        self.assertNotIn("offer", row)
        self.assertNotIn("source_revision", row)
        self.http.request.assert_called_once()

    def test_revocation_during_io_leaves_pending_then_close_without_replay(self):
        self.save()
        actor = VerifiedIdentity("local", "preview", datetime(2099, 1, 1, tzinfo=UTC))
        self.app = local_dispatch(self.root, lambda: actor)
        plan = self.plan(handle="pods")

        def revoke(*args, **kwargs):
            nonlocal actor
            actor = None

        self.http.request.side_effect = revoke
        with self.assertRaises(PermissionError):
            self.approve(plan)
        self.app = local_dispatch(self.root)
        self.assertEqual(self.state()["collections"][0]["status"], "pending")
        closed = self.app(PATH + "close-acquisition", {"id": plan["id"], "revision": 3})
        self.assertEqual(closed["receipt"]["status"], "unknown")
        self.assertTrue(self.approve(plan)["duplicate"])
        self.http.request.assert_called_once()

    def test_failed_reservation_never_calls_provider(self):
        self.save()
        plan = self.plan(handle="pods")
        with patch.object(Directory, "commit", side_effect=OSError), self.assertRaises(OSError):
            self.approve(plan)
        self.connection.assert_not_called()
        self.assertNotIn("collections", self.state())

    def test_handoff_and_feedback_request_direct_evidence_first(self):
        for case, field, value, expected in [
            ("handoff", "selected_sku", "wrong", "destination"),
            ("experience", "feedback", "mixed", "unmet"),
        ]:
            data = answer()
            data["acquisition"].update(id=case, origin="shopper")
            data["comparison"][field] = value
            self.save(data)
            plan = self.plan("original")
            self.assertEqual(plan["action"], "request")
            self.assertIn(expected, plan["reason"])
            self.assertNotIn("id", plan)
        self.connection.assert_not_called()

    def test_preview_target_cannot_change_in_process(self):
        self.save()
        plan = self.plan(handle="pods")
        plan["target"]["store"] = "other.myshopify.com"
        self.approve(plan)
        self.connection.assert_called_once_with(DOMAIN, timeout=20)

    def test_current_variant_assessment_is_separate_from_handoff_and_feedback(self):
        data = answer()
        data["capture"]["captured"] = datetime.now(UTC).date().isoformat()
        self.save(data)
        plan = self.plan("original", handle="pods")
        result = self.approve(plan)
        self.assertTrue(result["receipt"]["check"]["meets"])
        original = result["state"]["artefacts"][0]["data"]
        self.assertIsNone(original["handoff"])
        self.assertIsNone(original["purchase"])
        self.assertEqual(original["comparison"]["feedback"], "")
