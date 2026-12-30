"""A frozen merchant study must never issue requests from a replay or publish a policy."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import study_recording
from assurance_lab.commerce.application import hybrid
from assurance_lab.commerce.application import merchant_transfer as study
from assurance_lab.commerce.domain import merchant_transfer
from assurance_lab.evaluation.adapters.archive import read_recording
from assurance_lab.governance.adapters.ledger import journal


class MerchantTransferTests(unittest.TestCase):
    def setUp(self):
        self.panel = read_recording("transfer")
        self.report = read_recording("transfer-reads")["report"]

    def test_public_records_and_two_blind_judgments_cover_every_note(self):
        rows = merchant_transfer.freeze(**self.panel)
        self.assertEqual(len({r["input"]["product"] for r in rows}), 12)
        self.assertEqual(len({r["id"] for r in rows}), 24)
        self.assertEqual(sum(r["expected"] == "review" for r in rows), 13)
        self.assertEqual(
            {r["id"] for r in rows if r["basis"] == "omitted"}, {"02-context", "12-context"}
        )
        for r in rows:
            self.assertTrue(r["agreed"])
            self.assertLess(r["sources"][0][0], r["sources"][1][0])
            for review in r["reviews"]:
                self.assertIn(review["quote"], r["input"]["latest"])
                self.assertTrue(review["reason"].strip())

    def test_readers_never_get_the_key_and_reservations_prevent_a_second_run(self):
        with TemporaryDirectory() as folder:
            record = journal(Path(folder) / "ledger.sqlite")
            model = Mock()
            model.name = study.MODEL
            model.complete.return_value = {"verdict": "uncertain", "quote": ""}

            def measure(call):
                return call(), {"ms": 123, "input_tokens": 12, "output_tokens": 3}

            args = dict(**self.panel, model=model, measure=measure, record=record)
            trial = study.run(**args)
            self.assertEqual(len(trial["calls"]), 48)
            with self.assertRaises(ValueError):
                study.run(**args)
            self.assertEqual(model.complete.call_count, 48)
            calls = model.complete.call_args_list
            self.assertEqual(calls[:24], list(reversed(calls[24:])))
            for call in calls:
                prompt, evidence, schema, budget = call.args
                self.assertEqual(
                    set(evidence), {"market", "product", "claim", "previous", "latest"}
                )
                self.assertEqual((prompt, schema, budget), (hybrid.MINIMAL, hybrid.SCHEMA, 300))

    def test_evidence_and_review_drift_stop_before_reservation(self):
        for field in ("data", "reviews"):
            inputs = read_recording("transfer")
            if field == "reviews":
                inputs[field]["b"]["02-context"]["label"] = "watch"
            else:
                inputs[field]["offers"][0]["latest_pence"] += 1
            record = Mock()
            with self.assertRaises(ValueError):
                study.run(**inputs, model=Mock(), measure=Mock(), record=record)
            record.assert_not_called()
        with self.assertRaises(ValueError):
            study.run(**self.panel, model=Mock(), measure=Mock(), record=record)
        record.assert_not_called()

    def test_tampered_reads_are_rejected_even_with_recomputed_digest(self):
        self.report["calls"][0]["ms"] += 1
        with self.assertRaises(ValueError):
            study.replay(**self.panel, report=self.report)
        for key, value in (
            ("round", 2),
            ("id", "01-context"),
            ("ms", False),
            ("result", {"quote": "invented", "verdict": "same"}),
        ):
            report = read_recording("transfer-reads")["report"]
            report["calls"][0][key] = value
            with (
                patch.object(merchant_transfer, "RECORDING", study.fingerprint(report)),
                self.assertRaises(ValueError),
            ):
                study.replay(**self.panel, report=report)

    def test_governance_keeps_priority_stability_separate_from_reader_certainty(self):
        with patch(
            "assurance_lab.harness.adapters.live.LiveModel.complete", side_effect=AssertionError
        ):
            result = study_recording("transfer")["study"]
        self.assertEqual(result["release"], "hold")
        self.assertEqual(result["disputed"], [])
        self.assertEqual(result["verdict_flips"], ["06-context"])
        self.assertFalse(any(result["flips"].values()))
        self.assertEqual(len(result["scores"]), 2)
        for i, round_ in enumerate(result["scores"]):
            m = round_["metrics"]
            change = round_["comparisons"]["scoped_change"]
            self.assertEqual(change["status"], "hold")
            self.assertEqual(
                {c["id"] for c in change["fixed"]}, {"04-context", "07-context", "09-context"}
            )
            self.assertEqual(len(change["added_reads"]), 6)
            self.assertEqual(m["original"]["extra"], 3)
            self.assertEqual(m["scoped_change"]["uncertain"], 2 + i)
            for route, requests in (
                ("original", 8),
                ("scoped_change", 14),
                ("full", 24),
                ("delegate_changes", 20),
            ):
                score = m[route]
                self.assertEqual(
                    (score["hits"], score["missed"], score["requests"]), (13, 0, requests)
                )
                if route != "original":
                    self.assertEqual(score["extra"], 0)
                used = {
                    c["id"]
                    for c in result["cases"]
                    if c["reads"][i]["decisions"][route]["used_model"]
                }
                self.assertEqual(len(used), requests)
                for key in ("input_tokens", "output_tokens"):
                    self.assertEqual(
                        score[key],
                        sum(
                            c[key]
                            for c in self.report["calls"]
                            if c["round"] == i + 1 and c["id"] in used
                        ),
                    )
