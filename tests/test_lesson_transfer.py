"""Learning diagnostics run on frozen data with no release or project writes."""

import json
import unittest
from copy import deepcopy
from dataclasses import replace
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import lesson_inputs, study_recording
from assurance_lab.commerce.application import lessons as app
from assurance_lab.commerce.domain import lessons as policy
from assurance_lab.evaluation.adapters.archive import read_recording


class LessonTransferTests(unittest.TestCase):
    def setUp(self):
        self.inputs = lesson_inputs()
        self.panel = self.inputs["panel"]

    def test_blind_states_rotated_order_and_isolated_arms(self):
        seen = []
        lesson = self.inputs["version"]["proposal"]["lesson"]
        skill = self.inputs["skill"].instructions

        def invoke(key, arm, instructions, state):
            if arm == "triage":
                self.assertNotIn(lesson, instructions)
                self.assertEqual("updates" in state, key == "after")
                self.assertEqual("previous" in state, key == "after")
                self.assertNotIn("before", state)
                self.assertNotIn("after", state)
                return {"result": None}
            seen.append(arm)
            self.assertEqual(lesson in instructions, arm in ("lesson", "both"))
            self.assertEqual(skill in instructions, arm in ("skill", "both"))
            self.assertEqual(set(state), {"claim", "records", "remaining"})
            self.assertEqual(list(state["records"]), ["R0", "R1", "R2"][: 3 - state["remaining"]])
            return {"result": {"action": "next" if state["remaining"] else "unknown"}}

        journeys, rounds = app.execute(**self.inputs, invoke=invoke)
        self.assertEqual(len(seen) + len(rounds), policy.LIMIT)
        self.assertEqual(len(journeys), 32)
        for arm in policy.ARMS:
            for position in range(4):
                self.assertEqual(seen[3 * position :: 12].count(arm), 2)
        with self.assertRaises(ValueError):
            app.reserve(98, "test", "minimal", "", {})

    def test_refuse_stale_lesson_changed_skill_and_panel_before_any_provider_call(self):
        model = Mock()
        model.name = app.MODEL
        changed = deepcopy(self.panel)
        changed["cases"][0]["answer"] = "unknown"
        for update in [
            {"panel": changed},
            {"version": dict(self.inputs["version"], id="old")},
            {"skill": replace(self.inputs["skill"], instructions="other")},
        ]:
            record = Mock()
            with self.assertRaises(ValueError):
                app.run(
                    **{**self.inputs, **update}, model=model, measure=lambda f: f(), record=record
                )
            record.assert_not_called()
        model.complete.assert_not_called()

    def test_reformatting_does_not_change_observation_requests_or_replay(self):
        report = read_recording("lessons")["report"]

        def requests(panel, calls):
            model = Mock()
            model.name = app.MODEL
            model.complete.side_effect = [c["result"] for c in calls]
            run = app.run(
                **{**self.inputs, "panel": panel},
                model=model,
                measure=lambda f: (f(), {}),
                record=Mock(),
            )
            self.assertEqual([c["input"] for c in run["calls"]], [c["input"] for c in calls])
            return [json.dumps(c.args, ensure_ascii=False) for c in model.complete.call_args_list]

        control = requests(self.panel, report["calls"])
        self.assertEqual(len(control), 84)
        _, state, schema, _ = json.loads(control[-1])
        self.assertEqual(schema["required"], list("abcdefgh"))
        self.assertEqual(list(state["updates"]), ["f", "b"])
        self.assertEqual(list(state["previous"]), list("abcdefgh"))
        self.assertEqual(list(state["previous"]["a"]), ["route", "reason", "challenge"])
        for section in ("events", "updates", "previous"):
            panel, saved = deepcopy(self.panel), deepcopy(report)
            if section == "previous":
                first = saved["calls"][-2]
                first["result"] = {
                    k: dict(reversed(list(v.items())))
                    for k, v in reversed(list(first["result"].items()))
                }
            else:
                panel[section] = dict(reversed(list(panel[section].items())))
            with self.subTest(section=section):
                self.assertEqual(requests(panel, saved["calls"]), control)
                result = app.replay(**{**self.inputs, "panel": panel}, report=saved)
                self.assertEqual([r["id"] for r in result["triage"]], list("abcdefgh"))

    def test_reservation_precedes_read_failure_and_no_retry(self):
        model = Mock()
        model.name = app.MODEL
        record = Mock()

        def interrupted(call):
            self.assertEqual(record.call_args.args[0], "reserved")
            raise RuntimeError("unverified usage")

        with self.assertRaises(RuntimeError):
            app.run(**self.inputs, model=model, measure=interrupted, record=record)
        self.assertEqual(record.call_count, 2)
        model.complete.assert_not_called()

    def test_reject_unseen_quote_wrong_text_duplicate_and_exhausted_lookup(self):
        state = policy.visible(self.panel["cases"][0], 0)
        quote = {"source": "R0", "quote": "Alto lantern"}
        decision = {"action": "yes", "reason": "archived", "citations": [quote]}
        self.assertTrue(policy.accept(state, decision))
        for refs in (
            [],
            [dict(quote, source="R1")],
            [dict(quote, quote="altered")],
            [quote, quote],
        ):
            self.assertFalse(policy.accept(state, dict(decision, citations=refs)))
        next_read = dict(decision, action="next", citations=[])
        self.assertTrue(policy.accept(state, next_read))
        self.assertFalse(policy.accept(dict(state, remaining=0), next_read))
        self.assertFalse(policy.accept({"events": self.panel["events"]}, {}))

    def test_equal_answer_can_be_early_or_late_and_failures_stay_in_recall(self):
        def read(action, ref="R0"):
            return {
                "result": {"action": action, "citations": [{"source": ref}]} if action else None,
                "input_tokens": 1,
                "output_tokens": 1,
                "ms": 50,
            }

        report, terminal = self.panel["cases"][:2]
        late = policy.grade(report, [read("next"), read("yes")])
        early = policy.grade(terminal, [read("no")])
        failed = policy.grade(report, [read(None)])
        self.assertEqual(late["extra"], 1)
        self.assertTrue(early["early"] and early["unsupported"])
        self.assertFalse(late["path"] or early["path"] or failed["path"])
        total = policy.summary([late, early, failed], 3)
        self.assertEqual(total["correct"], 2)
        self.assertEqual(total["recall"], 1 / 3)
        self.assertEqual(total["precision"], 0.5)
        self.assertFalse(
            policy.compare([{"id": "one", "runs": {"a": early, "b": late}}], "a", "b")["retest"]
        )

    def test_replay_binds_each_branch_usage_and_blind_inputs(self):
        original = read_recording("lessons")["report"]
        for change in (
            {"ms": True},
            {"result": {"action": "next"}},
            {"extra": 1},
            {"input": "changed"},
        ):
            altered = deepcopy(original)
            altered["calls"][0].update(change)
            with self.assertRaises(ValueError):
                app.replay(**self.inputs, report=altered)
            with (
                patch.object(app, "RECORDING", app.fingerprint(altered)),
                self.assertRaises(ValueError),
            ):
                app.replay(**self.inputs, report=altered)

    def test_lab_is_offline_and_does_not_activate_the_draft(self):
        with patch("assurance_lab.harness.adapters.live.post") as provider:
            result = study_recording("lessons")["study"]
            self.assertEqual(result["release"], "hold")
            self.assertEqual(len(result["triage"]), 8)
            self.assertEqual(len(result["cases"]), 8)
            self.assertLessEqual(result["usage"]["calls"], 98)
            self.assertEqual(
                result["usage"]["calls"], sum(t["calls"] for t in result["totals"].values()) + 2
            )
            self.assertFalse(study_recording("authority")["study"]["memory"]["active"])
            provider.assert_not_called()

    def test_frozen_contrasts_and_reference_disagreement_survive_replay(self):
        result = study_recording("lessons")["study"]
        self.assertEqual(result["usage"]["calls"], 84)
        self.assertEqual(
            {k: v["path"] for k, v in result["totals"].items()},
            {"minimal": 7, "lesson": 6, "skill": 7, "both": 7},
        )
        self.assertEqual(result["comparisons"][0]["regressed"], ["revision"])
        self.assertFalse(any(item["retest"] for item in result["comparisons"][:2]))
        cases = {r["id"]: r for r in result["cases"]}
        self.assertTrue(cases["revision"]["runs"]["lesson"]["early"])
        self.assertEqual(cases["copies"]["answer"], "conflict")
        self.assertEqual({r["answer"] for r in cases["copies"]["runs"].values()}, {"unknown"})
        self.assertTrue(all(e["before"]["match"] and e["after"]["match"] for e in result["triage"]))
        self.assertEqual(result["triage"][0]["before"]["choice"]["route"], "pattern")
        self.assertEqual(result["triage"][0]["after"]["choice"]["route"], "case")
