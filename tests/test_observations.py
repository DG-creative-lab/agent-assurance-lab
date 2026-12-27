"""Fictional attempts in disposable projects. No field observations or credentials."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import local_dispatch
from assurance_lab.contracts import Project
from assurance_lab.projects.adapters.directory import Directory
from assurance_lab.projects.application import change, create
from assurance_lab.projects.domain.validation_memory import observation as current
from tests.test_commerce import manual, overview
from tests.test_shopper_outcomes import observation


def gap(status="timed_out", identity="first"):
    capture = manual()["capture"]
    del capture["answer"]
    return {
        "kind": "manual",
        "capture": capture,
        "acquisition": {
            "id": identity,
            "status": status,
            "reason": "No response",
            "origin": "research_probe",
            "prompt_family": "decaf",
            "repetition": 2,
        },
    }


class ObservationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.app = local_dispatch(self.root)
        self.path = "/api/p/Commerce/"

    def state(self):
        return self.app(self.path + "open", {})["state"]

    def save(self, data, **meta):
        if meta:
            data = {**data, "acquisition": meta}
        return self.app(
            self.path + "observe",
            {
                "revision": self.state()["revision"],
                "chat": None,
                "parent": None,
                "observation": data,
            },
        )

    def test_reimport_repetition_and_identical_answers_of_different_origins(self):
        first = self.save(manual(), id="a", origin="research_probe", permission="public")
        dup = self.save(manual(), id="a", origin="research_probe", permission="public")
        self.assertTrue(dup["duplicate"])
        self.assertEqual(dup["artefact"], first["artefact"])
        self.assertEqual(self.state()["revision"], 2)
        self.save(manual(), id="b", origin="research_probe", repetition=2)
        self.save(manual(), id="c", origin="shopper")
        self.save(manual())
        state = self.state()
        self.assertEqual(len(state["chats"]), 4)
        self.assertEqual(
            [e["origin"] for e in state["observations"]],
            ["research_probe", "research_probe", "shopper", "unknown"],
        )
        self.assertEqual(len({e["assignment"] for e in state["observations"]}), 4)
        self.assertIsNone(state["observations"][0]["source_time"])

    def test_misses_stay_visible_without_chats_and_retry_does_not_expand_sample(self):
        for status in ("timed_out", "denied", "failed", "unavailable"):
            self.save(gap(status, status))
            self.assertTrue(self.save(gap(status, status))["duplicate"])
        self.assertEqual(self.state()["chats"], [])
        self.assertEqual(self.state()["artefacts"], [])
        self.save(manual(), id="again", retry_of="timed_out")
        rows = self.state()["observations"]
        self.assertEqual(len(rows), 5)
        self.assertEqual(len({row["assignment"] for row in rows}), 4)
        self.assertEqual(rows[-1]["repetition"], 2)
        self.assertEqual(rows[-1]["prompt_family"], "decaf")
        self.assertEqual(rows[-1]["origin"], "research_probe")
        for parent in ("timed_out", "again"):
            with self.assertRaises(ValueError):
                self.save(manual(), id="branch", retry_of=parent)
        with self.assertRaises(ValueError):
            self.save(manual(), id="changed", retry_of="failed", origin="shopper")
        with self.assertRaises(ValueError):
            self.save(manual(), id="bad", assignment="failed")
        wrong = manual()
        wrong["capture"]["market"] = "US"
        with self.assertRaises(ValueError):
            self.save(wrong, id="bad", retry_of="denied")

    def test_run_identity_survives_import_and_offline_replay(self):
        data = manual() | {"kind": "serpapi", "data": overview()}
        saved = self.save(data, origin="research_probe")
        data["data"]["ignored"] = "discard-this"
        self.assertTrue(self.save(data, origin="research_probe")["duplicate"])
        with self.assertRaises(ValueError):
            self.save(data, id="other", origin="research_probe")
        with self.assertRaises(ValueError):
            self.save(data, origin="shopper")
        data["data"]["ai_overview"]["text_blocks"][0]["snippet"] = "Other"
        with self.assertRaises(ValueError):
            self.save(data, origin="research_probe")
        self.save(data, id="fixed", origin="research_probe", correction_of=saved["attempt"])
        with self.assertRaises(ValueError):
            self.save(data, id="fork", correction_of=saved["attempt"])
        with patch("socket.socket", side_effect=AssertionError("network")):
            self.app = local_dispatch(self.root)
            state = self.state()
        self.assertNotIn("discard-this", json.dumps(state))
        before, after = state["artefacts"]
        self.assertTrue(before["data"]["mention"])
        self.assertFalse(after["data"]["mention"])
        self.assertIsNone(after["data"]["candidate_inclusion"])
        self.assertIsNone(after["data"]["purchase"])
        self.assertEqual(after["data"]["acquisition"]["source_time"], "2026-01-01T03:00:00+00:00")
        with self.assertRaises(ValueError):
            current(state, before["id"])
        self.assertEqual(current(state, after["id"]), after)

    def test_original_machine_merchant_reference_is_time_and_variant_bound(self):
        data = observation()
        data["capture"].update(
            question="Decaf for Original under £15?",
            answer="Harbour decaf for Original costs £12.50.",
        )
        data["comparison"].update(
            required="Original", offered="Original", option="Machine", expected_variant="12"
        )
        data["shopify"]["offer"]["options"] = {"Machine": "Original", "Blend": "Decaf"}

        def save(identity):
            return self.save(
                data,
                id=identity,
                origin="shopper",
                permission="authorised",
                merchant_permission="public",
            )["state"]["artefacts"][-1]["data"]

        report = save("early")
        self.assertTrue(report["offer_check"]["meets"])
        self.assertEqual(report["comparison"]["feedback"], "")
        source = report["acquisition"]["merchant"]
        self.assertEqual(source["origin"], "merchant_reference")
        self.assertTrue(source["variant_confirmed"])
        self.assertEqual(source["permission"], "public")
        data["shopify"]["offer"]["retrieved"] = "2026-01-02T00:00:01Z"
        later = save("late")
        self.assertIsNone(later["offer_check"]["meets"])
        self.assertNotEqual(source["revision"], later["acquisition"]["merchant"]["revision"])
        data["comparison"]["expected_variant"] = "13"
        with self.assertRaises(ValueError):
            save("wrong")

    def test_no_synthetic_records_forged_scope_or_invented_feedback(self):
        for origin in ("simulation", "merchant_reference", "aggregate_report", "buyer_outcome"):
            with self.assertRaises(ValueError):
                self.save(manual(), id="x", origin=origin)
        for fields in (
            {"collector": "admin"},
            {"tenant": "other"},
            {"status": "failed"},
            {"permission": "private"},
            {"repetition": True},
        ):
            with self.assertRaises(ValueError):
                self.save(manual(), id="x", **fields)
        with self.assertRaises(ValueError):
            self.save(gap() | {"comparison": {}})
        data = manual()
        data["comparison"]["feedback"] = "satisfied"
        with self.assertRaises(ValueError):
            self.save(data, id="x", origin="research_probe")
        self.assertEqual(self.state()["revision"], 1)

    def test_project_and_tenant_isolation_stale_write_and_revocation(self):
        store = Directory(self.root)
        payload = {"chat": None, "parent": None, "observation": gap(), "revision": 1}
        for p in (Project("north", "a"), Project("north", "b"), Project("south", "a")):
            create(store, p, "Pilot", "")

            def record(guard, p=p):
                return change(p, store, guard, None, None, "observe", payload)

            with self.assertRaises(PermissionError):
                record(Mock(side_effect=["person", PermissionError()]))
            self.assertEqual(store.read(p)["revision"], 1)
            saved = record(lambda _: "person")
            self.assertFalse(saved["duplicate"])
            self.assertEqual(store.read(p)["observations"][0]["collector"], "person")
            with self.assertRaises(ValueError):
                record(lambda _: "person")
        self.save(gap())
        self.path = (
            "/api/p/"
            + self.app("/api/new-project", {"name": "Other", "instructions": ""})["id"]
            + "/"
        )
        with self.assertRaises(PermissionError):
            self.save(manual(), id="b", retry_of="first")
