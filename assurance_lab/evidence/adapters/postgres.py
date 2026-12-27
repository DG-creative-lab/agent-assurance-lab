"""Append-only records on the transaction opened for this request."""

from psycopg import Connection

from ..domain import FORMAT, Observation, RecordedAnswer, Reference


class PostgresRecords:
    def __init__(self, conn: Connection) -> None:
        self._conn = conn

    def find(self, reference: Reference) -> Observation | None:
        project = reference.project
        row = self._conn.execute(
            """
            SELECT plugin_version, recording_format, captured_at, prompt, answer, shortlist,
                   imported_by, imported_at
            FROM evidence.answers
            WHERE tenant_id = %s AND project_id = %s AND plugin_id = %s
              AND source_id = %s AND revision = %s
            """,
            (
                project.tenant_id,
                project.project_id,
                reference.plugin_id,
                reference.source_id,
                reference.revision,
            ),
        ).fetchone()
        if row is None:
            return None
        version, recording_format, captured, prompt, answer, shortlist, person, imported = row
        if recording_format != FORMAT:
            raise ValueError("Unsupported recording format")
        source = RecordedAnswer(
            reference.source_id, reference.revision, captured, prompt, answer, tuple(shortlist)
        )
        return Observation(project, reference.plugin_id, version, source, person, imported)

    def append(self, observation: Observation) -> Observation:
        project = observation.project
        source = observation.source
        self._conn.execute(
            """
            INSERT INTO evidence.answers
                (tenant_id, project_id, plugin_id, plugin_version, source_id, revision,
                 recording_format, captured_at, prompt, answer, shortlist, imported_by, imported_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT DO NOTHING
            """,
            (
                project.tenant_id,
                project.project_id,
                observation.plugin_id,
                observation.plugin_version,
                source.source_id,
                source.revision,
                FORMAT,
                source.captured_at,
                source.prompt,
                source.answer,
                list(source.shortlist),
                observation.imported_by,
                observation.imported_at,
            ),
        )
        # A second statement sees the winner of a concurrent insert at READ COMMITTED.
        saved = self.find(observation.reference)
        if saved is None:
            raise PermissionError("Evidence unavailable")
        return saved
