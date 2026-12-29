# Which merchant updates deserve a review?

[Open the operator replay](http://127.0.0.1:8765/#lab/sources) · [Source policy](../assurance_lab/commerce/domain/source_change.py) · [Replay code](../tests/source_benchmark.py) · [Recording](../web/src/source-benchmark.json)

**29 December 2026 · Exploratory replay.** Keep the workflow in shadow mode. Tess missed 49 of 69 potential case–page links when the uploaded URL was clean. Once a page matched, every revised note triggered a review, including six that preserved the selected fact. Broadening URL matching alone could increase interruptions.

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

## Reproduction and next decision

Run from the repository root with Python 3.12 or later.

```sh
python3 -B -m tests.source_benchmark
python3 -B -m unittest tests.test_source_benchmark
```

The replay seeds temporary project directories with the minimum citation projection and uses the real upload, activity, acknowledgement and inbox logic. It fixes the eligibility date, exercises no provider and bypasses identity and HTTP. The [endpoint suite](../tests/test_evaluation_lab.py) checks access separately. Timings include local manifest writes, rereads and inbox projection. They exclude merchant fetches, models and browser rendering.

For a separate local cross-check we supplied the original 258 URLs in temporary directories, alternating rule order over ten runs. Both rules reproduced the public recording on every run. Across 140 uploads per rule, current median and p95 were 29.73 and 40.20 ms. Trial median and p95 were 29.31 and 36.92 ms. Treat this as a local timing observation. The sanitised replay drops unrelated links and replaces opaque values, so timings will differ. No raw provider output, client files or credentials are needed for the public replay.

Next, freeze the proposed routing rule before collecting unseen URLs. Keep any relaxed match for discovery separate from exact citation review. Bind a case to the fact it relies on, record comparable timestamped snapshots, and have reviewers independently classify meaningful changes, unchanged facts, lost context and ambiguous evidence. Measure false alerts and misses before enabling notifications.
