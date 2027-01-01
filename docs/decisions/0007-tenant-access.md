# 0007 · Separate brand administration from project access

[Workspace](../workspace.md) · [Configuration ownership](0006-configuration-ownership.md) · [Issue 17](https://github.com/DG-creative-lab/agent-assurance-lab/issues/17)

**Decision for hosted access.** A brand owns one tenant. A person can have a different membership in each brand. Onboarding offers two roles, **Admin** and **User**. Every project requires an explicit assignment, including for an Admin. This limits access to unreleased campaigns and client documents while still letting an Admin manage brand settings.

The [pilot permissions](../workspace.md#provisional-permissions) and [existing schema](../../migrations/001_workspace.sql) cover all projects in a tenant. They remain unchanged. Hosted enforcement requires the session, database and membership work in [#22](https://github.com/DG-creative-lab/agent-assurance-lab/issues/22), [#23](https://github.com/DG-creative-lab/agent-assurance-lab/issues/23) and [#24](https://github.com/DG-creative-lab/agent-assurance-lab/issues/24).

## Authorisation contract

The server resolves a current verified issuer and subject to a person, then checks the active membership period, tenant, requested operation and resource owner. Project operations also require an active assignment for that membership and the exact pair of tenant and project IDs. A project selector, client role field, bookmarked URL or prior receipt proves nothing. Deny unknown operations and missing scope. Do not disclose inaccessible objects through lists, counts, errors or cached results.

For new method work, intersect installed capabilities, tenant entitlements, project enablement and operation permissions. An empty intersection means no execution. Historical reads require current project access even if the method has since been disabled. A rerun or new score requires current execution authority.

## Operation matrix

Each **Yes** requires the checks above. **Grant** requires the separate authority described below. **No** denies the operation in this role. Reviewer covers restricted legacy memberships only.

| Scope and operation | Admin | User | Reviewer |
| --- | --- | --- | --- |
| Tenant · list members, change roles and revoke membership | Yes | No | No |
| Tenant · create a project and manage assignments under the rules below | Yes | No | No |
| Tenant · inspect permitted configuration history, change or roll back delegated settings | Yes | No | No |
| Tenant · read membership and settings audit events, excluding project bodies | Yes | No | No |
| Tenant · inspect billing, invoices or payment details | Grant | Grant | No |
| Project · list assigned projects and available methods | Yes | Yes | Yes |
| Project · see safe effective settings relevant to an allowed task | Yes | Yes | Yes |
| Project · inspect override history, edit or roll back permitted overrides | Yes | No | No |
| Project · enable or disable an entitled plugin | Yes | No | No |
| Project · read reports, replay existing findings and inspect permitted raw evidence | Yes | Yes | Yes |
| Project · upload evidence or append corrections | Yes | Yes | No |
| Project · save provisional working notes | Yes | Yes | No |
| Project · record a formal review, subject to independence requirements | Yes | No | Yes |
| Project · register a study version or prepare an investigation | Yes | Yes | No |
| Project · run offline or append a new assessment | Yes | Yes | No |
| Project · read case history and receipts for visible work | Yes | Yes | Yes |
| Project · inspect the full scoped operational audit trail | Yes | No | No |
| Project · export a permitted report or evidence package | Grant | Grant | No |
| Project · submit a paid run or external change for approval | Yes | Yes | No |
| Project · authorise spend or an external change | Grant | Grant | No |
| Project · execute an approved paid or external operation | Grant | Grant | No |

A User can see a resolved source limit without seeing its protected history. A working note cannot approve a formal review. A configuration rollback selects an already permitted revision. It cannot roll back membership, restore access or release a model.

| Separately controlled operation | Required authority |
| --- | --- |
| Read a platform study, register a platform experiment or run a platform evaluation | Explicit platform grant for that operation. Platform access alone conveys no client data access. |
| Release or roll back a platform skill, model or policy | Explicit release or rollback grant, verified qualifying evidence where applicable and an audited decision. Neither tenant role nor a formal review suffices. |
| View billing | Tenant-specific billing read grant. Viewing charges conveys no spending authority. |
| Export content | Project export grant for the data class plus current read access to every included item. Check again at download. |
| Spend or change an external system | Separate grants for each effect and for approval versus execution. Bind approval to the exact action, scope, versions, expiry and applicable cap. Require both when an external write also costs money. |

Platform governance issues scoped grants after verifying the relevant brand mandate for client operations. Tenant role editors cannot mint these grants. Keep approver and requester distinct for consequential actions. An executor needs both execution authority and a still-valid approval. An Admin cannot increase a platform ceiling. No role can retrieve secret values through these views.

## Membership lifecycle

- **First Admin.** The platform onboarding team verifies the brand mandate and the intended person's identity, records the evidence and creates the first membership once. Neither signup order nor email domain proves ownership. A new project records an explicit initial Admin assignment in its creation transaction.
- **Delegation.** A tenant Admin manages other members within that brand. Only an Admin already assigned to a project can delegate its project access to another active member. Never allow self-assignment, self-promotion or assignment through a role edit. An unassigned Admin can see the minimum membership metadata needed to administer the brand, without project contents. Prevent assignment or role changes that would orphan a project.
- **Revocation.** A tenant Admin closes another membership or removes an assignment. Audit actor, reason, time, tenant, affected membership and project. Protect the last active Admin and last assigned project Admin in the same transaction, including racing removals. Rejoining creates a new period with no inherited assignments or approvals.
- **Recovery.** When the last Admin is unavailable, the platform recovery team verifies the brand mandate again. Require an independent second approval, record the replacement and any recovered assignments, notify the brand and invalidate superseded access. Recovery grants no continuing platform access to project contents.

## Legacy migration

| Existing role | Hosted treatment |
| --- | --- |
| `administrator` | Map to Admin in the same brand. Require explicit project assignments. No automatic platform, export, billing or effect grants. |
| `analyst` | Map to User. Carry forward only equivalent permitted work. No formal review or administration by implication. |
| `reviewer` | Preserve the restricted reviewer permissions on explicitly assigned projects. Keep this compatibility role out of onboarding. Never convert it to User automatically. |

Before migration, produce a per-brand comparison of effective permissions. Have the brand confirm project assignments and any new capabilities. Withhold unconfirmed or ambiguous access. Preserve historic person IDs, membership periods, roles, reviews and receipts. A replacement role requires a separately authorised membership change. Verify the migration on a copy and retain a reversible mapping.

## Revocation during work

Resolve current authority on each protected request and at each consequential boundary. On a downgrade, invalidate cached permissions, unsent previews, affected approvals and download handles. Remove stale views and ignore late responses after a tenant switch. A valid identity session may continue only with newly resolved permissions. An expired or revoked identity requires fresh authentication.

Recheck queued work before dispatch, sensitive writes, result delivery and export. Stop disallowed work before a new effect. If a call may already have happened, record a restricted receipt for the original scope, reconcile unknown cost and withhold delivery from the revoked actor. Do not retry automatically. Never transfer a job to another membership or erase an audit trail.

## Acceptance scenarios

Avery is Admin at North and User at South, assigned to each brand’s `pilot` project. Each project has a file named `offer`. Avery has no membership at East, no assignment to North’s `launch` and no separate grants.

| Attempt | Expected result |
| --- | --- |
| Open North/pilot, change an allowed override and enable an entitled method | Allow and audit North only. The same change at South is denied, including a direct API request. |
| Switch to South/pilot and open offer | Return only South’s bytes, current settings and history. Drop the late North response. A North object reference is denied in South. |
| Upload and run an enabled offline study at South | Allow. Deny formal review, membership edits, billing, export, spend, external changes and release. |
| Open North/launch, assign oneself or request East/pilot | Deny all three without exposing content, project lists or counts. |
| Disable a method at North after a study | Permit an authorised read of the saved finding. Deny new execution and rescoring with that method. |
| Downgrade Avery at North after another assigned Admin is in place | Deny settings writes and invalidate pending privileged actions. Preserve permitted assigned User work and independent South membership. |
| Revoke the South assignment during an export with a temporary export grant | Deny delivery and invalidate the handle. Retain the audit receipt. North access stays independent. |
| Expire the session or reuse a pooled connection after rollback | Deny the expired actor in every brand. A fresh transaction inherits no earlier scope. |
| Migrate a South reviewer | Permit assigned evidence review. Deny uploads, runs and tenant settings. Preserve previous attribution. |

Use these expected results for API, UI, cache, worker and restricted PostgreSQL tests as hosted enforcement lands.
