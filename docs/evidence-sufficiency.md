# Evidence sufficiency and autonomous investigation

The [calibration replay](calibration.md) separates necessary questions, useful lookups and avoidable uncertainty. [Open the operator study](http://127.0.0.1:8765/#lab/calibration).

[Recorded merchant study](http://127.0.0.1:8765/#lab/merchant) · [Decision policy](../assurance_lab/commerce/domain/sufficiency.py) · [Investigation loop](../assurance_lab/commerce/application/sufficiency.py) · [Behavioural tests](../tests/test_sufficiency.py)

## Check a claim in a project

Open **Sources → Open answer → Review a claim**. Select an exact, self-contained claim and open **Investigate across sources**. Confirm the product or variant. Its name must match the product header on a [dated web capture](evidence-quality.md). Leave it blank when only the shopper can identify the product or machine. Save a blind analyst review before running any checks on that claim.

The local preview shows the eligible passages. The local reader requires an exact whole-passage match. For semantic checks, preview Terra and inspect the full proposed inputs and funding before approval. Each request sends the claim, product, market, capture date and one passage. The demo requires a visitor key for that run. Free text inside the passage may itself contain sensitive data. A zero-passage plan stays offline.

Tess searches only saved project web records. She checks product, market, capture and review dates, ignores staging and navigation links, and excludes a different query variant of a cited path. She prioritises cited pages in answer order, then recency within each citation and among other sources. Identical passages after whitespace normalisation count once. Other pages carry an **Additional project source** label. They can support the claim while the citation itself remains insufficient. Distinct passages can share a publisher or page.

| Condition | Next action |
| --- | --- |
| Missing product scope | Ask for the product, variant or machine before reading. |
| Missing information or uncertain applicability | Read another eligible passage if available. Otherwise request evidence or the applicable variant. |
| Direct support or contradiction | Check a second available passage for exceptions. Retain a decisive assessment if the other passage adds no information. |
| Ambiguous claim | Ask the analyst to separate the conditions. |
| Conflicting evidence, failed read or unexamined material over budget | Withhold a conclusion for review. |

The [worked example](plugins.md#follow-one-claim-through-the-system) traces the Roastworks claim through both the reading procedure and the stopping rules. Each approved investigation uses the same version of the passage reader throughout. The receipt records the tool and any model skill separately from the sufficiency policy.

The two-passage cap and 8,000 characters per passage are pilot choices. Each reader starts afresh. A five-minute preview binds the approved roster, actor, funding, answer and file revisions. The service checks access and evidence before each read, then verifies the result against current state. An interrupted run can be closed after checking usage. Replaying an approval returns its receipt. Results remain dated records in the project. They never update scores, policies or knowledge automatically. An investigation removes later opinions about the same claim and answer revision from blind reader comparisons.

The analyst selects the claim and scope and authorises use of the proposed passages. Tess controls continuation and stopping within that scope. A request for evidence remains a handoff. No arbitrary web fetching, new shopping probes or messages to shoppers run in the loop. File labels are analyst assertions. They cannot guarantee product identity or source authority.

## UK coffee study · 28 December 2026

The [original study](uk-shopping-comparison.md) retained 65 answers from 80 attempts. We inspected all retained reference lists locally. Of 213 candidate links, 61 across 45 answers matched a URL in the curated source set under the [page matching rules](evidence-quality.md). [Overlap counts](uk-shopping-overlap.csv) measure availability only. Twenty retained answers had no such match and the 15 failed attempts remain unknown.

We selected 13 claims and one clarification from 12 retained answers covering all ten questions. Each excerpt was checked against the stored scoring text. The [frozen cases](../web/src/merchant-cases.json) record question, surface, round, relevant evidence, provisional label and product scope. The selection is purposive and several cases share a product or answer. We withheld expected actions from the reader. The missing machine case has an explicitly blank scope. It tests routing once that gap is known.

The projects contained answers and references without archived page bodies. On 28 December we prepared short factual notes from public page renderings, some cached, accessed separately from the original probes. This date marks preparation of the notes. Page publication times and stock at the time of the probes remain unknown. Evidence quotes in the replay are exact excerpts of those notes. A note can omit relevant context. We removed opaque tracking strings and selected a small relevant source pool per case. We did not insert these notes into client knowledge.

- [Grind](https://grind.co.uk/products/decaf-nespresso-pods-letterbox-pack), [Owens](https://owenscoffee.com/products/decaf-pods) and [The Coffee Pod](https://www.thecoffeepod.co.uk/contents/en-uk/p660_Mixed-Box-Including-DeCaf-Nespresso-Compatible-coffee-capsules.html) supply examples of machine restrictions, blend options and an itemised mixed pack.
- The [Roastworks Trio](https://www.roastworks.co.uk/products/capsule-taster-trio) and [capsule range](https://www.roastworks.co.uk/collections/all-nespresso-compatible) distinguish named varieties and listed prices from exact quantities. We required explicit evidence of caffeination for a claim about regular coffee.
- The [Colombia page](https://www.roastworks.co.uk/products/colombia-decaf-nespresso-compatible-capsules) supplied a pack-size note and a separate range-level machine warning. We scoped the warning to the Trio for the compatibility case. A single product listing cannot prove exclusivity across the catalogue.

### Results

| Reading strategy | Provisional matches | Requests | Summed request time |
| --- | ---: | ---: | ---: |
| First passage only, replayed | 13/14 | 13 | 27.18 s |
| Up to two passages, recorded | 13/14 | 20 | 41.77 s |

Seven cases ended supported, six needed more evidence and one asked the shopper. The sole disagreement was Q8. The additional source excludes Vertuo and refers to classic machines. The answer also asserts Original compatibility. The reference label anticipated support. Terra returned missing information twice. Its structured result does not identify which condition drove the abstention. Preserve this case and test each part separately.

The second reads cost 14.60 seconds combined and changed zero decisions. First-pass replay uses the same initial calls. It is a paired comparison within this sample. No case had a labelled contradiction, so these results cannot estimate the value of seeking counterevidence in conflicting records. Retain a challenge path and test targeted selection on independently reviewed examples before changing the default.

The 20 GPT-6.1 Terra requests used 6,516 input and 1,158 output tokens. Median request time was 1.93 seconds, nearest-rank p95 was 3.73 seconds. No SerpApi requests were made. Run `python -B -m tests.merchant_study` to validate the saved coverage counts, replay [recorded assessments](../web/src/merchant-run.json) through the policy, check quote grounding and compare the two strategies without provider access. The original project answers remain local. The public replay cannot independently reconstruct missing answers or authenticate the notes.
