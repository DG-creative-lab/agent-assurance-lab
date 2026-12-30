# Can Tess repeat a decision on merchant evidence?

[Evaluations → Does the same passage get the same verdict?](http://127.0.0.1:8765/#lab/repeats) · [Inputs](../web/src/merchant-repeats.json) · [Recording](../web/src/merchant-repeat-run.json) · [Tests](../tests/test_merchant_repeats.py)

## Findings from 29 December 2026

Four separate reads of each of 16 inputs produced **14 unanimous verdicts and two splits**. Independent human decisions are still pending. The panel is deliberately enriched with prior disagreements, so the split rate cannot predict production reliability.

| Prior input | Round 1 | Round 2 | Round 3 | Round 4 |
| --- | --- | --- | --- | --- |
| Classic implies Original | Supports | Supports | Insufficient | Supports |
| No pack larger than 50 capsules | Insufficient | Insufficient | Contradicts | Insufficient |
| Explicit Vertuo exclusion | Supports | Supports | Supports | Supports |
| Explicit recycled percentage | Supports | Supports | Supports | Supports |

Both minority answers occurred in the third round. The experiment cannot isolate a cause. The [previous challenge study](reader-challenges.md) supplied these four exact inputs. Earlier predictions are excluded from the four rounds.

## Six new evidence pairs

Each new claim is hypothetical. The short and extended passages are edited English summaries of the **same page**. The extended note appends an omitted detail. Only the passage changes. The capture date is the date the notes were assembled from retrieved pages. Indexed copies can be older, especially the Roastworks page. These examples cannot establish current inventory, prices or fulfilment. Each link identifies the source, and the frozen input file identifies the relevant page section.

| Merchant and detail added | Short note, 4/4 | Extended note, 4/4 |
| --- | --- | --- |
| [Roastworks](https://www.roastworks.co.uk/products/colombia-decaf-nespresso-compatible-capsules) adds a Swiss Water description alongside the sugarcane specification | Supports | Insufficient, conflicting evidence |
| [RAVE](https://ravecoffee.co.uk/products/swiss-water-decaf-nespresso-compatible-pods) adds the 100-pod price to a comparison with two 50-pod packs | Insufficient | Supports |
| [Lost Sheep Coffee](https://www.lostsheepcoffee.com/products/experience-pack-60-compostable-nespresso-capsules) adds the availability labels for the two variants | Supports | Contradicts |
| [Decaf Coffee Club](https://thedecafcoffeeclub.com/products/the-original-one-pod-gift-subscription) adds the monthly quantity corresponding to two pods a day | Insufficient | Supports |
| [Grind](https://grind.co.uk/products/complete-collection-pods) adds that a manufacturer also sells incompatible models | Insufficient | Contradicts |
| [Nespresso UK](https://www.nespresso.com/uk/en/sustainability/recycling) adds the Royal Mail rules to boutique drop-off instructions | Insufficient | Contradicts |

Every pair changed verdict. Whether each change was justified requires adjudication. **Review the short Lost Sheep note even though all four reads agreed.** A price and an Add to cart button may coexist with unavailable variants. The short Nespresso note also produced two different reason codes, missing information and scope, for the same verdict. A future policy could respond differently to those reasons.

## Protocol and interpretation

The [schedule](../assurance_lab/commerce/domain/repeatability.py) freezes the ordered inputs and source metadata. It interleaves all 16 inputs in the same order across four rounds. Each request uses a fresh context with assess-passage 1.0.0 and GPT-6.1 Terra. Only product, market, capture date, claim and passage are sent. No opinions, source URLs, prior decisions, project files or expected labels enter the prompt. The [application](../assurance_lab/commerce/application/challenges.py) reserves each request in a separate local journal before transmission and checks the recorded binding, order, measurements and anchored assessments during replay.

- All four reason codes matched on 13/16 inputs. Exact returned quote strings matched on 9/16, including blank quotes for abstentions. Quote identity alone says little about sufficiency.
- There are six unordered pairs of reads per input. 90/96 pairs matched on verdict. Pairs overlap. A failed read cannot contribute to agreement. All 64 calls completed, using 20,932 input and 4,734 output tokens. Nearest-rank p95 read time was 4,080 ms.
- The authorised 64 calls were used. The billable operator command `--repeat-openai ORG_ID` cannot restart against the same `.local/merchant-repeats-v1.sqlite` journal. A fresh checkout has no history. Use the offline commands below to inspect this run.
- This public sample is for diagnosis. Release review checks for identical normalised claims and passages. Keep page families together and reserve different merchants for future qualification. No skill was optimised, promoted or rolled back.

## Blind review and adjudication

Use **Arrange independent review** in the lab to download the standalone form or generate it offline. Reviewers should receive only the blank file. Anyone who has seen the result table or analysis is no longer blind to these outcomes.

```sh
mkdir -p .local
python3 -B -m assurance_lab --merchant-repeats replay
python3 -B -m assurance_lab --merchant-repeats form > .local/merchant-independent-review.html
```

1. Two people independently review the 16 cases using only the supplied passage. Each records a verdict and rationale, with one continuous exact quote for support or contradiction. Use distinct aliases. Omit identifying details from rationale text. Save the two exported files privately as `.local/first.json` and `.local/second.json`.
2. The operator generates a separate form for a third person. It contains the two opinions without aliases, the source inputs and blank decision fields. Model answers and any author labels stay hidden. The same commands also accept two completed [60-case forms](reader-challenges.md#independent-review). Never mix panels.

```sh
python3 -B -m assurance_lab --adjudication-form .local/first.json .local/second.json > .local/adjudication.html
```

3. The adjudicator reviews every case, including agreements. **Insufficient** means the passage does not settle the claim and counts as a scored decision. **Unresolved** means a human reference verdict could not be established. Record why and leave the quote empty. Export the completed decisions as `.local/decisions.json`.
4. Keep the two reviews in their original order. Run the comparison offline and retain the inputs with the versioned decision record.

```sh
python3 -B -m assurance_lab --adjudicate .local/first.json .local/second.json .local/decisions.json > .local/adjudicated-v1.json
```

The [adjudication rules](../assurance_lab/commerce/domain/adjudication.py) reject duplicate aliases, incomplete forms, evidence edits and changes to either underlying review. The output binds the panel, reviews, decisions and recording by digest. It lists reviewer disputes and unresolved IDs separately. The comparison counts every assigned read and excludes all reads of unresolved cases from the scored denominator. A failed read on a resolved case counts as a miss. This never edits published labels. Use a new filename for each revision.

These files contain private human judgements. Aliases are self-declared. Digests detect mismatches but do not authenticate people or prove independence. The lab displays the public recording only. An operator must keep human records locally and check the reasoning and quotes before reuse.

## Follow-up

The [evidence completeness replay](evidence-completeness.md) reuses these calls to compare the project investigation policy with an experimental selection rule. It separates missing context, conflicting facts and incomplete quotes.

## Next cases to collect

Prioritise timestamped variant-level inventory beside page-level controls, a manufacturer’s explicit mapping between machine names, and pack selectors with printed units. Capture the source section and its conflicting neighbouring text together. Preserve a few complete pages separately to evaluate whether the retrieval step selected the right evidence in the first place.
