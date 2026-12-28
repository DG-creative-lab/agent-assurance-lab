# Terra, Mini and Google on ten UK shopping questions

**27 December 2026 · 80 observations attempted · 65 answers retained**

Terra passed the same capture checks as Mini on all nine attempts Mini passed, plus seven more. That raised coverage from 45% to 80%. Median latency increased by 72 ms and the slowest responses took longer. Keep Terra as the default for standard OpenAI tests. The evidence here supports better acquisition coverage. It does not establish a general improvement in factual accuracy.

[Ten questions and schedule](../tests/shopping_benchmark.py) · [Mini data](uk-shopping-responses.csv) · [Terra and Google data](uk-shopping-terra-google.csv) · [Acquisition rules](research-probes.md)

## Coverage and time

| Surface | Retained | Brand unnamed | Roastworks named | Both rounds retained | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GPT-6.1 Terra | 16/20 | 6/10 | 10/10 | 8/10 questions | 4.62 s | 9.65 s |
| GPT-5.4 mini | 9/20 | 2/10 | 7/10 | 3/10 questions | 4.55 s | 6.76 s |
| Google AI Overview | 20/20 | 10/10 | 10/10 | 10/10 questions | 12.65 s | 25.79 s |
| Google AI Mode | 20/20 | 10/10 | 10/10 | 10/10 questions | 3.77 s | 5.80 s |

Time includes provider and collector work for every attempt, including exclusions. The 95th percentile uses the nearest rank. Every retained answer had at least one link. Two retained rounds measure repeatable capture, without assuming identical sources or wording.

### What changed for shoppers

| Question | Terra | Mini | What the retained answers establish |
| --- | ---: | ---: | --- |
| 1. Decaf for Original | 2/2 | 2/2 | Both surfaced compatible product options. |
| 2. UK speciality roasters | 2/2 | 0/2 | Terra named Clifton and Owens in each round. [Owens confirms Original compatibility](https://owenscoffee.com/products/decaf-pods). |
| 3. Mixed regular and decaf pack | 0/2 | 0/2 | Both Google surfaces returned text. The OpenAI cases remain unknown. |
| 4. Machine unspecified | 2/2 | 0/2 | Terra first asked for the machine in both rounds. Google offered options by machine type. |
| 5. Vertuo decaf | 0/2 | 0/2 | Google returned options. OpenAI omissions cannot be scored. |
| 6. Is the Trio all decaf? | 2/2 | 1/2 | Terra identified one decaf blend. Mini's retained answer also asserted an exact capsule count. |
| 7. Is the Trio suitable for a mixed preference? | 2/2 | 1/2 | Both accepted it for the mix. |
| 8. Does the Trio fit Vertuo? | 2/2 | 2/2 | Both advised against it. Confirm the restriction separately from a generic compatibility label. |
| 9. Decaf-only alternative for Original | 2/2 | 1/2 | Both identified Colombia Decaf. |
| 10. Under £15 before delivery | 2/2 | 2/2 | Both rejected it at £16. A listed price cannot prove the final checkout total. |

**The clearest behavioural difference was clarification.** For Q4 the machine determines whether the shopper can use the recommendation. [Nespresso's compatibility guidance](https://www.nespresso.com/uk/order/capsules/original) supports that distinction. In a conversation, ask for the machine first. For a one-shot answer, group options explicitly by system. Mini's excluded responses cannot tell us how it handled ambiguity.

**A correct decision can still carry an unsupported detail.** The [Trio listing](https://www.roastworks.co.uk/products/capsule-taster-trio) identifies three varieties and a £16 price. It does not clearly establish the pack contains three individual capsules. Both Google surfaces also used unit-level language for Q6. Check the [merchant's capsule restrictions](https://www.roastworks.co.uk/products/colombia-decaf-nespresso-compatible-capsules) for Q8 and Q9. These are selected claim checks, without full independent adjudication of every citation.

## What the harness missed

Of 20 question/round pairs, both OpenAI models passed 9, Terra alone passed 7, Mini alone passed 0 and neither passed 4. Every Terra exclusion had a completed response with one completed search and one unresolved page operation. Q3 and Q5 each failed twice. Each failure remains unknown. The original rule required a single completed search event and rejected any additional event. Preserve that baseline for comparisons.

Across the four surfaces, none of the 28 retained unnamed-brand answers mentioned Roastworks. The sample includes a machine ambiguity and a Vertuo exclusion, so these 28 answers do not represent 28 qualified sales opportunities. For the mixed-pack question, both Google surfaces omitted Roastworks in both rounds, yet all surfaces identified the mix when asked about the product by name. This suggests a specific follow-up on discovery for that need. It cannot identify why a product was absent or establish customer demand.

The Google exports also carry presentation text. Product-viewer instructions appeared in 27 of 40 answers. A Google search URL appeared in 14 of 40 reference lists. Preserve the original observation, remove interface text from scoring copies and check which references directly support each decision before ranking evidence quality.

## Usage and interpretation

The new run used 20 Terra requests, 20 AI Mode searches and 40 searches for 20 Overviews. Every Overview needed a detail lookup. The free plan went from 250 to 190 remaining searches according to the [SerpApi account endpoint](https://serpapi.com/account-api). No paid SerpApi plan was used.

| OpenAI usage | Terra | Mini |
| --- | ---: | ---: |
| Input / output tokens | 233,220 / 4,451 | 164,637 / 9,465 |
| Search events returned | 24 | 31 |
| Estimated total at one billed search per request | $0.455 | $0.366 |
| Estimated cost per retained answer | $0.0285 | $0.0407 |
| Alternative if every search event were billed | $0.495 total | $0.476 total |

The main scenario costs roughly 30% less per retained Terra answer, despite higher total spend. It uses [OpenAI standard short-context rates](https://developers.openai.com/api/docs/pricing) of $1/$5 per million Terra input/output tokens, [Mini rates](https://developers.openai.com/api/docs/models/gpt-5.4-mini) of $0.75/$4.50 and $0.01 per search. It treats reported input as uncached and assumes search content is included. Neither scenario confirms actual billing or how credits were applied.

The [original Mini sample](uk-shopping-benchmark.md) ran at 16:54–16:56 UTC. The new interleaved sample ran at 17:15–17:25 UTC with identical public questions and two rounds per surface. The original two setup failures remain outside both samples. Both OpenAI runs used Responses with low effort, a requested one-call limit, 1,800 maximum output tokens and approximate GB location. Google used English, desktop, GB and a cache bypass request. Time, provider behaviour and result availability may differ. These are controlled probes, separate from consumer ChatGPT sessions and actual shopper outcomes.

Run `python -m tests.shopping_comparison` from the repository root for the offline counts, paired outcomes and timings. The exports exclude raw answers, account data, local identifiers and provider receipts.
