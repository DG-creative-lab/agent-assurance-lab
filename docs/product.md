# What are we building?

[Home](../README.md) / Product brief

A commercial team should be able to bring one questionable agent decision, identify what the evidence supports and choose a test that could change its next action.

The first users are an agency analyst responsible for several clients, a brand lead who decides whether to intervene and a reviewer who checks the evidence. A future user is an agent developer comparing versions before release. These are working assumptions to validate with users.

**Our working objective** is to improve the shopper's decision and the brand's ability to fulfil it. A brand can gain mentions while sending buyers to unsuitable products. A justified exclusion can protect the customer. [What counts as a better decision?](shopper-outcomes.md) defines the feedback loop, first source-selection experiment and proposed measures.

**The first decision to test** is whether the promised offer meets the shopper's needs and whether the shopper reaches the stated seller, variant and price. The [market review](market-and-integrations.md) explains this choice. The [current pilot](../web/README.md) supports multiple local projects and standalone chats under one fictional analyst per server. The fuller workflow below describes the intended product.

The [three orders](learning-system.md) separate the external commercial environment, Tess’s understanding of it and the harness that shapes her investigations. A better offer, a more accurate belief and a better retrieval rule each require a different test.

## Entry and human involvement

The [planning workflow](investigation-workflow.md) separates how a user starts from what the system is allowed to do. Start directly from observed evidence, bring a question or supply a brief. Proposed scope and commercial policy remain reviewable.

## One investigation from the user's perspective

1. **Ask a question.** “Why did the assistant recommend a pack that does not fit my machine?” Select the client and project. The analyst can start from a brief, a recorded answer or a reusable scenario.
2. **Review the test.** Confirm the shopper's requirements, the exact product, sources, uncertainties, cost and what would count as a pass. Clarify ambiguous constraints before scoring.
3. **Investigate.** Investigate observed answers in the customer workspace. Test possible explanations separately in controlled trials. Keep traces of what the agent could see and which actions it took where instrumentation is available.
4. **Review the finding.** Show the claim, source, counterexample, limitations and unanswered question together. A reviewer can dispute a finding without changing the original observation.
5. **Decide and retest.** Assign one action to an owner, record the stopping rule and repeat the comparison under matched conditions. A successful simulation alone cannot establish a change in sales.

## Four questions, one report

| Intelligence area | Question | Evidence that could answer it |
| --- | --- | --- |
| Discovery | Did the product reach the agent's decision step? | Instrumented retrieval and candidate traces |
| Decision | Was the recommendation suitable? | Shopper constraints, dated offer facts and selected variant |
| Security | Did the agent stay within authorised intent? | Synthetic permission limits, changed terms and execution records |
| Measurement | What outcome can we substantiate? | Provenance, matched comparisons and, when available, independently verified merchant outcomes |

An analyst may need all four to explain a single journey. A project holds reusable knowledge across chats and investigations. Keep each investigation traceable to its evidence and let people open individual methods for detail.

## What success looks like

For the first pilot, give a reviewer an unfamiliar report. Can they identify the last verified step, distinguish a missing observation from a failed test, name the next action and explain what would change their mind? Record where they needed help.

The first release concerns investigation and evaluation. Live purchasing, publishing changes to merchant systems, general-purpose security testing and a public plugin marketplace are outside its scope.

[Review the pilot and proposed evaluation](commerce-pilot.md) · [See the delivery sequence](roadmap.md)
