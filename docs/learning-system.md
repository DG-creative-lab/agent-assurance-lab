# Tess and the three orders of learning

[Interactive map](http://127.0.0.1:8765/#system) · [Knowledge contracts](knowledge-contracts.md) · [Evaluation design](evaluation.md) · [Implementation inventory](architecture.md#implementation-inventory) · [Roadmap](roadmap.md)

**Phase 0 design.** The three orders describe what exists, what Tess believes about it and what determines her ability to learn. The commercial environment would continue to operate without Tess. Her model of it depends on what she can observe, what the analyst supplies and which tools and rules are available.

The architecture below is the target. The [working local workflow](#working-validation-memory) covers a limited part of it. The [architecture decision](decisions/0004-three-orders.md) records the boundary.

The [source authority pilot](authority.md) connects all three orders. A merchant describes its product in two incompatible ways. Tess separates the page claim from the unknown production method and proposes a wider lesson. The harness preserves both drafts, reopens review on linked checks and keeps the proposal out of active instructions. The event history is a frozen public example, separate from project memory.

## Canonical map

```mermaid
flowchart TB
  subgraph W["1 · External commercial reality · partially observable"]
    Shopper["Shopper, intent and constraints"] <--> Surface["AI assistant, session and tools"]
    Offer["Brand, product, merchant and offer"] --> Sources["Pages, feeds, indexes and reviews"]
    Sources --> Surface
    Surface --> Answer["Visible response and links"]
    Answer --> Outcome["Selection, fulfilment and buyer experience"]
    Offer --> Outcome
  end
  subgraph H["3 · Adaptive harness · governs Tess's side of the boundary"]
    subgraph A["3A · Operations"]
      Acquire["Permitted observation and sampling"]
      Act["Approved probe or merchant intervention"]
      Runtime["Models, skills, retrieval, memory and validation"]
      subgraph K["2 · Tess's evolving representation"]
        Evidence["Attributed observations and business assertions"]
        Claims["Entities, relationships, claims and competing beliefs"]
        Test["Hypothesis, falsifier and prediction"]
        Evidence --> Claims --> Test
        Test -->|compare prediction with outcome| Claims
      end
      Acquire --> Evidence
      Runtime -->|construct context and check claims| Claims
      Test -->|propose| Act
    end
    subgraph B["3B · Evaluation and governance"]
      Assess["Independent labels, replay and held-out tests"]
      Gate["Review, staged release and rollback"]
      Assess --> Gate
    end
    Runtime -->|trace| Assess
    Gate -->|approved version| Runtime
    Gate -->|capabilities and limits| Acquire
    Gate -->|authority and budget| Act
  end
  Analyst["Client analyst and policy owner"] -->|brief, terms and constraints| Evidence
  Analyst -->|scoped authorisation| Gate
  Answer -->|captured sample| Acquire
  Sources -->|dated snapshot| Acquire
  Outcome -->|if observed| Acquire
  Act -.->|research question| Surface
  Act -.->|authorised change| Offer
```

**The boundary matters.** Tess can influence the world through authorised actions. She cannot inspect a hidden shortlist, make an assistant choose a product or infer a buyer's satisfaction from a link. The harness determines what is accessible. It also constrains how Tess can revise her representation and act on it.

## What changes in each order

| Order | State | Who can change it | What would count as progress |
| --- | --- | --- | --- |
| 1 · World | Shopper needs, information environment, platform behaviour, seller terms and actual outcomes | Shoppers, platforms, competitors and merchants. A client may authorise one intervention. | More shoppers reach suitable offers without more unsuitable endorsements. |
| 2 · Knowledge | Evidence, entities, scoped relationships, uncertain beliefs, predictions and outcomes | Tess can propose revisions. Source owners and analysts supply evidence. Authority and review rules determine acceptance. | Better predictions, fewer unsupported claims and fewer unresolved questions when evidence exists. |
| 3A · Operations | Allowed sources, sampling, tool and model versions, context, decision rules and execution | A released configuration governs each run. Tess chooses within its limits. | Better investigation under a fixed scope and budget. |
| 3B · Adaptation and governance | Evaluation criteria, independent labels, candidate versions, approvals and recovery | Evaluation owners set the test. A release authority decides which candidate can operate. | Reproducible gains on new cases, with a tested fallback. |

3A and 3B belong to one order. An investigator can suggest a new rule. It cannot see withheld answers, approve its own release, change the meaning of success mid-run or enlarge its own access.

## Four operations

1. **Observe.** The harness and sampling plan select a limited view of the world. Save origin, purpose, permissions, coverage and missing results. A new connector changes what is visible even if shoppers have changed nothing.
2. **Infer.** Combine new observations, analyst assertions and prior knowledge. Update only the relationships the evidence supports. Keep contradictions and competing explanations. A belief can change without any merchant action.
3. **Intervene.** Register the prediction and what would refute it before requesting authority. Distinguish proposed, approved, attempted and verified actions. Re-observe the environment, including unplanned changes.
4. **Adapt.** Compare candidate mechanisms with the incumbent using independent evidence. Retain the prior version when gains are uncertain. Changing the evaluator requires a separate review and rescoring of both arms.

## Three learning processes in one investigation

A shopper wants decaf pods for an Original machine. A captured answer omits the brand. The product page says “decaf” and says nothing about machine compatibility.

| Process | One change to investigate | Separate test |
| --- | --- | --- |
| Knowledge revision | A dated manufacturer specification establishes the selected variant fits the Original machine. | Replay the same answer with the old and updated knowledge. Tess should resolve compatibility and keep the cause of omission unknown. |
| Commercial learning | With merchant approval, the listing now explicitly names the compatible machine. | Compare matched probes with unchanged listings. Check incompatible-machine requests too. Collect fulfilment and direct shopper feedback separately. |
| Harness improvement | Candidate retrieval includes the manufacturer specification already in the corpus. | Freeze the query, corpus, knowledge and labels. Compare retrieval, false endorsements, interruptions, latency and cost on held-out product families. |

These changes can happen independently. An accurate correction to a catalogue can improve Tess’s knowledge even if no external recommendation changes. A better recommendation after a platform release cannot by itself establish that our intervention worked.

## Choosing the next observation

First identify the decision at risk and what evidence could change it. Ask the user for a preference or missing authority. For a factual gap, compare permitted sources on expected reduction in decision error, time, spend, interruption and risk. Stop when no feasible action could materially change the recommendation. Return the unresolved question and coverage limits.

In the example, checking the variant specification can rule out an unsuitable offer. Repeating the same visibility query cannot establish compatibility. A later probe may discriminate between two explanations of omission. With no reliable probability estimates, record this qualitative ranking and its assumptions. Automated value-of-information selection is a design goal.

## Data acquisition and limits

Treat ChatGPT, personal assistants, Google AI Overviews, Google AI Mode and other surfaces as distinct observation channels. A provider API response, a consumer interface capture and aggregated traffic answer different questions. No connector availability is implied.

| Route | Preserve | Permitted inference |
| --- | --- | --- |
| Supplied observation or authorised customer dataset | Source, consent or permitted use, date, surface, question, visible answer, citations and known gaps | Evidence of the recorded interaction only |
| Merchant reference or web snapshot | Seller, variant, market, terms, source, capture time, review date and revision | Support for a scoped property subject to source quality |
| [Analyst-approved probe](research-probes.md) | Sampling plan, synthetic question, actual surface, settings, repetitions, attempt receipts and missing results | Behaviour under those conditions. It cannot estimate natural demand without a sampling frame. |
| Controlled simulation | Scenario version, known offers, seeded buyer need and decision rule | Causal tests inside that simulator only |
| Direct buyer outcome or operational record | Separate source, relevant order or handoff link, timing, response coverage and consent | Evidence for the specific outcome measured |

Start with existing authorised sources. Ask the analyst for goals, trade-offs or missing authority. If the gap concerns an observable fact, propose the cheapest discriminating lookup. Record a limit or refusal when the source is unavailable. The pilot supports supplied observations, offline file checks, the [existing import routes](market-and-integrations.md) and [one approved public Shopify read](active-acquisition.md) from a project brief. The project planner can submit an approved question through Responses or SerpApi. Unattended monitoring and merchant changes remain outside this slice.

## Working validation memory

1. In a project, use **Record observation** if there is a baseline. A project check also works alone. Add [labelled knowledge files](validation.md) for the relevant terms.
2. Open **Check a claim** on the project page or in a project chat. A check is read-only. **Save to validation memory** explicitly persists the result. Linking a baseline requires a prediction. The analyst confirms that the product and shopper need correspond.
3. Under **Validation memory**, choose the expected decision and explain why. A later entry supersedes the previous label for that case. **Withdraw feedback** removes its active label. All entries stay readable.
4. To assess a prediction, open the original observation, plan and record its retest, then select the later retest when saving feedback. The app checks parent, creation order, market and capture-date order. An upload after a prediction does not prove the observation was collected prospectively. Verify the scenario and actual collection time manually.
5. **Replay checks** runs the current deterministic checker against the project's current files. It shows changed decisions and collects active challenges. No model request, publication, external lookup or policy change occurs. A future repeated check shows a compact prior label after the evidence decision.

### Storage, compaction and learning

| Data | Durable local record | Derived view and invalidation |
| --- | --- | --- |
| Knowledge and external observations | Per-project files and investigation artefacts with parent links | Eligible evidence is parsed afresh. The project search index is rebuildable. Original capture and assessment live together in the local brief. |
| Chats and project guidance | Project manifest, messages, plans and file references | Bounded planning fields with origins. Feedback text stays out of prompts and search. |
| Validation case | Manifest entry with project revision, claim, action, citations, relevant file IDs and content digests, policy version, time, local actor, optional observation and prediction | Exact scoped fingerprint. Recheck before saving. Unrelated uploads do not invalidate a match. New relevant facts, changes, expiry and policy changes can invalidate it. |
| Feedback | Append-only entries in the same manifest with case ID, actor, time, expected action, reason and optional retest assessment | Latest entry per case. One active signal per distinct fingerprint. Conflicting expectations remain disputed. No majority vote. |
| Harness candidates | Recomputed from current cases and feedback | Group by property and actual → expected action. Count labels that would be fixed, broken or still missed by a blanket change. A local diagnostic, never an independent test score. |

The fingerprint includes the tenant, project, trimmed claim, case-folded product and market, policy, decision and relevant evidence. It excludes unrelated scan counts, free-text predictions and reviewer comments. Two predictions about one claim stay separate as histories but share one label for the factual check. Each unique fingerprint is re-evaluated once per replay. Parsed files are reused for that request only. A previous signal can return if exactly the same dependencies become eligible again. A withdrawal prevents reuse. Compaction produces a reversible projection and preserves the underlying records.

Local pilot choices include 64 files per check, 100 saved checks per project, the existing 16 MB project limit and plaintext storage. Existing projects initialise history on the first save. The fictional analyst can prepare an investigation and annotate it. Feedback has no formal reviewer authority. The check and feedback operations require project evidence and study-preparation permissions. They reject stale edits and standalone access. The local manifest is mutable by the machine owner. The pilot provides no tamper-proof audit log.

Hosted design should use scoped database records for identities, entities, revisions, event links and labels, plus immutable object versions for original evidence. Derived indexes and summaries must inherit access and deletion boundaries. Keep dependencies and coverage in each summary. Rebuild after source changes, permission changes and policy updates. Reuse across clients needs a separate, explicitly authorised data policy.

## What remains open

The [observation ledger](observations.md) preserves missing attempts, retry links and corrections locally. The pilot recalls exact feedback and generates regression candidates. A [local operator can qualify and roll back a reading skill](skill-lifecycle.md). General belief revision, unattended collection, causal attribution and hosted release control remain open. See the [current phase and acceptance criteria](roadmap.md#phase-1-acceptance-cases), [comparison protocol](evaluation.md) and [current validation study](validation.md).

[Memory domain](../assurance_lab/projects/domain/validation_memory.py) · [Application boundary](../assurance_lab/projects/application.py) · [Regression tests](../tests/test_validation_memory.py)
