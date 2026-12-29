"""Invariants for retrospective coverage, scoped selection and investigation replay."""

import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from assurance_lab.bootstrap import completeness_report, merchant_repeats
from assurance_lab.commerce.application.completeness import evaluate
from assurance_lab.commerce.domain.completeness import REQUIREMENTS, coverage, omit_redundant
from tests.merchant_study import ROOT


class EvidenceChecklistTests(unittest.TestCase):
    def test_delete_each_required_fact_and_preserve_unrelated_ones(self):
        rows = merchant_repeats()
        self.assertEqual(set(REQUIREMENTS), {r["topic"] for r in rows})
        for row in rows:
            if row["stage"] != "extended":
                continue
            topic = row["topic"]
            original = row["input"]["passage"]
            self.assertFalse(coverage(topic, [original])["missing"])
            for name, span in REQUIREMENTS[topic].items():
                with self.subTest(topic=topic, detail=name):
                    clipped = original.replace(span, "")
                    self.assertEqual(coverage(topic, [clipped, clipped])["missing"], [name])
                    self.assertFalse(coverage(topic, [span, clipped])["missing"])

    def test_availability_requires_variant_status_not_button(self):
        brief = "For £31 it is 20 Smooth, 20 Morning and 20 Decaf. There is an Add to cart control."
        result = coverage("Variants versus availability", [brief])
        self.assertEqual(result["missing"], ["Availability of that variant"])
        self.assertEqual(len(result["found"]), 1)

    def test_no_conflict_inferred_from_absence(self):
        topic = "Conflicting methods"
        empty = coverage(topic, [])
        self.assertEqual(len(empty["missing"]), 2)
        self.assertFalse(empty["conflict"])
        row = next(
            r for r in merchant_repeats() if r["topic"] == topic and r["stage"] == "extended"
        )
        self.assertTrue(coverage(topic, [row["input"]["passage"]])["conflict"])


class ExcerptTests(unittest.TestCase):
    def setUp(self):
        base = {
            "file": "a",
            "source": "https://example.org/p?variant=1",
            "cited": True,
            "captured": "2026-12-29",
            "review_by": "2026-12-31",
            "passage": "Listed.",
        }
        self.plan = {
            "remaining": 0,
            "sources": [base, base | {"file": "b", "passage": "Listed. Out of stock."}],
        }

    def test_exact_same_page_prefix_is_redundant_in_either_order_and_plan_is_preserved(self):
        for reverse in (False, True):
            plan = deepcopy(self.plan)
            if reverse:
                plan["sources"].reverse()
            result = omit_redundant(plan)
            self.assertEqual(len(plan["sources"]), 2)
            self.assertEqual([r["file"] for r in result["sources"]], ["b"])

    def test_keep_independent_sources_dates_variants_near_matches_and_overflow(self):
        for change in (
            {"cited": False},
            {"captured": "2026-12-28"},
            {"review_by": "2026-12-30"},
            {"source": "https://example.org/p?variant=2"},
            {"source": "https://another.org/p?variant=1"},
            {"passage": "Other. Listed."},
            {"passage": "Listed.Out"},
            {"passage": "Listed.ish"},
            {"passage": "Different."},
        ):
            with self.subTest(change=change):
                plan = deepcopy(self.plan)
                plan["sources"][1].update(change)
                self.assertIs(omit_redundant(plan), plan)
        for plan in (
            self.plan | {"remaining": 1},
            self.plan | {"sources": []},
            self.plan | {"sources": self.plan["sources"][:1]},
        ):
            self.assertIs(omit_redundant(plan), plan)


class CompletenessReplayTests(unittest.TestCase):
    def test_bundled_results_match_offline_replay_without_live_calls_or_changes(self):
        with (
            patch(
                "assurance_lab.harness.adapters.live.LiveModel.complete", side_effect=AssertionError
            ),
            patch("assurance_lab.bootstrap.passage_release", side_effect=AssertionError),
        ):
            report = completeness_report()
        self.assertEqual(report, json.loads((ROOT / "merchant-completeness.json").read_text()))
        self.assertEqual(len(report["groups"]), 6)
        for name, expected in {
            "short": (24, 0, 8, 0, 8922),
            "both": (48, 24, 0, 8, 19016),
            "prefix": (24, 24, 0, 4, 10094),
        }.items():
            total = report["summary"][name]
            self.assertEqual(total["assigned"], 24)
            self.assertEqual(
                tuple(
                    total[k]
                    for k in ("reads", "complete", "decisive_with_gaps", "review", "tokens")
                ),
                expected,
            )
        self.assertEqual(len(report["prior"]), 4)
        gaps = {r["id"] for r in report["prior"] if r["missing"]}
        self.assertEqual(gaps, {"4a0dd42e8c1b8294", "0e5353df2f973b0d"})

    def test_complete_does_not_imply_decisive_and_removed_reviews_are_visible(self):
        groups = {r["topic"]: r["trials"] for r in completeness_report()["groups"]}
        for i in range(4):
            stock = groups["Variants versus availability"]
            self.assertEqual(
                [stock[k][i]["action"] for k in ("short", "both", "prefix")],
                ["supports", "review", "contradicts"],
            )
            for mode in ("both", "prefix"):
                process = groups["Conflicting methods"][mode][i]
                self.assertFalse(process["missing"])
                self.assertTrue(process["conflict"])
                self.assertEqual(process["action"], "review")
        route = groups["Collection route exceptions"]["both"]
        self.assertEqual(
            [t["quote_gaps"] for t in route], [["Applicable drop-off route"], [], [], []]
        )

    def test_tampering_or_substitution_blocks_comparison(self):
        rows = merchant_repeats()
        doc = json.loads((ROOT / "merchant-repeat-run.json").read_text())["report"]
        with self.assertRaises(ValueError):
            evaluate(rows, doc | {"rows": doc["rows"][1:]})
        rows[0]["input"]["product"] = "Similar product"
        with self.assertRaises(ValueError):
            evaluate(rows, doc)
