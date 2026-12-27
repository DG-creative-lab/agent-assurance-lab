"""Hand-scored cases exercised against the memory and PostgreSQL compositions."""

import unittest
from dataclasses import fields, replace
from datetime import UTC, datetime
from unittest.mock import Mock

from assurance_lab.bootstrap import memory_evidence, memory_experiments, preview_experiment
from assurance_lab.evidence.adapters.recording import parse_recording
from assurance_lab.experiments.adapters.offline import recorded_shortlist
from assurance_lab.experiments.domain import Conflict, Outcome, StudyKey, Trial, Verdict
from tests.test_evidence import FIXTURE, METHOD, OTHER, example_workspace
from tests.test_workspace import NORTH, SOUTH, session

KEY = StudyKey(NORTH, METHOD, "pilot-study")
TARGET = "Orchard Decaf, 10 pods"
ORIGINAL = "exact-mention/v1"
ALTERNATIVE = "first-position/v1"


class ExperimentContract:
    def setUp(self):
        self.actor = session()
        self.runner = Mock(side_effect=recorded_shortlist)
        self.evidence, self.engine = self.seed()
        self.source = parse_recording(FIXTURE)
        self.ref = self.evidence.import_answer(NORTH, METHOD, self.source)
        self.trial = Trial("one", self.ref, TARGET)

    def prepare(self, *extra):
        return self.engine.prepare(NORTH, KEY, (self.trial, *extra), ORIGINAL)

    def test_replay_pins_recording_and_scoring_rule_without_execution(self):
        plan = self.prepare()
        self.assertEqual(plan.created_by, "p1")
        self.assertEqual(plan.plugin_version, "0.1.0")
        first = self.engine.run(NORTH, KEY, "one")
        self.assertEqual(first.verdict, Verdict.MATCH)
        scenario = self.runner.call_args.args[0]
        self.assertEqual({f.name for f in fields(scenario)}, {"prompt", "answer", "shortlist"})
        changed = replace(self.source, revision=2, shortlist=self.source.shortlist[:1])
        self.evidence.import_answer(NORTH, METHOD, changed)
        self.runner.side_effect = AssertionError("Replay must not call execution")
        self.actor = session("admin")
        new = self.engine.rescore(NORTH, KEY, ALTERNATIVE)
        self.assertEqual((new.matches, new.eligible), (0, 1))
        self.assertEqual(self.engine.rescore(NORTH, KEY, ALTERNATIVE), new)
        self.assertEqual(self.engine.replay(NORTH, KEY, ALTERNATIVE), new)
        history = self.engine.history(NORTH, KEY)
        self.assertEqual(history.plan, plan)
        self.assertEqual(len(history.findings), 2)
        self.assertIn(first, history.findings)
        self.assertEqual({f.actor for f in history.findings}, {"p1", "p3"})
        self.assertEqual(self.engine.replay(NORTH, KEY, ORIGINAL).rate, 1)
        self.assertEqual(self.runner.call_count, 1)

    def test_timeout_missing_retry_and_unrun_trial_keep_assignment_count(self):
        second = replace(self.source, source_id="second", shortlist=self.source.shortlist[:1])
        ref = self.evidence.import_answer(NORTH, METHOD, second)
        self.prepare(Trial("two", ref, TARGET))
        self.runner.side_effect = [TimeoutError(), None, self.source.shortlist, second.shortlist]
        for _ in range(2):
            self.assertEqual(self.engine.run(NORTH, KEY, "one").verdict, Verdict.UNKNOWN)
            result = self.engine.replay(NORTH, KEY, ORIGINAL)
            self.assertIsNone(result.rate)
            self.assertEqual((result.eligible, result.unknown), (0, 2))
        self.engine.run(NORTH, KEY, "one")
        partial = self.engine.replay(NORTH, KEY, ORIGINAL)
        self.assertEqual((partial.assigned, partial.eligible, partial.unknown), (2, 1, 1))
        with self.assertRaises(Conflict):
            self.engine.run(NORTH, KEY, "one")
        self.engine.run(NORTH, KEY, "two")
        result = self.engine.replay(NORTH, KEY, ORIGINAL)
        self.assertEqual(
            (result.assigned, result.attempts, result.matches, result.eligible), (2, 4, 1, 2)
        )
        self.assertEqual(result.rate, 0.5)
        attempts = self.engine.history(NORTH, KEY).attempts
        self.assertEqual(
            [a.outcome for a in attempts if a.trial_id == "one"],
            [Outcome.TIMEOUT, Outcome.MISSING, Outcome.OBSERVED],
        )

    def test_empty_annotations_never_score_as_a_miss(self):
        empty = replace(self.source, source_id="empty", shortlist=())
        ref = self.evidence.import_answer(NORTH, METHOD, empty)
        self.prepare(Trial("empty", ref, TARGET))
        finding = self.engine.run(NORTH, KEY, "empty")
        self.assertEqual(finding.verdict, Verdict.UNKNOWN)
        self.assertIsNone(self.engine.replay(NORTH, KEY, ORIGINAL).rate)
        self.assertIsNone(self.engine.rescore(NORTH, KEY, ALTERNATIVE).rate)
        with self.assertRaises(Conflict):
            self.engine.run(NORTH, KEY, "empty")

    def test_reject_overwrites_duplicate_cases_unknown_methods_and_substitution(self):
        with self.assertRaises(Conflict):
            self.prepare(replace(self.trial, trial_id="copy"))
        with self.assertRaises(Conflict):
            self.prepare(self.trial)
        with self.assertRaises(ValueError):
            self.engine.prepare(NORTH, KEY, (self.trial,), "unknown/v1")
        with self.assertRaises(PermissionError):
            self.engine.prepare(
                NORTH, replace(KEY, plugin_id="uninstalled"), (self.trial,), ORIGINAL
            )
        with self.assertRaises(PermissionError):
            self.engine.prepare(
                NORTH, KEY, (replace(self.trial, source=replace(self.ref, revision=2)),), ORIGINAL
            )
        self.prepare()
        with self.assertRaises(Conflict):
            self.prepare()
        with self.assertRaises(PermissionError):
            self.engine.run(NORTH, KEY, "unknown")
        self.runner.side_effect = lambda _: ("substituted",)
        with self.assertRaises(Conflict):
            self.engine.run(NORTH, KEY, "one")
        self.assertEqual(self.engine.history(NORTH, KEY).attempts, ())

    def test_same_study_and_trial_ids_are_isolated_even_for_dual_member(self):
        self.prepare()
        self.engine.run(NORTH, KEY, "one")
        for project in (SOUTH, OTHER):
            key = replace(KEY, project=project)
            with self.assertRaises(PermissionError):
                self.engine.prepare(project, key, (self.trial,), ORIGINAL)
            with self.assertRaises(PermissionError):
                self.engine.replay(project, KEY, ORIGINAL)
            with self.assertRaises(PermissionError):
                self.engine.run(project, KEY, "one")
            with self.assertRaises(PermissionError):
                self.engine.history(project, key)
            local = replace(self.source, shortlist=self.source.shortlist[:1])
            ref = self.evidence.import_answer(project, METHOD, local)
            self.engine.prepare(project, key, (replace(self.trial, source=ref),), ORIGINAL)
            self.engine.run(project, key, "one")
            self.assertEqual(self.engine.replay(project, key, ORIGINAL).rate, 0)
            self.assertEqual(self.engine.replay(NORTH, KEY, ORIGINAL).rate, 1)

    def test_reviewer_and_disabled_method_allow_historical_replay_only(self):
        self.prepare()
        self.engine.run(NORTH, KEY, "one")
        for subject in ("reviewer", "avery"):
            self.actor = session(subject)
            if subject == "avery":
                self.disable()
            self.assertEqual(self.engine.replay(NORTH, KEY, ORIGINAL).rate, 1)
            with self.assertRaises(PermissionError):
                self.prepare()
            with self.assertRaises(PermissionError):
                self.engine.run(NORTH, KEY, "one")
            with self.assertRaises(PermissionError):
                self.engine.rescore(NORTH, KEY, ALTERNATIVE)
        self.actor = replace(session(), expires_at=datetime.now(UTC))
        with self.assertRaises(PermissionError):
            self.engine.replay(NORTH, KEY, ORIGINAL)

    def test_revocation_during_execution_prevents_commit_and_replay(self):
        self.prepare()

        def revoke_then_return(scenario):
            self.revoke()
            return scenario.shortlist

        self.runner.side_effect = revoke_then_return
        with self.assertRaises(PermissionError):
            self.engine.run(NORTH, KEY, "one")
        with self.assertRaises(PermissionError):
            self.engine.replay(NORTH, KEY, ORIGINAL)
        self.actor = session("reviewer")
        history = self.engine.history(NORTH, KEY)
        self.assertEqual((history.attempts, history.findings), ((), ()))


class MemoryExperiments(ExperimentContract, unittest.TestCase):
    def seed(self):
        self.access = example_workspace()
        evidence = memory_evidence(lambda: self.actor, self.access)
        return evidence, memory_experiments(lambda: self.actor, self.access, evidence, self.runner)

    def disable(self):
        self.access.settings[NORTH] = frozenset()

    def revoke(self):
        members = self.access.memberships
        members[0] = replace(members[0], revoked_at=datetime.now(UTC))

    def test_preview_explains_scope(self):
        text = preview_experiment()
        self.assertIn("1/1", text)
        self.assertIn("0/1", text)
        self.assertIn("purchase remain unknown", text)
