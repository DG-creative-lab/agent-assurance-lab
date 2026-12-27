-- Apply once as the schema owner in a transaction. No runtime grants yet.
CREATE SCHEMA workspace;

CREATE TABLE workspace.people (
    person_id text PRIMARY KEY CHECK (btrim(person_id) <> ''),
    issuer text NOT NULL CHECK (btrim(issuer) <> ''),
    subject text NOT NULL CHECK (btrim(subject) <> ''),
    UNIQUE (issuer, subject)
);

CREATE TABLE workspace.tenants (
    tenant_id text PRIMARY KEY CHECK (btrim(tenant_id) <> '')
);

-- Close a membership by setting revoked_at. Rejoining creates another row.
CREATE TABLE workspace.memberships (
    membership_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    tenant_id text NOT NULL REFERENCES workspace.tenants,
    person_id text NOT NULL REFERENCES workspace.people,
    role text NOT NULL CHECK (role IN ('administrator', 'analyst', 'reviewer')),
    joined_at timestamptz NOT NULL DEFAULT statement_timestamp(),
    revoked_at timestamptz CHECK (revoked_at >= joined_at)
);
CREATE UNIQUE INDEX one_active_membership ON workspace.memberships (tenant_id, person_id)
    WHERE revoked_at IS NULL;

CREATE TABLE workspace.projects (
    tenant_id text NOT NULL REFERENCES workspace.tenants,
    project_id text NOT NULL CHECK (btrim(project_id) <> ''),
    PRIMARY KEY (tenant_id, project_id)
);

CREATE TABLE workspace.entitlements (
    tenant_id text NOT NULL REFERENCES workspace.tenants,
    plugin_id text NOT NULL CHECK (btrim(plugin_id) <> ''),
    PRIMARY KEY (tenant_id, plugin_id)
);

-- A setting may outlive an entitlement. It cannot grant access on its own.
CREATE TABLE workspace.project_plugins (
    tenant_id text NOT NULL,
    project_id text NOT NULL,
    plugin_id text NOT NULL CHECK (btrim(plugin_id) <> ''),
    enabled boolean NOT NULL DEFAULT false,
    PRIMARY KEY (tenant_id, project_id, plugin_id),
    FOREIGN KEY (tenant_id, project_id) REFERENCES workspace.projects
);
