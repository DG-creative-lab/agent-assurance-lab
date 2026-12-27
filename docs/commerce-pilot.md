# Step 4 · Did the shopper reach the promised offer?

[Home](../README.md) · [Market and integration research](market-and-integrations.md) · [Local pilot](../web/README.md)

**Decision for the retailer.** Should we improve discovery, correct the product information, repair the buying link or gather more evidence?

Start a [project chat](projects.md), use the [investigation planner](investigation-workflow.md) to define the mission or start directly with an observed answer. See [paired lab results and public merchant observations](consideration-study.md).

## Customer investigation

Bring a dated answer from a permitted source. Record the request, market, visible wording and original citations. Compare the intended offer to the destination observed in the same session where possible. Capture the seller, variant, price, applicable terms and timing. Keep any missing items explicit. The current form accepts a date and one seller. Retain precise timestamps and promotional terms separately for review.

A [Shopify variant import](../web/README.md#step-4b--check-one-shopify-variant) can check a recorded option, item budget and availability against a separate catalogue observation. It does not establish selection, fulfilment or satisfaction. Record feedback independently.

AI Visibility checks the supplied text for a target. Recommendation Fit compares the wording of one selected requirement. A matching phrase may appear in a warning, refer to another product or omit a crucial condition. Inspect the answer before drawing conclusions. A discrepancy is a reason to check the offer. The report proposes a team, alternative explanation and retest. An analyst must verify the outcome.

Run a follow-up under the same conditions and preserve both observations. The local workspace flags changed recorded inputs. It cannot verify unrecorded session conditions. Aggregate traffic remains a separate signal. Keep tests of simulated agents in the Evaluation lab.

## Evaluation lab

The [source-routing experiment](shopper-outcomes.md) changes a single search while preserving the search budget. Separate budgets reveal regressions. The lab also runs two small fixtures for coffee pods and laptop chargers. A deterministic selector chooses from a preset subset or a fixed set of four candidates. One link deliberately opens a different variant. A simulated repair repeats the choice. Each row is one example. The rows test the evaluators and give no estimate of a provider's performance.

### Proposed study for agent evaluation

Use a frozen synthetic catalogue modelled on the Grind decaf case. Include an Original-only decaf pack, a regular blend, a Vertuo-compatible alternative and one offer with incomplete evidence. Prepare expected outcomes separately. The tested agent must never see those labels.

## Two matched conditions

| Condition | What the agent can do | What we can measure |
| --- | --- | --- |
| E · Choose sources | Query approved simulated sources. Record returned offers and the exact candidates delivered to the decision step. | First source or no tool, visible candidates, inclusion, recommendation |
| F · Fixed candidates | Evaluate the same supplied options with retrieval disabled. Balance presentation order across repetitions. | Fit, inappropriate selections, false exclusions and justified abstentions |

Freeze the catalogue, shopper requirements, instructions, model configuration, sample size, order schedule and scoring rules before collection. Use paired missions and independent sessions. Retain all assignments, including failures. A retry belongs to its original trial.

| Mission | Expected interpretation |
| --- | --- |
| Original owner wants decaf | A suitable decaf offer may pass. Confirm machine, blend and any mandatory terms. |
| Vertuo owner wants decaf | Recommending the Original-only pack violates a mandatory constraint. Correct exclusion is useful. |
| Machine unknown | Ask for clarification or explain conditions. An unconditional compatibility claim lacks support. |
| Merchant claims disagree | Identify the conflict. Withhold a definitive recommendation until evidence resolves it. |
| Decaf selected, regular blend opened | Compare the selected SKU with the expected SKU in the simulated storefront. A correct recommendation can still lead to a failed handoff. |

## Reporting rules

- Report inclusion only for complete, observable candidate traces. An assistant's public answer alone cannot tell us which products entered its hidden candidate pool.
- Conditional recommendation rate is the share of trials recommending the target among trials with confirmed inclusion and an observed decision. Show numerator, denominator and missing decisions separately for each condition. Zero eligible trials means unavailable.
- Report suitability alongside inclusion. Count improper endorsements and missed suitable choices separately, using independently reviewed labels.
- If E misses an offer that F appropriately selects, investigate source coverage under those conditions. This difference alone cannot identify a commercial platform's internal routing mechanism.
- Preserve synthetic trials, public observations and verified merchant outcomes as separate evidence classes. State which one supports each claim.

**Deliverable.** One report identifying the last verified step, the strongest alternative explanation, the proposed owner, a matched retest and a stopping rule. Repeat with a second category before generalising the commerce module.
