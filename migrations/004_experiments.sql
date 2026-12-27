-- A separate role can read pinned answers, with no rights to import or change evidence.
GRANT assurance_catalogue TO assurance_experiments;
GRANT USAGE ON SCHEMA evidence TO assurance_experiments;
GRANT SELECT ON evidence.answers TO assurance_experiments;
ALTER POLICY read_answer ON evidence.answers TO assurance_evidence, assurance_experiments;

CREATE SCHEMA experiments;
CREATE TABLE experiments.studies (
    tenant_id text NOT NULL,
    project_id text NOT NULL,
    plugin_id text NOT NULL,
    study_id text NOT NULL,
    plugin_version text NOT NULL,
    protocol text NOT NULL,
    evaluator text NOT NULL,
    actor text NOT NULL REFERENCES workspace.people,
    sample_size integer NOT NULL CHECK (sample_size > 0),
    PRIMARY KEY (tenant_id, project_id, plugin_id, study_id),
    UNIQUE (tenant_id, project_id, plugin_id, study_id, sample_size),
    FOREIGN KEY (tenant_id, project_id) REFERENCES workspace.projects
);

CREATE TABLE experiments.trials (
    tenant_id text NOT NULL,
    project_id text NOT NULL,
    plugin_id text NOT NULL,
    study_id text NOT NULL,
    trial_id text NOT NULL,
    sample_size integer NOT NULL,
    position integer NOT NULL CHECK (position BETWEEN 1 AND sample_size),
    source_id text NOT NULL,
    revision integer NOT NULL,
    target text NOT NULL,
    actor text NOT NULL REFERENCES workspace.people,
    PRIMARY KEY (tenant_id, project_id, plugin_id, study_id, trial_id),
    UNIQUE (tenant_id, project_id, plugin_id, study_id, position),
    UNIQUE (tenant_id, project_id, plugin_id, study_id, source_id),
    FOREIGN KEY (tenant_id, project_id, plugin_id, study_id, sample_size)
        REFERENCES experiments.studies (tenant_id, project_id, plugin_id, study_id, sample_size),
    FOREIGN KEY (tenant_id, project_id, plugin_id, source_id, revision) REFERENCES evidence.answers
);

CREATE TABLE experiments.attempts (
    tenant_id text NOT NULL,
    project_id text NOT NULL,
    plugin_id text NOT NULL,
    study_id text NOT NULL,
    trial_id text NOT NULL,
    attempt_no integer NOT NULL CHECK (attempt_no > 0),
    outcome text NOT NULL CHECK (outcome IN ('observed', 'missing', 'timeout')),
    actor text NOT NULL REFERENCES workspace.people,
    recorded_at timestamptz NOT NULL,
    PRIMARY KEY (tenant_id, project_id, plugin_id, study_id, trial_id, attempt_no),
    FOREIGN KEY (tenant_id, project_id, plugin_id, study_id, trial_id)
        REFERENCES experiments.trials
);
CREATE UNIQUE INDEX one_observation_per_trial ON experiments.attempts
    (tenant_id, project_id, plugin_id, study_id, trial_id) WHERE outcome = 'observed';

CREATE TABLE experiments.findings (
    tenant_id text NOT NULL,
    project_id text NOT NULL,
    plugin_id text NOT NULL,
    study_id text NOT NULL,
    trial_id text NOT NULL,
    attempt_no integer NOT NULL,
    evaluator text NOT NULL,
    verdict text NOT NULL CHECK (verdict IN ('match', 'miss', 'unknown')),
    actor text NOT NULL REFERENCES workspace.people,
    recorded_at timestamptz NOT NULL,
    PRIMARY KEY (tenant_id, project_id, plugin_id, study_id, trial_id, attempt_no, evaluator),
    FOREIGN KEY (tenant_id, project_id, plugin_id, study_id, trial_id, attempt_no)
        REFERENCES experiments.attempts
);

-- The existing workspace policies resolve the active person, tenant and selected project.
-- Run as invoker so all four tables inherit the same caller restrictions.
CREATE FUNCTION experiments.may_write(text, text, text, text) RETURNS boolean
LANGUAGE sql STABLE SECURITY INVOKER AS $$
    SELECT EXISTS (
        SELECT FROM workspace.memberships m
        JOIN workspace.entitlements e ON e.tenant_id = m.tenant_id
        JOIN workspace.project_plugins s ON (s.tenant_id, s.plugin_id) = (e.tenant_id, e.plugin_id)
        WHERE (s.tenant_id, s.project_id, s.plugin_id, m.person_id) = ($1, $2, $3, $4)
          AND m.role IN ('administrator','analyst') AND s.enabled
    )
$$;

GRANT USAGE ON SCHEMA experiments TO assurance_experiments;
DO $$
DECLARE relation text;
BEGIN
    FOREACH relation IN ARRAY ARRAY['studies', 'trials', 'attempts', 'findings'] LOOP
        EXECUTE format('ALTER TABLE experiments.%I ENABLE ROW LEVEL SECURITY', relation);
        EXECUTE format('GRANT SELECT, INSERT ON experiments.%I TO assurance_experiments', relation);
        EXECUTE format('CREATE POLICY view_history ON experiments.%I FOR SELECT TO assurance_experiments
            USING ((tenant_id, project_id) IN (SELECT tenant_id, project_id FROM workspace.projects))',
            relation);
        EXECUTE format('CREATE POLICY append_record ON experiments.%I FOR INSERT TO assurance_experiments
            WITH CHECK (experiments.may_write(tenant_id, project_id, plugin_id, actor))', relation);
    END LOOP;
END $$;
