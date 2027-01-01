# 0006 · Give each configuration family one owner

[Architecture](../architecture.md) · [Source inventory](../configuration-inventory.md) · [Issue 16](https://github.com/DG-creative-lab/agent-assurance-lab/issues/16)

**Decision for new work.** The [pilot](../architecture.md#implementation-inventory) still uses local files, packaged skills and pinned studies. This decision defines their migration contracts without changing the running system.

## Decide where a value belongs

Ask who may change it, what it affects and how an earlier decision would be reconstructed. A single operation can use several kinds of values. For example, a project can prefer two sources, a platform policy can cap reads, and the host must reject an unauthorised third read even if a prompt requests it.

| Kind | Example | Authority and lifetime |
| --- | --- | --- |
| Typed configuration | Retrieval depth or an approved reader profile | Owning module validates a scoped, versioned choice. Resolve and pin it before work starts. |
| Governed policy | Candidate release threshold or maximum spend | Governance records the approved rule, effective period and decision. A brand can tighten a delegated limit within the platform ceiling. |
| Deployment setting | Loopback port, object service endpoint or local archive root | Deployment operator supplies validated startup settings to bootstrap. Record a safe deployment revision when it affects results. |
| Secret | Provider key or database password | Credential service owns rotation and revocation. Inject a scoped handle only into the required adapter. Never persist values in configuration, receipts, logs or exports. |
| Immutable content | Merchant page, skill text or study recording | Content owner records a revision, provenance and digest. Keep small fields with their record and large bodies in private versioned objects. |
| Derived projection | Search index or dashboard total | Rebuild from authorised inputs and a versioned algorithm. A cache miss cannot authorise a read or establish evidence. |
| Code invariant | Verify a quote against the original passage and enforce scope | Reviewed code checks every path, including offline and model-free controls. No configuration switch can disable the check. |

## Boundaries

Follow the [module dependency rules](../architecture.md#ports-and-adapters-inside-a-module). Domain functions receive typed values and enforce invariants without I/O. Application services resolve external dependencies through ports they own. Only the owning module's adapters write its tables or object namespace. Other modules request operations through those ports. Share stable identifiers through contracts. A cross-module reference conveys identity only.

Bootstrap composes approved implementations, deployment profiles and credential providers. The owning module defines business defaults and validations. Web and CLI request the same authorised effective values and verified results. A registry entry selects a reviewed implementation by ID. It cannot supply executable expressions, arbitrary imports, endpoints, file paths or grants.

## Resolve, record and retire

1. **Define.** The owner specifies the type, units, schema version, allowed scopes, default, bounds, sensitivity, approval rule and compatibility with readers and runners. An absent value inherits only where declared. Explicit clearing has a declared meaning or fails validation.
2. **Resolve.** Check [current authority](0007-tenant-access.md). Apply platform defaults, permitted tenant choices and then permitted project overrides. Validate each layer against its parent and host restrictions. Reject unknown keys, unsupported versions, conflicting activations and missing required values before any effect. Show users only the effective fields they may see.
3. **Activate.** Store immutable revisions. Rollback is a new activation of a compatible earlier revision under current rules. Apply the [same transaction checks](#activation-and-rollback) to both.
4. **Pin.** Record the resolved values or immutable references, their origins, runner and evaluator versions, evidence revisions and cost assumptions. Preserve the exact ordered request representation where order affects the model. A digest over sorted keys alone misses presentation changes. Distinguish estimates, reservations and actual usage.
5. **Replay.** Load the original versions and verify content under current access. Changing a timeout or evaluator creates a linked projection or assessment. Preserve the original result. A new execution gets a new run ID. Retrying finalisation cannot dispatch the provider again.
6. **Retire.** Additive fields may use an old reader only when compatibility tests prove identical meaning. A changed unit, default, order or interpretation requires a new compatible reader or explicit migration. Deprecate for new work first. Inventory dependants, verify migration and rollback, then retire readers only after retention and replay obligations are addressed. Report unavailable history explicitly when the original cannot be reproduced.

### Activation and rollback

At the time the change takes effect, perform all three steps in one transaction.

1. Compare the active revisions at the target and every inherited scope with those observed during validation. Check for newly inserted overrides where none existed.
2. Recheck authority and approvals. Resolve the proposed configuration against current parents and validate the complete result against current limits.
3. Switch the active pointer and append a record of actor, reason, scope, selected revision, inherited revisions, effective time and required approval references.

Protect the checked revisions through commit. On conflict leave the pointer unchanged and require fresh resolution and validation.

**Acceptance check.** Validate a project override of eight reads under a tenant ceiling of ten. Lower the ceiling to five without changing the project revision. Both activating the pending override and rolling back to a historical eight-read revision must fail, including when the tenant change commits between validation and the switch. Verify the project pointer stays unchanged.

Repeat with a fresh, permitted four-read override and verify the activation records the new tenant revision. If the ceiling drops after activation, reject an out-of-bounds configuration at the next resolution before any effect.

## Two ways to extend a study

**Different data, same behaviour.** For a repeat of the [failure study](../failures.md), select the approved runner and register a new immutable panel or repetition count. Validate the schedule and derive the maximum requests before seeking approval. Twelve cases × two strategies × two passes × at most two calls gives a ceiling of 96. The original used 89. A single pass would allow at most 48 with that design. Preserve the original run and separate blind labels from execution. Reuse the viewer and compare the new version offline. The [registry pilot](https://github.com/DG-creative-lab/agent-assurance-lab/issues/14) will implement this path.

**Different behaviour.** An additional lookup after a failed read changes the permitted action sequence. Specify the failure and simpler control, review the domain strategy and port changes, version the runner, test access loss, budget, stopping and fallback, then register the implementation in bootstrap. Compare action sequences and outcomes with [governance criteria](../substitution-governance.md). Approval to run an experiment does not release its behaviour.

## Review checklist

- [ ] Identify the owner, scope, lifecycle, compatibility rule and one source of truth. Record the migration test in the [inventory](../configuration-inventory.md).
- [ ] Test a permitted operation, denied direct request, tenant switch and revoked grant. Race activation and rollback against changes to the target and inherited revisions. Recheck authority before effects and delivery.
- [ ] Show evidence provenance, ordered inputs, unavailable-content handling and independent scoring. Keep labels and future evidence out of decisions.
- [ ] Compare workloads and cost, protecting caps and reservations in every arm. Show safe retries and reconciliation of unknown outcomes.
- [ ] Demonstrate replay, rollback and an offline control. Report changed shopper outcomes and reviewer work. Keep contributor instructions out of runtime skills.

[Architecture tests](../../tests/test_architecture.py) currently check imports. [CI selection](../../ci/plan.py) routes affected suites and [documentation checks](../../ci/docs.py) validate local links. [Issue 37](https://github.com/DG-creative-lab/agent-assurance-lab/issues/37) adds checks for unregistered runtime configuration, source-tree dependencies, cross-module writes, schema compatibility, isolated package replay and two-brand adapter tests. Until then reviewers check these explicitly.

The owning module maintainer is accountable for each temporary exception. Record the specific path, named owner, reason, compensating test, removal issue and expiry in the PR and inventory. The architecture reviewer checks scope and expiry. Reject expired or unowned exceptions. This process cannot waive access, evidence integrity, approval or spending controls.
