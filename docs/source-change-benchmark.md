# Which merchant updates deserve a review?

[Open the operator replay](http://127.0.0.1:8765/#lab/sources) · [Source policy](../assurance_lab/commerce/domain/source_change.py) · [Replay code](../tests/source_benchmark.py) · [Recording](../web/src/source-benchmark.json)

**29 December 2026 · Exploratory replay.** Keep the workflow in shadow mode. Tess missed 49 of 69 potential case–page links when the uploaded URL was clean. Once a page matched, the original rule queued every revision. The [claim-aware pilot](#claim-aware-priority) kept all twelve visible and moved two to Watch. Broadening URL matching alone could increase interruptions.

## Finding affected cases

The [UK study](uk-shopping-comparison.md) contains 80 attempts for ten questions. We used the 65 retained answers and all 258 citations, with the other 15 attempts still unknown. The replay treats each answer as one case. It uploads a dated note and then a revision at the clean address for each of seven public pages. We score the inbox after the revision and check that it displaced the first reminder. One answer can cite multiple pages.

| Page and field checked | Expected pairs | Current | Trial |
| --- | ---: | ---: | ---: |
| [Grind](https://grind.co.uk/products/decaf-nespresso-pods-letterbox-pack) · blends and process | 12 | 1 | 12 |
| [Owens](https://owenscoffee.com/products/decaf-pods) · machine fit | 5 | 2 | 5 |
| [The Coffee Pod](https://www.thecoffeepod.co.uk/contents/en-uk/p660_Mixed-Box-Including-DeCaf-Nespresso-Compatible-coffee-capsules.html) · decaf count | 2 | 0 | 2 |
| [Roastworks Taster Trio](https://www.roastworks.co.uk/products/capsule-taster-trio) · price | 25 | 10 | 25 |
| [Roastworks range](https://www.roastworks.co.uk/collections/all-nespresso-compatible) · bundle prices | 9 | 1 | 9 |
| [Roastworks Colombia](https://www.roastworks.co.uk/products/colombia-decaf-nespresso-compatible-capsules) · pack options | 12 | 6 | 12 |
| [RAVE](https://ravecoffee.co.uk/products/swiss-water-decaf-nespresso-compatible-pods) · larger pack price | 4 | 0 | 4 |
| **Total** | **69** | **20** | **69** |

- The [sanitised roster](uk-source-routes.csv) keeps every retained slot and the query shapes of 73 links to the selected paths. We excluded three variant-specific references from the generic-page target and counted one duplicate pair once. Of 48 answers with an expected match, the current rule reached 17 and the trial reached 48. No extra pairs appeared under these labels. This differs from the [earlier overlap audit](evidence-sufficiency.md) because the source set and the treatment of query parameters changed.
- The current rule ignores fragments and UTM parameters. The trial also treats the observed `googsrc=ai-uk` query, alone or followed by `srsltid`, as a discovery hint. It preserves separate variants, currencies, markets and unknown query parameters. No stored citation was edited. The trial exists only in the benchmark.
- We defined the proxy labels and trial rule after seeing these URLs. The 100% trial recall is an in-sample check of the proposed mapping. Equivalent page content has not been established for every link. Finding an affected case does not qualify a source to support a claim.

## Deciding whether a review would help

This second panel holds the citation match constant. Each isolated case starts with a clean citation. Acknowledge the initial note, upload a revision, then repeat that revision. Score only the second upload for review relevance. These are constructed tests on real public evidence.

| Revision | Expected reminders | Actual reminders |
| --- | ---: | ---: |
| Six [short and extended notes](merchant-repeatability.md) from the same page, with a new decision-relevant detail | 6 | 6 |
| Six new summaries from public page reads consistent with the named fact in the [earlier notes](evidence-sufficiency.md) | 0 | 6 |
| Exact repeat of each revision | 0 additional | 0 additional |

The first two rows give **6/6 recall and 6/12 precision** for the provisional review labels. The duplicate check is a separate reliability control. The panels are small and deliberately balanced. They cannot estimate the rate of useful alerts in production. A shortened summary can lose context outside the named fact, so an analyst could reasonably dispute a label.

For example, the RAVE note adds a 100-pod price that allows a two-pack comparison. The revised Taster Trio note still gives the same £16 price. A text comparison cannot distinguish those situations. Some public renderings were cached, including a Colombia page indexed over a year earlier. Dates describe when notes were assembled. The original shopping study saved no full page snapshots. **No merchant offer change over time was verified.**

## Claim-aware priority

[Policy](../assurance_lab/commerce/domain/claim_change.py) · [Replay](../tests/claim_benchmark.py) · [Recording](../web/src/claim-benchmark.json) · [Failure cases](../tests/test_claim_change.py)

Open **Was a review useful?** in the operator replay. The same page can matter for several reasons. A new note that preserves the price might omit the pack sizes. Tess puts the price case on **Watch** and keeps the case that needs both in **Review**. Both stay actionable. This changes their order only.

| Priority rule | Useful revisions in Review | Same fact in Review | Same fact on Watch | Review precision |
| --- | ---: | ---: | ---: | ---: |
| Page text changed | 6/6 | 6/6 | 0/6 | 50% |
| Claim-aware v1 | 6/6 | 4/6 | 2/6 | 60% |

The Taster Trio price (£16) and Colombia pack options (10 and 60) moved to Watch. The four remaining same-fact cases concern blends, compatibility, decaf count and multiple bundle prices. The rule cannot safely compare those yet. A retained excerpt alongside an exception or contradiction still warrants review.

**How we constructed the prior records.** Each temporary case has a single claim as its answer. For the six short notes we reused the claim and first reader result from the [repeatability study](merchant-repeatability.md). For the other six we wrote claims about the named facts, assumed support and took the entire earlier note as the quote. The replay inserts these prior records, then uses the project upload and inbox paths. The scorer reads the provisional labels after ranking. The separate recording includes a digest of the original study.

**Limits.** We designed the rule on these examples. Every stable case uses an authored reference and every useful revision uses a recorded read. That makes the origin of the reference a confounder. Review recall here is conditional on an exact page match and says nothing about the 49 missed links above. We measured priority, with no reduction in reminder count and no measured saving in analyst time. The two Watch results are hypotheses to check before any suppression.

## Reproduction and next decision

Run from the repository root with Python 3.12 or later.

```sh
python3 -B -m tests.source_benchmark
python3 -B -m tests.claim_benchmark
python3 -B -m unittest tests.test_source_benchmark tests.test_claim_change
```

The replay seeds temporary project directories with the minimum citation projection and uses the real upload, activity, acknowledgement and inbox logic. It fixes the eligibility date, exercises no provider and bypasses identity and HTTP. The [endpoint suite](../tests/test_evaluation_lab.py) checks access separately. Timings include local manifest writes, rereads and inbox projection. They exclude merchant fetches, models and browser rendering.

For a separate local cross-check we supplied the original 258 URLs in temporary directories, alternating rule order over ten runs. Both rules reproduced the public recording on every run. Across 140 uploads per rule, current median and p95 were 29.73 and 40.20 ms. Trial median and p95 were 29.31 and 36.92 ms. Treat this as a local timing observation. The sanitised replay drops unrelated links and replaces opaque values, so timings will differ. No raw provider output, client files or credentials are needed for the public replay.

Next, freeze the proposed routing rule before collecting unseen URLs. Keep any relaxed match for discovery separate from exact citation review. Collect comparable timestamped snapshots for unseen cases with real prior reviews. Include stable and changed facts for each type of prior review. Have reviewers independently classify meaningful changes, unchanged facts, lost context and ambiguous evidence without seeing the priority. Measure false alerts and misses before enabling notifications.
