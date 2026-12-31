"""No paid operations. Check blindness, held-out transfer and replay from disk."""

import unittest
from copy import deepcopy
from dataclasses import replace
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import coffee_inputs, generalisation_inputs, study_recording
from assurance_lab.commerce.application import generalisation as study
from assurance_lab.commerce.domain import generalisation as policy
from assurance_lab.commerce.domain import pattern_mining
from assurance_lab.evaluation.adapters.archive import read_recording


class GeneralisationTests(unittest.TestCase):
    def test_review_agreement_and_same_twelve_handoffs(self):
        with patch("socket.socket", side_effect=AssertionError):
            result = study_recording("generalisation")["study"]
        self.assertEqual(result["release"], "hold")
        self.assertEqual(
            result["usage"], {"requests": 92, "tokens": 49623, "failed": 0, "p95_ms": 4646}
        )
        repeat = result["repeat"]
        self.assertIsNone(repeat["references"]["05"])
        self.assertEqual(repeat["references"]["12"], "pattern")
        self.assertEqual(repeat["original"]["12"], "case")
        self.assertEqual(repeat["unstable"], {"simple": ["11"], "skill": ["02"]})
        self.assertEqual([r["blind"]["flips"] for r in repeat["rounds"]], [["02"], ["11"], ["02"]])
        for arm, total in (("simple", 29), ("skill", 28)):
            self.assertEqual(sum(r["blind"][arm]["exact"] for r in repeat["rounds"]), total)
            for row in repeat["rounds"]:
                self.assertEqual(row["blind"][arm]["pattern_precision"], 0.75)
                self.assertEqual(row["blind"][arm]["pattern_recall"], 1)
        self.assertEqual(repeat["offline"]["pattern_recall"], 2 / 3)

    def test_grounding_scope_and_impact_are_separate(self):
        result = study_recording("generalisation")["study"]
        coffee = result["coffee"]["scores"]
        self.assertEqual(coffee["simple-1"]["overreach"], ["i", "k"])
        self.assertEqual(coffee["simple-1"]["errors"], [])
        for arm in ("simple-2", "skill-1", "skill-2"):
            self.assertTrue(coffee[arm]["grounded"])
            self.assertEqual(coffee[arm]["applicable"], ["i"])
            self.assertEqual(coffee[arm]["applied"], ["i"])
            self.assertFalse(coffee[arm]["improved_in_scope"])
        mixed = result["mixed"]["scores"]
        self.assertEqual(set(mixed), {"alone", "simple-2"})
        self.assertEqual(mixed["simple-2"]["applicable"], [])
        self.assertEqual(mixed["simple-2"]["regressed"], ["d"])

    def test_feature_search_holds_out_entire_merchants_and_breaks_on_formatting(self):
        rows = study_recording("transfer")["study"]["cases"]
        folds = pattern_mining.evaluate(rows)
        self.assertEqual(len(folds), 3)
        for fold in folds:
            self.assertEqual(
                fold["condition"], {"feature": "sentence endings", "side": "at least", "cut": 2}
            )
            changed = deepcopy(rows)
            for row in changed:
                if row["merchant"] == fold["merchant"]:
                    row["expected"] = "review"
            new = next(
                f for f in pattern_mining.evaluate(changed) if f["merchant"] == fold["merchant"]
            )
            self.assertEqual(new["flagged"], fold["flagged"])
            self.assertEqual(new["condition"], fold["condition"])
        scores = pattern_mining.compare(folds)
        self.assertEqual(scores["alerts"]["checks"], 16)
        self.assertEqual(scores["flagged"]["precision"], 3 / 7)
        self.assertEqual(scores["reformatted"]["recall"], 0)
        self.assertIsNone(pattern_mining.learn([]))
        rows[0]["agreed"] = False
        with self.assertRaises(ValueError):
            pattern_mining.evaluate(rows)

    def test_model_sees_only_archive_then_one_claim_and_the_proposed_text(self):
        params = coffee_inputs()
        notes, examples = policy.coffee_split(params["data"], params["cases"])
        calls = []

        def inspect(stage, key, arm, prompt, state, schema, valid, tokens):
            calls.append(stage)
            if stage == "discover":
                self.assertEqual(state, notes)
                self.assertNotIn("Vertuo", prompt)
                self.assertNotIn("SKU", prompt)
                self.assertTrue(
                    all(
                        set(doc) == {"text", "title", "date", "market", "publisher", "url"}
                        for doc in state.values()
                    )
                )
                return {
                    "route": "candidate",
                    "lesson": "idea",
                    "test": "check",
                    "boundary": "local",
                    "citations": [{"source": k, "quote": notes[k]["text"]} for k in ("N1", "N2")],
                }
            self.assertEqual(set(state), {"claim", "note", "candidate"})
            self.assertEqual(state["claim"], examples[key]["claim"])
            self.assertNotIn(state["note"]["publisher"], {d["publisher"] for d in notes.values()})
            self.assertEqual(
                state["candidate"],
                None
                if arm == "alone"
                else {"lesson": "idea", "test": "check", "boundary": "local"},
            )

        study.discover(notes, examples, params["skill"], inspect)
        self.assertEqual(calls, ["discover"] * 4 + ["transfer"] * 20)
        params["cases"][9]["sources"][1]["passage"] = notes["N1"]["text"]
        with self.assertRaises(ValueError):
            policy.coffee_split(params["data"], params["cases"])

    def test_malformed_outputs_bad_citations_or_missing_discoveries(self):
        params = generalisation_inputs()
        notes, _ = policy.split(params["data"])
        result = {
            "route": "candidate",
            "lesson": "idea",
            "boundary": "local",
            "test": "check",
            "citations": [{"source": k, "quote": notes[k]["text"]} for k in ("N1", "N2")],
        }
        self.assertTrue(policy.valid_discovery(notes, result))
        for key, value in (("source", "H1"), ("quote", "forged"), ("quote", " ")):
            bad = deepcopy(result)
            bad["citations"][0][key] = value
            self.assertFalse(policy.valid_discovery(notes, bad))
        result["citations"] *= 2
        self.assertFalse(policy.valid_discovery(notes, result))
        calls = []

        def failed(stage, *args):
            calls.append(stage)

        study.execute(params["data"], params["skill"], failed)
        self.assertEqual(calls.count("transfer"), 8)
        self.assertFalse(
            policy.valid_transfer(
                {"note": notes["N1"], "candidate": None},
                {"verdict": "supports", "reason": "why", "quote": "forged", "applies": "yes"},
            )
        )

    def test_protocol_drift_and_budget_fail_before_billing(self):
        params = generalisation_inputs()
        model = Mock()
        model.name = study.MODEL
        record = Mock()
        measure = Mock()
        params["skill"] = replace(params["skill"], instructions="changed")
        with self.assertRaises(ValueError):
            study.run(**params, model=model, measure=measure, record=record)
        prior = read_recording("pattern-reads")["prior"]
        prior["calls"].append(prior["calls"][0])
        with self.assertRaises(ValueError):
            study.run_coffee(
                **coffee_inputs(), prior=prior, model=model, measure=measure, record=record
            )
        record.assert_not_called()
        measure.assert_not_called()
        with self.assertRaises(ValueError):
            study.reserve(92, "transfer", "a", "alone", "", {}, {}, 500)
        with self.assertRaises(ValueError):
            study.verify(prior, prior["binding"], study.PROTOCOL, study.RECORDING, Mock())
