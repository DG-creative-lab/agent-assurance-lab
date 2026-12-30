# What counts as a better decision?

[Product brief](product.md) · [Build map](build-map.md) · [Research protocol](commerce-pilot.md) · [Try the workspace](../web/README.md)

**Working product thesis.** Help brands earn and fulfil suitable recommendations. A merchant should want an agent to recommend the right item when it genuinely helps, ask a question when a requirement is missing and decline an unsuitable offer. Some of the most valuable fixes will be changes to the offer, inventory, terms or destination itself.

For example, a shopper needs decaf pods for an Original machine by Friday. An answer mentions the merchant, a listing has the right blend and the link opens the right SKU. None of that establishes delivery by Friday. The useful next check is delivery eligibility for that address and time. If the merchant cannot fulfil it, recommending a different supplier can be the right decision. A later complaint about taste is new evidence about a different question.

## What each observation can support

| Question | Evidence needed | Failure to avoid |
| --- | --- | --- |
| What does the shopper need? | Their request, hard limits, preferences and any clarification | Converting a passing reference to a price into a spending limit without review |
| What options were possible? | Scoped reference inventory, access rules, market and time | Treating a single retailer's feed as the entire market |
| Where did a viable option disappear? | Separate source calls, deduplicated retrieval, delivery to the model, explicit evaluation, retention and selection records | Inferring a hidden rejection from a missing mention |
| Was the offer feasible? | Independent offer facts for the relevant seller, variant, market and time | Treating the agent's own description as ground truth |
| Was the decision good? | Feasibility, preferences, alternatives and reasons to clarify or abstain | Giving credit for an unsuitable recommendation or penalising a correct exclusion |
| What happened next? | Landing observation, fulfilment records and buyer feedback, each separately | Inferring satisfaction from checkout, or causality from a traffic increase |

A real customer case will usually have gaps. The product should expose the most consequential unknown and propose one way to resolve it. The controlled lab can vary one mechanism at a time because the reference market and decision rule are specified.

## A proposed optimisation loop

1. **Define the mission first.** Record the shopping need before looking at the brand result. Separate mandatory constraints from preferences. Decide what evidence would falsify the claim.
2. **Locate the last supported step.** For a missing product, distinguish an unobserved route from a known omission. For an observed recommendation, compare the intended offer with an independent source and the actual destination.
3. **Select one test.** Write a hypothesis, a competing explanation and the smallest intervention that separates them. Example — keep the product and price fixed and change only a link's preselected variant. Predict fewer incorrect selections. Check that incompatible requests still lead to clarification or exclusion.
4. **Compare under matched conditions.** Record the intervention, baseline and new observation, including missing results. Inspect other budgets, markets and incompatible requests for regressions. A before/after pair alone is insufficient for causal attribution.
5. **Decide what to retain.** Reject a harmful intervention. Limit a promising one to the tested conditions and repeat on untouched cases. Keep an explicit rollback rule. Seek direct feedback after the decision.
6. **Improve the investigation itself.** Later, compare two ways of selecting the next check on fresh missions, with equal time and cost limits. Measure how often they resolve the right cause, how many incorrect interventions they propose and what they cost. This would test whether our learning process is improving.

A new observation can correct one decision. A validated policy can change later decisions. Evidence that the system selects better experiments over time requires a separate evaluation. The pilot supports human-led retests, multiple synthetic studies and explicit [validation memory](learning-system.md#working-validation-memory). It can recall feedback on a matching check. It cannot establish commercial impact, revise a general world model or deploy a policy. See [how to compare each kind of learning](evaluation.md).

## First engineering experiment

In **Evaluations → Where did a single journey break down?**, six fictional headphones have known item prices and battery lives. The shopper maximises hours subject to an inclusive price ceiling. Two equal-cost searches are allowed. Both start with the same marketplace. The second uses either a general index or a specialist. The selector deduplicates offers, excludes unaffordable ones and chooses the longest-lasting remaining pair. It cannot see other offers. The evaluator can check its decision against the whole fictional market.

| Budget | Index route | Specialist route | Difference |
| --- | --- | --- | --- |
| £80 | 28 hours | 36 hours | +8 hours |
| £45 | 22 hours | 16 hours | −6 hours |
| £55 | 22 hours | 18 hours | −4 hours |

Both routes discover five products. The same discovery count conceals different outcomes. The selector is perfect within its delivered set, so the loss in this exercise occurs upstream. The rule proposes a switch only for an improvement and blocks a general switch if a separate budget check gets worse. A missing feasible choice has no numerical loss. The reference values are stipulated. These are regression examples visible to the developer, with no claim of statistical generalisation, platform behaviour or buyer satisfaction.

**Paired study.** The [new lab protocol](consideration-study.md) compares a learned threshold with both fixed routes on two separate catalogues. One budget in the Seasonal catalogue exposes a regression. Extend the protocol to additional product mixes and independently reviewed labels. Reserve unseen missions for final evaluation. Retain abstentions and failures, evaluate incorrect endorsements and missed suitable choices separately, and measure hours lost only where a feasible comparison exists. Keep the same search budget. A useful rule must survive changes in source overlap, product mix and availability.

## How to measure value in a merchant pilot

Proposed measures need independent labels and review. Always report the assigned count, eligible count and unresolved cases alongside each result.

- **Shopper benefit.** How often was a feasible option reached when one was known to exist? How often did the system correctly exclude an unsuitable offer or seek a necessary clarification? What did buyers report afterwards, and how many responded?
- **Brand opportunity.** Among reviewed requests where the brand had a suitable offer and the decision was observed, how often was that offer recommended and correctly reached? Report unsuitable endorsements separately. A suitable alternative may still be better.
- **Operational value.** How long did it take to identify a supported action? Did a repeat test confirm the change? Did the same intervention cause a regression elsewhere?

The local pilot covers dated catalogue evidence, explicit option and item-budget checks, availability, reported landing details, direct feedback labels and a follow-up note. A [public variant read](active-acquisition.md) can add an independent catalogue snapshot in a saved project. A merchant file is supplied evidence. It cannot authenticate itself. The app has no full buyer preference model, shipping or tax verification, controlled field study or cross-client memory. Any future reusable lesson needs a scoped, versioned record, evidence, counterexamples, expiry and review.
