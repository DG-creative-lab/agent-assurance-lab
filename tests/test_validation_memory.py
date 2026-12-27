"""End-to-end feedback through disposable project manifests. No provider calls."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from assurance_lab.bootstrap import local_dispatch
from tests.test_commerce import manual
from tests.test_validation import CLAIM, NOTE


class MemoryLoopTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.app = local_dispatch(self.root, model=object())
        self.prefix = "/api/p/Commerce/"

    def state(self):
        return self.app(self.prefix + "open", {})["state"]

    def call(self, action, **payload):
        payload.setdefault("revision", self.state()["revision"])
        return self.app(self.prefix + action, payload)

    def add(self, body):
        self.call("upload", name="terms.txt", text=body)

    def save(self, claim=CLAIM, prediction="", obs=None):
        check = self.call("validate", claim=claim)
        return self.call(
            "remember-check",
            claim=claim,
            stamp=check["stamp"],
            prediction=prediction,
            observation=obs,
        )["case"]

    def note(self, case, expected, **changes):
        return self.call(
            "validation-feedback",
            **{
                "case": case,
                "expected": expected,
                "reason": "Consider the seller",
                "retest": None,
                "outcome": None,
                **changes,
            },
        )

    def test_compaction_restart_withdrawal_and_no_overriding_facts(self):
        self.add(NOTE)
        case = self.save()
        self.note(case, "hold")
        self.app = local_dispatch(self.root, model=object())
        before = self.state()
        self.assertEqual(before["validation_notes"][0]["actor"], "local-analyst")
        result = self.call("validate", claim=CLAIM)
        self.assertEqual(result["action"], "supported")
        self.assertEqual(result["prior"]["expected"], "hold")
        self.assertEqual(self.call("validation-memory")["regressions"][0]["case"], case)
        self.assertEqual(self.state(), before)
        self.note(case, "supported")
        self.assertEqual(self.call("validate", claim=CLAIM)["prior"]["status"], "agreed")
        self.note(case, "withdraw")
        self.assertIsNone(self.call("validate", claim=CLAIM)["prior"])
        self.assertEqual(len(self.state()["validation_notes"]), 3)
        self.assertEqual(self.call("validation-memory")["regressions"], [])

    def test_only_relevant_evidence_invalidates_and_old_decision_is_preserved(self):
        self.add(NOTE)
        case = self.save()
        self.note(case, "hold")
        self.add(NOTE.replace("UK", "DE"))
        self.add("Just a note.")
        self.assertTrue(self.call("validation-memory")["statuses"][case]["fresh"])
        self.assertEqual(self.call("validate", claim=CLAIM)["prior"]["status"], "challenged")
        self.assertIsNone(self.call("validate", claim={**CLAIM, "value": "GBP 52"})["prior"])
        self.add(NOTE.replace("49.00", "52"))
        current = self.call("validation-memory")
        self.assertFalse(current["statuses"][case]["fresh"])
        self.assertEqual(current["statuses"][case]["current"], "hold")
        self.assertFalse(current["regressions"])
        self.assertIsNone(self.call("validate", claim=CLAIM)["prior"])
        self.assertEqual(self.state()["validation_cases"][0]["result"]["action"], "supported")

    def test_repeated_labels_cannot_inflate_or_vote_away_disagreement(self):
        a = self.save()
        with self.assertRaises(ValueError):
            self.save()
        b = self.save(prediction="This field is missing.")
        self.note(a, "supported")
        self.note(b, "supported")
        self.assertEqual(self.call("validation-memory")["patterns"][0]["count"], 1)
        self.note(b, "hold")
        self.assertFalse(self.call("validation-memory")["regressions"])
        self.assertEqual(self.call("validate", claim=CLAIM)["prior"]["status"], "disputed")
        self.note(b, "withdraw")
        self.assertEqual(self.call("validation-memory")["regressions"][0]["case"], a)

    def test_absence_to_presence_and_policy_change_require_new_validation(self):
        case = self.save()
        self.note(case, "supported")
        self.add(NOTE)
        self.assertFalse(self.call("validation-memory")["statuses"][case]["fresh"])
        case = self.save()
        with patch("assurance_lab.commerce.domain.validation.VERSION", "future"):
            self.assertFalse(self.call("validation-memory")["statuses"][case]["fresh"])

    def test_prediction_links_only_to_follow_up_of_same_observation(self):
        baseline = self.call("observe", chat=None, parent=None, observation=manual())
        original = baseline["artefact"]

        def retest(data):
            return self.call("observe", chat=baseline["chat"], parent=original, observation=data)[
                "artefact"
            ]

        previous = retest(manual())
        claim = {**CLAIM, "product": "Harbour", "value": "GBP 12.50"}
        with self.assertRaises(ValueError):
            self.save(claim, obs=original)
        with self.assertRaises(ValueError):
            self.save({**claim, "market": "DE"}, "Different market", original)
        case = self.save(claim, "The next answer will omit price.", original)
        for invalid in (original, previous):
            with self.assertRaises(ValueError):
                self.note(case, "hold", retest=invalid, outcome="unclear")
        data = manual()
        data["capture"]["market"] = "DE"
        with self.assertRaises(ValueError):
            self.note(case, "hold", retest=retest(data), outcome="consistent")
        later = retest(manual())
        self.note(case, "hold", retest=later, outcome="inconsistent")
        state = self.state()
        self.assertEqual(state["validation_notes"][0]["retest"], later)
        self.assertFalse(self.call("validation-memory")["regressions"])
        self.assertEqual(state["artefacts"][0]["data"]["comparison"]["feedback"], "")
        self.assertIsNone(state["artefacts"][0]["data"]["purchase"])

    def test_no_cross_project_history_or_standalone_access(self):
        case = self.save()
        self.note(case, "supported")
        signature = self.call("validate", claim=CLAIM)["stamp"]
        other = self.app("/api/new-project", {"name": "Another", "instructions": ""})
        self.prefix = f"/api/p/{other['id']}/"
        response = self.call("validate", claim=CLAIM)
        self.assertNotEqual(response["stamp"], signature)
        self.assertIsNone(response["prior"])
        with self.assertRaises(PermissionError):
            self.note(case, "supported")
        with self.assertRaises(ValueError):
            self.call(
                "remember-check", claim=CLAIM, stamp=signature, prediction="", observation=None
            )
        for action in ("remember-check", "validation-memory", "validation-feedback"):
            with self.assertRaises(PermissionError):
                self.app("/api/chats/" + action, {})
            with self.assertRaises(PermissionError):
                local_dispatch(self.root, identity=lambda: None)(self.prefix + action, {})

    def test_shadow_change_counts_collateral_errors_and_never_applies(self):
        self.add(NOTE)
        self.add(NOTE.replace("Alder", "Birch"))
        self.note(self.save(), "hold")
        self.note(self.save({**CLAIM, "product": "Birch"}), "supported")
        report = self.call("validation-memory")
        self.assertEqual(
            report["patterns"],
            [
                {
                    "field": "price",
                    "actual": "supported",
                    "expected": "hold",
                    "count": 1,
                    "regressions": 1,
                    "other": 0,
                }
            ],
        )
        self.assertEqual(self.call("validate", claim=CLAIM)["action"], "supported")

    def test_replay_detects_source_expiry_and_drops_active_hint(self):
        from datetime import UTC, datetime

        self.add(NOTE)
        self.note(self.save(), "hold")
        with patch("assurance_lab.bootstrap.datetime") as clock:
            clock.now.return_value = datetime(2099, 2, 2, tzinfo=UTC)
            self.assertFalse(self.call("validation-memory")["regressions"])
            self.assertIsNone(self.call("validate", claim=CLAIM)["prior"])

    def test_permission_loss_before_save_blocks_commit(self):
        from datetime import UTC, datetime, timedelta

        from assurance_lab.workspace.domain import VerifiedIdentity

        preview = VerifiedIdentity("local", "preview", datetime.now(UTC) + timedelta(minutes=5))
        before = self.state()
        check = self.call("validate", claim=CLAIM)
        identities = iter([preview, preview, preview, None])
        restricted = local_dispatch(self.root, identity=lambda: next(identities, None))
        with self.assertRaises(PermissionError):
            restricted(
                self.prefix + "remember-check",
                {
                    "revision": before["revision"],
                    "claim": CLAIM,
                    "stamp": check["stamp"],
                    "observation": None,
                    "prediction": "Unauthorised change",
                },
            )
        self.assertEqual(self.state(), before)

    def test_stale_or_forged_feedback_never_changes_memory(self):
        case = self.save()
        before = self.state()
        for changes in (
            {"actor": "admin"},
            {"reason": "  "},
            {"revision": 1},
            {"outcome": "consistent"},
            {"revision": True},
        ):
            with self.assertRaises(ValueError):
                self.note(case, "hold", **changes)
        with self.assertRaises(ValueError):
            self.note(case, "publish")
        with self.assertRaises(ValueError):
            self.call("remember-check", claim=CLAIM, stamp="wrong", prediction="", observation=None)
        self.assertEqual(self.state(), before)
