# 0002 · Shared tables for the workspace catalogue

[Architecture](../architecture.md) / Provisional for Step 1

## Decision

Keep identities and memberships in one workspace schema. Qualify tenant data by tenant ID and project settings by the composite project key. Use an explicit transaction per lookup. Bind issuer, subject, tenant and project with parameterised transaction-local settings. Use schema-qualified tables, explicit query predicates and row policies for the dedicated catalogue role.

GTM Lab scopes each workspace with a transaction-local schema search path. A schema per client would simplify selecting a client's tables for export, but every schema change would need rollout and version checks across all clients. Shared tables allow one migration and a single consistent lookup across identities, memberships and client data. They make a selective restore more involved. A restore must reconcile shared people and memberships and verify that other tenants remain unchanged.

## Limits

- The reader gets select access only to the five lookup tables. Its row policies narrow people to issuer and subject, active membership to that person and tenant, and client configuration to an active membership. Project data also requires the selected project ID. The tenant directory stays inaccessible.
- The application chooses the settings. A client with arbitrary SQL on the reader connection could choose another scope. Owners, superusers and roles with `BYPASSRLS` can bypass these policies. Keep credentials and raw connections away from plugins and callers. Use a dedicated pool with no session-level scope defaults.
- Isolation tests use a local, non-owner reader on a size-one pool. They do not establish production identity verification, resilience to compromised database credentials, proxy behaviour, backup isolation or safe write paths. Validate deployment roles, transport, pool configuration, migration tracking and restore before hosting client data.
