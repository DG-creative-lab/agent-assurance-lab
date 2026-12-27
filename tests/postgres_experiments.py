"""Exercise real role grants, durable replay, races and atomic attempt writes."""

import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from psycopg import errors

from assurance_lab.bootstrap import postgres_evidence, postgres_experiments
from assurance_lab.experiments.adapters.postgres import PostgresStudies
from assurance_lab.experiments.domain import Conflict, Verdict
from assurance_lab.workspace.adapters.postgres import project_connection

from .postgres_cluster import disposable_postgres
from .postgres_evidence import seed_workspace
from .test_experiments import KEY, ORIGINAL, ExperimentContract
from .test_workspace import NORTH, SOUTH


class PostgresExperiments(ExperimentContract, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owner, cls.evidence_pool, cls.pool = cls.enterClassContext(
            disposable_postgres(evidence=True, experiments=True)
        )

    def seed(self):
        seed_workspace(self.owner)
        return (
            postgres_evidence(lambda: self.actor, self.evidence_pool),
            postgres_experiments(lambda: self.actor, self.pool, self.runner),
        )

    def disable(self):
        self.owner.execute(
            "UPDATE workspace.project_plugins SET enabled = false WHERE tenant_id='north'"
        )

    def revoke(self):
        self.owner.execute("""
            UPDATE workspace.memberships SET revoked_at = now()
            WHERE tenant_id = 'north' AND person_id = 'p1'
        """)

    def test_frozen_sample_rejects_extra_assignment_and_detects_missing_case(self):
        self.prepare()
        with (
            self.assertRaises(errors.CheckViolation),
            project_connection(self.pool, "example", "avery", NORTH, read_only=False) as conn,
        ):
            conn.execute("""
                INSERT INTO experiments.trials
                SELECT tenant_id,project_id,plugin_id,study_id,'extra',sample_size,2,
                       source_id,revision,target,actor FROM experiments.trials
            """)
        self.owner.execute("DELETE FROM experiments.trials")
        with self.assertRaisesRegex(Conflict, "Incomplete trial assignments"):
            self.engine.history(NORTH, KEY)

    def test_fresh_service_replays_and_detects_changed_saved_finding(self):
        self.prepare()
        self.engine.run(NORTH, KEY, "one")
        fresh = postgres_experiments(lambda: self.actor, self.pool)
        self.assertEqual(fresh.replay(NORTH, KEY, ORIGINAL).rate, 1)
        self.owner.execute("UPDATE experiments.findings SET verdict = 'miss'")
        with self.assertRaises(Conflict):
            fresh.replay(NORTH, KEY, ORIGINAL)

    def test_failure_between_attempt_and_score_rolls_back_then_retry_starts_at_one(self):
        self.prepare()
        with (
            patch.object(PostgresStudies, "add_finding", side_effect=RuntimeError("write failed")),
            self.assertRaisesRegex(RuntimeError, "write failed"),
        ):
            self.engine.run(NORTH, KEY, "one")
        self.assertEqual(
            self.owner.execute("SELECT count(*) FROM experiments.attempts").fetchone(), (0,)
        )
        self.assertEqual(self.engine.run(NORTH, KEY, "one").number, 1)

    def test_simultaneous_attempts_commit_one_result(self):
        self.prepare()
        gate = Barrier(2, timeout=5)

        def arrive(scenario):
            gate.wait()
            return scenario.shortlist

        self.runner.side_effect = arrive

        def attempt():
            try:
                return self.engine.run(NORTH, KEY, "one").verdict
            except Conflict:
                return "conflict"

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: attempt(), range(2)))
        self.assertCountEqual(results, [Verdict.MATCH, "conflict"])
        result = self.engine.replay(NORTH, KEY, ORIGINAL)
        self.assertEqual((result.attempts, result.eligible), (1, 1))

    def test_role_cannot_change_sources_or_history_or_read_other_project(self):
        self.prepare()
        self.engine.run(NORTH, KEY, "one")
        with project_connection(self.pool, "example", "avery", SOUTH) as conn:
            self.assertEqual(
                conn.execute("""
                SELECT (SELECT count(*) FROM experiments.studies),
                       (SELECT count(*) FROM experiments.trials),
                       (SELECT count(*) FROM experiments.attempts),
                       (SELECT count(*) FROM experiments.findings)
            """).fetchone(),
                (0, 0, 0, 0),
            )
        for sql in (
            "DELETE FROM experiments.trials",
            "UPDATE experiments.findings SET verdict = 'miss'",
            "INSERT INTO evidence.answers DEFAULT VALUES",
        ):
            with (
                self.assertRaises(errors.InsufficientPrivilege),
                project_connection(self.pool, "example", "avery", NORTH, read_only=False) as conn,
            ):
                conn.execute(sql)
        for subject, project, actor in (
            ("avery", SOUTH, "p1"),
            ("reviewer", NORTH, "p2"),
            ("avery", NORTH, "p2"),
        ):
            with (
                self.assertRaises(errors.InsufficientPrivilege),
                project_connection(self.pool, "example", subject, project, read_only=False) as conn,
            ):
                conn.execute(
                    """
                    INSERT INTO experiments.studies
                    VALUES ('north','pilot','ai_visibility','forged','0.1.0',
                            'recorded-shortlist/v1','exact-mention/v1',%s,1)
                """,
                    (actor,),
                )
