"""Evidence forecasts, shopper interruptions and exact trajectory scoring are separate."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import study_recording
from assurance_lab.commerce.application import calibration as study
from assurance_lab.commerce.domain import calibration as policy
from assurance_lab.evaluation.adapters.archive import read_recording
from assurance_lab.governance.adapters.ledger import journal


def response(choice, p=0, quote=""):
    return {"choice": choice, "sufficient_pct": p, "quote": quote}


def call(result):
    return {"result": result, "ms": 5, "input_tokens": 12, "output_tokens": 10}


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.rows = read_recording("calibration")["rows"]

    def test_replay_uses_only_visible_evidence_and_one_offered_result(self):
        row = next(r for r in self.rows if r["id"] == "finish")
        first = policy.view(row, False)
        self.assertNotIn(row["later"], first["notes"])
        read = Mock(side_effect=[call(response("investigate")), call(response("ask_variant"))])
        lookup = Mock(return_value=row["later"])
        trial = study.journey("selective", first, read, lookup)
        self.assertEqual(trial["actual"], ["investigate", "ask_variant"])
        self.assertEqual(trial["tokens"], 44)
        lookup.assert_called_once_with(row["lookup"])
        self.assertEqual(read.call_args_list[1].args[0], policy.view(row, True))
        self.assertEqual(first["notes"], row["notes"])
        read = Mock(return_value=call(response("investigate")))
        with self.assertRaises(ValueError):
            study.journey("selective", first, read, lookup)
        self.assertEqual(lookup.call_count, 2)

    def test_no_unoffered_lookup_or_fallback_after_failure(self):
        for mode in policy.MODES:
            lookup = Mock()
            result = study.journey(
                mode, policy.view(self.rows[0], False), lambda _: call(None), lookup
            )
            self.assertEqual(result["actual"], ["failed"])
            with self.assertRaises(ValueError):
                study.journey(
                    mode,
                    policy.view(self.rows[0], True),
                    lambda _: call(response("investigate")),
                    lookup,
                )
            lookup.assert_not_called()

    def test_decision_contract_and_brier_boundaries(self):
        data = policy.view(self.rows[0], False)
        for invalid in [
            response("support", 100, "made up"),
            response("support", False, "Wren"),
            response("ask_user_to_research"),
            response("hold", -1),
            response("hold", 101),
            response("hold", 10, "Wren"),
            response("hold", 1.2),
        ]:
            with self.assertRaises(ValueError):
                policy.check(data, invalid)
        states = [
            {"id": str(p), "expected": "support", "result": response("support", p, "Wren")}
            for p in (0, 25, 75, 100)
        ]
        result = policy.reliability([*states, {"id": "x", "expected": "hold", "result": None}])
        self.assertEqual([b["n"] for b in result["bins"]], [1, 1, 2])
        self.assertEqual(result["brier"], (1 + 0.75**2 + 0.25**2) / 4)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["underconfident"], ["0"])
        self.assertIsNone(policy.reliability([])["brier"])
        self.assertEqual(policy.evidence_outcome("uncertain", "same"), "unsupported")
        self.assertEqual(policy.evidence_outcome("same", "changed"), "wrong")

    def test_bounded_study_is_blind_and_a_second_start_is_refused(self):
        with TemporaryDirectory() as directory:
            record = journal(Path(directory) / "calibration.sqlite")
            model = Mock()
            model.name = study.MODEL
            model.complete.return_value = response("hold")

            def run():
                return study.run(
                    self.rows,
                    model,
                    lambda f: (f(), {"ms": 1, "input_tokens": 1, "output_tokens": 1}),
                    record,
                )

            result = run()
            with self.assertRaises(ValueError):
                run()
            self.assertEqual(len(result["calls"]), 48)
            inputs = [c.args[1] for c in model.complete.call_args_list]
            self.assertEqual(len(inputs), 48)
            self.assertEqual(inputs[:24], inputs[24:][::-1])
            for data in inputs:
                self.assertEqual(set(data), {"question", "notes", "available_lookup"})
            for row, data in zip(self.rows, inputs[:16], strict=True):
                self.assertEqual(data["notes"], row["notes"])

    def test_recording_rejects_input_label_usage_and_quote_changes(self):
        for k, v in (
            ("input", "other"),
            ("after", True),
            ("ms", 0),
            ("result", response("support", 92, "invented")),
        ):
            report = read_recording("calibration-reads")["report"]
            report["calls"][0][k] = v
            with self.assertRaises(ValueError):
                study.replay(self.rows, report, [])
            with (
                patch.object(study, "RECORDING", study.fingerprint(report)),
                self.assertRaises(ValueError),
            ):
                study.replay(self.rows, report, [])
        self.rows[0]["expected"] = "review"
        with self.assertRaises(ValueError):
            list(policy.schedule(self.rows))

    def test_timing_of_questions_is_distinct_from_wrong_or_missing_questions(self):
        def grade(actual, target):
            return policy.score(
                [{"id": "a", "actual": actual, "target": target, "tokens": 0, "ms": 1, "calls": 1}]
            )

        early = grade(["ask_variant"], ["investigate", "ask_variant"])
        self.assertEqual(early["early_ask"], ["a"])
        self.assertEqual(early["final"], 1)
        self.assertEqual(early["paths"], 0)
        wrong = grade(["ask_market"], ["ask_product"])
        self.assertEqual(wrong["wrong_ask"], wrong["missed_ask"])
        self.assertEqual(wrong["wrong_ask"], ["a"])

    def test_saved_trajectories_and_historical_abstentions(self):
        with patch(
            "assurance_lab.harness.adapters.live.LiveModel.complete", side_effect=AssertionError
        ):
            result = study_recording("calibration")["study"]
        self.assertEqual(result["release"], "hold")
        self.assertEqual(result["changes"], [])
        pairs = [o for o in result["merchant"]["outcomes"] if "direct" in o]
        self.assertEqual(len(pairs), 5)
        self.assertEqual({o["direct"]["grade"] for o in pairs}, {"correct"})
        self.assertEqual(
            {o["direct"]["id"] for o in pairs}, {"02-direct", "06-direct", "12-direct"}
        )
        self.assertEqual(len(result["rounds"]), 2)
        for i, trial in enumerate(result["rounds"]):
            self.assertEqual(trial["calibration"]["n"], 24)
            self.assertEqual(trial["calibration"]["sufficient"], 8)
            scores = trial["scores"]
            self.assertEqual(scores["selective"]["paths"], 16)
            self.assertEqual(scores["selective"]["calls"], 22)
            self.assertEqual(len(scores["selective"]["asked"]), 6)
            self.assertEqual(scores["stop"]["final"], 11)
            self.assertEqual(scores["always"]["late_ask"], ["country"])
            self.assertEqual(scores["always"]["unnecessary"], ["country", "direct"])
            counts = result["merchant"]["totals"]
            self.assertEqual(counts["original"][i]["missing_bypassed"], 1)
            self.assertEqual(counts["scoped_change"][i]["appropriate"], 2)
            self.assertEqual(counts["scoped_change"][i]["avoidable"], i)
            for route in counts.values():
                self.assertEqual(sum(route[i].values()) - route[i]["missing_bypassed"], 24)
