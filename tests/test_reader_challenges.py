"""Tests for diagnostic contrasts, provenance, prediction replay and blind annotation."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from assurance_lab.bootstrap import challenge_cases, challenge_report, passage_protocol
from assurance_lab.commerce.application.challenges import replay, run
from assurance_lab.commerce.domain.challenges import (
    CORPUS,
    compare_reviews,
    expand,
    fingerprint,
    review_packet,
)
from assurance_lab.governance.adapters.ledger import journal
from tests.merchant_study import CASES, ROOT, plan_for


def panel():
    return json.loads((ROOT / "reader-challenges.json").read_text())


def recorded():
    return json.loads((ROOT / "reader-challenge-run.json").read_text())["report"]


class ReaderChallengeTests(unittest.TestCase):
    def setUp(self):
        self.rows = challenge_cases()

    def test_invariants_and_provenance(self):
        self.assertEqual(fingerprint(self.rows), CORPUS)
        self.assertEqual(len(self.rows), 60)
        self.assertEqual(len({r["id"] for r in self.rows}), 60)
        for group in panel()["groups"]:
            family = [r for r in self.rows if r["family"] == group["id"]]
            self.assertEqual(len(family), 3)
            self.assertEqual(
                len({r["expected"] for r in family}), 1 if group["kind"] == "control" else 3
            )
            changes = {k for k in family[0]["input"] if len({c["input"][k] for c in family}) > 1}
            self.assertEqual(changes, {"claim"} if group["kind"] == "merchant" else {"passage"})
        for change in ("source", "file", "cited", "repeat"):
            data = panel()
            data["groups"][0]["source"][change] = "changed"
            with self.assertRaises(ValueError):
                expand(data, CASES)

    def test_alias_disagreement_reuses_exact_input_without_changing_earlier_label(self):
        case = next(
            r for r in self.rows if r["family"] == "alias" and r["expected"] == "insufficient"
        )
        original = CASES[9]
        self.assertEqual(original["expected"], "supports")
        p = plan_for(original)
        self.assertEqual(
            case["input"], {k: p[k] if k in p else p["sources"][1][k] for k in case["input"]}
        )
        previous = json.loads((ROOT / "merchant-run.json").read_text())[9]["steps"][1]
        self.assertEqual(previous["assessment"]["verdict"], "insufficient")
        current = next(r for r in recorded()["rows"] if r["id"] == case["id"])
        self.assertEqual(current["result"]["assessment"]["verdict"], "supports")

    def test_replay_scores_verdict_and_family_separately(self):
        summary = challenge_report("replay")
        self.assertEqual(
            summary["total"],
            {
                "cases": 60,
                "matches": 58,
                "families": 20,
                "complete": 18,
                "wrong_decisive": 1,
                "missed_decisive": 1,
                "failures": 0,
                "quote_flags": 1,
            },
        )
        self.assertEqual(summary["by_kind"]["merchant"]["matches"], 19)
        self.assertEqual(summary["by_kind"]["fictional"]["matches"], 30)
        self.assertEqual(summary["by_kind"]["control"]["matches"], 9)
        self.assertEqual(
            fingerprint(recorded()),
            "b2001a025c13410adb2c57a65094a4508718f5eadfdc6c211fbfb34797e0f980",
        )

    def test_reject_changed_binding_missing_swapped_and_fabricated_results(self):
        for change in ("model", "missing", "swap", "quote", "timing"):
            doc = recorded()
            first = doc["rows"][0]
            if change == "model":
                doc["binding"]["model"] = "other"
            if change == "missing":
                doc["rows"].pop()
            if change == "swap":
                first["id"] = doc["rows"][1]["id"]
            if change == "quote":
                first["result"]["assessment"]["quote"] = "invented"
            if change == "timing":
                first["ms"] = -1
            with self.subTest(change=change), self.assertRaises(ValueError):
                replay(self.rows, doc, passage_protocol())

    def test_freeze_and_call_boundary(self):
        record, read = Mock(), Mock()
        read.return_value = (
            {"status": "failed"},
            {"ms": 10, "input_tokens": 80, "output_tokens": 5},
        )
        for subset in (self.rows[:-1], self.rows[::-1], self.rows + [self.rows[0]]):
            with self.assertRaises(ValueError):
                run(subset, passage_protocol(), read, record)
        read.assert_not_called()
        record.assert_not_called()
        doc = run(self.rows, passage_protocol(), read, record)
        self.assertEqual(read.call_count, 60)
        for call in read.call_args_list:
            self.assertEqual(
                set(call.args[0]), {"product", "market", "captured", "claim", "passage"}
            )
        summary = replay(self.rows, doc, passage_protocol())["total"]
        self.assertEqual((summary["failures"], summary["complete"]), (60, 0))

    def test_interrupted_study_does_not_retry_or_touch_release_journal(self):
        with TemporaryDirectory() as temp:
            record = journal(Path(temp) / "challenge.sqlite")
            read = Mock(side_effect=OSError)
            with self.assertRaises(OSError):
                run(self.rows, passage_protocol(), read, record)
            with self.assertRaises(ValueError):
                run(self.rows, passage_protocol(), read, record)
            read.assert_called_once()

    def test_blind_form_never_contains_predictions_or_reference_labels(self):
        packet = challenge_report("blind")
        self.assertEqual(packet, review_packet(self.rows))
        html = challenge_report("form")
        self.assertNotIn("__BLIND_PANEL__", html)
        self.assertNotIn("gpt-6.1-terra", html)
        self.assertIn(json.dumps(packet).replace("<", "\\u003c"), html)
        for item in packet["cases"]:
            self.assertEqual(set(item), {"id", "input", "verdict", "quote", "rationale"})
            self.assertFalse(item["verdict"] or item["quote"] or item["rationale"])
            self.assertEqual(
                set(item["input"]), {"product", "market", "claim", "passage", "captured"}
            )

    def test_blind_votes_are_independent_and_never_overwrite_the_key(self):
        first = review_packet(self.rows)
        first["reviewer"] = "Morgan"
        for vote in first["cases"]:
            vote.update(verdict="insufficient", rationale="Unresolved")
        other = deepcopy(first)
        other["reviewer"] = "Taylor"
        vote = other["cases"][0]
        vote.update(verdict="supports", quote=vote["input"]["passage"])
        result = compare_reviews(self.rows, first, other)
        self.assertEqual(result["disputed"], [vote["id"]])
        self.assertEqual(len(result["both_challenge"]), 39)
        self.assertEqual(fingerprint(self.rows), CORPUS)
        for change in ("same", "blank", "foreign", "reorder", "missing", "quote"):
            bad = deepcopy(other)
            if change == "same":
                bad["reviewer"] = " moRGan "
            if change == "blank":
                bad["cases"][0]["rationale"] = " "
            if change == "foreign":
                bad["cases"][0]["input"]["product"] = "unrelated"
            if change == "reorder":
                bad["cases"].reverse()
            if change == "missing":
                bad["cases"].pop()
            if change == "quote":
                bad["cases"][0]["quote"] = "made up"
            with self.subTest(change=change), self.assertRaises(ValueError):
                compare_reviews(self.rows, first, bad)
