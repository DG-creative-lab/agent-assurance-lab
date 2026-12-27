-- Provision the unprivileged assurance_catalogue role separately.
-- Missing settings are NULL on a fresh connection and may be empty after SET LOCAL.
ALTER TABLE workspace.people ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspace.memberships ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspace.projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspace.entitlements ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspace.project_plugins ENABLE ROW LEVEL SECURITY;

CREATE POLICY current_person ON workspace.people FOR SELECT TO assurance_catalogue
    USING (issuer = nullif(current_setting('lab.issuer', true), '')
       AND subject = nullif(current_setting('lab.subject', true), ''));

CREATE POLICY current_membership ON workspace.memberships FOR SELECT TO assurance_catalogue
    USING (tenant_id = nullif(current_setting('lab.tenant_id', true), '')
       AND revoked_at IS NULL
       AND person_id IN (SELECT person_id FROM workspace.people));

-- The membership policy already narrows the subqueries to this tenant and person.
CREATE POLICY current_project ON workspace.projects FOR SELECT TO assurance_catalogue
    USING (tenant_id = nullif(current_setting('lab.tenant_id', true), '')
       AND project_id = nullif(current_setting('lab.project_id', true), '')
       AND EXISTS (SELECT FROM workspace.memberships WHERE revoked_at IS NULL));

CREATE POLICY tenant_methods ON workspace.entitlements FOR SELECT TO assurance_catalogue
    USING (tenant_id = nullif(current_setting('lab.tenant_id', true), '')
       AND EXISTS (SELECT FROM workspace.memberships WHERE revoked_at IS NULL));

CREATE POLICY project_methods ON workspace.project_plugins FOR SELECT TO assurance_catalogue
    USING (tenant_id = nullif(current_setting('lab.tenant_id', true), '')
       AND project_id = nullif(current_setting('lab.project_id', true), '')
       AND EXISTS (SELECT FROM workspace.memberships WHERE revoked_at IS NULL));

GRANT USAGE ON SCHEMA workspace TO assurance_catalogue;
GRANT SELECT ON workspace.people, workspace.memberships, workspace.projects,
    workspace.entitlements, workspace.project_plugins TO assurance_catalogue;
