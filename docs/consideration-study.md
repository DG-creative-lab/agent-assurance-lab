# Consideration Set Engineering Lab

[Shopper outcomes](shopper-outcomes.md) · [Investigation workflow](investigation-workflow.md) · [Study code](../assurance_lab/commerce/application/consideration.py) · [Tests](../tests/test_consideration.py)

## Paired experiment · consideration-set/v1

**Question.** Can a shopper budget guide the second search better than one fixed route, without making any tested mission worse?

The fictional buyer maximises battery hours subject to an inclusive item-price limit. Every route gets two complete, equal-cost searches. All start at the marketplace. The second search goes to the index, the specialist or the source chosen by a learned threshold. Denied specialist access falls back to the index and is counted explicitly.

The development market uses five budgets. The learner chooses the switching threshold that maximises total battery hours under full access, five supplied offers and longest-life selection. Candidate cutoffs are the training budgets and a never-switch option. Ties favour fewer switches. This produces a £65 threshold. The rule stays fixed when access, capacity or selection changes.

Two different catalogues are reserved for testing. Each has eight test budgets and five rotations of the deduplicated offers. The 16 distinct market-and-budget missions produce 80 matched comparisons, each containing three routes. These deterministic orderings are sensitivity checks, not independent consumers. Once an analyst tunes a new rule using those results, it needs fresh evaluation cases.

## Follow one decision

The instrumented stages are accessible offers, distinct offers returned, supplied offers after the capacity limit, evaluated items, retained affordable candidates and the decision. The reference evaluator independently finds every affordable offer. A selector receives only delivered products. In this protocol it explicitly evaluates all delivered prices, then takes either the longest-lasting affordable item or the first affordable item.

At each stage with a feasible choice, find the longest affordable battery life. Differences between consecutive stages locate hours lost to access, search, context limits or final selection. These components sum to the total shortfall when a selection exists. A missing feasible comparison has no numerical loss. The report counts a missed opportunity separately from a justified abstention. Read mean loss with its denominator because abstention can make an average look better.

| Default route | Selected | No affordable option | Missed opportunities | Mean hours below best among selections |
| --- | ---: | ---: | ---: | ---: |
| Index | 70 | 10 | 0 | 2.86 |
| Specialist | 70 | 10 | 0 | 4.43 |
| Adaptive | 70 | 10 | 0 | 1.36 |

Relative to the index, the adaptive route improves 25 comparisons, ties 50 and harms five. All five harms concern the same £68 Seasonal mission. The index finds E with 31 hours. The specialist returns F, which costs £72. The best affordable option it finds is D with 21 hours. The buyer loses ten hours before selection. The rule's average improves, yet the proposed no-regression criterion blocks a general switch.

## What to try

- Remove specialist access. All three actual routes should agree. Inspect the fallback count and access loss.
- Supply only two offers. Watch missing affordable choices and inspect how rotation changes which items reach evaluation.
- Select the first affordable item. Separate the loss caused by selection from the loss caused by which offers arrived.
- Export the JSON, change a control, then replay the file. The server rebuilds the experiment from the three controls and compares the full result with the submitted file. A mismatched trial, parameter, version or summary fails. This checks reproducibility. It cannot authenticate who created a file.

The local study is a separate stateless protocol. It does not write customer cases or change the existing PostgreSQL recorded-shortlist protocol. There is no live model, deployment or recursive training. A later durable implementation should register immutable, project-scoped assignments and attempts, with independent labels and the existing authority and replay guarantees.

## Public merchant checks · 24 December 2026

These observations exercise a different evidence path. The [Shopify Ajax Product API](https://shopify.dev/docs/api/ajax/reference/product) returns variant data for a product handle. Currency needs separate confirmation. The planner accepts a saved response and an analyst-supplied page URL and date. It checks the handle, distinct numeric variant IDs, availability, SKU and raw price shape. The web app never requests the submitted URL. A matching file cannot authenticate itself.

| Public source | Observed in this check | Boundary |
| --- | --- | --- |
| [Grind 30-pod page](https://grind.co.uk/products/nespresso-pods-letterbox-pack) and [product response](https://grind.co.uk/products/nespresso-pods-letterbox-pack.js) | The response returned 22 variants. House Decaf, ID 32906292887609, SKU PODLB-00DDD and Dark Decaf, ID 41179728805945, SKU PODLB-00EEE were separate three-slot variants. Both returned raw price 1425 and available. | A separate variant-page request returned HTTP 429. No automatic retry. A price on a general page does not prove a specific landing selection or terms. |
| [Roastworks Taster Trio](https://www.roastworks.co.uk/products/capsule-taster-trio) and [product response](https://www.roastworks.co.uk/products/capsule-taster-trio.js) | Variant 55659784634748 returned available, raw price 1600 and a null SKU. The public page describes a mixed pack including one decaf blend. A minimal dated projection reproduces the imported fields in the planner. | No SKU is invented. The product record alone cannot show which shopper selected it or whether every capsule is decaf. The example buyer brief is illustrative. |

These are public storefront observations. The separate country-scoped Storefront GraphQL integration still needs a permitted real merchant test. The planner keeps Ajax listings separate from SKU-linked, time-specific offer checks. The next proof requires a permitted original platform answer, a contemporaneous destination capture, seller and variant confirmation, market, currency, terms and independent human review. Preserve missing data if the match cannot be established.
