# Knowledge contracts and lifecycle

[Canonical map](learning-system.md) · [Versioning and evaluation](evaluation.md) · [Current storage](projects.md#storage-and-limits)

**Design contracts with local [observations](observations.md) and [commercial knowledge](commercial-knowledge.md) workflows.** These are logical records and invariants. They do not require a graph database, a new service or changes to existing project files. The [inventory](architecture.md#implementation-inventory) separates working code from gaps.

## Identity, authority and time

Use a stable identity scoped by tenant, project, record type and local ID. References pin a revision. A display name, prompt, SKU without a seller or URL alone cannot identify a version. Keep external identifiers and their namespaces. Record conflicting mappings as proposals until resolved.

Each durable revision carries an author or producing tool, creation time, source and dependency references, purpose and permitted uses, effective interval when known, review deadline when applicable, and a superseded revision if any. Distinguish when a fact applied from when Tess learned it. A policy published on Tuesday with effect from Monday must not appear in a replay of Monday's knowledge. Record source time precision and timezone. Never invent a timestamp from a date.

Resolve current identity, membership, project, method and capability before returning data. Historic access uses current authority. Keep client content and derived indexes scoped. Sharing the vocabulary across clients does not grant permission to share instances, beliefs or examples. Any future ecosystem corpus requires independent rights, attribution and release review. Retention and deletion rules apply to originals and derived copies.

## Observation contract

The unit is one collection attempt for a particular mission, surface and context. Keep three independent classifications. For example, a researcher can send a synthetic question to a real platform and import the response manually. It is a real response to a research probe, with no evidence of natural customer demand.

| Dimension | Required distinction |
| --- | --- |
| Origin and purpose | Shopper interaction, controlled research probe, merchant reference, buyer outcome, aggregate report, simulation or unknown. Distinguish declared intent from inferred intent. |
| Channel | Actual surface and mode, API, merchant system, supplied document or simulator. Store provider, exposed model/version, locale, market, session conditions and unavailable fields. |
| Collection | Manual entry, import or authorised tool. Record source revision, collector, permission, time, transformations and immutable evidence reference where retained. |
| Sampling | Sampling frame, inclusion rule, assignment, prompt family, repetition, attempt and retry parent. Record unobserved strata, unavailable access and known selection bias. |
| Result | Observed, unavailable, denied, timed out or failed. Keep returned content separate from absence of content. Attach evidence only when it exists. |

Keep one assignment across retries. Distinct repetitions remain distinct even if their bytes match. Reimporting the same attempt and same payload is idempotent. An altered payload for the same source identity needs a linked correction. A visible omission is a property of a captured answer. It cannot establish hidden exclusion, lack of eligibility or failed purchase. Missing source classification stays unknown. Quarantine unmapped legacy captures from population or causal estimates.

## Two ontologies and the relationships between them

**Ecosystem.** A mission has constraints and preferences. A session on a platform surface contains turns, tool observations when exposed, answers, citations and destinations. A decision can lead to a handoff, selection, fulfilment and feedback. Pages, indexes and feeds are distinct sources. Link events only with attributable evidence. An assistant's hidden state remains unknown.

**Business.** A brand describes products. A product has variants and capabilities. A merchant sells a variant through a dated offer with a seller, channel, market, price, currency, availability and terms. Source representations describe particular entities and versions. A business objective, commercial restriction and tool permission have separate owners.

**Connecting relations.** Each assertion has a subject, predicate, object or typed value, scope, time, evidence for and against, and status. Never propagate success automatically along the rows.

| Relation | Minimum support | What remains unknown |
| --- | --- | --- |
| Suitability | Required need matched to the exact variant's verified capability and applicable terms | Whether the platform could find the evidence |
| Representation | Snapshot accurately expresses that capability for that variant | Whether a particular tool could retrieve it |
| Accessibility | Permitted, reproducible retrieval in the relevant channel | Whether the assistant actually retrieved it |
| Recognition | Exposed trace or explicit correct use of the property in the response | Which hidden factors affected ranking |
| Consideration | Instrumented candidate event for this turn | Why an option was retained or dropped |
| Recommendation | Observable endorsement linked to this offer and request | Whether the buying link resolves correctly |
| Fulfilment | Linked merchant record for the actual selection and delivery | Whether the shopper was satisfied |
| Satisfaction | Attributable direct outcome feedback with response coverage | Outcomes for people who did not respond |

A mention is weaker than a recommendation. Attribution of influence needs an experiment or other justified identification strategy. Distinguish an appropriate exclusion from an unobserved candidate. Record landed SKU and seller as independent handoff evidence.

## Logical records and compaction

| Record family | Generate and revise | Compact without losing distinctions |
| --- | --- | --- |
| Observation ledger | Append attempts and source revisions with the acquisition fields above. | Deduplicate storage of identical content. Retain separate events, provenance, strata and denominators. |
| Entities, relationships and policies | Resolve identifiers and aliases, preserve client assertions, verify scoped properties and effective periods. | Materialise a current view per entity, seller, market and time. Preserve prior and conflicting versions. |
| Beliefs | Infer an explanation with support, counterevidence, alternatives, uncertainty and a condition for revision. | Retrieve the most relevant current explanation and its strongest counterexample. Preserve the derivation and unknowns. |
| Hypotheses and experiments | Freeze prediction, alternative, falsifier, plan, controls, approval, trials and outcomes. | Summarise by protocol and comparable cohort. Keep negative results, attempts, original predictions and missing outcomes. |
| Validation memory | Record an independent decision and any later analyst labels or withdrawals separately. | One active signal per comparable case. Preserve disagreement, source links and individual assessments. |
| Harness evaluations | Curate versioned cases, independent labels, task definitions, traces and release evidence. | Aggregate by version, risk and stratum. Keep failures and split lineage. Exclude held-out labels from operational context. |

Harness configurations and approvals belong to the release history. They are referenced by runs and cannot be changed by editing a knowledge file.

## From input to revision

1. **Acquire.** Check purpose and authority. Preserve the original capture or permitted reference, lineage and gaps.
2. **Resolve.** Propose scoped entities and aliases. Keep uncertain matches apart. Link assertions to exact source spans or records.
3. **Assess.** Classify each proposition as unknown, supported, contradicted or disputed. A negative claim needs positive evidence for the negative. Mark expired or superseded support ineligible for present use. An annotation cannot certify a merchant fact.
4. **Investigate.** A belief becomes testable by specifying a prediction, competing explanation, outcome window, disconfirming result and comparison. A failed prediction revises the belief and preserves the earlier reasoning record.
5. **Retrieve.** Filter by authority, scope, effective time and knowledge cutoff before ranking. Return the claim, dependencies, coverage gaps, counterevidence and freshness. If the context budget cannot fit a material restriction, pause or narrow the question.
6. **Compact and invalidate.** Produce a rebuildable projection with a version, source manifest and exclusions. Recompute affected views on new contrary evidence, changed access, expiry, remapping or rule changes. Revoked references stay out of active context even when cached.
7. **Learn.** Preserve commercial outcomes, belief revisions and proposed harness tests independently. Adjudicate candidates before admission to an evaluation set. Never train or release directly from project votes.

## Choosing an action

Scope and safety filter the feasible actions first. If the answer depends on a user preference, ask one question. For an observable fact, compare permitted lookups by how much each could change the decision. When calibrated estimates exist, rank by expected reduction in decision loss minus acquisition and interruption cost in comparable units. Otherwise use a documented qualitative rationale. A lookup that cannot change any feasible action has little decision value. Missing authority or exhausted evidence can require withholding.

**Example.** A request requires every capsule to be decaf. One flavour's ingredient list cannot settle that constraint. Check the complete pack before buying more visibility probes. If the pack contains caffeine, record an exclusion. If its contents remain unknown, retain the gap. Neither result licenses a claim about hidden platform reasoning.
