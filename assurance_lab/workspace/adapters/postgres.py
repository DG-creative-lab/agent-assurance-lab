"""Read a complete workspace scope in one statement on a pooled connection."""

from collections.abc import Iterator
from contextlib import contextmanager

from psycopg import Connection
from psycopg_pool import ConnectionPool

from ..domain import Membership, Project, ProjectScope, Role


@contextmanager
def project_connection(
    pool: ConnectionPool, issuer: str, subject: str, project: Project, *, read_only: bool = True
) -> Iterator[Connection]:
    # Transaction-local settings expire on both commit and rollback. Use a dedicated,
    # unprivileged pool and keep explicit scope predicates even with row security.
    with pool.connection() as conn, conn.transaction():
        if read_only:
            conn.execute("SET TRANSACTION READ ONLY")
        conn.execute(
            """
            SELECT set_config('lab.tenant_id', %s, true),
                   set_config('lab.project_id', %s, true),
                   set_config('lab.issuer', %s, true),
                   set_config('lab.subject', %s, true)
            """,
            (project.tenant_id, project.project_id, issuer, subject),
        )
        yield conn


class PostgresProjectAccess:
    def __init__(self, pool: ConnectionPool) -> None:
        self._pool = pool

    def resolve(self, issuer: str, subject: str, project: Project) -> ProjectScope | None:
        with project_connection(self._pool, issuer, subject, project) as conn:
            return resolve_scope(conn, issuer, subject, project)


def resolve_scope(
    conn: Connection, issuer: str, subject: str, project: Project
) -> ProjectScope | None:
    """Use the caller's scoped transaction for both authority and subsequent work."""
    row = conn.execute(
        """
        SELECT p.tenant_id, p.project_id, m.person_id, m.role,
               ARRAY(SELECT e.plugin_id FROM workspace.entitlements e
                     WHERE e.tenant_id = p.tenant_id),
               ARRAY(SELECT s.plugin_id FROM workspace.project_plugins s
                     WHERE (s.tenant_id, s.project_id) = (p.tenant_id, p.project_id)
                       AND s.enabled)
        FROM workspace.people a
        JOIN workspace.memberships m ON m.person_id = a.person_id
        JOIN workspace.projects p ON p.tenant_id = m.tenant_id
        WHERE a.issuer = %s AND a.subject = %s AND m.revoked_at IS NULL
          AND p.tenant_id = %s AND p.project_id = %s
        """,
        (issuer, subject, project.tenant_id, project.project_id),
    ).fetchone()
    if row is None:
        return None
    tenant, key, person, role, entitled, enabled = row
    return ProjectScope(
        Membership(tenant, person, Role(role)),
        Project(tenant, key),
        frozenset(entitled),
        frozenset(enabled),
    )
