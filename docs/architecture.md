# Architecture

[Home](../README.md) / Architecture

The [three-order architecture](learning-system.md) is the conceptual model. This page maps the existing code to it. See the [knowledge contracts](knowledge-contracts.md), [evaluation design](evaluation.md) and [delivery phases](roadmap.md) for proposed behaviour.

For the workspace migration see [frontend decision 0008](decisions/0008-frontend.md). For new work, use [configuration ownership](decisions/0006-configuration-ownership.md), the [migration inventory](configuration-inventory.md) and the [hosted access matrix](decisions/0007-tenant-access.md). These decisions guide the transition from the local pilot. The inventory below describes what runs today.

## Implementation inventory

A first-order event occurs outside Tess. Every stored capture is a representation of that event. Order 3A runs the investigation. Order 3B evaluates the mechanisms and controls changes. These distinctions describe responsibilities inside the [modular monolith](decisions/0001-modular-monolith.md).

| Boundary and learning process | Implemented locally | Gap |
| --- | --- | --- |
| External inputs → knowledge and commercial evidence | [Capture, Comparison and OfferSnapshot](../assurance_lab/commerce/domain/__init__.py), [import adapters](../assurance_lab/commerce/adapters/), supplied answers, dated variants, aggregate reports and optional collection commands | **Partial.** Source text and date cannot alone distinguish a real shopper from a research probe. The [local ledger](observations.md) records declared origin, sampling and missing attempts. Independent provenance checks, unattempted strata and managed collection remain open. |
| Knowledge → commercial assessment | [Commerce investigation](../assurance_lab/commerce/application/__init__.py), [Visibility and Fit](plugins.md), handoff and buyer feedback, linked retests | **Partial.** A mention is weaker than an endorsement. No inferred hidden shortlist, controlled field intervention or verified fulfilment. |
| Knowledge → revision | [Project context](../assurance_lab/projects/domain/), [directory storage](../assurance_lab/projects/adapters/directory.py), artefacts, dated [property checks](../assurance_lab/commerce/domain/validation.py) and [validation history](../assurance_lab/projects/domain/validation_memory.py) | **Partial.** Exact scoped replay works. [Project knowledge](commercial-knowledge.md) now pins explicit seller and variant links, evidence, beliefs and pattern revisions. [Event-driven drafts](knowledge-formation.md) use a project-owned port and a replaceable offline commerce policy. Cross-source identity resolution and broader learning remain open. |
| 3A → investigation | [Planner](../assurance_lab/planning/application.py), [harness](../assurance_lab/harness/), method routing, FTS5 retrieval, context budgets, model drafts and explicit evidence checks | **Partial.** The [acquisition policy](active-acquisition.md) handles one merchant lookup. [Bounded investigation](evidence-sufficiency.md) checks up to two saved passages. Cross-source selection quality and full run manifests remain open. |
| Project review → investigation | A [source monitor](../assurance_lab/projects/ports.py) binds uploads to [commerce matching](../assurance_lab/commerce/domain/source_change.py). [Activity](../assurance_lab/projects/domain/lab.py) and reminders read the same manifest. [Platform evaluation](../assurance_lab/evaluation/application.py) has a separate grant. | **Local shadow workflow.** No automatic verdict, external action, cross-project promotion or hosted operator identity. |
| 3B → independent evaluation | [Evidence revisions](../assurance_lab/evidence/), [study assignments, attempts and rescoring](../assurance_lab/experiments/), [paired commerce study](consideration-study.md), [memory](openai-memory-study.md), [retrieval](retrieval-study.md) and [validation](validation.md) studies | **Working in bounded experiments.** The generic engine uses synthetic recorded shortlists. Project replay uses analyst labels. Neither supplies independent field outcomes. |
| 3B → evidence selection | [Discovery](discovery.md) tests source choice in an archive. [Adaptive acquisition](adaptive-acquisition.md) measures one further lookup against stopping on the same evidence. [Investigation costs](cost-study.md) tests combined decisions, spending limits and fallback on timeout. [Authority](authority.md) compares a saved listing with a question about the actual batch. | **Operator replay.** The recorded searches supply leads. They cannot verify page contents or establish current project facts. |
| 3B → lesson revision and testing | [Governance](../assurance_lab/governance/domain.py) reconstructs two drafts and their supporting observations. [Lesson transfer](lesson-transfer.md) tests the second draft on eight held-out fictional cases. [Hypothesis testing](falsification.md) separately measures the effect of two archived proposals on source selection and final findings. | **Diagnostic only.** [Pattern review](evaluation-lab-design.md#pattern-review-today) shows why the draft needs review. Neither draft is active. |
| 3B → release authority | [Workspace](workspace.md) permissions, scoped access, explicit live draft selection and [reader release controls](skill-lifecycle.md) | **Local pilot.** [Governance](../assurance_lab/governance/README.md) can qualify and roll back one reader. Hosted reviewer identity, shared spend accounting and managed deployment remain open. |

**Operator replay.** The [evaluation service](../assurance_lab/evaluation/application.py) checks the operator’s grant before reading and before returning a study. The [archive adapter](../assurance_lab/evaluation/adapters/archive.py) reads allowlisted fixtures. In [bootstrap](../assurance_lab/bootstrap.py), `study_recording` combines discovery records, the authority pilot, the amended run and subsequent checks to reconstruct the history shown in Pattern review. `lesson_inputs` selects the second draft for the transfer test. Replays never write to projects, activate lessons or start paid requests. Funded runs use separate CLI commands.

**Storage boundary.** The [local project decision](decisions/0003-project-memory.md) covers files, manifest, SQLite cache and working context. The [workspace decision](decisions/0002-workspace-storage.md) and [migrations](../migrations/) cover the catalogue, synthetic evidence and experiments. They do not put the local web project's files or validation feedback behind PostgreSQL row policies.

## How a project investigation runs

The web application uses the local path below. [Bootstrap](../assurance_lab/bootstrap.py) wires the loopback HTTP adapter to application services and supplies the identity, enabled methods, storage and provider adapters. An analyst can skip planning and start with evidence.

```mermaid
flowchart TD
    User["Analyst in a project"] --> Access["Workspace checks identity, scope and enabled methods"]
    Access --> Plan["Planning and harness · brief, question and selected context"]
    Access --> Import["Import an answer or log a missing attempt"]
    Plan --> Probe["Approved research probe"]
    Import --> History["Projects · observation history and original references"]
    Probe --> History
    History -->|usable answer| Case["Commerce · Visibility and Fit"]
    History -->|missing or held| Queue["Sources · inspect or plan a fresh attempt"]
    Case --> Offer["Approved Shopify read or supplied offer"]
    Case --> Claim["Analyst selects an exact claim"]
    Files["Project files · dated passages"] --> Claim
    Files -->|SQLite search and analyst selection| Plan
    Claim --> Reader["Independent citation check or bounded investigation"]
    Reader --> Review["Analyst reviews findings in project"]
    Offer --> Review
    Review -->|manual decision and linked retest| History
    History -->|optional link| Memory["Structured checks, predictions and feedback"]
    Memory --> Replay["Local replay and review"]
```

### Where state changes hands

| Operation | Authoritative write and consumer | Failure or recovery boundary |
| --- | --- | --- |
| [Projects](../assurance_lab/projects/application.py) and [planning](../assurance_lab/planning/application.py) | A project directory holds files and artefacts. The manifest links chats, revisions and history. [SQLite](../assurance_lab/harness/adapters/sqlite.py) provides a search index. Standalone chats use a separate store. | [Directory commits](../assurance_lab/projects/adapters/directory.py) check the revision and replace a local manifest. The lock is process-local. A live planning turn can incur charges outside the approved-read receipt flow. |
| [Probe](research-probes.md), [variant lookup](active-acquisition.md), [reader](independent-reader.md) or [investigation](evidence-sufficiency.md) | A server-held preview binds inputs to the actor and project. Approval reserves a pending receipt before provider work. The project records the outcome, including unsuccessful attempts. | Replaying the same approval returns its recorded receipt. After interruption, check provider usage before closing as unknown. Closing never retries. This mechanism has no shared spend ledger. |
| [Review](evidence-quality.md) and [validation memory](learning-system.md#working-validation-memory) | Human citation reviews, reader results and investigation traces are separate records. Structured property checks can link to a prediction, later feedback and a retest. | A later human opinion cannot serve as a blind baseline for the same exposed claim. A changed source can invalidate a comparison. Neither path silently rewrites the original answer. |
| [Brief export](../web/src/features/evidence/Brief.tsx) and [lab replay](../web/src/MerchantLab.tsx) | The browser assembles a text brief with human reviews and merchant receipts. The [Lab](evaluation-lab-design.md) projects authorised project activity and separately fetches the selected platform recording. | Reader and investigation traces stay in the project. An export alone cannot reproduce all conclusions. Lab results grant no permission to change project knowledge or policy. |

The catalogue, synthetic evidence and recorded-shortlist services below are separate compositions. Passing their database tests does not demonstrate isolation of the web project store. See the [first-release checks](build-map.md#proposed-first-mvp).

## The offline catalogue example

```mermaid
flowchart LR
    CLI["CLI · selected project"] --> List["ListProjectPlugins"]
    List --> Identity["CurrentIdentity port"]
    Session["Synthetic session"] -. implements .-> Identity
    List --> Policy["Available plugin policy"]
    List --> Port["ProjectAccess port"]
    Adapter["MemoryProjectAccess"] -. implements .-> Port
    Database["PostgresProjectAccess"] -. implements .-> Port
    Root["bootstrap.py"] --> Adapter
    Root --> Database
    Root --> List
    Visibility["AI Visibility manifest"] --> Root
    Fit["Recommendation Fit manifest"] --> Root
```

Read the [composition root](../assurance_lab/bootstrap.py), [use case](../assurance_lab/workspace/application.py), [ports](../assurance_lab/workspace/ports.py) and [adapters](../assurance_lab/workspace/adapters/) in that order. Each invocation reads the current verified identity and checks its expiry. The selected tenant and project are the only caller inputs. One lookup resolves the person, membership, project, tenant entitlements and project settings. The domain checks scope and role before filtering the registry. Missing authority denies access. An authorised catalogue may be empty.

The offline preview injects a fictional session. The PostgreSQL composition takes a trusted identity provider and a caller-managed pool. The separate [hosted dispatcher](workspace.md#hosted-request-boundary) requires a verified brand session and an assignment resolver. It checks the current actor for each project, preview, queued validation and result. A production session verifier and assignment-aware database adapter are still required.

## Local product boundary

The [commerce pilot](../assurance_lab/commerce/README.md) accepts supplied observations through the loopback HTTP adapter. Bootstrap injects a fictional analyst, project access, installed methods and concrete adapters. Projects own local files, chats, saved plans, normalised briefs, collection attempts and opt-in validation history. The [planner](investigation-workflow.md) uses structured inputs. Explicit live turns may send planning fields to a provider and incur charges. They do not collect a shopper interaction.

The [local claim checker](validation.md) reads eligible project files independently of search rank. Project feedback appears after validation. It cannot alter a fact or grant a capability. The [paired lab](consideration-study.md) uses synthetic replay records. A separate [merchant study](evidence-sufficiency.md) replays selected public claims. It has no automatic promotion path into project evidence. Aggregate traffic uses a separate endpoint.

[Research probes](research-probes.md) and merchant checks share scoped approval, pending receipts and recovery. Probes add separate research assignments and may use paid quota. The project server can also perform one approved [public variant check](active-acquisition.md) and retain a separate receipt. The optional one-shot collection commands create user-held files. They are separate from the application server and the future governed execution path. Production requires verified identity, scoped storage and export authorisation, provider governance and evidence retention.

## Target module map

```mermaid
flowchart TB
    U["React workspace / CLI"] --> API["Inbound adapters"]
    API --> W["Workspace · membership and project"]
    W --> P["Installed methods · selected per project"]
    P --> V["AI Visibility"]
    P --> F["Recommendation Fit"]
    V --> C["Commerce · missions and offers"]
    F --> C
    V --> X["Experiments · protocols and trials"]
    F --> X
    X --> H["Harness · bounded execution"]
    X --> E["Evidence · observations and assessments"]
    H --> G["Governance · authority and limits"]
    G --> A["Allowed provider or simulator"]
    A --> E
    E --> R["Review · decision and retest"]
```

Arrows show the intended flow of work. Each module talks through a contract or injected port. The diagram does not grant permission to read another module's tables. Workspace access and evidence checks also apply to imports, reads, exports, background work and replay.

### Ports and adapters inside a module

| Location | Owns | Allowed dependencies |
| --- | --- | --- |
| `domain` | Business values, invariants and decisions | Standard library and shared contracts |
| `application` | Inbound use cases that coordinate work | Its own domain, ports and shared contracts |
| `ports` | Interfaces required by the use cases | Its own domain and shared contracts |
| `adapters` | HTTP, database, provider or simulator integration | Its own module and technical dependencies |
| `bootstrap.py` | Concrete wiring and registration | Implementations chosen for this deployment |

Start with files. Grow them into packages only as needed. An application service is a valid inbound interface. Introduce a protocol when a caller needs a replaceable dependency. Both catalogue adapters implement `ProjectAccess` and run the same behavioural tests.

For collaboration across modules, define a consumer-owned port. Wire the supplying service or a translating adapter at the composition root. Share only stable values through `contracts.py`. Keep provider types, mutable state and commerce vocabulary out of the common contracts. No sibling plugin imports.

[Import tests](../tests/test_architecture.py) check static Python imports and include deliberately invalid examples. They do not isolate untrusted code or exercise database access. Only reviewed first-party plugins belong in this process.

### Plugins, skills and tools

The layers above define which code can depend on which implementation. [Decision 0005](decisions/0005-agent-extensions.md) defines who can select a method, supply instructions, run an operation and judge the result. The [extension guide](plugins.md) maps current capabilities to these roles and follows the Roastworks example through the system.

For the two saved-passage workflows, the host checks **AI Visibility**, selects the [assess-passage skill](../assurance_lab/commerce/skills/assess-passage/SKILL.md) for model reads and binds a [typed reader](../assurance_lab/commerce/ports.py). The [investigation loop](../assurance_lab/commerce/application/sufficiency.py) receives only a callable that can read one passage. Commerce controls continuation. Projects owns the approval and receipt. A separate [offline replay](../tests/merchant_study.py) can check the recorded decisions without running the model.

### Tenant and authority model

The [pilot](workspace.md#provisional-permissions) checks tenant membership and project ownership. The [hosted design](decisions/0007-tenant-access.md) also requires an explicit assignment for project access, including for a tenant Admin. Project administration requires both tenant Admin status and approval on that assignment. The current schema has no assignment table.

A tenant is a client workspace. A person can be an analyst for one client and a reviewer for another. A project belongs to exactly one tenant. Project names and resource identifiers can repeat across clients.

- The session identifies the actor. The selected tenant and project identify the requested scope. Resolve active membership, role, project ownership, enabled method and allowed operation on the server.
- The host owns roles, capability grants and budgets. A model may propose a hypothesis, experiment or action. A plugin manifest, prompt or external document cannot authorise it.
- Recheck scope when reading evidence, recalling memory, submitting jobs, committing results and exporting reports. Revalidate approvals before costly or consequential actions. A revoked member loses access without deleting other members' work.
- Include tenant, project, plugin identity and relevant revisions in cache, memory, replay and job keys. Carry actor and approval references into queued work. Preserve the original record when evidence or policy changes.
- The catalogue uses shared PostgreSQL tables, composite keys and transaction-local row security. [The storage decision](decisions/0002-workspace-storage.md) covers migration, restore and privilege trade-offs.

### Recorded evidence

The [evidence module](../assurance_lab/evidence/README.md) owns its import and review use cases and its transaction port. Bootstrap supplies the current workspace authority and a store within one transaction. Both modules use the shared immutable `Project` key. The evidence adapter queries its own table. Database policies reuse workspace row restrictions and limit the separate evidence role to appending and reading scoped revisions.

Source revisions preserve the sanitised text and plugin version. Historical reads recheck project membership without requiring current enablement. An answer without a candidate trace has unknown candidate membership, even if the visible shortlist is empty.

### Offline experiments

The [recorded-shortlist protocol](../assurance_lab/experiments/README.md) fixes a study and its sample before scoring. The shared `EvidenceReference` identifies one answer revision within a tenant, project and method. Bootstrap translates that revision to a scenario without exposing the target to execution. An independent rule evaluates the recorded annotations. The experiment adapter writes only its own tables.

The runner, evaluator and scoped store are replaceable dependencies. The PostgreSQL implementation keeps local computation and writes inside a short transaction. The same pattern would hold locks and connections during external calls, so provider execution will require separate reservations and recovery.

### Execution and evidence

A **study** pins a protocol and immutable input revisions. Each **trial** is one assigned test. An **attempt** records an execution or retry. An **observation** records what a source or simulator actually returned. An **assessment** interprets observations with a versioned evaluator. A human **decision** records what to do next.

Keep execution state separate from evidence quality. A completed attempt can yield an inconclusive assessment. A missing response cannot silently become a negative result. Keep a previous assessment readable after rescoring.

Proposed sequence for paid work: validate scope → reserve budget → record attempt → call provider → store receipt → reconcile cost → evaluate. If a process stops after a possible external call, mark the outcome uncertain and reconcile before retrying. Cancellation stops new calls. Record any late receipt against the original attempt. No automatic second charge.

[Plugin contract](plugins.md) · [Architecture decision](decisions/0001-modular-monolith.md)
