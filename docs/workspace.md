# Workspace domain model

Steps 1–3 · Catalogue, recorded evidence and offline studies · [Architecture](architecture.md) · [Roadmap](roadmap.md)

## A case to build around

Avery is an analyst for North and a reviewer for South. Both clients have a project called `pilot`. North enables AI Visibility. South enables Recommendation Fit. Switch clients in the preview and the list changes. Revoking Avery in North leaves South access and North's other members and project history intact.

## Ownership and identity

| Concept | Key | Rule |
| --- | --- | --- |
| Verified identity | Issuer and subject | A trusted session adapter supplies these exact claims and a timezone-aware expiry. |
| Person | Internal person ID | One unique issuer and subject pair maps to a person. Email and display name play no role. |
| Tenant | Tenant ID | Each client owns a workspace. A person can participate in several. |
| Membership | Tenant and person | At most one active role per pair. Revocation timestamps close rows. Rejoining inserts a new row. |
| Project | Tenant ID and project ID | The tenant owns the project. Identifiers may repeat across clients. |
| Tenant plugin entitlement | Tenant ID and plugin ID | Limits which installed methods the client may use. |
| Project plugin setting | Tenant, project and plugin ID | Enables a method within the tenant's entitlement. Absence means disabled. |

The platform registers manifests in a stable order. The workspace knows only method IDs and manifest metadata. A project setting may survive entitlement loss. Reinstating the entitlement makes any still-enabled setting effective again.

## Provisional permissions

In the current pilot, an active membership covers all projects in its tenant. A tenant administrator has no authority in another client without a separate membership. [Decision 0007](decisions/0007-tenant-access.md) defines the hosted Admin and User roles, explicit project assignments and migration of existing reviewers. Those changes are not yet enforced here.

| Operation in an active workspace | Administrator | Analyst | Reviewer |
| --- | --- | --- | --- |
| View available methods, evidence and reports or replay saved findings | Yes | Yes | Yes |
| Import evidence, prepare a study, run offline or rescore | Yes | Yes | No |
| Record a review | Yes | No | Yes |
| Manage membership or enable entitled methods | Yes | No | No |
| Authorise spend or external changes by role alone | No | No | No |

[Domain policy](../assurance_lab/workspace/domain.py) defines and tests the full matrix. The catalogue, evidence and experiment services enforce the relevant operations. Offline preparation, execution and rescoring require an active method. Read-only replay uses historical versions. Import requires an installed, entitled, enabled method. Historical reads require current project access even when the method has been disabled. Every later use case must check its own operation and resource scope. Spend and external actions require separate governance.

A **formal review** uses the record-review permission. A [local validation note](learning-system.md#working-validation-memory) is an analyst’s provisional label using evidence access and study preparation. It does not issue an approval, certify a fact or grant release authority.

## First use case

1. The caller selects a tenant and project. [ListProjectPlugins](../assurance_lab/workspace/application.py) reads `CurrentIdentity` on each call. Missing, blank, expired or timezone-naive credentials fail with `Authentication required`.
2. [ProjectAccess](../assurance_lab/workspace/ports.py) resolves issuer and subject to the internal person and loads current membership, project ownership, entitlements and settings together. PostgreSQL does this in a single data query.
3. The domain checks the returned scope and permission to list. Unknown people, missing or revoked membership, mismatched tenant and unknown project all fail with `Project unavailable`.
4. Return installed manifests in registry order, filtered by both entitlement and enablement. An authorised empty catalogue returns an empty tuple. The result grants no execution authority.

### Composition and trust

`preview_catalogue()` uses synthetic in-memory data. The [PostgreSQL factory](../assurance_lab/bootstrap.py) expects a callable that obtains a verified human session for the current request and a dedicated, open Psycopg pool. The caller manages the pool lifetime.

```python
from assurance_lab.bootstrap import postgres_catalogue
from assurance_lab.workspace.domain import Project

catalogue = postgres_catalogue(current_identity, pool)
methods = catalogue(Project("north", "pilot"))
```

`VerifiedIdentity` represents an upstream verification result. Constructing it authenticates nobody. A hosted adapter must verify the issuer, audience, signature, human principal, session lifetime and revocation, and honour any session scope restrictions. Never construct identities from a request's actor, role, email or unverified claims. Account linking, tenant onboarding, membership administration and a production session provider remain open.

## PostgreSQL and verification

Use the [optional test setup](../README.md#check-postgresql-isolation). The suite requires a non-root user on a Unix-like system. It creates an empty temporary cluster with random credentials, a loopback-only listener, no Unix socket and a one-connection catalogue or evidence pool. The experiment suite adds a two-connection pool to exercise concurrent attempts. It ignores inherited PostgreSQL connection variables. The owner seeds workspace data. The separate evidence role appends observations. Each suite stops and removes its test cluster on exit.

For an empty database, provision separate `assurance_catalogue`, `assurance_evidence` and `assurance_experiments` roles without owner, superuser or row-security bypass privileges. As a separate trusted migrator with authority to grant role membership, apply [001](../migrations/001_workspace.sql), [002](../migrations/002_catalogue.sql), [003](../migrations/003_evidence.sql) and [004](../migrations/004_experiments.sql) once in order in the same transaction. Both specialised roles inherit catalogue read permissions. Provide separate dedicated pools to `postgres_catalogue`, `postgres_evidence` and `postgres_experiments`. The experiment role can read scoped evidence and append experiment records. It cannot import or edit answers. The [test fixture](../tests/postgres_cluster.py) demonstrates these grants on temporary clusters. Deployment migration tracking, rollback procedures and restore rehearsal remain open. See [storage and isolation](decisions/0002-workspace-storage.md).

### Acceptance cases

| Behaviour | Executable evidence |
| --- | --- |
| Same project identifier, different roles and settings, switch back | [Shared contract](../tests/test_workspace.py) |
| Revoke and rejoin, preserve peer and second-client access | Shared contract and [database history check](../tests/postgres_workspace.py) |
| Disable one method, remove entitlement, ignore stale and uninstalled methods | Shared contract |
| Deny foreign scope even for a dual member, distinguish valid empty projects | Shared contract |
| Refuse invalid sessions, duplicate registrations, inconsistent snapshots and unauthorised operations | [Offline tests](../tests/test_workspace.py) |
| Switch on a reused connection, clear scope after commit and failed SQL, deny unscoped reads and reader writes | [Database tests](../tests/postgres_workspace.py) |

The [evidence suite](../tests/postgres_evidence.py) checks scoped imports, historical reads and failed writes. The [experiment suite](../tests/postgres_experiments.py) covers replay and study history. Report exports still need separate checks. A read reflects its statement snapshot. Revocation committed after that snapshot takes effect on the next lookup. Revalidate authority at execution or commit for consequential work.

## Reuse decisions

GTM Lab `ce6080a` informed the transaction-local scope, pooled reuse and isolation checks. Scout `e755a2c` informed the verified identity boundary, current role checks, expiry, selector substitution and dual-membership scenarios. This repository runs independently. There is no default client, single-reviewer ownership or global administrator bypass.
