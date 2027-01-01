# Tess · What needs a decision?

**Local pilot and target design · 30 December 2026** · [Standalone walkthrough](evaluation-lab-preview.html) · [Research and lecture notes](evaluation-lab-research.md) · [Current learning cycle](evidence-completeness.md)

The first screen should tell a person or delegated worker **what changed, which decision it affects and what they are allowed to do next**. Keep the same case across chats, observations, checks, decisions and retests. A project organises work for a client. A chat can open several cases. A case can outlive a chat. A run is a particular execution of a check. A decision cites the revisions and runs it used.

The standalone walkthrough uses fictional roles and sample cases. For working software open the [local Lab](http://127.0.0.1:8765/#lab/inbox) or [operator catalogue](http://127.0.0.1:8765/#lab/evaluations). [Epic #8](https://github.com/DG-creative-lab/agent-assurance-lab/issues/8) tracks the implementation and acceptance tests.

## What works locally

The personal server grants the local operator platform access. The visitor demo has project views only. An injected identity needs a separate explicit platform grant. Neither route bypasses the current workspace identity and scope check. This pilot has a single local analyst per server. Anyone who can act as that local analyst shares its access. There is no hosted sign-in or secure multi-user delegation.

1. Choose a project, then open **Cases**. A saved investigation artefact is the case for now. A corrected observation stays in history. A retest has its own artefact. The standalone view requires an explicit project selection for project records.
2. In **Knowledge**, [record an offer and trace a decision](commercial-knowledge.md). Review [Tess’s offline drafts](knowledge-formation.md) and keep or dismiss them with a note. The operator can [replay the separate fictional comparison](http://127.0.0.1:8765/#lab/formation). For a raw source upload choose **Manage files**. Save a dated web file using the format shown there. Use a page cited by an existing answer. Upload a changed copy with the same product and market to see the difference. The file and check commit in the same project revision.
3. Open **Review inbox**. Start with **Review claim** to see which claim needs attention and why. Compare the two saved copies and expand the earlier check for the exact quote. **Watch · Same value** keeps lower-priority changes in the same inbox. **Open case** returns to the existing evidence workflow. **Acknowledge** clears one reminder for one case. It gives no verdict, changes no historical evidence and authorises no spending.
4. Inspect **Activity** for submissions, approvals, results, corrections, saved feedback, skipped matches and acknowledgements. It projects the project manifest, including requests and latency when recorded. Viewing a recording creates no project event. Platform simulation runs are session results and do not have a durable activity ledger yet.
5. The operator can browse **Evaluations** by question. Each view identifies origin and mode. Opening a study never starts a simulation. Choosing **Run simulation** starts local calculations including recalculation on setting changes. Release status is read-only. Use [Pattern review](#pattern-review-today) to trace a proposed lesson back to the evidence.

Open [investigation costs](http://127.0.0.1:8765/#lab/cost) to compare combined and separate calls, select a source outage or budget limit and inspect changed answers. The [cost study](cost-study.md) distinguishes measured usage from acquisition estimates.

Open [adaptive acquisition](http://127.0.0.1:8765/#lab/adaptive) to compare the selected path with the alternative on each claim. The [study](adaptive-acquisition.md) separates a defensible answer from the best answer attainable in the archive.

Open [failure-driven evaluation](http://127.0.0.1:8765/#lab/failures) to inspect repeat mistakes and compare the same investigation with and without an explicit falsification instruction. The [study](failures.md) separates historical problems from transfer to fresh merchants.

Open [hypothesis testing](http://127.0.0.1:8765/#lab/falsification) for the [paired merchant study](falsification.md). Choose a case and switch between the short instruction and the lesson. Check the prediction against the evidence Tess opened, then compare her answer with the independent references. This is a passive platform evaluation.

Open [pattern generalisation](http://127.0.0.1:8765/#lab/generalisation) to inspect proposed lessons, blind judgements and held-out claims with and without the idea. [Study limits](pattern-generalisation.md) explain why a plausible pattern can fail to improve decisions.

Open [Models, skills and rules](http://127.0.0.1:8765/#lab/substitutions) from Skill governance or Releases. Compare case corrections, new errors, added calls and usage. Follow the comparison to [new UK offers](http://127.0.0.1:8765/#lab/transfer) to inspect two blind AI judgments, both Terra readings and the decisions each route would make. The [retest criteria](substitution-governance.md) are independent of release approval.

Open **Rules and Terra** for the [hybrid claim comparison](hybrid-claim-validator.md). Inspect the cases where Terra and the rules disagreed and compare the same model with and without a skill. This is an offline replay.

The [source-change benchmark](source-change-benchmark.md) measures missed case links separately from the usefulness of claim review. [Inspect the operator replay](http://127.0.0.1:8765/#lab/sources).

### Pattern review today

[Pattern review](http://127.0.0.1:8765/#lab/patterns) is a **read-only operator replay**. Start with [source discovery](http://127.0.0.1:8765/#lab/discovery) to see the archive decisions that informed the first draft. Open the [authority study](http://127.0.0.1:8765/#lab/authority) to see the four investigations behind the revision. Compare the two drafts and their citations in Pattern review, then inspect [lesson transfer](http://127.0.0.1:8765/#lab/lessons) to see how draft two performed on new cases.

The replay computes `review_required` from [later evidence checks](authority.md#a-lesson-that-can-change). Four checks concern three cases cited by draft two. The fifth check, about Sony’s recommended price, remains visible on its case. It does not trigger review because draft two did not cite that investigation. The status explains why the draft warrants another look. It creates no project inbox item and both drafts remain inactive.

The [target design](#target-design) proposes a separate process to submit eligible project evidence and accept or reject a lesson. Those controls are unavailable in this view. Changing Tess’s instructions would also require separate release approval.

### Contracts and boundaries

Use the existing same-origin JSON POST transport. Prefix project operations with `/api/p/{project}/`. Standalone `/api/chats/` can return the platform catalogue and recordings for an authorised operator but cannot address project history.

| Operation | Input | Result |
| --- | --- | --- |
| `catalogue` | Empty object | Available destinations, project actions and studies with permitted run operations |
| `lab-recording` | Study ID in `study` | One allowlisted recording after operator checks before reading and before returning it |
| `lab-release` | Empty object | Active skill version, digest and whether it matches the package |
| `lab-history` | Current project `revision` | Current case IDs, pending event and case pairs, and scoped events newest first |
| `acknowledge-source` | `revision`, `event`, `case` | New project revision if this reminder is still eligible and the actor may prepare work |

The [source policy](../assurance_lab/commerce/domain/source_change.py) runs synchronously on upload. It compares eligible page text after whitespace normalisation. Claim assessment requires a matching URL and market using [existing rules](../assurance_lab/commerce/domain/quality.py), including UK and GB aliases and exact variant parameters. Only previous copies with the same case-insensitive product label participate in text comparison. An equal capture date uses upload order. The label is supplied by the uploader. Matching a citation does not verify the product, prove a contradiction or establish what happened at an earlier date.

The inbox also flags **Possible page match** for two Google UK tracking formats on otherwise matching GB pages. The source event and Activity identify these cases in `discovery_only`. Check the original citation before using the page. This [discovery rule](source-change-benchmark.md#discovery-boundary) cannot attach a claim, qualify evidence or rewrite the source. The [new product study](claim-holdout.md) evaluates claim priority on exact matches separately.

On changed copies, the [claim policy](../assurance_lab/commerce/domain/claim_change.py) uses prior analyst reviews, assessed reader results and cited steps of completed investigations. The project verifies the exact answer and file revisions. The policy checks that the claim belongs to the answer and the quote to an eligible copy in the same series. Each event stores the policy version and per-case priority, reasons and references into the append-only project records. Activity uses those references so a later opinion cannot replace the original assessment. Older events without references remain page-level reminders.

**Watch** requires every linked claim to have support and pass a narrow comparison of a named GBP price or two pack sizes. Tess checks the reviewed copy, latest previous copy and incoming text. Changed amounts, missing quotes, uncertain context, unresolved assessments and unrecognised wording stay in **Review**. Cases without a matching assessment keep normal priority. This heuristic cannot establish semantic equivalence. Acknowledgement remains manual at either priority.

The [project projection](../assurance_lab/projects/domain/lab.py) keeps the latest actionable revision per case, page, market and product. The first eligible copy can also prompt review. A duplicate renews the evidence for an outstanding reminder without changing its original claim impact or reopening an acknowledgement. The inbox shows the latest eligible copy linked to that event. Acknowledgement records both the original event and the file reviewed. When all linked copies expire, the reminder disappears and earlier changes stay closed. Older, unrelated and ineligible uploads create no reminders. Existing files are not backfilled into events. No crawler, scheduler, model call, external notification or automatic decision runs.

The [catalogue](../assurance_lab/evaluation/domain.py) and [application gate](../assurance_lab/evaluation/application.py) protect the web routes. The [recording adapter](../assurance_lab/evaluation/adapters/archive.py) reads the existing public and fictional JSON fixtures on demand. Those fixtures remain public in source control. Never add private evidence to that archive. See the [endpoint tests](../tests/test_evaluation_lab.py).

### What each recording verifies

The [study dispatcher](../assurance_lab/bootstrap.py) and [web views](../web/src/Study.jsx) handle the catalogue as follows. A successful access check permits a read. It says nothing about the quality of a study or permission to release a change.

| Catalogue IDs | What happens on open |
| --- | --- |
| [`skills`](../web/src/SkillLab.jsx) | The server runs the [same verification as the CLI](skill-lifecycle.md#reproduce-review-and-roll-back). Operators can inspect and export that historical decision. [Releases](../web/src/EvaluationLab.jsx) reads the active version separately. |
| `transfer`, `calibration`, `discovery`, `authority`, `lessons`, `formation`, `generalisation`, `falsification`, `failures`, `adaptive` | Study-specific server replays check saved inputs and recordings and recalculate results. Pattern review also checks later evidence against the lesson version. |
| [`cost`](cost-study.md#reproduce-offline) | The server verifies the versioned simulation definition, ordered model requests and original result. The view separates measured usage from projected costs. The offline CLI can compare alternative prices or timing and reassess the same projection with a different evaluator. |
| `sources`, `substitutions` | The server verifies the hybrid reference and recomputes its analysis. Substitutions also replays the comparison profiles. The other source benchmark, claim and holdout summaries are saved measurements. |
| [`validation`](../web/src/validation.mjs), [`merchant`](../web/src/MerchantLab.jsx), [`reader`](../web/src/ReaderLab.jsx) | The browser rescores saved decisions under selected limits or recounts matches and usage. These views rely on the supplied rows. |
| `challenges`, `repeats`, `completeness`, `memory`, `retrieval` | Display saved measurements and analysis with local filtering or counts. The web read does not run a qualification check. A separately requested memory run is a new calculation. |
| `single`, `paired`, [`cycle`](../web/src/CycleLab.jsx) | No archive read. The simulations require an explicit start. The guide links to the comparison without asserting a release outcome. |

## Target design

## One case, three different questions

A shopper needs a decaf pack they can order now. A recommendation quotes a price. A later page summary shows an unavailable variant.

| Learning order | User question and outcome | Home | Who can see it in the proposal |
| --- | --- | --- | --- |
| 1 · Commercial observations | What did the assistant say, where did the link land, what was available then, and what happened to the shopper? Preserve unknowns. | Project → Cases → Evidence | Authorised project actors, including a platform operator explicitly working in that scope |
| 2 · Tess’s world model | Can we rely on the recommendation? Which claim, policy or assumption needs revision? What evidence would change the decision? | Project → Cases → Assessment and Knowledge | Same case scope. Separately approved tenant knowledge can serve eligible projects. |
| 3 · Harness evaluation and governance | Did capture, retrieval, interpretation or the decision rule fail? Would changing it improve results without new harm? | Platform → Pattern review, Evaluations and Releases | Platform operator only in the pilot design. Independent review is a separate assignment. |

**Reusable knowledge is a scope and validation decision across the three orders.** A seller’s stock status is an observation. A brand’s preorder terms are client knowledge. “A cart button alone does not establish variant stock” is a candidate evidence standard. Turning that standard into a mandatory check changes the harness and requires its own evaluation. Audience behaviour, for example whether a particular group accepts backorders, needs separate outcome evidence and a defined population. It cannot be learned from availability markup.

## Navigation and ownership

Default the design review to **Platform admin** with every module visible. Allow the operator to select any fictional client and project explicitly. In a hosted product, the platform role alone should confer no ambient right to read private project records. Treat privileged support access as an explicit, time-limited, logged grant. This recommendation needs a product decision.

| Destination | Purpose | First useful action | Owner and integration |
| --- | --- | --- | --- |
| Inbox | Prioritise decisions and information gaps in the active project | Compare what changed and inspect the proposed next action | A projection of cases, approvals and review tasks. Recompute from permitted records. |
| Cases | Reconstruct a shopper journey, investigate and retest | Open exact evidence and distinguish the historical question from a fresh check | Projects own cases. Commerce observations, probes, reader and sufficiency checks contribute immutable revisions and receipts. |
| Knowledge | Show active claims, exceptions, counterevidence and proposed revisions | Inspect scope, challenge a belief or propose a scoped correction | Project knowledge owns revisions. Retrieval reads only eligible versions. A shared candidate enters separate curation. |
| Activity | Explain why work happened, who authorised it, how much it cost and what changed | Open a receipt or inspect a suppressed event | A scoped projection of starts, skips, approvals, attempts, failures, corrections and outcomes. |
| Pattern review | Decide whether a lesson applies beyond one case | Check rights, evidence, population limits and counterexamples before accepting or rejecting a proposal | Proposed curation workflow. No private case export, inherited permissions or release approval. |
| Evaluations | Test a component against a known failure or an unseen cohort | Choose a question, inspect source and protocol, then replay or propose a comparison | Platform evaluator owns definitions, cases approved for that use, scores and split history. Protected labels never enter operating context. |
| Releases | Decide whether to hold, approve or roll back a change | Inspect paired evidence, blockers, costs and responsible operator | Governance owns the release journal. Only a passing study may enter approval. |

Project actions remain reachable from chat and Sources. A client should see their evidence, case decisions, relevant limitations, an explanation of the procedure version and the way to challenge it. They do not need internal candidate instructions or another client's outcomes. For later delegated formal review, expose only the assigned evidence packet through a separate task. Hide other opinions and predictions from blind reviewers.

### Mapping earlier views to the new Lab

The earlier Lab requested a synthetic baseline on mount and bundled every recording. The [new interface](../web/src/EvaluationLab.jsx) first loads the permitted catalogue. The following map records the migration from the earlier views.

| Earlier surface | Earlier behaviour | Destination |
| --- | --- | --- |
| Paired study | Deterministic fictional comparison on opening or changing the design. Uploaded replay is separate. | Evaluations → Shopper simulation → Compare search routes |
| Single cases and routing | Local synthetic baseline plus route calculations | Same simulation definition → Inspect a mission |
| Memory | Saved fictional trials plus explicitly requested local rule/model runs | Evaluations → Context selection → Memory |
| Retrieval | Recorded passage selection and clarification examples | Same family → Retrieval |
| Validation | Recorded fictional decisions and local rescoring when constraints change | Evaluations → Investigation policy |
| Source reader | Recorded fictional single-passage checks | Evaluations → Reading evidence |
| Merchant study | Fixed public shopping sample with curated notes and recorded reads. Changing display mode compares existing results. | Evaluations → Reading evidence → Merchant benchmark |
| Improvement cycle | Explanatory map | Contextual guide alongside Evaluations |
| Version comparison | Saved incumbent, manual and GEPA study. Operator commands govern local activation. | Evaluations → Compare versions, linked to Releases |
| Challenge cases | Frozen public notes and fictional cases with provisional labels | Evaluations → Case library and review tasks |
| Repeatability | Four saved reads per input with a blind review export | Evaluations → Reading evidence → Stability |
| Completeness | Offline replay of existing reads with retrospective checklists | Evaluations → Reading evidence → Missing facts |
| Sources and Validation memory outside the Lab | Actual scoped imports, approved observations and checks, dated decisions and analyst corrections | Cases and Knowledge. Keep original entry points and link to the same records. |

A public merchant benchmark is a harness evaluation even though its evidence is commercial. A private merchant retest belongs to a project even when it uses the same evaluator. Keep **evaluation target**, **data origin**, **access scope**, **trigger** and **execution mode** as independent fields. Replace a page-wide “Synthetic only” banner with per-run provenance. A filter change, replay and fresh provider call must look different.

## Logical integration contract

The proposed modules are responsibilities inside the [existing modular monolith](architecture.md). No new services or databases are required to review the design.

```mermaid
flowchart TD
  Request["Human or delegated request"] --> Gate
  Event["Source version, correction or approved timer"] --> Gate
  Gate{"Eligible, new and worth investigating?"} -->|No| Receipt["Scoped activity record"]
  Gate -->|Yes| Case["Case, evidence revisions and permitted context"]
  Case --> Decision{"Can the evidence settle it?"}
  Decision -->|Gap| Plan["Find evidence, ask, wait or request approval"]
  Plan -->|Permitted observation| Case
  Decision -->|Conflict| Review["Independent review or unresolved"]
  Decision -->|Supported action| Outcome["Decision, intervention if approved, linked retest"]
  Review --> Outcome
  Outcome --> Receipt
  Receipt --> Local["Project knowledge revision"]
  Local -->|Approved and applicable| Case
  Local -. Separate permitted abstraction .-> Candidate["New hypothesis, no inherited access"]
  Candidate --> Test["Independent examples and counterexamples"]
  Test -->|Scoped finding| Shared["Versioned pattern with limits and expiry"]
  Shared -->|Eligible hint| Case
  Test -->|Procedure change| Eval["Isolated comparison on fresh cases"]
  Eval --> Release{"Pass and separately approved?"}
  Release -->|No| Hold["Hold and record why"]
  Release -->|Yes| Observe["Scoped rollout, monitoring and rollback"]
  Observe -->|New outcome| Gate
```

- **Definition** owns the decision question, target order, required capabilities, eligible evidence, input/output contracts, evaluation rubric and version. One definition can run within different authorised scopes. It never confers access.
- **Case** owns a stable ID under tenant and project, the shopper need, intended decision, latest status, owner and links to chats, evidence revisions and previous decisions. A case-specific check runs against a case. A general study binds an independently approved dataset and split instead.
- **Run** records the definition version, subject, evidence revisions, effective and recorded times, actor and delegation, trigger plus initiating event, purpose, policy and budget, mode, exact attempts, source IDs actually read, outputs, costs, failure reason and follow-up. Replays reference a parent. An operator viewing a recording does not become its initiator.
- **Assessment** records claim, support, counterevidence, required facts, uncertainties, competing explanations and what would falsify it. **Decision** adds action, reasoning, authority, expiry and expected result. **Outcome** records what was subsequently observed, including unknown or unobserved. Keep observation, prediction and intervention separate.
- **Evaluation** returns an explanation and a recommendation. **Governance** alone accepts a release decision. No result grants access or alters a tenant policy.

## Who starts work?

| Trigger | Cheap deterministic decision | Tess may propose | What stays gated |
| --- | --- | --- | --- |
| Human or delegated request | Resolve scope, load a reusable definition and preview cost | Identify the gap and recommend a check | New spending or external effects require authority |
| New source revision, correction, failed probe or linked retest | Match changed IDs to open claims, deduplicate and check freshness | Reassess the affected claim or put it in a digest | New evidence cannot rewrite the prior decision |
| Explicitly configured schedule | Check due window, owner, budget, prior attempt and current access | Refresh a time-sensitive baseline | Schedule creation cannot expand access or funding |
| Tess detects a material gap during a permitted run | Bind a child proposal to the parent, stop limits and already tried actions | Continue locally, request information, propose one approval or stop | No self-granted authority or unlimited recursion |
| Operator replay | Resolve the frozen versions and current read rights | Compare effects of one change offline | No fresh provider request, label rewrite or release |

A user request can be reproducible. A scheduled run can be badly biased. Pin the question, cohort, versions, timing, budget and stopping rule. Record suppressed duplicates and skipped opportunities. Deduplicate on scope, definition revision, subject and triggering revision or schedule window. Record intentional repeats as separate assigned attempts. Recheck rights and input revisions at execution, before material effects and before delivering a result. A pending approval expires on relevant changes.

Start with an event listener for **a saved source revision affecting an open case**. Evaluate it silently in replay before notifying anyone. Estimate the value of new information qualitatively. Would knowing the exact stock state change our decision? Would a new probe answer the historical question? Compare suppress, watch, digest, ask and request one approval. Measure detection precision and recall, action suitability, interruption cost, time to resolution, latency, spend and incremental shopper value separately. Include uneventful cases and missed opportunities. A click, approval or prediction match cannot establish causal benefit.

## Persistence and reuse

Retain the [project memory decision](decisions/0003-project-memory.md). The pilot already uses a [private project directory](../assurance_lab/projects/adapters/directory.py), an atomic manifest, file bodies and artefacts, plus [SQLite FTS5](../assurance_lab/harness/adapters/sqlite.py) for eligible project material. It does not yet support this full knowledge lifecycle. Avoid a second writable Markdown memory or a global vector index.

1. **Preserve the case.** Keep original revisions and linked decisions in their authorised project. Record scope, rights, effective time, observation time, expiry, dependencies and retention. Corrections supersede a view without silently altering what a prior decision used. Apply deletion and withdrawal to derivatives.
2. **Draft locally.** A proposed knowledge revision includes kind, subject, predicate, value, applicability, uncertainty, support, counterexamples, owner, expiry and a test that could invalidate it. Separate a brand policy from an empirical observation. Default to project only.
3. **Approve scope explicitly.** A tenant policy can become reusable inside approved projects after owner review. Project grants need not include all tenant data. Wider applicability and permission to reuse are independent questions. Neither popularity nor removing a name grants reuse rights.
4. **Generalise separately.** Default to public, licensed or fictional examples. Only explicitly eligible private evidence can enter a controlled abstraction process. Do not copy case text, identifiers, embeddings or rare attributes to a shared pool. Check rights and disclosure risk, obtain separate approval, formulate a new hypothesis with cohort boundaries, test on independent merchants and negative cases, then publish only a reviewed version. Store restricted lineage separately. If evidence is sparse, keep the hypothesis local or unresolved. A shared pattern is a prior to test, never proof of a particular merchant fact or a substitute for an applicable rule.
5. **Index the permitted view.** Keep project, tenant and reviewed shared collections separately addressable. Filter by actor, purpose, resource grants, status, market and time before ranking. Index entity IDs and aliases alongside text. Recheck each result before serving it. Key derived caches by scope, grants, revision and policy. Invalidate dependent summaries, indexes and pending plans when a source changes or access is revoked. Suppress affected shared revisions pending reassessment.
6. **Compact for a decision.** Pin the current question, hard constraints, action limits and unresolved gaps. Add applicable current claims plus the strongest counterexample, each with exact source references. Collapse repeated content while retaining distinct events for denominators. Fetch details on demand. Retire stale summaries and test whether prices, negations, time and variants survive compaction. Leave evaluation labels out of operational memory.
7. **Move storage only when needed.** For hosted collaboration use scoped PostgreSQL metadata, revisions, grants and event records with private immutable object storage for bodies. Start with full-text and structured filters. Test hybrid search or a graph only against demonstrated retrieval failures, stale results, isolation tests and latency budgets.

## One interface for people and delegated agents

Use the same application use cases behind the UI and any future API, CLI or MCP adapter. Scope comes from verified identity and explicit delegation. Effective permissions are the intersection of the principal’s current grants, the agent grant, purpose, project, enabled method, time and budget. Enforce them on the service and storage boundaries for reads, listings, counts, exports, jobs and streaming. A role preview is purely illustrative.

| Proposed actor | Project operations | Platform operations |
| --- | --- | --- |
| Analyst | Inspect authorised cases, run permitted offline checks, propose evidence and corrections | None |
| Assigned reviewer | Read the approved packet, submit an independent judgement, abstain | No release rights |
| Tenant administrator | Manage tenant access and approve tenant knowledge where authorised | No access by tenant role alone |
| Platform administrator | Explicit selected project access in pilot, separate grants when hosted | Curate permitted studies, inspect governance, hold or approve eligible releases with an auditable decision |
| Delegated worker | Read scoped cases and propose an action within a revocable grant | No implicit admin, self-approval, policy promotion or cross-client access |

Proposed read operations include listing eligible cases, getting a case at a revision and reading an authorised receipt. Proposal operations accept expected revision, purpose, evidence IDs and idempotency key. Return status, reason code, missing facts, allowed next actions, required approval, cost ceiling, expiry and links to permitted evidence. If stale, require a fresh preview. A revoked grant yields no case contents. Keep blind labels separate. Execution, external messages, funding, sharing and release remain distinct grants. The walkthrough’s **Agent contract** illustrates the projection.

## Before shared use

Keep the standalone walkthrough as an illustration of future roles. Verify identical project IDs under different tenants in the web store, delegated review, grant revocation mid-run, stale approvals, duplicate events, mixed-market evidence, counterevidence after compaction, restricted direct links and tenant-safe exports before shared use. Measure whether people can explain why a case appeared and what to do next. Use labelled changed and unchanged pages to measure alert precision, recall and latency before enabling notifications.
