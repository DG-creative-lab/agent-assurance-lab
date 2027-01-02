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

In the current pilot, an active membership covers all projects in its tenant. A tenant administrator has no authority in another client without a separate membership. [Decision 0007](decisions/0007-tenant-access.md) defines the hosted Admin and User roles, explicit project assignments and migration of existing reviewers. The [hosted request boundary](#hosted-request-boundary) checks assignments separately. The pilot and its existing PostgreSQL catalogue still use the table below.

| Operation in an active workspace | Administrator | Analyst | Reviewer |
| --- | --- | --- | --- |
| View available methods, evidence and reports or replay saved findings | Yes | Yes | Yes |
| Import evidence, prepare a study, run offline or rescore | Yes | Yes | No |
| Record a review | Yes | No | Yes |
| Manage membership or enable entitled methods | Yes | No | No |
| Authorise spend or external changes by role alone | No | No | No |

[Domain policy](../assurance_lab/workspace/domain.py) defines and tests the full matrix. The catalogue, evidence and experiment services enforce the relevant operations. Offline preparation, execution and rescoring require an active method. Read-only replay uses historical versions. Import requires an installed, entitled, enabled method. Historical reads require current project access even when the method has been disabled. Every later use case must check its own operation and resource scope. Spend and external actions require separate governance.

A **formal review** uses the record-review permission. A [local validation note](learning-system.md#working-validation-memory) is an analyst’s provisional label using evidence access and study preparation. It does not issue an approval, certify a fact or grant release authority.

## Hosted request boundary

Avery can administer North’s `pilot` and work as a User in South’s `pilot`. Knowing the name of North’s `launch` project gives Avery no access to it. Each tenant can enable different methods. The [request tests](../tests/test_hosted_access.py) exercise these cases against the workspace port and the same dispatcher used by the [browser tests](../web/tests/hosted.test.tsx).

### Host responsibilities

Use [`hosted_dispatch(identity=…, access=…, store=…)`](../assurance_lab/bootstrap.py) with a request-local identity provider, an [assigned access resolver](../assurance_lab/workspace/ports.py) and an explicitly provisioned project store. Keep one dispatcher for the lifetime of in-process reader previews. There are no sample projects, default users, credentials or live providers on this path. Use `local_dispatch` only for the separate development pilot. Pilot services reject hosted sessions.

1. Verify the session upstream on every lookup. Return a `VerifiedSession` with issuer, subject, timezone-aware expiry, active tenant, a non-secret generation and any independent platform grants. Return `None` when revoked or unauthenticated. Change generation at sign-in, brand switch and session replacement. Never pass a bearer token to a job or the browser directory.
2. Resolve each assignment for the exact person, tenant, membership period and project. Intersect the tenant and assignment roles. Supply current entitlements, enabled methods and separate file and project export grants. The existing Analyst value represents User. Preserve restricted Reviewers. A demotion ends the project administration approval even after later promotion.
3. Advance the assignment revision or session generation on every relevant authority change, including removal followed by restoration. A rejoin needs a new membership period and fresh assignments. The context digest covers these facts and detects stale requests. Every use still requires a fresh server lookup.
4. Mount only this dispatcher on the authenticated host. Enforce same-origin requests, protect against forged submissions, disable response caching and map permission failures to a generic 401 or 403. Serve the browser at `/t/<brand>`. After changing the active session or receiving a downgrade notification, dispatch `workspace-session-change` so the page drops stale views immediately. Navigation, expiry and access denials also clear the view. Focus rechecks access.

### Request and worker flow

- Post an empty object to `/api/t/<brand>/projects`. Only authorised summaries and their context digests are returned. Select an assigned project with `#p/<project>`. Append `/chat/<chat>`, `/memory` or `/lab/<study>` for a particular view. The hosted routes treat `new`, `system` and `lab` as ordinary project IDs. The pilot retains its existing shortcuts.
- Post project actions to `/api/t/<brand>/p/<project>/<context>/<action>`. The server checks scope before reading data, at protected operations and again before delivery. Settings history and edits require project administration. Platform studies require a platform read grant. Running a supported simulation additionally requires a run grant and the enabled methods. Literal evidence checks bind the preview to its original authority.
- The hosted browser uses the checked workspace capabilities for settings, imports, planning, evidence checks and exports. The current actor can close only their own interrupted checks. A historical plan or receipt remains visible on a permitted read. The chat’s current plan determines whether it can continue. Disabling its method blocks replies and plan saves, including saves from older artefacts. A new chat can reuse an older plan whose own method is still enabled. A plan with a disabled method cannot supply assumptions for a new chat, even with automatic routing. AI Visibility supports ordinary observation imports. Attaching a Shopify snapshot also requires Recommendation Fit. The planner checks Recommendation Fit and import permission before accepting Shopify listings. Live probes, merchant requests, Terra previews, citation judgements and local model comparisons stay in the pilot. A denied request clears the hosted workspace.
- For mutations, pass the current operation and actor check through the project store. The directory adapter rechecks under the writer lock and immediately before replacing files, including the manifest that publishes settings, reservations and results. A revoked actor cannot publish a result. The separate host-only accounting path may still discard the exact pending receipt and retain known usage. A production database adapter must enforce authority and publication in the same transaction.
- A trusted scheduler may call `queue_validation(project, context, payload)` with the project revision and claim. It snapshots the actor, scope and inputs. Bind the worker to the original person's current session before calling `execute(job)`. Stale jobs fail without switching to a service account. Neither function accepts queued authority from an HTTP payload.

The [in-memory resolver](../assurance_lab/workspace/adapters/memory.py) and temporary directories are offline test doubles. The application boundary does not deploy a login service, a hosted HTTP server or a persistent queue. Production assignment storage and membership changes remain in [#23](https://github.com/DG-creative-lab/agent-assurance-lab/issues/23) and [#24](https://github.com/DG-creative-lab/agent-assurance-lab/issues/24). Keep the existing local HTTP server on loopback.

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
