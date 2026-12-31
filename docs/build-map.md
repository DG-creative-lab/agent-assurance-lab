# Tess · From local pilot to first release

[Home](../README.md) · [Product objective](product.md) · [How the modules connect](architecture.md#how-a-project-investigation-runs) · [Longer-term roadmap](roadmap.md)

**Checkpoint · 30 December 2026.** Tess can help one analyst investigate a questionable AI shopping answer, check claims against saved evidence and plan a retest. The current build is suitable for a supervised walkthrough using public or sanitised data. We still need to show that a merchant can use it independently and that a reviewer can reproduce a decision.

The product goal is a better decision for the shopper and a better response from the brand. A brand missing from a shortlist may be the right outcome when its product cannot meet the need.

## What works together today

| Analyst's question | Working path | What remains unknown |
| --- | --- | --- |
| What is the shopper trying to do? | Start with a question, brief or recorded answer. [Projects](projects.md) keep chats, files and plans. [Planning](investigation-workflow.md) uses selected context and can ask for missing details. | Whether a draft accurately represents the shopper or a brand policy. The analyst confirms scope. |
| What did an assistant show? | [Import evidence](../web/README.md) or approve a [research probe](research-probes.md) through OpenAI Responses, Google AI Overview or AI Mode. Keep missing attempts, corrections and original references. | A probe cannot establish what a particular shopper saw. Hidden candidates and reasons for omission remain unknown. |
| Did the proposed offer fit? | [Visibility and Fit](plugins.md) check mentions and selected wording. A [Shopify check](active-acquisition.md) can inspect the specified variant in the personal workspace. | A mention may be a warning. A later price cannot prove the historical offer, the page the shopper reached or a purchase. |
| Can we defend the finding? | Save a dated web passage and a human verdict. The [independent reader](independent-reader.md) checks a citation. A separate [investigation](evidence-sufficiency.md) can inspect up to two eligible passages and stop, ask or escalate. | The analyst supplies the claim and product scope. Page text is supplied manually. Reader isolation does not guarantee a different underlying model or an independent human judgement. |
| What should the brand do next? | The brief proposes an owner, alternative explanation, retest and stopping rule. A follow-up can link back to the observation. [Validation memory](learning-system.md#working-validation-memory) separately records structured checks, predictions and feedback. | The exported brief omits independent reader and multi-source results. We have no demonstrated chain from recommendation to a verified shopper outcome. |
| Is this happening again? | [Tess’s drafts](knowledge-formation.md) flag selected SKU and price discrepancies, suggest possible repeats and withdraw affected drafts after corrections. | Reviewers still check common causes and choose evidence. No automatic promotion or cross-client learning. |
| Is Tess improving? | [Evaluation studies](evaluation.md) compare methods offline and expose regressions. The Lab replays public and fictional cases to test source choice and verification. [Paired hypothesis tests](falsification.md) measure whether a lesson changes a decision. | Evidence for generalisation, controlled deployment and rollback. Replays do not update production behaviour. |

### What the coffee study tells us

[Ten UK questions](uk-shopping-comparison.md) produced 65 retained answers from 80 attempts. The other 15 remain unknown. The [merchant replay](evidence-sufficiency.md) used 14 selected cases from 12 retained answers and short merchant notes prepared afterwards. Thirteen routes matched provisional labels. The seven additional reads changed no decisions. The set contained no labelled contradiction, and the missing-machine case supplied an empty product field explicitly.

This shows that we can measure the cost of a second read. It does not show how often Tess detects an unstated need, whether second reads protect against conflicting evidence, or whether the shopper was better served.

### Can Tess learn when to keep investigating?

A shopper asking how a batch was made needs stronger evidence than someone asking what a listing says. Three operator studies follow that distinction from source selection to a proposed change in Tess’s instructions.

| Question | What the saved runs show |
| --- | --- |
| [Can Tess find the relevant records?](discovery.md) | Tess saw the same 16-record archive in two orders. She opened every required source for all ten UK questions in both orders. The first two keyword results covered 8/10 questions. Tess’s final actions matched the reference on 9/10 and 10/10. The difference was the conflicting Roastworks listing. |
| [Can a search resolve the conflict?](authority.md) | The saved copy names both sugarcane and Swiss Water. Three search citations led back to the same listing. They could not establish the process used for the current batch. Tess proposed a lesson about repeated sources and batch evidence. |
| [Does that lesson help on new claims?](lesson-transfer.md) | With basic instructions Tess answered, stopped and cited correctly on 7/8 cases. With the lesson added she scored 6/8, stopping before a mill correction. With the investigation skill, both conditions scored 7/8. Both lesson drafts remain inactive. |

[Pattern review](evaluation-lab-design.md#pattern-review-today) lets an operator trace the drafts and later checks. In a project, a changed upload can already prompt a case review. The [supervised MVP](https://github.com/DG-creative-lab/agent-assurance-lab/issues/10) still needs to show how a change revises dependent claims, when a reviewer should intervene and whether a merchant’s response improves the outcome on retest.

## Proposed first MVP

**One analyst and one reviewer should be able to decide whether to correct an offer, repair a buying link, investigate discovery or withhold judgement.** Start with one UK merchant, one product family and one shopping need. Use a supervised local pilot to qualify that workflow. Treat shared, hosted access as a separate release decision.

| Order | Work before the first pilot release | Evidence that closes the gap |
| --- | --- | --- |
| 1 · Verify a real journey | Collect an authorised answer, actual destination and contemporaneous merchant record for the same market, seller and variant. Record timing, conditions and permission. Include a mismatch and a missing result alongside a valid match. | A second person can trace every material claim to its dated source and explain where the evidence ends. No unsupported conversion claim. |
| 2 · Make the decision portable | Combine the original observation, individual claims, citations, additional evidence, counterexamples and uncertainty in one reviewable brief. Include decision, responsible person, retest and stopping rule. Check exports for sensitive information. | An unfamiliar reviewer can reconstruct the finding from the exported material, dispute it and identify what would change the decision without opening the developer workspace. |
| 3 · Close the feedback loop | Have a merchant use a fresh case without coaching. Record the action taken, time to decision and points of confusion. Repeat under matched conditions, logging changes and unknowns. | The team can distinguish a better answer, a corrected destination and a measured shopper outcome. Keep both attempts and explain any regression. |
| 4 · Qualify the pilot | Have reviewers label fresh examples before seeing Tess's decisions. Include contradictions, compound claims, outdated prices, ambiguous variants and legitimate exclusions. Agree acceptable precision, recall, latency and cost before assessing the holdout. | Compare the single-read and bounded policies on the same cases. Report false assurances, missed conflicts, abstentions, coverage and cost. Verify interrupted requests and recovery with test providers. |

**For a hosted or confidential MVP, add these gates before inviting clients.** Verify sign-in and membership revocation. Enforce tenant and project boundaries on files, indexes, receipts and exports. Confirm reviewer visibility, retention, deletion, backups and tenant restore. Before delegated spend, add budget reservations, cancellation and reconciliation for uncertain outcomes. Demonstrate these controls on the deployed path, including visitor-funded sessions. The local BYOK demo shares a fictional identity across visitors.

**Defer until there is evidence of need.** Broader provider coverage, continuous monitoring, automatic policy promotion, purchasing and merchant publishing can wait. Claim decomposition and selective second reads are candidates to evaluate against the failure cases above. They do not need to block the first supervised walkthrough.

## How this relates to the original plan

The [roadmap](roadmap.md) describes learning capabilities. Phase 1 remains open because field provenance and independent review are incomplete. The numbered product steps track delivery.

| Step | Current state |
| --- | --- |
| 0–1 · [Scaffold](decisions/0001-modular-monolith.md) and [workspace](workspace.md) | Modular application and permission policy implemented. Memory and PostgreSQL catalogue adapters share behavioural checks. |
| 2–3 · [Evidence](../assurance_lab/evidence/README.md) and [experiments](../assurance_lab/experiments/README.md) | Synthetic revisions and recorded-shortlist scoring support replay. These stores are separate from the web project's local data. |
| 4B–4C · [Commerce pilot](commerce-pilot.md) | Real research probes and local validation work. End-to-end merchant evidence and usability testing remain open. |
| 5 · [Supervised execution](../assurance_lab/governance/README.md) | Partial. Explicit previews, scoped approvals and pending receipts cover selected reads. Shared budgets, reconciliation and managed execution remain open. |
| 6 · [Additional assurance](product.md) | Planned. Verify authority under changed terms and connect results to measurable outcomes. |

[Run the local workspace](../web/README.md) · [Explore the merchant replay locally](http://127.0.0.1:8765/#lab/merchant) · [Run the offline previews](../README.md#try-the-architecture-preview)
