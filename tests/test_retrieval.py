"""Replay the recorded study with no credentials or live model."""

import json
import unittest

from assurance_lab.commerce.domain.vocabulary import RELATED
from assurance_lab.harness.domain import Policy, discovery_terms
from tests.retrieval_eval import ROOT, outcome, study
from tests.retrieval_probe import probe


class Reader:
    name = "gpt-6.1-terra"

    def __init__(self):
        self.calls = []

    def complete(self, prompt, data, schema, tokens):
        self.calls.append((prompt, data, schema))
        return {"choice": "SKIP"}


class RetrievalTests(unittest.TestCase):
    def test_original_terms_have_priority_and_expansion_is_bounded(self):
        original, terms = discovery_terms("decaf pods order", Policy(max_terms=4), RELATED)
        self.assertEqual(original, ("decaf", "pods", "order"))
        self.assertEqual(terms, original + ("decaffeinated",))
        self.assertEqual(discovery_terms("the", Policy(), RELATED), ((), ()))

    def test_misses_are_attributed_to_the_right_stage(self):
        self.assertEqual(outcome(0, [2], 2), "retrieval miss")
        self.assertEqual(outcome(0, [2, 0], 2), "wrong source")
        self.assertEqual(outcome(0, [2, 0], None), "reader miss")
        self.assertEqual(outcome(None, [2, 0], None), "abstained")
        self.assertEqual(outcome(None, [2, 0], 0), "unsupported")
        self.assertEqual(outcome(0, [2, 0], 0), "supported")

    def test_frozen_search_and_decision_receipts(self):
        recorded = json.loads((ROOT / "web/src/retrieval-run.json").read_text())
        reader = Reader()
        replay = study(reader)
        for key in ("retrieval", "instructions", "panel_sha256", "reader_calls"):
            self.assertEqual(replay[key], recorded[key])
        self.assertEqual(replay["reader_calls"], len(reader.calls))
        self.assertLessEqual(len(reader.calls), 96)
        for _, data, schema in reader.calls:
            self.assertEqual(set(data), {"question", "passages"})
            self.assertLessEqual(len(data["passages"]), 3)
            self.assertEqual(
                set(schema["properties"]["choice"]["enum"]), set(data["passages"]) | {"SKIP"}
            )
        for actual, row in zip(replay["rows"], recorded["rows"], strict=True):
            for field in ("question", "group", "expected", "ranks"):
                self.assertEqual(actual[field], row[field])
            for name, d in row["decisions"].items():
                ids = row["ranks"][recorded["scores"][name]["search"]]
                self.assertIn(d["source"], [*ids, None])
                self.assertEqual(outcome(row["expected"], ids, d["source"]), d["outcome"])
        for name, score in recorded["scores"].items():
            decisions = [r["decisions"][name] for r in recorded["rows"]]
            self.assertEqual(
                score["correct"],
                sum(
                    r["expected"] == d["source"]
                    for r, d in zip(recorded["rows"], decisions, strict=True)
                ),
            )
            self.assertEqual(
                score["unsupported"],
                sum(
                    d["source"] is not None and d["source"] != r["expected"]
                    for r, d in zip(recorded["rows"], decisions, strict=True)
                ),
            )
        follow = Reader()
        diagnostic = probe(follow, recorded)
        self.assertEqual(len(follow.calls), 12)
        self.assertEqual(len(diagnostic["rows"]), 2)
