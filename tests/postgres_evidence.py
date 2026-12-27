"""Evidence contract and database-level checks against the disposable cluster."""

import unittest
from dataclasses import replace
from datetime import UTC, datetime

from psycopg import errors

from assurance_lab.bootstrap import postgres_evidence
from assurance_lab.evidence.adapters.postgres import PostgresRecords
from assurance_lab.evidence.domain import Observation
from assurance_lab.workspace.adapters.postgres import project_connection

from .postgres_cluster import disposable_postgres
from .test_evidence import METHOD, OTHER, EvidenceContract
from .test_workspace import NORTH, SOUTH


def seed_workspace(owner):
    owner.execute("""
        TRUNCATE workspace.people, workspace.tenants CASCADE;
        INSERT INTO workspace.people VALUES ('p1','example','avery'),
            ('p2','example','reviewer'), ('p3','example','admin');
        INSERT INTO workspace.tenants VALUES ('north'), ('south');
        INSERT INTO workspace.memberships (tenant_id,person_id,role) VALUES
            ('north','p1','analyst'), ('south','p1','analyst'),
            ('north','p2','reviewer'), ('north','p3','administrator');
        INSERT INTO workspace.projects VALUES
            ('north','pilot'), ('south','pilot'), ('north','other');
        INSERT INTO workspace.entitlements
            SELECT tenant_id, method FROM workspace.tenants
            CROSS JOIN (VALUES ('ai_visibility'), ('uninstalled')) AS methods(method);
        INSERT INTO workspace.project_plugins
            SELECT tenant_id, project_id, method, true FROM workspace.projects
            CROSS JOIN (VALUES ('ai_visibility'), ('uninstalled'), ('recommendation_fit'))
            AS methods(method);
    """)


class PostgresEvidenceTests(EvidenceContract, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owner, cls.pool = cls.enterClassContext(disposable_postgres(evidence=True))

    def seed(self):
        seed_workspace(self.owner)
        return postgres_evidence(lambda: self.actor, self.pool)

    def disable(self):
        self.owner.execute("""
            UPDATE workspace.project_plugins SET enabled = false
            WHERE tenant_id = 'north' AND project_id = 'pilot'
        """)

    def revoke(self):
        self.owner.execute("""
            UPDATE workspace.memberships SET revoked_at = now()
            WHERE tenant_id = 'north' AND person_id = 'p1'
        """)

    def test_insert_policy_rechecks_scope_actor_role_and_entitlement(self):
        item = Observation(NORTH, METHOD, "0.1.0", self.source, "p1", datetime.now(UTC))
        for actor, invalid in (
            ("avery", replace(item, project=SOUTH)),
            ("avery", replace(item, project=OTHER)),
            ("avery", replace(item, imported_by="p3")),
            ("avery", replace(item, plugin_id="recommendation_fit")),
            ("reviewer", replace(item, imported_by="p2")),
        ):
            with (
                self.subTest(actor=actor, item=invalid),
                self.assertRaises(errors.InsufficientPrivilege),
                project_connection(self.pool, "example", actor, NORTH, read_only=False) as conn,
            ):
                PostgresRecords(conn).append(invalid)
        with (
            self.assertRaises(errors.InsufficientPrivilege),
            project_connection(self.pool, "example", "avery", NORTH, read_only=False) as conn,
        ):
            self.disable()
            PostgresRecords(conn).append(item)
        self.assertEqual(
            self.owner.execute("SELECT count(*) FROM evidence.answers").fetchone(), (0,)
        )

    def test_failed_import_rolls_back_and_reuses_clean_backend(self):
        with (
            self.assertRaises(errors.DivisionByZero),
            project_connection(self.pool, "example", "avery", NORTH, read_only=False) as conn,
        ):
            pid = conn.info.backend_pid
            item = Observation(NORTH, METHOD, "0.1.0", self.source, "p1", datetime.now(UTC))
            PostgresRecords(conn).append(item)
            conn.execute("SELECT 1 / 0")
        self.evidence.import_answer(SOUTH, METHOD, self.source)
        with project_connection(self.pool, "example", "avery", NORTH) as conn:
            self.assertEqual(conn.info.backend_pid, pid)
            self.assertIsNone(conn.execute("SELECT * FROM evidence.answers").fetchone())
        self.assertEqual(
            self.owner.execute("SELECT tenant_id FROM evidence.answers").fetchall(), [("south",)]
        )

    def test_scoped_history_cannot_be_changed_deleted_or_read_unscoped(self):
        for project in (NORTH, OTHER, SOUTH):
            self.evidence.import_answer(project, METHOD, self.source)
        with self.pool.connection() as conn:
            self.assertIsNone(conn.execute("SELECT * FROM evidence.answers").fetchone())
        with project_connection(self.pool, "example", "reviewer", NORTH) as conn:
            rows = conn.execute("SELECT tenant_id, project_id FROM evidence.answers").fetchall()
            self.assertEqual(rows, [("north", "pilot")])
        for query in ("DELETE FROM evidence.answers", "UPDATE evidence.answers SET answer = 'new'"):
            with (
                self.assertRaises(errors.InsufficientPrivilege),
                project_connection(self.pool, "example", "avery", NORTH, read_only=False) as conn,
            ):
                conn.execute(query)
