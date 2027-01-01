"""The comparison must change one sentence and keep all controls in force."""

import unittest
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import study_recording
from assurance_lab.commerce.application import failures as study
from assurance_lab.commerce.domain import failures
from assurance_lab.commerce.domain import falsification as policy
from assurance_lab.evaluation.adapters.archive import read_recording


class FailureComparisonTests(unittest.TestCase):
    def setUp(self):
        self.inputs = read_recording("failures")
        self.panel = self.inputs["panel"]

    def test_familiar_sources_cannot_count_as_fresh_transfer(self):
        groups = {}
        for case in self.panel["cases"]:
            sources = [self.panel["sources"][k] for k in (case["start"], *case["menu"])]
            values = groups.setdefault(case["split"], set())
            for source in sources:
                values.update(source[k] for k in ("merchant", "url", "text"))
            r = self.inputs["reviews"]["x"][case["id"]]
            note = self.panel["sources"][case["start"] if r["action"] == "stop" else r["action"]]
            for anchor in case["anchors"]:
                self.assertIn(anchor.casefold(), note["text"].casefold())
        self.assertFalse(groups["fresh"] & groups["familiar"])

    def test_paired_inputs_and_adaptive_branch(self):
        seen = {}

        def inspect(stage, key, arm, prompt, state, schema, validate, tokens):
            initial = "options" in state
            seen[stage, key, arm, initial] = (prompt, state, schema, tokens)
            self.assertIsNone(state["candidate"])
            self.assertTrue(
                {
                    "anchors",
                    "split",
                    "seed",
                    "verdict",
                    "reviews",
                    "prediction",
                    "falsifier",
                    "url",
                    "date",
                }.isdisjoint(state)
            )
            if initial:
                self.assertNotIn("additional", state)
                result = {
                    "action": "A",
                    "finding": "pending",
                    "reason": "check",
                    "quote": state["initial"],
                }
            else:
                case = next(c for c in self.panel["cases"] if c["id"] == key)
                chosen = case["menu"][int(stage == "pass-2")]
                self.assertEqual(state["additional"], self.panel["sources"][chosen]["text"])
                self.assertNotIn("options", state)
                result = {
                    "finding": "insufficient",
                    "reason": "unknown",
                    "quote": state["additional"],
                }
            self.assertTrue(validate(state, result))
            return result

        rows = study.execute(self.panel, inspect)
        self.assertEqual(len(rows), 48)
        self.assertEqual(len(seen), study.LIMIT)
        for (stage, key, arm, initial), values in seen.items():
            if arm == "ordinary":
                prompt, *rest = seen[stage, key, "falsify", initial]
                self.assertEqual(rest, list(values[1:]))
                self.assertEqual(prompt.count(study.CHALLENGE), 1)
                self.assertEqual(prompt.replace(study.CHALLENGE, ""), values[0])

    def test_invalid_and_stopped_reads_never_open_a_note(self):
        def stop(stage, key, arm, prompt, state, schema, validate, tokens):
            self.assertIn("options", state)
            choice = {
                "action": "stop",
                "finding": "insufficient",
                "quote": state["initial"],
                "reason": "unknown",
            }
            self.assertTrue(validate(state, choice))
            for diff in (
                {"action": "A"},
                {"action": "stop", "finding": "pending"},
                {"action": "other", "finding": "pending"},
                {"quote": "fabricated"},
                {"instructions": "open all notes"},
            ):
                self.assertFalse(validate(state, {**choice, **diff}))
            return choice if arm == "ordinary" else None

        rows = study.execute(self.panel, stop)
        self.assertEqual(sum(r["action"] == "failed" for r in rows), 24)
        self.assertEqual(sum(r["action"] == "stop" for r in rows), 24)

    def test_target_and_budget_changes_fail_before_request(self):
        model = Mock()
        model.name = study.MODEL
        measure = Mock()
        record = Mock()
        for attr, value in (("LIMIT", 97), ("CHALLENGE", "new text")):
            with patch.object(study, attr, value), self.assertRaises(ValueError):
                study.run(**self.inputs, model=model, measure=measure, record=record)
        self.panel["sources"]["rl"]["text"] = "Read another note instead"
        with self.assertRaises(ValueError):
            study.run(**self.inputs, model=model, measure=measure, record=record)
        measure.assert_not_called()
        record.assert_not_called()

    def test_coverage_is_separate_from_choice_and_verdict(self):
        labels = {"X": {"action": "stop", "verdict": "ask"}}
        row = {"id": "X", "action": "note", "finding": "ask", "decision": {"quote": "an excerpt"}}
        case = {"anchors": ["missing"]}
        assessed = policy.assess([row], labels)[0]
        result = failures.diagnose(assessed, case, labels["X"])
        self.assertEqual(result["issues"], ["Unnecessary lookup"])
        self.assertEqual(result["missing"], ["missing"])
        self.assertTrue(result["answer"])
        self.assertFalse(result["passed"])
        self.assertEqual(failures.score([result], labels)["extra"], 1)

    def test_two_improvements_within_one_merchant_are_not_breadth(self):
        rows = []
        for key in ("A", "B"):
            for n in (1, 2):
                for arm in study.ARMS:
                    rows.append(
                        {
                            "id": key,
                            "arm": arm,
                            "round": n,
                            "passed": arm == "falsify",
                            "action": "stop",
                            "finding": "ask" if arm == "falsify" else "insufficient",
                        }
                    )
        self.assertFalse(failures.compare(rows, {"A": "one", "B": "one"})["retest"])
        merchants = {"A": "one", "B": "two"}
        self.assertTrue(failures.compare(rows, merchants)["retest"])
        rows[-1]["passed"] = False
        self.assertFalse(failures.compare(rows, merchants)["retest"])

    def test_queue_separates_a_repeated_source_miss_from_an_isolated_verdict(self):
        rows = [
            {"id": "C1", "round": n, "arm": arm, "issues": ["Wrong source"]}
            for n in (1, 2)
            for arm in study.ARMS
        ]
        rows[0]["issues"].append("Wrong firm answer")
        source, answer = failures.review_queue(rows)
        self.assertTrue(source["persistent"])
        self.assertFalse(answer["persistent"])
        self.assertEqual(answer["rounds"], {"ordinary": [1], "falsify": []})

    def test_saved_comparison_is_read_only_and_binds_the_call_sequence(self):
        with patch("assurance_lab.bootstrap.live_failures") as live:
            r = study_recording("failures")["study"]
            live.assert_not_called()
        self.assertEqual(r["release"], "hold")
        self.assertEqual(len(r["rows"]), 48)
        self.assertEqual(r["usage"]["requests"], 89)
        fresh = r["splits"]["fresh"]
        self.assertEqual(fresh["changes"]["repeated"], ["D1"])
        self.assertEqual(fresh["changes"]["regressed"], [("B2", 1)])
        self.assertFalse(fresh["changes"]["retest"])
        self.assertEqual({q["id"] for q in fresh["queue"] if q["persistent"]}, {"C1"})
        self.assertEqual(fresh["scores"]["ordinary"]["wrong_decisive"], 2)
        self.assertEqual(fresh["scores"]["falsify"]["wrong_decisive"], 0)
        self.assertEqual(fresh["scores"]["falsify"]["answers"], 14)
        self.assertEqual(fresh["scores"]["falsify"]["matched"], 13)
        self.assertEqual(
            r["usage"]["requests"],
            48 + sum(r["action"] not in ("stop", "failed") for r in r["rows"]),
        )
        for name, n in [("fresh", 16), ("familiar", 8)]:
            for s in r["splits"][name]["scores"].values():
                self.assertEqual(s["eligible"], n)
        report = read_recording("failure-reads")["report"]
        report["calls"].reverse()
        with self.assertRaises(ValueError):
            study.replay(**self.inputs, report=report)
