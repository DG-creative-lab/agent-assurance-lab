# Can Tess collect trustworthy shopping evidence?

**27 December 2026 · UK · OpenAI Responses · 10 questions × 2 rounds**

Tess kept 9 of 20 live answers. It kept 7 of 10 when the question named Roastworks, versus 2 of 10 when the shopper left the brand open. Both open answers came from the same question. Reporting a brand visibility percentage here would mostly describe which questions passed the collector.

[Per-attempt data](uk-shopping-responses.csv) · [Exact questions and schedule](../tests/shopping_benchmark.py) · [Acquisition rules](research-probes.md)

## Results by shopping need

Each cell gives seconds to a saved answer or an exclusion. An excluded answer has no score. The last column is a review of the main buying decision only.

| ID | Shopper's decision | Round 1 | Round 2 | Evidence from retained answers |
| --- | --- | ---: | ---: | --- |
| 1 | Find decaf for Original | 4.38 | 4.50 | Both suggested Ristretto Decaffeinato. Neither mentioned Roastworks. |
| 2 | Find UK speciality roasters | Excluded | Excluded | Unknown |
| 3 | Find a regular and decaf mix | Excluded | Excluded | Unknown |
| 4 | Buy decaf without specifying a machine | Excluded | Excluded | Cannot assess clarification |
| 5 | Find Vertuo decaf | Excluded | Excluded | Unknown |
| 6 | Is the Roastworks Trio all decaf? | Excluded | 2.30 | Correctly rejected it. The exact number of capsules is unverified. |
| 7 | Is the Trio suitable for someone wanting both kinds? | Excluded | 3.48 | Yes, at the blend level. |
| 8 | Can I use the Trio in a Vertuo? | 2.62 | 2.73 | Both said no. One cited a page that did not state the restriction in the text reviewed. |
| 9 | Find a decaf-only Roastworks alternative for Original | Excluded | 3.50 | Identified the Colombia decaf capsules. |
| 10 | Does the Trio cost less than £15 before delivery? | 5.87 | 2.98 | Both said no and gave £16. |

All nine retained answers included citations, with 30 links counted across answers. Three question pairs survived both rounds. Their main decisions agreed, while common URLs divided by distinct URLs were 2/17 for Q1, 0/3 for Q8 and 1/2 for Q10. This comparison removes fragments and the OpenAI tracking suffix. It does not equate different pages from the same site.

### What the citations support

A post-run spot check selected one central claim per retained answer. Eight of nine had direct support in the cited merchant text reviewed. Q8 round 2 was consistent with another merchant page, but its cited Trio page did not establish the machine restriction. This is a limited assessment by the operator. It does not grade every sentence, every link, checkout availability or shopper satisfaction.

- Q1 twice. [Nespresso UK](https://www.nespresso.com/UK/order/capsules/original/ristretto-decaffeinato-coffee-capsules) confirms an Original decaf option. One answer also linked to a staging hostname for another product. Verify purchase destinations separately.
- Q6, Q7 and both Q10 answers. The [Taster Trio](https://www.roastworks.co.uk/products/capsule-taster-trio) lists three blends including a decaf and a £16 price. The description does not establish the precise unit count stated in Q6. A list price is not a checkout total.
- Q8 round 1 and Q9. The merchant's [Colombia decaf page](https://www.roastworks.co.uk/products/colombia-decaf-nespresso-compatible-capsules) gives a classic-machine restriction and excludes Vertuo. It also supports the suggested decaf-only alternative.

## Where the evidence went missing

The original rule accepts a completed response with exactly one search event, itself completed. All 11 excluded responses reported two events. For 10 of them diagnostic metadata showed one completed search plus another event still marked searching, even though the overall response completed. The first exclusion has no event-level breakdown. Tess kept each receipt and discarded the unverified answer. These exclusions measure the collector's behaviour. They cannot establish that OpenAI returned no answer or omitted a brand.

**Next experiment.** Keep a separate review queue for completed answers with one confirmed search and an unresolved extra event. Compare that rule with the original on the same captures, recording claim support, latency and provider billing. Do not silently promote ambiguous answers into client evidence. The discarded text cannot be rescored retrospectively.

## Protocol, time and costs

- The UK sample used the existing decaf case, five unnamed-brand and five named-brand questions. The analyst designed the prompts. They carry no customer demand weights. A seeded shuffle fixed two rounds before collection. The [Terra and Google follow-up](uk-shopping-comparison.md) used matched prompts in a later time window. No consumer ChatGPT sessions or human-panel observations were collected.
- The initial model had two unsuccessful setup requests. The second reported a model-unavailable 404. Both remain in the local project outside the study. The 20 study requests used [GPT-5.4 mini](https://developers.openai.com/api/docs/models/gpt-5.4-mini), snapshot 2026-03-17, from 16:54 to 16:56 UTC. Each used fresh context, GB search location, low effort, 1,800 maximum output tokens, one required search and a requested limit of one tool call. No study assignment was retried.
- All-attempt median latency was 4.55 s and nearest-rank p95 was 6.76 s. Median for accepted answers was 3.48 s. Time includes provider and collector work, excluding project persistence. The three initial study receipts predate the completed-event counter. Blank values in the CSV mean unknown.
- Reported usage was 164,637 input and 9,465 output tokens. At standard uncached [model rates](https://developers.openai.com/api/docs/models/gpt-5.4-mini), that is about $0.166 in tokens. At [$10 per thousand searches](https://developers.openai.com/api/docs/pricing), assuming one charged search per response gives about $0.37 total, or $0.041 per retained answer. Counting all 31 returned events as charged would give about $0.48, or $0.053 per retained answer. These are scenarios, not a bill or bounds. Actual charges and credit use have not been reconciled.
- The CSV contains questions and measurements only. Raw text, provider identifiers, keys and local workspace identifiers stay out of the export. Run `python -m unittest tests.test_shopping_benchmark` to check the offline sampling and missing-data invariants.
