"""A reader cannot change the evidence or schema of a reserved study request."""

import unittest
from copy import deepcopy
from unittest.mock import Mock

from assurance_lab.bootstrap import cost_inputs
from assurance_lab.commerce.application import adaptive, cost_study, failures
from assurance_lab.evaluation.adapters.archive import read_recording


class StudyRecordingTests(unittest.TestCase):
    def record(self, study, inputs, complete):
        reader = Mock()
        reader.name = study.MODEL
        reader.complete.side_effect = complete
        events = []

        def measure(call):
            self.assertEqual(events[-1][0], "reserved")
            return call(), {"ms": 1, "input_tokens": 1, "output_tokens": 1}

        report = study.run(
            **inputs, model=reader, measure=measure, record=lambda k, v: events.append((k, v))
        )
        calls = report["calls"]
        self.assertEqual(reader.complete.call_count, len(calls))
        self.assertEqual([v for k, v in events if k == "measured"], calls)
        return calls

    def test_replaced_excerpt_fails_in_each_recording_path(self):
        def invent(prompt, state, schema, tokens):
            stop = {"action": "stop", "reason": "test"}
            answer = {"finding": "supports", "quote": "invented excerpt", "reason": "test"}
            if "initial" in state:
                state["initial"] = answer["quote"]
                return {**stop, **answer}
            if tokens == 400:
                return stop
            state["notes"]["first"] = answer["quote"]
            answer["source"] = "first"
            return {"choice": stop, "answer": answer} if tokens == 650 else answer

        for study, inputs, count in (
            (failures, read_recording("failures"), 48),
            (adaptive, read_recording("adaptive"), 96),
            (cost_study, cost_inputs(), 96),
        ):
            with self.subTest(study=study.__name__):
                calls = self.record(study, inputs, invent)
                self.assertEqual(len(calls), count)
                for call in calls:
                    self.assertEqual(call["result"] is None, call["arm"] != "choice")

    def test_changed_requests_fail_without_tainting_later_calls_or_prior_answers(self):
        saved = read_recording("cost-reads")["report"]["calls"]
        responses = iter(deepcopy(saved))
        previous = None

        def complete(prompt, state, schema, tokens):
            nonlocal previous
            call = next(responses)
            result = call["result"]
            if call["request"] == 1:
                schema["properties"]["choice"]["required"].clear()
            elif call["request"] == 2:
                state["estimated_lookup"]["usd"] = 1
            elif call["request"] == 3:
                state["notes"]["initial"] = state["notes"].pop("initial")
            if previous:
                previous["answer"]["quote"] = "changed after return"
            previous = result
            return result

        calls = self.record(cost_study, cost_inputs(), complete)
        self.assertEqual([c["input"] for c in calls], [c["input"] for c in saved])
        self.assertEqual(
            [c["result"] for c in calls], [None] * 3 + [c["result"] for c in saved[3:]]
        )
