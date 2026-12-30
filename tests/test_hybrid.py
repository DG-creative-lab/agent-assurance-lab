"""Test decision boundaries, independent reads and frozen replay without provider access."""

import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import hybrid_inputs, study_recording, verify_hybrid
from assurance_lab.commerce.application.hybrid import MINIMAL, binding, replay, run, triage
from assurance_lab.commerce.domain.hybrid_study import baseline, schedule
from assurance_lab.governance.adapters.ledger import journal

USAGE = {"input_tokens": 100, "output_tokens": 20, "ms": 127}


class HybridTests(unittest.TestCase):
    def setUp(self):
        self.rows, self.skill = hybrid_inputs()
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Network")))
        self.model = Mock()
        self.model.name = "controlled"
        self.model.complete.side_effect = lambda instructions, data, schema, limit: {
            "verdict": "same",
            "quote": data["latest"],
        }
        self.binding = binding(self.model.name, self.skill)

    def execute(self, record):
        return run(self.rows, self.model, self.skill, lambda f: (f(), USAGE), record)

    def test_single_use_budget_masked_inputs_and_reuse(self):
        folder = Path(self.enterContext(TemporaryDirectory()))
        record = journal(folder / "pilot.sqlite")
        report = self.execute(record)
        self.assertEqual(self.model.complete.call_count, 112)
        for i, call in enumerate(self.model.complete.call_args_list):
            instructions, data, _, _ = call.args
            self.assertEqual(set(data), {"market", "product", "claim", "previous", "latest"})
            self.assertEqual(data, self.rows[i // 2]["input"])
            self.assertIn(instructions, (MINIMAL, MINIMAL + "\n\n" + self.skill.instructions))
        with self.assertRaises(ValueError):
            self.execute(record)
        summary = replay(self.rows, report, self.binding)["scores"]["all"]
        self.assertEqual(summary["minimal"]["missed"], 28)
        self.assertEqual(summary["hybrid_skill"]["requests"], 30)
        self.assertEqual(summary["hybrid_skill"]["input_tokens"], 3000)
        self.assertEqual(self.model.complete.call_count, 112)

    def test_no_model_for_clear_decisions_or_unsupported_bindings(self):
        read = Mock(side_effect=AssertionError("Unauthorised"))
        for row in self.rows[:2]:
            impact = baseline(row["input"])
            self.assertFalse(triage(impact, row["input"], read)["used_model"])
        for impact in (
            None,
            {"priority": "review", "claims": [{"reason": "scope"}]},
            {"priority": "review", "claims": [{"reason": "unresolved"}]},
            {"priority": "review", "claims": [{"reason": "quote_missing"}] * 2},
        ):
            self.assertEqual(triage(impact, {}, read), {"priority": "review", "used_model": False})

    def test_only_a_grounded_same_decision_can_lower_priority(self):
        data = self.rows[2]["input"]
        impact = baseline(data)
        for read in [
            Mock(side_effect=TimeoutError),
            Mock(return_value={"verdict": "same", "quote": data["previous"]}),
            Mock(return_value={"verdict": "same", "quote": " "}),
            Mock(return_value={"verdict": "same", "quote": data["latest"], "dismiss": True}),
            Mock(return_value={"verdict": "uncertain", "quote": ""}),
            Mock(return_value={"verdict": "changed", "quote": data["latest"]}),
        ]:
            self.assertEqual(triage(impact, data, read)["priority"], "review")
            read.assert_called_once_with(data)
        read = Mock(return_value={"verdict": "same", "quote": data["latest"]})
        self.assertEqual(triage(impact, data, read)["priority"], "watch")
        self.assertEqual(impact["priority"], "review")

    def test_modified_corpus_rejected_before_reservation(self):
        for key in ("id", "expected", "input"):
            rows = deepcopy(self.rows)
            rows[1][key] = "other"
            with self.assertRaises(ValueError):
                list(schedule(rows))

    def test_replay_requires_complete_matching_calls_usage_and_quotes(self):
        report = self.execute(Mock())
        for key, value in (
            ("input_tokens", 0),
            ("output_tokens", True),
            ("ms", -1),
            ("arm", "skill"),
            ("id", 2),
            ("request", 3),
            ("result", {"verdict": "same", "quote": "injected"}),
        ):
            changed = deepcopy(report)
            changed["calls"][0][key] = value
            with self.assertRaises(ValueError):
                replay(self.rows, changed, self.binding)
        with self.assertRaises(ValueError):
            replay(self.rows, report, self.binding | {"model": "unseen"})
        report["calls"].pop()
        with self.assertRaises(ValueError):
            replay(self.rows, report, self.binding)

    def test_interruption_preserves_reservation_and_stops(self):
        record = Mock()
        self.model.complete.side_effect = RuntimeError("interrupted")
        with self.assertRaises(RuntimeError):
            self.execute(record)
        self.assertEqual([call.args[0] for call in record.call_args_list], ["started", "reserved"])

    def test_published_report_replays_offline(self):
        saved = study_recording("sources")["hybrid"]
        self.assertEqual(verify_hybrid(saved["report"]), saved)
        scores = saved["analysis"]["scores"]
        self.assertEqual(scores["prices"]["rules"]["extra"], 8)
        self.assertEqual(scores["all"]["rules"]["requests"], 0)
        self.assertEqual(scores["fictional"]["skill"]["requests"], 24)
        self.assertEqual(scores["all"]["hybrid_skill"]["requests"], 30)

        self.assertEqual(scores["all"]["minimal"]["extra"], 0)
        self.assertEqual(scores["all"]["skill"]["extra"], 1)
        self.assertEqual(scores["all"]["hybrid_minimal"]["extra"], 1)
        self.assertEqual(scores["exploratory"]["without_value_shortcut"]["requests"], 48)
        self.assertEqual(scores["exploratory"]["without_value_shortcut"]["extra"], 0)
        self.assertEqual(saved["analysis"]["cases"][44]["rule"], "value_changed")
        self.assertEqual(saved["analysis"]["cases"][42]["decisions"]["skill"], "review")
        with patch("assurance_lab.harness.adapters.live.MODEL", "future-model"):
            self.assertEqual(verify_hybrid(saved["report"]), saved)
        saved["report"]["calls"][0]["ms"] += 1
        with self.assertRaises(ValueError):
            verify_hybrid(saved["report"])
