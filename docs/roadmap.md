# Tess implementation plan

[Home](../README.md) · [Architecture](learning-system.md) · [Current build and gaps](architecture.md#implementation-inventory) · [Delivery history](build-map.md)

**Phase 0 defines the architecture. Phase 1 is in progress.** Phases describe learning capabilities. The earlier Step 0–6 sequence tracks product delivery and remains useful for interpreting code, studies and hosted readiness. The local commerce pilot is still at Step 4B. There is no one-to-one mapping between a phase and a step.

The [first MVP plan](build-map.md#proposed-first-mvp) defines a narrower supervised pilot, its acceptance evidence and the additional requirements for hosted clients.

## Dependency order

| Phase | Deliverable | Evidence needed to move on |
| --- | --- | --- |
| 0 · Architecture | [Canonical map](learning-system.md), [knowledge lifecycle](knowledge-contracts.md), [comparison design](evaluation.md), [decision](decisions/0004-three-orders.md) and inventory | Trace one shopper mission through evidence, inference, intervention and adaptation. Separate known facts from proposed capabilities. |
| 1 · Observability | One acquisition contract for supplied answers, research probes and independent merchant references | Pass the cases below before expanding connectors. Capture a permitted comparison or record which evidence remains unavailable. |
| 2 · Ontologies | Scoped identities for missions, platforms, brands, products, variants, sellers and offers. Connect them through explicit relations. | Distinguish two sellers of one SKU, conflicting market terms and suitability without demonstrated consideration. |
| 3 · Living knowledge | Revision, challenge, time-aware retrieval, compaction and invalidation | Reproduce an earlier judgment, resolve a correction and keep counterevidence. Revoked and stale material cannot re-enter active context. |
| 4 · Investigation | Choose the next observation, register hypotheses, alternatives and falsifiers, track intervention and retest | Compare clarification, lookup and withholding on matched missions. Verify timing, missing outcomes, drift and the cost per resolved need. |
| 5 · Validation and attribution | Independent cases, blind checking, counterexamples and matched outcomes | Separate changes to evidence, knowledge, harness and evaluator. Report task-specific precision, recall, latency, costs and unknowns. No lift claim from one pair. |
| 6 · Governed adaptation | Candidate policies, independent qualification, scoped release and rollback | Demonstrate failure containment, frozen evaluation criteria, separate release authority, cost controls and recovery before deployment. |

The [commercial knowledge pilot](commercial-knowledge.md) exercises parts of Phases 2 and 3 in the local project. An analyst can bind a decision to dated offers, inspect corrections and propose patterns. [Offline knowledge formation](knowledge-formation.md) covers incident and pattern drafts, corrections and reviewer feedback. Field verification, broader pattern discovery and governed retrieval remain open.

The [reading skill lifecycle](skill-lifecycle.md) exercises the Phase 6 decision path on a fictional panel while Phase 1 observation work continues. It does not close the field validation or hosted release requirements.

Existing checks and labs supply regression baselines at multiple phases. Preserve their tests and historical results. An earlier capability can be useful while later release criteria remain open.

## Phase 1 acceptance cases

The [local acquisition workflow](observations.md) implements the first slice. Offline tests cover origins, attempts, corrections, scoped references and missing results. A permitted field comparison and independent review remain open. The ledger covers logged attempts only. [Active acquisition](active-acquisition.md) now supports local guidance and one approved public Shopify read per preview. The [first AI probes](research-probes.md) support individually approved, potentially billable requests. The [first matched comparison](uk-shopping-comparison.md) and [offline evidence review](evidence-quality.md) cover two Google surfaces and two OpenAI models. The [independent source reader](independent-reader.md) now checks one claim against a dated passage in shadow mode. The [bounded investigation](evidence-sufficiency.md) searches saved project evidence and compares one and two reads on selected UK shopping claims. Managed scheduling, billing reconciliation and evaluation against independent merchant judgements remain open.

Start with one decaf variant and a shopper who requires compatibility with an Original machine. Use authorised public or sanitised input in the existing importer and project flow. Default to offline fixtures for repeatable checks.

1. **Separate origins.** A supplied shopper interaction, an analyst-written probe sent to a real surface, a simulation, a merchant reference and aggregate traffic remain distinct. Imported legacy data with no origin stays unknown. Compare two otherwise identical answers from different sources.
2. **Preserve the sample.** Reimporting one attempt is idempotent. A new repetition with identical text remains a separate observation. A retry belongs to the original assignment. Missing, denied and failed attempts never count as negative answers.
3. **Bind the offer.** Match a contemporaneous seller, market, variant and source revision. Show unresolved identity, time or permission gaps. A current price alone cannot establish an earlier price.
4. **Respect inference limits.** A missing mention leaves candidate inclusion unknown. A matching merchant term supports a scoped capability. Satisfaction requires separate evidence.
5. **Keep history safe.** Preserve original and corrected observations. Test stale revisions, revoked access, identical IDs across tenants and projects, and replay without provider access. Never put a synthetic case into a client report.
6. **Qualify the pilot.** Have an independent reviewer explain the last supported step, alternative explanation and next useful observation. Record coverage and uncertainty even if no claim can be made.

## Parallel release conditions

- Before confidential data, verify hosted identity, onboarding, reviewer scope, isolation, exports, retention, deletion, backups and tenant-specific recovery.
- Before delegated spend or external changes, implement Step 5 authority, limits, receipts, cancellation and reconciliation. Current [explicit live drafts](identity-and-access.md) and separate operator commands have narrower controls.
- For Step 4C product validation, observe a merchant using an unfamiliar case. Measure decision quality, interpretation of uncertainty and time to action. Keep comparative experiments separate from usability evidence.

## Existing delivery evidence

### Reuse map

| Reference | Bring across first | Leave behind |
| --- | --- | --- |
| GTM Lab | The guided shortlist → buying link → decision flow, retrieval fixtures, reviewed evidence rules and PostgreSQL isolation tests | Single-reviewer identity assumptions, global activation switch, hard-coded pilot routes |
| Scout | Membership and role scenarios, diagnostic evidence states, approval lifecycle, verified receipts and recovery tests | Whole runtime imports, SQLite-specific triggers, fixed approval sequences for routine reads |

### Step 1 progress

The [catalogue slice](workspace.md) implements session-based identity lookup, membership and role checks, project ownership, entitlement and enablement. Memory and PostgreSQL share a behavioural suite. The database suite exercises row security, read-only privileges, pooled tenant switching, revocation and rollback.

Before accepting client data, connect verified hosted sessions, define provisioning and confirm the proposed permissions and reviewer visibility. Test deployment privileges and tenant-specific restore. The first evidence write and read now have independent scope tests. Study history and replay also check project scope. Add equivalent coverage for report exports when implemented. The [local pilot](commerce-pilot.md) remains limited to public or sanitised data.

### Step 2 progress

The [recorded evidence slice](../assurance_lab/evidence/README.md) imports synthetic assistant answers, preserves revisions and shows reviewers the visible shortlist and missing evidence. Run `make preview-evidence` for the offline example. The shared contract covers access changes, identical source IDs across projects, retry and correction. Database tests exercise write restrictions and rollback.

### Step 3 progress

The [experiment engine](../assurance_lab/experiments/README.md) freezes recorded-answer assignments, keeps timeout and missing attempts, and scores the annotated shortlist. Run `make preview-experiment` to compare two rules and replay the original finding. The PostgreSQL tests check competing attempts, rollback, altered findings, current authority and scoped reads.

### Step 4 progress

The [local web pilot](../web/README.md) accepts supplied evidence, runs Visibility and Fit separately or together and exports an investigation brief. The [evaluation lab](commerce-pilot.md) keeps simulated candidate delivery and variant swaps separate from observations. The earlier shortlist protocol is unchanged.

**Step 4B.** The [shopper outcome protocol](shopper-outcomes.md) separates answer wording, offer feasibility, a recorded handoff and buyer feedback. A Shopify Storefront command and file import are available. A live request to a public fictional store validated the transport only. In the lab, changing the second search can help one mission and hurt another. The routing comparison remains a controlled example.

The [planner and delegation model](investigation-workflow.md) allow question-first and brief-first intake. The [Consideration Set Engineering Lab](consideration-study.md) now fits a threshold on one catalogue and tests it against two others. The same guide records the first real public catalogue checks and the remaining validation gaps.

The [project pilot](projects.md) now keeps separate chats, knowledge files and saved artefacts locally. Test returning to a campaign with a second question and tracing each brief to its source. Hosted storage and reviewed knowledge remain open.

The [first orchestration slice](decisions/0003-project-memory.md) selects a planning method, searches eligible project context on request and explains the fields used. The [retrieval probe](memory-research.md) established a baseline for the [evidence-selection study](retrieval-study.md). This slice stays within Step 4. Step 5 still requires approval, cost and recovery controls.

The [synthetic memory experiment](investigation-agent.md) compares fixed rules, a Gemma reader and the seed retained by GEPA. The [OpenAI follow-up](openai-memory-study.md) tested a selected revision. Standalone chats have their own history. No experiment deploys a candidate to user conversations.

The [validation and clarification study](validation.md) adds a scoped project claim check and an offline replay of two blind model readings. The development winner failed held-out precision. Keep the experimental policy out of chat pending independent labels and new cases.

The [validation memory loop](learning-system.md) preserves scoped checks, predictions, later retests and provisional analyst labels. Replay retires mismatched evidence and surfaces counterexamples for independent evaluation.
