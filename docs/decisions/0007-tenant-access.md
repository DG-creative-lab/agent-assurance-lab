# 0007 · Separate brand administration from project access

[Workspace](../workspace.md) · [Configuration ownership](0006-configuration-ownership.md) · [Issue 17](https://github.com/DG-creative-lab/agent-assurance-lab/issues/17)

**Decision for hosted access.** A brand owns one tenant. A person can have a different membership in each brand. Onboarding offers two roles, **Admin** and **User**. Every project requires an explicit assignment, including for an Admin. This limits access to unreleased campaigns and client documents while still letting an Admin manage brand settings.

The [pilot permissions](../workspace.md#provisional-permissions) and [existing schema](../../migrations/001_workspace.sql) cover all projects in a tenant. They remain unchanged. The [hosted request boundary](../workspace.md#hosted-request-boundary) enforces assigned access with injected ports for [#22](https://github.com/DG-creative-lab/agent-assurance-lab/issues/22). Database enforcement and membership administration remain in [#23](https://github.com/DG-creative-lab/agent-assurance-lab/issues/23) and [#24](https://github.com/DG-creative-lab/agent-assurance-lab/issues/24).

## Authorisation contract

The server resolves a current verified issuer and subject to a person, then checks the active membership period, tenant, requested operation and resource owner. Project operations also require an active assignment for that membership and the exact pair of tenant and project IDs. A project selector, client role field, bookmarked URL or prior receipt proves nothing. Deny unknown operations and missing scope. Do not disclose inaccessible objects through lists, counts, errors or cached results.

Read the **tenant rows** using the current membership role. For **project rows**, use the permissions approved on that assignment, bounded by the current tenant role. A **project Admin** must hold both an active tenant Admin role and explicit approval to administer that project. A tenant Admin with an ordinary User assignment uses the User column there. Role changes alone never expand project permissions.

For new method work, intersect installed capabilities, tenant entitlements, project enablement and operation permissions. An empty intersection means no execution. Historical reads require current project access even if the method has since been disabled. A rerun or new score requires current execution authority.

## Operation matrix

Each **Yes** requires the checks above. **Grant** requires the separate authority described below. **No** denies the operation in this role. Reviewer covers restricted legacy memberships only.

| Scope and operation | Admin | User | Reviewer |
| --- | --- | --- | --- |
| Tenant · list members, change roles and revoke membership | Yes | No | No |
| Tenant · create a new project with its first project Admin | Yes | No | No |
| Tenant · inspect permitted configuration history, change or roll back delegated settings | Yes | No | No |
| Tenant · read membership and settings audit events, excluding project bodies | Yes | No | No |
| Tenant · inspect billing, invoices or payment details | Grant | Grant | No |
| Project · list assigned projects and available methods | Yes | Yes | Yes |
| Project · grant or revoke assignments and approve project administration for others | Yes | No | No |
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

- **First tenant Admin.** The platform onboarding team verifies the brand mandate and the intended person's identity, records the evidence and creates the first membership once. Neither signup order nor email domain proves ownership.
- **New project.** In one transaction create a fresh project, explicitly assign the creating tenant Admin as its first project Admin and audit both actions. If any step fails, create neither record. This is the only self-assignment exception. A retry, restore or request naming an existing project cannot grant access.
- **Tenant administration.** A tenant Admin can change another member's role or close their membership. Prohibit self-promotion. Show only the membership metadata needed to administer the brand. Promoting a User leaves every existing project assignment at User access.
- **Project delegation.** Only a current project Admin may grant, change or remove another active member's assignment on that project. To confer administration, that Admin must explicitly approve a different current tenant Admin for the specific membership period, project and assignment. Recheck both parties at commit. Never infer approval from a tenant role edit or an ordinary assignment.
- **Revocation.** Demotion to User ends all project administration approvals in that brand. Retain ordinary User access on those assignments. Removing an assignment ends its approval. Neither re-promotion nor re-assignment restores it. Rejoining creates a new membership period with no inherited assignments or approvals.

For every change, audit actor, reason, time, tenant, affected membership, applicable project and previous and new permissions. In the same transaction prevent loss of the last active tenant Admin or the last project Admin on any affected project, including concurrent demotions and removals. A tenant Admin with only User access to a project cannot count as its replacement Admin.

## Recovery

When normal delegation is impossible, the platform recovery team verifies unavailability and the brand mandate for the requested scope. Require an independent second approver distinct from the requester and beneficiary. Record the evidence, approvals and replacement, invalidate superseded access atomically and notify the brand. Recovery gives platform staff no continuing project access.

| Trigger | Permitted replacement |
| --- | --- |
| Last tenant Admin unavailable | Restore tenant administration to a verified replacement. No project assignments transfer automatically. If replacing that membership would orphan projects, obtain separate recovery approval for each affected project in the same transaction. |
| Last project Admin unavailable, even with other active tenant Admins | Verify an existing tenant Admin as the replacement and explicitly assign and approve them for that project only. Leave unrelated assignments and tenant roles unchanged. If any project Admin is available, use normal delegation. |

## Legacy migration

| Existing role | Hosted treatment |
| --- | --- |
| `administrator` | Map to Admin in the same brand. Confirm assignments and administration separately for each project. No automatic platform, export, billing or effect grants. |
| `analyst` | Map to User. Carry forward only equivalent permitted work. No formal review or administration by implication. |
| `reviewer` | Preserve the restricted reviewer permissions on explicitly assigned projects. Keep this compatibility role out of onboarding. Never convert it to User automatically. |

Before migration, produce a per-brand comparison of effective permissions. Have the brand confirm project assignments and any new capabilities. For an existing project with no confirmed project Admin, use the project recovery safeguards to establish the first one before enabling access. Withhold unconfirmed or ambiguous access. Preserve historic person IDs, membership periods, roles, reviews and receipts. A replacement role requires a separately authorised membership change. Verify the migration on a copy and retain a reversible mapping.

## Revocation during work

Resolve current authority on each protected request and at each consequential boundary. On a downgrade, invalidate cached permissions, unsent previews, affected approvals and download handles. Remove stale views and ignore late responses after a tenant switch. A valid identity session may continue only with newly resolved permissions. An expired or revoked identity requires fresh authentication.

Recheck queued work before dispatch, sensitive writes, result delivery and export. Stop disallowed work before a new effect. If a call may already have happened, record a restricted receipt for the original scope, reconcile unknown cost and withhold delivery from the revoked actor. Do not retry automatically. Never transfer a job to another membership or erase an audit trail.

## Acceptance scenarios

Avery is a tenant Admin and approved project Admin for North’s `pilot`, and a User assigned to South’s `pilot`. Each project has a file named `offer`. Avery has no membership at East, no assignment to North’s `launch` and no separate grants. Start each scenario independently.

| Attempt | Expected result |
| --- | --- |
| Open North/pilot, change an allowed override and enable an entitled method | Allow and audit North only. The same change at South is denied, including a direct API request. |
| Switch to South/pilot and open offer | Return only South’s bytes, current settings and history. Drop the late North response. A North object reference is denied in South. |
| Upload and run an enabled offline study at South | Allow. Deny formal review, membership edits, billing, export, spend, external changes and release. |
| Open North/launch, assign oneself or request East/pilot | Deny all three without exposing content, project lists or counts. |
| Disable a method at North after a study | Permit an authorised read of the saved finding. Deny new execution and rescoring with that method. |
| Avery promotes Blake, a North/launch User, to tenant Admin. Blake tries to assign Avery to launch | Deny delegation. Blake retains User access until an existing launch Admin approves Blake for launch. That approval changes no other project. |
| A brand’s sole tenant Admin creates its first project. Later another project Admin takes over and removes the creator’s assignment | Audit the first assignment with creation. Retrying creation cannot restore access. |
| North’s only launch Admin is unavailable while Avery still administers pilot | Deny self-assignment. With independent recovery approval, appoint Avery for launch alone. Leave pilot unchanged. |
| The sole tenant Admin becomes unavailable | Recover tenant administration with independent approval. Require separate approval for each orphaned project before replacing the old membership. |
| Downgrade Avery at North after another pilot Admin is in place, then promote Avery again | Invalidate pending privileged actions on downgrade. Restore tenant authority on promotion. Keep pilot at User access until fresh project approval. South is unchanged. |
| Revoke the South assignment during an export with a temporary export grant | Deny delivery and invalidate the handle. Retain the audit receipt. North access stays independent. |
| Expire the session or reuse a pooled connection after rollback | Deny the expired actor in every brand. A fresh transaction inherits no earlier scope. |
| Migrate a South reviewer | Permit assigned evidence review. Deny uploads, runs and tenant settings. Preserve previous attribution. |

Use these expected results for API, UI, cache, worker and restricted PostgreSQL tests as hosted enforcement lands.
