# Does the narrower price rule work on fresh offers?

The [calibration replay](calibration.md) separates necessary questions, useful lookups and avoidable uncertainty. [Open the operator study](http://127.0.0.1:8765/#lab/calibration).

[Inspect the operator replay](http://127.0.0.1:8765/#lab/transfer) · [Original comparison](substitution-governance.md) · [Offer records](../web/src/merchant-transfer.json) · [Blind reviews](../web/src/merchant-transfer-reviews.json) · [Terra reads](../web/src/merchant-transfer-run.json)

**Decision on 30 December 2026. Keep the simplified hybrid as the leading candidate. Hold release.** It avoided three unnecessary alerts without losing a required review. The existing [governance check](../assurance_lab/governance/domain.py) also counts uncertain reads. The simplified hybrid used more of them in both rounds. No production route, skill, customer upload or approval changed.

## What repeated

The unit of evaluation is a decision to **Review** or **Watch** one previously supported claim. There were 13 required reviews and 11 supported restatements per round. All priorities repeated on the second read. The two rounds cover the same 24 cases, drawn from 12 offers at three providers.

| Route | False alerts | Misses | Review precision | Recall | Reads per round | Uncertain, R1 / R2 | Tokens, R1 / R2 | Call p95 in seconds, R1 / R2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original hybrid | 3 | 0 | 81.25% | 100% | 8 | 1 / 1 | 1,872 / 1,890 | 3.03 / 2.16 |
| Simplified hybrid | 0 | 0 | 100% | 100% | 14 | 2 / 3 | 3,530 / 3,501 | 3.71 / 3.58 |
| Terra with minimal instructions | 0 | 0 | 100% | 100% | 24 | 2 / 3 | 5,770 / 5,741 | 3.51 / 2.52 |

One funded run made 48 Terra requests, 11,511 total input and output tokens, with no failed calls. Both hybrids reused those readings. Their usage and p95 describe the subsets they would have used. These timings exclude local work and queues. A small sample makes p95 sensitive to a single slow request. The simplified route would use 42% fewer requests than reading everything. The original would need six fewer calls still, at the cost of three additional human reviews per round.

**Original** keeps apparent changes of value in Review and delegates changed context and missing quotes to Terra. **Simplified** means the narrower `scoped_change` route. It only takes that price shortcut when the change looks like a single comparable amount for the same product and terms. **Terra** reads every note with the same [minimal prompt](../assurance_lab/commerce/application/hybrid.py) and no extra comparison skill. All paths preserve host validation. An uncertain answer leads to Review.

**Separate exploratory check.** Removing the changed-value shortcut entirely (`delegate_changes`) produced the same priorities as the simplified hybrid with 20 reads per round and 4,898 / 4,869 tokens. This comparison was added after seeing the results. It used no new calls.

## What the averages hide

- **04-context** retained the Apple Pencil USB-C education price in pence alongside another price for regular customers.
- **07-context** kept the standard console price unchanged while reducing the standalone PS5 drive price.
- **09-context** retained the second-class letter price in pence beside a first-class price in pounds.

The original rule treated the other amount as a change to the target. The simplified route sent all three to Terra. The ten notes both hybrids skipped were direct price statements. The full reads agreed with the reference on all ten.

In **02-context** and **12-context** the supplied summary omitted the target offer. An uncertain answer was appropriate. In **06-context**, a price cut for the standalone PS5 drive, Terra returned changed once and uncertain once. Both answers correctly preserved Review. The original hybrid handled two of these three cases without asking a model. Counting model uncertainty alone can reward a shortcut simply for bypassing difficult inputs.

**Next experiment.** Preserve the current hold. Add an independent label for whether the available evidence can settle the claim. Track appropriate abstention on missing evidence, avoidable abstention on answerable notes and confident errors on both. Score those on a common denominator including bypassed cases. Freeze a new protocol before using it to decide on a release.

## How the reference was built

These are public historical UK prices. They do not describe live checkout availability.

- Offers 01–04 use Apple Pencil Pro and USB-C retail and education prices from [Apple UK in May 2024](https://www.apple.com/uk/newsroom/2024/05/apple-unveils-the-redesigned-11-inch-and-all-new-13-inch-ipad-air-with-m2/) and [March 2025](https://www.apple.com/uk/newsroom/2025/03/apple-introduces-ipad-air-with-powerful-m3-chip-and-new-magic-keyboard/).
- Offers 05–07 use [PlayStation's October 2023 prices](https://blog.playstation.com/2023/10/10/new-look-for-ps5-console-this-holiday-season/) and [April 2025 update](https://blog.playstation.com/2025/04/13/ps5-price-to-rise-in-europe-australia-and-new-zealand/). The update explicitly retained the standard disc console price. The numeric restatement carries the earlier amount forward. Offer 08 compares [PS5 Pro at launch](https://blog.playstation.com/2024/09/10/welcome-playstation-5-pro-the-most-visually-impressive-way-to-play-games-on-playstation/) with [the March 2026 announcement](https://blog.playstation.com/?p=417048). Dates are announcement dates. These are recommended retail prices.
- Offers 09–12 use UK Standard counter tariffs, page 6 of Royal Mail's [April](https://www.royalmail.com/sites/royalmail.com/files/2025-03/our-prices-april-2025--v1-ta.pdf#page=6) and [October 2025](https://www.royalmail.com/sites/royalmail.com/files/2025-09/our-prices-october-2025-v1-ta.pdf#page=6) guides. Dates are effective dates.

Prices were transcribed in integer pence. The reference compares the same offer across dates, with a deliberate missing-support flag on two contextual summaries. Each offer appears once as a direct price and once in an authored context. Two separate AI reviewers received differently shuffled opaque IDs, product, market, claim and both notes. They saw no prices outside those notes, expected labels, policy, route or predictions. Each supplied a priority, reason and verbatim excerpt. Both matched the reference on all 24. No cases were dropped. Their judgments test interpretation of the notes. Neither independently audited the source transcription. Reviewers may share model biases. There was no human adjudication.

The records, generated cases, reviewer answers and model binding were fixed before Terra ran. The second round used reverse order. Only the five evidence fields went to Terra. An eligible prior citation was simulated to isolate triage. The experiment does not test capture, URL resolution, the authenticity of a prior review or end-to-end shopper outcomes. Some stressors deliberately revisit known failure types. Controlled summaries from three providers cannot establish generalisation to raw pages. Reserve new merchant families, non-price terms and human labels for qualification.

## Reproduce offline

```sh
python3 -B -m assurance_lab --merchant-transfer
python3 -B -m unittest tests.test_merchant_transfer tests.test_substitutions tests.test_hybrid
```

The replay checks evidence, reviews, binding and recording digests, exact pairing, anchored quotes and usage, then reruns the [actual routes](../assurance_lab/commerce/domain/hybrid.py). The operator Lab has no live action. The separate billable CLI option `--merchant-transfer-openai ORG_ID` requires funding approval, uses the local private configuration, reserves every request and refuses a second start against the same journal. An interrupted attempt needs inspection. A new recording cannot silently replace this replay.
