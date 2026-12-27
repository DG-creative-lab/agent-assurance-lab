"""Opt in with make check-postgres. All fixture writes use the test cluster owner."""

import unittest

from psycopg import errors

from assurance_lab.bootstrap import postgres_catalogue
from assurance_lab.workspace.adapters.postgres import PostgresProjectAccess, project_connection

from .postgres_cluster import disposable_postgres
from .test_workspace import (
    ENTITLEMENTS,
    MEMBERSHIPS,
    NORTH,
    PEOPLE,
    PROJECTS,
    SETTINGS,
    SOUTH,
    TWO,
    CatalogueContract,
    session,
)


class PostgresCatalogueTests(CatalogueContract, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owner, cls.pool = cls.enterClassContext(disposable_postgres())

    def seed(self):
        with self.owner.transaction(), self.owner.cursor() as cur:
            cur.execute("TRUNCATE workspace.people, workspace.tenants CASCADE")
            cur.executemany(
                "INSERT INTO workspace.people VALUES (%s, %s, %s)",
                [(person, *key) for key, person in PEOPLE.items()],
            )
            cur.executemany(
                "INSERT INTO workspace.tenants VALUES (%s)",
                [(tenant,) for tenant in ENTITLEMENTS],
            )
            cur.executemany(
                """INSERT INTO workspace.memberships (tenant_id, person_id, role)
                   VALUES (%s, %s, %s)""",
                [(m.tenant_id, m.person_id, m.role.value) for m in MEMBERSHIPS],
            )
            cur.executemany(
                "INSERT INTO workspace.projects VALUES (%s, %s)",
                [(p.tenant_id, p.project_id) for p in PROJECTS],
            )
            cur.executemany(
                "INSERT INTO workspace.entitlements VALUES (%s, %s)",
                [(t, plugin) for t, ids in ENTITLEMENTS.items() for plugin in ids],
            )
            cur.executemany(
                "INSERT INTO workspace.project_plugins VALUES (%s, %s, %s, true)",
                [
                    (p.tenant_id, p.project_id, plugin)
                    for p, ids in SETTINGS.items()
                    for plugin in ids
                ],
            )
        return PostgresProjectAccess(self.pool)

    def revoke_north(self):
        self.owner.execute(
            """UPDATE workspace.memberships SET revoked_at = now()
               WHERE tenant_id = 'north' AND person_id = 'p1'"""
        )

    def rejoin_north(self):
        self.owner.execute(
            """INSERT INTO workspace.memberships (tenant_id, person_id, role)
               VALUES ('north', 'p1', 'reviewer')"""
        )
        history = self.owner.execute(
            """SELECT role FROM workspace.memberships
               WHERE tenant_id = 'north' AND person_id = 'p1' AND revoked_at IS NOT NULL"""
        ).fetchall()
        self.assertEqual(history, [("analyst",)])

    def disable_north_two(self):
        self.owner.execute(
            """UPDATE workspace.project_plugins SET enabled = false
               WHERE tenant_id = 'north' AND project_id = 'pilot' AND plugin_id = 'two'"""
        )

    def remove_north_one_entitlement(self):
        self.owner.execute(
            "DELETE FROM workspace.entitlements WHERE tenant_id = 'north' AND plugin_id = 'one'"
        )

    def test_bootstrap_lists_registered_manifests_only(self):
        catalogue = postgres_catalogue(session, self.pool)
        self.assertEqual(catalogue(NORTH), ())
        self.owner.execute("INSERT INTO workspace.entitlements VALUES ('north', 'ai_visibility')")
        self.owner.execute(
            "INSERT INTO workspace.project_plugins VALUES ('north', 'pilot', 'ai_visibility', true)"
        )
        self.assertEqual([m.plugin_id for m in catalogue(NORTH)], ["ai_visibility"])

    def test_row_security_even_without_query_filters_and_after_commit(self):
        with project_connection(self.pool, "example", "avery", SOUTH) as conn:
            pid = conn.info.backend_pid
            self.assertEqual(
                conn.execute("SELECT * FROM workspace.projects").fetchall(), [("south", "pilot")]
            )
            self.assertEqual(
                conn.execute("SELECT person_id FROM workspace.people").fetchall(), [("p1",)]
            )
            self.assertEqual(
                conn.execute("SELECT role FROM workspace.memberships").fetchall(), [("reviewer",)]
            )
            self.assertEqual(
                conn.execute("SELECT * FROM workspace.entitlements").fetchall(), [("south", "two")]
            )
            self.assertEqual(
                conn.execute(
                    "SELECT DISTINCT tenant_id, project_id FROM workspace.project_plugins"
                ).fetchall(),
                [("south", "pilot")],
            )
        self.assert_clean(pid)
        self.catalogue(NORTH)
        self.assert_clean(pid)

    def test_row_security_hides_client_data_from_revoked_or_foreign_member(self):
        self.revoke_north()
        for subject, project in (("avery", NORTH), ("blair", SOUTH)):
            with (
                self.subTest(subject=subject),
                project_connection(self.pool, "example", subject, project) as conn,
            ):
                self.assertEqual(
                    conn.execute(
                        """SELECT (SELECT count(*) FROM workspace.memberships),
                                  (SELECT count(*) FROM workspace.projects),
                                  (SELECT count(*) FROM workspace.entitlements),
                                  (SELECT count(*) FROM workspace.project_plugins)"""
                    ).fetchone(),
                    (0, 0, 0, 0),
                )

    def assert_clean(self, pid):
        with self.pool.connection() as conn:
            self.assertEqual(conn.info.backend_pid, pid)
            self.assertEqual(
                conn.execute(
                    """SELECT nullif(current_setting('lab.tenant_id', true), ''),
                              nullif(current_setting('lab.project_id', true), ''),
                              nullif(current_setting('lab.issuer', true), ''),
                              nullif(current_setting('lab.subject', true), '')"""
                ).fetchone(),
                (None, None, None, None),
            )
            self.assertEqual(
                conn.execute(
                    """SELECT (SELECT count(*) FROM workspace.people),
                          (SELECT count(*) FROM workspace.memberships),
                          (SELECT count(*) FROM workspace.projects),
                          (SELECT count(*) FROM workspace.entitlements),
                          (SELECT count(*) FROM workspace.project_plugins)"""
                ).fetchone(),
                (0, 0, 0, 0, 0),
            )

    def test_database_failure_rolls_back_before_reusing_same_connection(self):
        with (
            self.assertRaises(errors.DivisionByZero),
            project_connection(self.pool, "example", "avery", NORTH) as conn,
        ):
            pid = conn.info.backend_pid
            self.assertEqual(
                conn.execute("SELECT tenant_id FROM workspace.projects").fetchone(), ("north",)
            )
            conn.execute("SELECT 1 / 0")
        self.assert_clean(pid)
        self.assertEqual(self.catalogue(SOUTH), (TWO,))
        self.assert_clean(pid)

    def test_catalogue_role_cannot_write_even_outside_read_only_transaction(self):
        with self.assertRaises(errors.InsufficientPrivilege), self.pool.connection() as conn:
            conn.execute("UPDATE workspace.project_plugins SET enabled = false")

    def test_database_enforces_membership_and_project_keys(self):
        with self.assertRaises(errors.UniqueViolation):
            self.owner.execute(
                """INSERT INTO workspace.memberships (tenant_id, person_id, role)
                   VALUES ('north', 'p1', 'administrator')"""
            )
        with self.assertRaises(errors.ForeignKeyViolation):
            self.owner.execute(
                "INSERT INTO workspace.project_plugins VALUES ('north', 'empty', 'two', true)"
            )
