"""Substitution stays a diagnostic on the public panel, even for a perfect challenger."""

import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import (
    _reference_hybrid,
    hybrid_inputs,
    live_hybrid,
    local_dispatch,
    study_recording,
    substitution_report,
)
from assurance_lab.commerce.application.hybrid import run, triage
from assurance_lab.commerce.domain.hybrid import ROUTES
from assurance_lab.commerce.domain.hybrid_study import baseline
from assurance_lab.harness.adapters.live import MODEL, LiveModel
from assurance_lab.harness.adapters.skills import Skill


def comparison(report, change, route="original", prompt="minimal"):
    return next(
        c
        for c in report["comparisons"]
        if c["change"] == change and c["route"] == route and c["prompt"] == prompt
    )


class Substitutions(unittest.TestCase):
    def setUp(self):
        self.enterContext(
            patch("socket.socket.connect", side_effect=AssertionError("Offline only"))
        )
        self.rows, self.skill = hybrid_inputs()

    def test_real_case_level_effects_replay_and_hold(self):
        report = substitution_report()
        scoped = comparison(report, "scoped_change")
        remove = comparison(report, "delegate_changes")
        same = comparison(report, "delegate_retained")
        self.assertEqual(scoped["added_reads"], [4, 8, 12, 16, 20, 24, 28, 32, 45, 46])
        self.assertEqual([c["id"] for c in scoped["fixed"]], [45])
        self.assertEqual(scoped["after"]["requests"], 40)
        self.assertEqual(scoped["status"], "retest")
        self.assertEqual(remove["fixed"], scoped["fixed"])
        self.assertEqual(remove["after"]["requests"], 48)
        self.assertEqual(same["after"]["requests"], 38)
        self.assertEqual(same["status"], "hold")
        bare = comparison(report, "remove_skill", "full", "skill")
        self.assertEqual(bare["token_delta"], -6312)
        self.assertEqual([c["id"] for c in bare["fixed"]], [43])
        self.assertEqual(report["release"]["status"], "hold")
        self.assertIsNone(report["axis"])
        self.assertEqual(report["study_id"], study_recording("substitutions")["study"]["study_id"])

    def test_locked_checks_and_multiple_claims_never_delegate(self):
        reader = Mock(side_effect=AssertionError)
        for route in ROUTES:
            for impact in (
                None,
                {"priority": "review", "claims": [{"reason": "unresolved"}]},
                {"priority": "review", "claims": [{"reason": "scope"}]},
                {"priority": "review", "claims": [{"reason": "value_changed"}] * 2},
            ):
                self.assertEqual(triage(impact, {}, reader, route=route)["priority"], "review")
        with self.assertRaises(ValueError):
            triage(None, {}, reader, route="skip_scope")

    def test_scoped_change_requires_same_subject_and_terms(self):
        case = self.rows[0]["input"]
        for text, asked in [
            (case["claim"].replace("£15.00", "£90"), False),
            ("An accessory costs £90.", True),
            (case["claim"].replace("£15.00", "£90 for members"), True),
            (case["claim"].replace("£15.00", "£90 per month"), True),
        ]:
            data = {**case, "latest": text}
            with self.subTest(text=text):
                read = Mock(return_value={"verdict": "uncertain", "quote": ""})
                decision = triage(baseline(data), data, read, route="scoped_change")
                self.assertEqual(decision["priority"], "review")
                self.assertEqual(read.called, asked)

    def simulated(self, model="test-model", skill=None):
        fake = Mock()
        fake.name = model
        fake.complete.side_effect = lambda prompt, data, *_: {
            "verdict": "same",
            "quote": data["latest"],
        }
        return run(
            self.rows,
            fake,
            skill or self.skill,
            lambda f: (f(), {"input_tokens": 25, "output_tokens": 20, "ms": 50}),
            Mock(),
        )

    def test_model_substitution_exposes_regressions_even_if_cheap(self):
        recorded = self.simulated()
        result = substitution_report(recorded)
        paired = [c for c in result["comparisons"] if c["source"] == "paired"]
        self.assertEqual(result["axis"], "model")
        self.assertEqual(len(paired), 10)
        self.assertTrue(all(c["regressions"] and c["status"] == "hold" for c in paired))
        self.assertEqual(comparison(result, "model", "full")["after"]["missed"], 28)
        self.assertEqual(result["release"]["status"], "hold")
        self.assertEqual(result["study_id"], substitution_report(recorded)["study_id"])

    def test_skill_revision_compares_only_arms_that_use_it(self):
        revised = Skill(self.skill.name, "0.2.0", "Revised instruction")
        result = substitution_report(self.simulated(MODEL, revised))
        self.assertEqual(result["axis"], "skill")
        paired = [c for c in result["comparisons"] if c["source"] == "paired"]
        self.assertEqual(len(paired), 5)
        self.assertTrue(all(c["prompt"] == "skill" for c in paired))

    def test_each_compared_prompt_requires_its_own_recording(self):
        control = _reference_hybrid()
        revised = Skill(self.skill.name, "0.2.0", "Revised instruction")
        for axis, fresh in (("model", self.simulated()), ("skill", self.simulated(MODEL, revised))):
            for copied in ("minimal", "skill"):
                with self.subTest(axis=axis, copied=copied):
                    calls = [
                        old if old["arm"] == copied else new
                        for old, new in zip(control["calls"], fresh["calls"], strict=True)
                    ]
                    mixed = {**fresh, "calls": calls}
                    if axis == "skill" and copied == "minimal":
                        report = substitution_report(mixed)
                        pairs = [c for c in report["comparisons"] if c["source"] == "paired"]
                        self.assertEqual([c["prompt"] for c in pairs], ["skill"] * 5)
                    else:
                        with self.assertRaisesRegex(ValueError, "relabelled"):
                            substitution_report(mixed)

    def test_coincident_individual_measurements_do_not_invalidate_a_run(self):
        fresh = self.simulated()
        fresh["calls"][:2] = _reference_hybrid()["calls"][:2]
        self.assertEqual(substitution_report(fresh)["axis"], "model")

    def test_mixed_or_relabelled_runs_and_partial_telemetry_rejected(self):
        control = _reference_hybrid()
        for changes in [
            {},
            {"model": "new"},
            {"version": "0.2.0"},
            {"skill_sha256": "a" * 64},
            {"model": "new", "version": "0.2.0", "skill_sha256": "a" * 64},
            {"model": "new", "schema": "replaced"},
        ]:
            candidate = deepcopy(control)
            candidate["binding"].update(changes)
            with self.assertRaises(ValueError):
                substitution_report(candidate)
        simulated = self.simulated()
        for key, value in (
            ("request", True),
            ("ms", None),
            ("result", {"verdict": "same", "quote": "wrong"}),
        ):
            candidate = deepcopy(simulated)
            candidate["calls"][0][key] = value
            with self.assertRaises(ValueError):
                substitution_report(candidate)
        with self.assertRaises(ValueError):
            substitution_report({**simulated, "calls": simulated["calls"][:-1]})
        with self.assertRaises(ValueError):
            substitution_report({**simulated, "corpus": "other"})

    def test_extra_call_metadata_cannot_disguise_a_relabelled_control(self):
        for change in ({"model": "other"}, {"version": "0.2.0", "skill_sha256": "a" * 64}):
            candidate = _reference_hybrid()
            candidate["binding"].update(change)
            candidate["calls"][0]["note"] = "copied for audit"
            with self.subTest(change=change), self.assertRaises(ValueError):
                substitution_report(candidate)

    def test_failures_or_extra_abstentions_cannot_look_like_savings(self):
        # A fallback to Review on case 2 preserves priority while weakening the evidence.
        for verdict in ("uncertain", "failed"):
            challenger = _reference_hybrid()
            challenger["binding"]["model"] = "test-model"
            for call in challenger["calls"]:
                call["input_tokens"] = 1
                if call["id"] == 2:
                    call["result"] = {"verdict": verdict, "quote": ""}
            with self.subTest(verdict=verdict):
                pair = comparison(substitution_report(challenger), "model", "full")
                self.assertFalse(pair["regressions"])
                self.assertEqual(pair["status"], "hold")
                self.assertLess(pair["token_delta"], 0)

    def test_operator_only_no_ambient_candidate_or_release(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        route = "/api/chats/lab-recording"
        payload = {"study": "substitutions"}
        candidate = self.simulated()
        app = local_dispatch(root, challenger=candidate)
        self.assertEqual(app(route, payload)["study"]["axis"], "model")
        self.assertIsNone(local_dispatch(root)(route, payload)["study"]["candidate"])
        with self.assertRaises(PermissionError):
            local_dispatch(root, demo=True)(route, payload)
        with self.assertRaises(ValueError):
            app(route, {**payload, "candidate": candidate})
        self.assertEqual(app("/api/chats/lab-release", {})["name"], "assess-passage")

    def test_explicit_study_model_does_not_change_default_or_rebill_control(self):
        key = "sk-" + "x" * 40
        with patch("assurance_lab.harness.adapters.live.post", side_effect=ValueError) as post:
            for model in ("test-model", None):
                with self.assertRaises(ValueError):
                    LiveModel("openai", key, study_model=model).complete("", {}, {}, 100)
                self.assertEqual(post.call_args.args[2]["model"], model or MODEL)
            post.reset_mock()
            with (
                patch("assurance_lab.harness.adapters.live.development_key", return_value=key),
                self.assertRaises(ValueError),
            ):
                live_hybrid("org-sample", study_model=MODEL)
            post.assert_not_called()
