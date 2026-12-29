"""Test the study and human decision path with offline fixtures only."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from assurance_lab.bootstrap import (
    adjudication_report,
    challenge_cases,
    merchant_repeats,
    merchant_report,
    passage_protocol,
)
from assurance_lab.commerce.application.challenges import replay_repeats, run_repeats
from assurance_lab.commerce.domain.adjudication import adjudicate, adjudication_packet
from assurance_lab.commerce.domain.challenges import fingerprint, review_packet
from assurance_lab.commerce.domain.repeatability import CORPUS, schedule
from assurance_lab.governance.adapters.ledger import journal
from tests.merchant_study import ROOT


def recording():
    return json.loads((ROOT / "merchant-repeat-run.json").read_text())["report"]


class RepeatabilityTests(unittest.TestCase):
    def test_six_genuine_pairs_and_four_frozen_prior_inputs(self):
        old = {c["id"]: c["input"] for c in challenge_cases()}
        rows = merchant_repeats()
        self.assertEqual(fingerprint(rows), CORPUS)
        self.assertEqual(len({r["id"] for r in rows}), 16)
        sources = {}
        for row in rows:
            self.assertNotIn("expected", row)
            self.assertEqual(row["id"], fingerprint(row["input"])[:16])
            if row["stage"] == "prior":
                self.assertEqual(row["input"], old[row["id"]])
            else:
                self.assertTrue(row["source"].startswith("https://") and row["section"])
                sources.setdefault(row["source"], {})[row["stage"]] = row["input"]
        self.assertEqual(len(sources), 6)
        for pair in sources.values():
            short, long = pair["short"], pair["extended"]
            self.assertEqual({k for k in short if short[k] != long[k]}, {"passage"})
            self.assertTrue(long["passage"].startswith(short["passage"] + " "))

    def test_recording_replays_with_split_votes_and_divergent_reasons(self):
        doc = recording()
        self.assertEqual(
            fingerprint(doc), "f8fd06c3735274cca429aec4d8b5514177072ae8fc70ef4dce4ff4071cce1f3b"
        )
        summary = replay_repeats(merchant_repeats(), doc, passage_protocol())
        total = merchant_report("replay")
        self.assertEqual(total, summary["total"])
        self.assertEqual((total["stable"], total["split"], total["same_reason"]), (14, 2, 13))
        self.assertEqual((total["matching_pairs"], total["planned_pairs"]), (90, 96))
        self.assertEqual((total["tokens"], total["p95_ms"]), (25666, 4080))
        self.assertEqual(
            {k for k, v in summary["outcomes"].items() if v["split"]},
            {"0e5353df2f973b0d", "4a0dd42e8c1b8294"},
        )

    def test_invalid_panel_never_starts_and_interrupted_run_cannot_restart(self):
        rows = merchant_repeats()
        read = Mock(side_effect=OSError)
        with TemporaryDirectory() as tmp:
            record = journal(Path(tmp) / "test.sqlite")
            for bad in (rows[:-1], rows[::-1], rows + [rows[0]]):
                with self.assertRaises(ValueError):
                    run_repeats(bad, passage_protocol(), read, record)
            with self.assertRaises(OSError):
                run_repeats(rows, passage_protocol(), read, record)
            with self.assertRaises(ValueError):
                run_repeats(rows, passage_protocol(), read, record)
            read.assert_called_once()

    def test_exact_budget_and_failures_never_inflate_stability(self):
        rows = merchant_repeats()
        read = Mock(
            return_value=({"status": "failed"}, {"ms": 5, "input_tokens": 80, "output_tokens": 12})
        )
        record = Mock()
        doc = run_repeats(rows, passage_protocol(), read, record)
        self.assertEqual(read.call_count, 64)
        self.assertEqual(record.call_count, 130)
        for i, (reservation, row) in enumerate(schedule(rows)):
            self.assertEqual(read.call_args_list[i].args, (row["input"],))
            self.assertEqual(record.call_args_list[1 + 2 * i].args, ("reserved", reservation))
        total = replay_repeats(rows, doc, passage_protocol())["total"]
        self.assertEqual(
            (total["stable"], total["matching_pairs"], total["assessed_pairs"], total["failed"]),
            (0, 0, 0, 64),
        )
        self.assertEqual(total["planned_pairs"], 96)

    def test_replay_rejects_missing_reordered_and_relabelled_rounds(self):
        for change in ("missing", "round", "order", "skill", "timing"):
            doc = recording()
            if change == "missing":
                doc["rows"].pop()
            if change == "round":
                doc["rows"][1]["round"] = 2
            if change == "order":
                doc["rows"].reverse()
            if change == "skill":
                doc["binding"]["digest"] = "other"
            if change == "timing":
                doc["rows"][1]["ms"] = 0
            with self.subTest(change=change), self.assertRaises(ValueError):
                replay_repeats(merchant_repeats(), doc, passage_protocol())


def complete(packet, name):
    packet["reviewer"] = name
    for item in packet["cases"]:
        item.update(verdict="insufficient", rationale="Synthetic test only")
    return packet


class AdjudicationTests(unittest.TestCase):
    def setUp(self):
        self.rows = merchant_repeats()
        self.left = complete(review_packet(self.rows), "Left")
        self.right = complete(review_packet(self.rows), "Right")
        first = self.right["cases"][0]
        first.update(verdict="supports", quote=first["input"]["passage"])
        self.packet = adjudication_packet(self.rows, self.left, self.right)

    def test_adjudicator_sees_anonymised_arguments_no_model_or_key(self):
        self.assertEqual(set(self.packet), {"reviewer", "reviews", "corpus", "opinions", "cases"})
        for opinions, case in zip(self.packet["opinions"], self.packet["cases"], strict=True):
            self.assertEqual(len(opinions), 2)
            for vote in opinions:
                self.assertEqual(set(vote), {"quote", "rationale", "verdict"})
            self.assertEqual(set(case), {"input", "id", "quote", "rationale", "verdict"})
            self.assertFalse(case["verdict"])
        self.assertNotIn('opinions": [', merchant_report("form"))

    def test_no_reuse_of_aliases_incomplete_votes_or_changed_basis(self):
        for change in ("alias", "modified", "opinions", "blank", "quote", "changed-input"):
            decision = complete(deepcopy(self.packet), "Third")
            left = deepcopy(self.left)
            first = decision["cases"][0]
            if change == "alias":
                decision["reviewer"] = "  LEFT "
            if change == "modified":
                left["cases"][0]["rationale"] = "Changed"
            if change == "opinions":
                decision["opinions"][0][0]["verdict"] = "supports"
            if change == "blank":
                first["rationale"] = ""
            if change == "quote":
                first.update(verdict="unresolved", quote=first["input"]["passage"])
            if change == "changed-input":
                first["input"]["market"] = "US"
            with self.subTest(change=change), self.assertRaises(ValueError):
                adjudicate(self.rows, left, self.right, decision)
        self.left["cases"][0]["verdict"] = "unresolved"
        with self.assertRaises(ValueError):
            adjudication_packet(self.rows, self.left, self.right)

    def test_offline_workflow_preserves_unresolved_separately_on_both_panels(self):
        with TemporaryDirectory() as tmp:
            paths = [Path(tmp) / f"{i}.json" for i in range(3)]
            for rows, reads in [(self.rows, 4), (challenge_cases(), 1)]:
                left = complete(review_packet(rows), "One")
                right = complete(review_packet(rows), "Two")
                left["cases"][0].update(
                    verdict="supports",
                    quote=rows[0]["input"]["passage"],
                    rationale="</script><script>example</script>",
                )
                for p, data in zip(paths[:2], (left, right), strict=True):
                    p.write_text(json.dumps(data))
                html = adjudication_report(paths[:2])
                self.assertNotIn("</script><script>example", html)
                packet = json.loads(html.split('type="application/json">')[1].split("</script>")[0])
                complete(packet, "Three")
                packet["cases"][0]["verdict"] = "unresolved"
                paths[2].write_text(json.dumps(packet))
                result = adjudication_report(paths)
                self.assertEqual(result["disputed"], [rows[0]["id"]])
                self.assertEqual(result["unresolved"], result["disputed"])
                self.assertEqual(result["comparison"]["scored"], (len(rows) - 1) * reads)
                self.assertEqual(result["comparison"]["unresolved_reads"], reads)
