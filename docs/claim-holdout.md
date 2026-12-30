# Transfer test for claim-aware priority

## Protocol fixed before collecting prices

Freeze the rule at commit `885470d` (`claim-change/v1`, SHA-256 `85573c8e191743c64fc4692d711e695eaabac4844b8de053335bdf69af8e852f`). Keep the original coffee examples out. Run offline, with exact page matches. Score the URL discovery change separately.

Select eight new UK products from at least four merchant domains outside coffee, at most two per domain. Use public pages that display a previous or regular price and a different advertised price in GBP for the same item. Exclude ranges, ambiguous variants, codes and comparisons against a third party. Record the product, URL, price labels and amounts before running the policy. Keep every selected product regardless of outcome.

For each product, construct one supported prior claim at the reference amount. Replay four revisions independently using the same prior assessment, page, product and market. Cross the reference and advertised amounts with two writing styles. Use the same product name throughout. In the compact format use “PRODUCT is £AMOUNT.” In the contextual format append a sentence identifying the seller. This prevents the style or the origin of the prior review from predicting the label. Amount equality defines a stable fact. A different amount warrants review. Score after all decisions. Count missing reminders separately and fail the replay if any disappear.

Report Review precision, recall, false alerts on stable amounts and material changes assigned Watch, overall and by format. Compare with reviewing everything. Any material change outside Review blocks suppression. Even a perfect result cannot authorise suppression. Four related observations per product are paired probes. They do not provide 32 independent merchant histories.

This evaluates transfer to unseen products with a controlled price comparison. The sequence of notes and the prior assessment are constructed. Separate dates, natural edits, independent human judgements and live offer availability are outside this test.

## Results on 30 December 2026

[Inspect each product](http://127.0.0.1:8765/#lab/sources) · [Inputs](../tests/claim_prices.csv) · [Replay](../tests/claim_holdout.py) · [Recording](../web/src/claim-holdout.json)

**The rule recognised every amount change but relied on the wording of the note.** The eight short restatements of the same price went to Watch. Adding a second sentence identifying the same seller sent all eight back to Review. The parser requires the price at the end of the statement and declines to interpret extra text. Retain both priorities in the visible inbox.

| Policy and format | Changed in Review | Stable in Review | Stable on Watch | Changed on Watch | Review precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Review all | 16 | 16 | 0 | 0 | 50% | 100% |
| Frozen rule, short | 8 | 0 | 8 | 0 | 100% | 100% |
| Frozen rule, seller sentence | 8 | 8 | 0 | 0 | 50% | 100% |
| Frozen rule, pooled | 16 | 8 | 8 | 0 | 66.7% | 100% |

All 32 revisions produced one reminder each. A false alert means the case had Review priority despite a stable price. A Watch case still needs acknowledgement. This balanced sample provides no estimate of interruption rates in a client project. The earlier 60% study covered different questions and cannot measure improvement against this result.

### Merchant evidence

We used the amounts visible together on each product page when assembling the panel. Some indexed pages were cached. The figures below describe those renderings only. We excluded suggested retail prices, search snippets without a matching page and listings with unclear variants. Each replay uses the selected variant and a simulated prior review via the project's citation review operation. None of these reviews are human endorsements.

| Seller | Product and source | Reference | Advertised |
| --- | --- | ---: | ---: |
| IKEA | [SOLBO lamp](https://www.ikea.com/gb/en/p/solbo-table-lamp-white-owl-30325696/) | £15 | £9 |
| IKEA | [SKRUVSTA swivel chair](https://www.ikea.com/gb/en/p/skruvsta-swivel-chair-flackarp-medium-grey-10397788/) | £99 | £75 |
| Habitat | [Ribbed Globe lamp](https://www.habitat.co.uk/product/3136823) | £26 | £17.33 |
| Habitat | [Mushroom floor lamp](https://www.habitat.co.uk/product/6790840?utm_custom2=F112PBXN) | £52 | £34.66 |
| Argos | [Bosch Styline kettle](https://www.argos.co.uk/product/4239712) | £85 | £59.99 |
| Argos | [Russell Hobbs Bronte kettle](https://www.argos.co.uk/product/7353444) | £60 | £41.99 |
| Boots | [No7 serum, 75 ml](https://www.boots.com/no7-skincare/no7-skincare-restore-renew/no7-restore-and-renew-multi-action-serum-75ml-10288478) | £49.95 | £39.96 |
| Boots | [CeraVe cream, 562 ml](https://www.boots.com/cerave/cerave-moisturisers/cerave-moisturising-cream-with-ceramides-for-dry-to-very-dry-skin-562ml-10378643) | £19.50 | £16.57 |

### Replay and next test

Run `python3 -B -m tests.claim_holdout` and `python3 -B -m unittest tests.test_discovery`. The replay checks the frozen policy and input hashes. The [routing study](source-change-benchmark.md) reuses the original UK coffee citation roster independently. No model, merchant request or credential is required for either replay.

The [hybrid comparison](hybrid-claim-validator.md) reused these products as development examples. A future candidate should distinguish incidental seller text from a new condition such as membership, an expiry or a changed quantity. Test it against fresh, separately dated captures with blinded reviewer labels before changing the alert policy. Retain the exact product, variant and market checks.
