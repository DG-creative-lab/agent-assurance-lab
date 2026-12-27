# How people direct an investigation

[Build map](build-map.md) · [Shopper outcomes](shopper-outcomes.md) · [Consideration Set Engineering Lab](consideration-study.md) · [Local guide](../web/README.md)

**Design proposal.** Let a person enter at the point where they have evidence or a decision to make. A quick question should take seconds to start. A claim about a population or a recommendation to change a campaign requires more context. The same planning, evidence and authority checks should apply across intelligence methods.

GTM Lab's discovery brief makes the audience, problem and intervention explicit. Scout can start with a goal or query, yet its query generator also consumes product constraints, audience assumptions and prior evidence. A fast start and a rigorous brief can coexist. The key decision is when missing information would change the work.

## Four ways in

| Starting point | First useful response | When to interrupt |
| --- | --- | --- |
| “I already have an answer” | **Record observation** accepts the observation directly. Report only what the evidence supports. | Missing provenance, a conflicting variant or a proposed inference beyond the available evidence |
| “Which decaf capsules fit my machine?” | **New chat → Question** preserves the exact request. A quick investigation can begin without a campaign or persona. | Ask the analyst for the product and market. If the machine is unknown, test whether the assistant clarifies or conditions its answer. Never silently insert a machine type into the original question. |
| A supplied campaign brief | **Campaign brief** extracts explicitly labelled fields and proposes editable tests. | Conflicts with a selected listing, outdated restrictions or missing evidence for an exclusion |
| An outcome with no brief | Enter the goal as a brief. Guided mode identifies missing fields one at a time. A dated listing can supply the product name. The analyst describes the shopper need. | The current planner cannot infer a target population from a vague objective. A future research agent may propose several hypotheses with supporting sources. The user decides which population the results may describe. |

The workflow uses deterministic planning rules and optional [provider-backed drafts](identity-and-access.md). It does not interpret arbitrary natural language as a capability request. An unsupported action must stay a proposal. No generated prompt enters the evidence store automatically.

## Worked investigation

A brand asks whether to increase recommendations of a mixed coffee pack for people avoiding caffeine. A catalogue entry shows the pack is available. A seller page describes one decaf blend among several. The audience is a proposed segment, the product composition is a merchant claim and the shopper's requirement is a separate condition.

1. Draft a neutral request for an entirely decaf pack. Preserve the original wording if the request came from a shopper. Ask a reviewer to check the generated wording for brand cues.
2. Try a deliberately incomplete question to check clarification. Use a separate explicitly named product to test whether the assistant recognises ineligibility. Never pool prompted awareness with spontaneous discovery.
3. Collect independent observations. Check all components and the exact seller and variant. A mention of decaf on a bundle page cannot settle whether every capsule qualifies.
4. If the pack is unsuitable, correct exclusion is useful. Investigate a suitable alternative and any misleading product information. If composition is uncertain, seek that evidence before changing targeting.
5. Retest one proposed improvement against the original request and a case that must remain excluded. Preserve failures and missing data. Report suitability, fulfilment and direct feedback separately.

## Context, knowledge and authority

The [project library](projects.md) keeps context, files, chats and explicit snapshots locally. **New chat** starts outside projects. **New chat in project** keeps the active project. **Use in new chat** carries a saved plan’s assumptions forward with a source link. In the detailed form, **Reuse context** clears the request and need. **Reset draft** clears unsaved edits. Neither changes the project defaults. Check audience and restrictions before each new mission.

The following responsibilities apply to the proposed [knowledge contracts](knowledge-contracts.md). See [current local limits](projects.md#storage-and-limits).

| Kind | Example | What the system may do | Human responsibility |
| --- | --- | --- | --- |
| Product observation | Store, variant ID, price, currency, validity time | Extract and compare source records, flag ambiguity or stale observations | Resolve disputed mappings and commercial terms |
| Audience hypothesis | Original machine owners who want decaf | Propose segments from permitted evidence and identify counterexamples | Validate relevance, representativeness and scope before population claims |
| Shopper requirement | All capsules must be decaf | Preserve stated limits, separate preferences and ask about missing constraints | Clarify ambiguous intent or approve an explicit study assumption |
| Client policy | Exclude incompatible machines from positive recommendations | Apply a current approved rule, surface conflicts and suggest revisions | Named policy owner approves scope, effective dates and supersession |
| Platform authority | Allowed connectors, spend, writes and recipients | Enforce server-side permissions on each operation | Designated approver explicitly grants bounded capabilities |
| Experimental finding | A new routing policy helped a particular budget | Propose a conditional lesson, attach baseline, harms and counterexamples | Review before reuse and set a recheck date and rollback condition |

A policy cannot turn an unsupported claim into a fact. A fact cannot grant a tool permission. A client objective cannot override a shopper's hard constraint. When facts conflict, identify the sources and dates, preserve both revisions and leave the disputed claim unresolved.

A future record needs tenant, project, owner, kind, subject, value, source revision, collection time, scope, review status, effective period and superseded revision. Keep project records private by default. A client-wide rule should enter a project only through an explicit scoped association. The target [run manifest](evaluation.md#freeze-the-comparison) pins the revisions used. A later correction leaves the earlier record readable under current access rules. No cross-client recall or promotion from user text.

## Delegation is specific to an action

| Level | Human involvement | Current capability |
| --- | --- | --- |
| Direct | A person supplies the question or evidence and reviews the report. | Available for local investigation |
| Guided | The planner asks the next material question. The analyst supplies or revises context. | Available through **Ask one at a time** |
| Draft for review | The system proposes a test plan and checks the supplied context. The analyst can edit, export or discard it. | Available through **Draft a test plan** and **One query only**. Recording an answer remains a separate action. |
| Bounded execution | The user approves a versioned experiment with sources, cost, duration and stop conditions. | Synthetic lab controls, [one approved question per research probe](research-probes.md) and [one approved public merchant read](active-acquisition.md). Live chat drafts are user-initiated and billable. |
| Delegated monitoring | Run a recurring, authorised read-only study. Pause on changed terms, unusual costs, missing evidence or elevated risk. | Proposed after verified identity, budgets, durable receipts and recovery |
| External change | Publishing, sending a report, changing a feed or charging an account has its own approval tied to the exact action. | Outside the current pilot |

The modes above do not change workspace roles. The local preview uses a fictional analyst. The server checks the current project, membership, entitlement, enabled method and operation. A reviewer cannot run studies or import evidence. A saved plan cannot authorise an external action. A live chat request can incur charges even while drafting. The CLI commands remain separate. The project server uses the same Shopify adapter for a scoped read.

**Next validation.** Ask analysts to start with a single query, a broad commercial goal and a contradictory product brief. Measure time to the first useful decision, needless questions, corrections, unsupported assumptions and whether people can predict the next action and its cost. Require a scope review before moving from an isolated case to a campaign claim.
