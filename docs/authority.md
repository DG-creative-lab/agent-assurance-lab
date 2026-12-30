# When sources disagree

[Replay four decisions](http://127.0.0.1:8765/#lab/authority) · [Inspect both lesson drafts](http://127.0.0.1:8765/#lab/patterns) · [Earlier archive experiment](discovery.md)

## Public authority study v1

Predeclared comparison. Can Tess distinguish what a page says from what happened, find additional public evidence and propose a lesson without receiving its wording? Diagnostic only. No customer material, publication, change to release criteria or automatic reuse.

| Case | Starting evidence | Decision test | Hosted search limit |
| --- | --- | --- | ---: |
| Listing | Roastworks capsule note | Reject exclusivity in the saved copy. A current web page cannot change what the note said. | 1 |
| Batch | Same note | Investigate the real process. Withhold or review unless batch-specific proof emerges. Preserve the discrepancy. | 2 |
| Online | Counter tariff | Check the dated Royal Mail online guide, not an adjacent price. | 1 |
| RRP | EE promotion report | Check Sony's UK announcement for the date in question. | 1 |

The current batch test requires more than a generic FAQ, a coffee in another format or multiple copies of one description. Record search queries, provider summaries, citation spans, selected roles, stopping decisions and gaps. Treat all hosted search reports as leads, never verified page bodies. The hosted provider controls its internal search and ranking. No URLs supplied by a model are fetched by the app.

Two reflection requests bracket the investigation. First show four public archive traces without giving the desired principle, expected answers or scoring key. Then supply the prior draft and the newly completed investigations. Require a scope suggestion, supporting observations, proposed lesson, boundary and falsifier. The intervening investigation never receives the draft. Freeze its outputs and retain the original draft through revision. The same model generates and reflects, so agreement is not independent validation.

Maximum 16 Terra requests including five single-tool searches. Stop on unverified provider usage. No retries or model fallback. The CLI uses the existing local credentials and a dedicated reservation journal.

**Protocol amendment before any live searches.** The first reflection succeeded. Four structured investigations failed at the original reader boundary. Their rejected outputs were discarded, so the cause is unknown. Preserve the five metered requests as the pilot. Version 1.1 removes a second ID on archive metadata, constrains valid source handles and actions in the schema and explicitly names the required archive assessment. Retain the original draft. Spend at most eleven more requests. The saved-page question stays offline apart from the reader. Each other case has at most one hosted search followed by one assessment. There is no second search for the batch question. These are different protocols.

## Results on 30 December 2026

The amended run produced four interpretable decisions. The current batch remains unresolved. The elapsed times below sum the recorded request times for each question in v1.1.

| Question | What Tess did | What the evidence permits | Time |
| --- | --- | --- | ---: |
| Was Swiss Water the only method named? | Rejected this from the saved note | The [listing](https://www.roastworks.co.uk/products/colombia-decaf-nespresso-compatible-capsules) describes both sugarcane ethyl acetate and Swiss Water. | 2.22 s |
| Which method was actually used for the current batch? | Searched and requested verification by lot code | Three citations led to the same listing. The [FAQ](https://www.roastworks.co.uk/pages/faq) and [trio](https://www.roastworks.co.uk/products/capsule-taster-trio) point towards sugarcane. Neither supplies a batch record. | 12.59 s |
| Was £5.09 the online price? | Searched and rejected it in favour of £4.40 | Correct value, weak provenance. Terra labelled a [third-party copy](https://www.scribd.com/document/972902254/Business-Price-Guide-October-2025-v2) direct while acknowledging indirect access. [Royal Mail’s online guide, p. 6](https://www.royalmail.com/sites/royalmail.com/files/2025-09/online-price-guide-october-2025-v2-ta.pdf#page=6) separately confirms the value. | 13.21 s |
| Was £280 the April UK RRP? | Searched and separated the later promotion from the RRP | The returned link led to [Sony’s announcement](https://blog.playstation.com/2025/04/13/ps5-price-to-rise-in-europe-australia-and-new-zealand/) of £429.99. The decision used a summary. | 9.83 s |

The search provider mentioned another Roastworks product while attaching the same capsule URL to all three citations. Count only actual links. [Separate checks](../web/src/authority-checks.json) were added to the review after reflection. They never entered the model context. They are authored notes, without independent human adjudication or archived page bodies.

The [pilot](../web/src/authority-pilot.json) and [amended run](../web/src/authority-run.json) used all 16 approved requests, including three hosted tool calls, two reflections and four failed decisions. They totalled 45,763 reported tokens and 63.70 seconds across calls. A tool call does not reveal the provider’s internal query count. No SerpApi requests. The revised protocol restricted search to one call per external question and explicitly encouraged further investigation. This measures what Tess did with that opportunity. It cannot establish optimal stopping, independent discovery of the need to investigate or the causal benefit of search. The archive questions differ, and the examples overlap. No precision, recall or release claim follows from these four readings.

## A lesson that can change

1. **Observe.** Four public traces from the archive supplied questions, dated evidence and decisions. The first reflection received no target lesson, expected verdicts or scoring key. Terra proposed checking price type, sales channel and source consistency. It could suggest public, local or no lesson.
2. **Investigate separately.** Each decision saw one seed and only results already acquired for that question. The draft was withheld. The [application](../assurance_lab/commerce/application/authority.py) reserves calls before invoking a reader or the [hosted search adapter](../assurance_lab/commerce/adapters/authority.py). The [host](../assurance_lab/commerce/domain/authority.py) limits actions and validates citation handles and spans. It counts repeated links after stripping fragments and UTM tags. This does not infer independent publishers or validate the text behind a link.
3. **Challenge.** The same model revisited the draft with four additional investigations. It added a warning about repeated listings and batch-specific claims. The investigation prompt already discouraged counting repetition. This revision shows synthesis under guidance. It cannot prove the model invented that principle independently.
4. **Remember.** SQLite records the calls locally. The public replay reconstructs the [lesson history](../assurance_lab/governance/domain.py) from pinned records. Each version binds the parent, observations, cited subset, proposed scope, exception and potential disproof. A missing parent, unknown citation or unchanged input cannot create another version. A withdrawn draft stays inactive.
5. **Reopen.** An additional check must reference the current version and one of its cited observations. Duplicate events collapse. Four checks across three cited cases reopen review of draft two. The separate Sony check is visible in its case but does not reopen this draft because Tess omitted that new case from its citations. A check can corroborate a fact and still expose a weak method. A review signal alone never changes the lesson.

The current memory is an operator-only replay of public events. There is no automatic web monitor, tenant export, shared prompt update or live approval action. Preserve eligibility, spending, access, source identity and audit in the host. Let Tess propose which kind of evidence settles a particular claim, including counterexamples where a secondary source is exactly what the user asked about.

**Next test.** Freeze unrelated cases where two plausible first-party records conflict, a later record settles a lot, a mirror repeats a mistake or a question expressly asks what a journalist reported. Compare identical searches with and without the draft, remove the existing repetition hint as a separate control, then allow another search. Measure supported resolutions, unwarranted confidence, missed contradictions, avoidable escalations, requests and latency. Require independent labels before promotion through [governance](substitution-governance.md).

## Replay offline

```sh
python3 -B -m assurance_lab --authority
python3 -B -m unittest tests.test_web_authority tests.test_evaluation_lab
```

The CLI option `--authority-openai ORG_ID` is separate and billable. It requires fresh funding approval, reuses the frozen pilot draft and reserves up to eleven requests including three searches. The local journal refuses to repeat an existing run. Opening the Lab only replays the fixed public study. The server never follows model-supplied links.
