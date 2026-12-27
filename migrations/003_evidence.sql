-- The evidence connection inherits scoped workspace reads. The catalogue stays read-only.
GRANT assurance_catalogue TO assurance_evidence;
CREATE SCHEMA evidence;

CREATE TABLE evidence.answers (
    tenant_id text NOT NULL,
    project_id text NOT NULL,
    plugin_id text NOT NULL,
    plugin_version text NOT NULL,
    source_id text NOT NULL,
    revision integer NOT NULL CHECK (revision > 0),
    previous_revision integer GENERATED ALWAYS AS (nullif(revision - 1, 0)) STORED,
    recording_format text NOT NULL CHECK (recording_format = 'synthetic-answer/v1'),
    captured_at timestamptz NOT NULL,
    prompt text NOT NULL,
    answer text NOT NULL,
    shortlist text[] NOT NULL,
    imported_by text NOT NULL REFERENCES workspace.people,
    imported_at timestamptz NOT NULL,
    PRIMARY KEY (tenant_id, project_id, plugin_id, source_id, revision),
    FOREIGN KEY (tenant_id, project_id) REFERENCES workspace.projects,
    FOREIGN KEY (tenant_id, project_id, plugin_id, source_id, previous_revision)
        REFERENCES evidence.answers (tenant_id, project_id, plugin_id, source_id, revision)
);

ALTER TABLE evidence.answers ENABLE ROW LEVEL SECURITY;

-- Workspace policies restrict these subqueries to the current person and project.
CREATE POLICY read_answer ON evidence.answers FOR SELECT TO assurance_evidence
    USING (EXISTS (
        SELECT FROM workspace.projects p
        WHERE (p.tenant_id, p.project_id) = (answers.tenant_id, answers.project_id)
    ));

CREATE POLICY import_answer ON evidence.answers FOR INSERT TO assurance_evidence
    WITH CHECK (EXISTS (
        SELECT FROM workspace.memberships m
        JOIN workspace.entitlements e ON e.tenant_id = m.tenant_id
        JOIN workspace.project_plugins s USING (plugin_id)
        WHERE m.person_id = answers.imported_by AND m.role IN ('administrator', 'analyst')
          AND e.tenant_id = answers.tenant_id AND e.plugin_id = answers.plugin_id
          AND (s.tenant_id, s.project_id) = (answers.tenant_id, answers.project_id)
          AND s.enabled
    ));

GRANT USAGE ON SCHEMA evidence TO assurance_evidence;
GRANT SELECT, INSERT ON evidence.answers TO assurance_evidence;
