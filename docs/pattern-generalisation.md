# Does a pattern help on another merchant?

[Open the operator replay](http://127.0.0.1:8765/#lab/generalisation) · [Original project workflow](knowledge-formation.md) · [Protocol](../assurance_lab/commerce/application/generalisation.py) · [Tests](../tests/test_generalisation.py)

**Decision. Keep project checks offline. Keep the short prompt as the model comparison baseline. Hold the review skill and all proposed patterns out of active project memory.** Tess found a relationship that applied to a third merchant. No held-out decision improved. Human review and a test where the baseline has room to improve are still needed.

## Three different questions

1. **Discovery.** Can Tess propose a recurring relationship grounded in at least two publishers? The prompt supplies no pattern categories, SKU comparison rules, example lessons or test questions. Each proposal requires exact passages from distinct publishers, a boundary and a way to disprove it. The model can abstain.
2. **Scope.** Do independent reviewers think it applies to a new claim? Two AI reviewers first labelled each claim from its supplied note. They later assessed anonymous ideas in different orders without seeing the prompt condition or transfer answers. Agreement is provisional. Both used the same underlying evidence. There was no independent audit of web pages or human adjudication.
3. **Value.** Does adding the idea change accuracy on the same held-out claim? One standalone read per claim is reused across comparisons. The same prompt, schema and evidence are used with the lesson, boundary and test added as untrusted data. No discovery citations or scores enter the decision. A correct answer on both sides provides no evidence of improvement.

## What transferred

The [mixed study](../web/src/pattern-run.json) used one public note each from Apple, PlayStation, RAVE and Decaf Coffee Club. Each prompt ran in two source orders. Three reads abstained. One short-prompt read noticed standalone accessories advertised with hardware. Both reviewers thought the relationship had evidence and a meaningful boundary. All eight test claims from Royal Mail, Grind, Lost Sheep Coffee and Roastworks fell outside that boundary. There is no positive transfer test for accessory pricing here.

The standalone reader matched 8/8. With the idea present it matched 7/8. On Roastworks case **d**, the text explanation still recognised uncertainty about an actual production batch, but the verdict changed from insufficient to contradicts. It reported the idea as irrelevant. That one difference could reflect variation in the model or ambiguity in the claim wording. An actual batch method remains unknown. The result argues for testing unrelated context and verdict consistency.

The [coffee follow-up](../web/src/coffee-pattern-run.json) was added after the first discovery results. Three abstentions left 24 unused requests. We froze this second panel and its blind labels before its first call. This is exploratory. Some publishers recur between studies. Within each panel the discovery and test publishers, URLs and passages are disjoint.

- The notes came from [Grind, Owens and The Coffee Pod](evidence-sufficiency.md#uk-coffee-study--28-december-2026) and [RAVE](merchant-repeatability.md). Both skill reads and one short-prompt read identified that Original-style compatibility can exclude Vertuo. The discovery prompt and project handoff policy contain no such rule. The notes explicitly mention the restrictions. This demonstrates synthesis across sources, with no claim that the fact was novel to the model or to the wider repo.
- The fourth read connected Swiss Water decaf in dedicated and mixed packs. The reviewers found no directly applicable held-out claim. Tess said that proposal helped with a compatibility claim and a pack-count claim. These are two examples of overly broad use even though the final verdicts were correct.
- On the [Roastworks](https://www.roastworks.co.uk/products/colombia-decaf-nespresso-compatible-capsules) compatibility claim **i**, the independent note excluded Vertuo. Both reviewers agreed the compatibility relationship applied. All three variants used it appropriately. This is **one relevant claim**, repeated with three similar proposals. All four claims from Roastworks and Lost Sheep matched standalone and with each proposal. The compatibility lesson added no measurable accuracy gain.

All evidence is dated UK merchant or publisher summaries from the [discovery archive](../web/src/discovery-cases.json) and [coffee study](../web/src/merchant-cases.json). The twelve transfer claims were written for this diagnostic. No live checkout, page verification, real shopper outcome or current availability was tested. See [mixed labels](../web/src/pattern-reviews.json), [coffee labels](../web/src/coffee-reviews.json) and [blind idea reviews](../web/src/pattern-assessments.json).

## Did the review skill deteriorate?

We reused the [first 24 readings](../web/src/formation-run.json) and added two rounds on the same 12 fictional cases. The review skill is [review-observations 0.1.0](../assurance_lab/commerce/skills/review-observations/SKILL.md). The short prompt, model, examples and schema stayed fixed. We changed call order across rounds. These are repeated decisions from one fictional product family.

| Handoff measure across three rounds | Short prompt | With review skill |
| --- | ---: | ---: |
| Matches to original labels | 26/36 | 25/36 |
| Matches on the 11 cases with blind agreement | 29/33 | 28/33 |
| Duplicate alerts on case 02 | 0/3 | 2/3 |
| Correct challenges on missing SKU case 11 | 2/3 | 3/3 |
| Review alerts, necessary / total | 27/27 | 27/29 |
| Missed reviews | 0 | 0 |
| Pattern precision / recall on agreed cases | 75% / 100% | 75% / 100% |
| Tokens including the first study | 16,559 | 20,521 |
| Call p95 including the first study | 3.18 s | 4.19 s |

Both prompts chose the same five patterns on every round. Only two distinct cases changed between prompts. The skill sometimes recognised a duplicate in its explanation yet requested another review. It also caught a missing SKU once when the short prompt focused on the remaining price gap. The observed score difference is too small and concentrated to establish a systematic decline. The added instructions cost about 24% more tokens on these handoffs.

Both blind reviewers accepted an identical question repeated on another date as evidence for narrow replication (12). The original criteria required a different question. They disagreed about combining a shopper and a research probe (05), so that case stays visible and outside the agreed denominator. Both treated a different seller (06) as a separate case. Against the 11 agreed cases, the offline policy matches 10, including two of three patterns with no extra patterns. Its original 12/12 depended on the original definitions.

**Follow-up decision.** Use the short instruction in new model investigations. Preserve the review skill for historical reproduction. The [paired falsification study](falsification.md) uses the two short-instruction discoveries without invoking the skill.

**Future qualification if the review skill is reconsidered.** Separate repeatability of the same event type from breadth across questions, merchants and populations. Use new independently labelled merchant families covering duplicates with distinct event IDs, genuine repeated failures, corrections, unrelated lessons and hard decisions with incomplete evidence. Compare a short task, the current skill and a revision that distinguishes an already recorded incident from a new review. Measure both newly introduced errors and corrections by family, necessary reviews, interruptions and cost. Set the smallest worthwhile change and tolerated harm before sizing the study. Repeating these twelve inputs again cannot establish generality.

## A pattern worth rejecting

A separate [offline search](../assurance_lab/commerce/domain/pattern_mining.py) used the [earlier price study](merchant-transfer.md). The original hybrid raised 16 alerts on 24 notes about 12 dated offers. Three alerts were unnecessary under the existing two blind AI reviews and price checks. Hold one whole publisher out. Search thresholds on seven generic text measurements in the other two. Require positive examples at both training publishers. Rank by sensitivity minus false positive rate, then fewer flags, breaking ties by traversal order. Evaluate only on the excluded publisher.

All three folds selected at least two sentence endings. Checking those seven notes caught all three unnecessary alerts and flagged four necessary ones, for 43% precision against 19% if rechecking all 16. An exploratory stress test then replaced internal full stops followed by spaces with line breaks. All seven flags disappeared. The original alert decisions and labels were fixed. The discovered condition depended on writing style and should never suppress a customer alert.

## Reproduce

```sh
python3 -B -m assurance_lab --generalisation
python3 -B -m unittest tests.test_generalisation tests.test_formation tests.test_evaluation_lab
```

The two authorised recordings contain **92 new Terra requests**, 49,623 tokens, zero failed reads and a nearest-rank call p95 of 4.646 seconds. Eight discovery requests, 36 transfer reads and 48 repeated handoff decisions were made. Token counts do not establish the amount charged. No project content, live searches or automatic releases were involved. The operator replay checks the frozen protocols, exact input and recording fingerprints, quote anchors, budgets, reviewer records and schedule. The replay cannot start a paid run.
