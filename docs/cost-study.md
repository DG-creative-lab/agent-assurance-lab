# Is another lookup worth the cost?

[Compare investigations](http://127.0.0.1:8765/#lab/cost) · [Merchant cases](../web/src/adaptive-cases.json) · [Reviews](../web/src/adaptive-reviews.json) · [New Terra calls](../web/src/cost-run.json) · [Earlier controls](adaptive-acquisition.md)

**Keep the separate decision as the benchmark. Test the combined call further before changing project behaviour.** A combined call saved round trips on completed answers and made an immediate fallback possible on timeout. It also used more tokens and missed a conflict about an exact discount threshold. Showing a price and a delay gave no consistent advantage. Keep spending limits in the host.

## What changed for shoppers

We reused 12 authored questions about Sonos, Dropbox, Netflix, LEGO, Spotify and Cricut. We kept four earlier questions about Google, Roastworks and IKEA separate. These are dated summaries of public merchant material. All 16 questions had appeared in the earlier study. The two passes give a repeatability check on the same questions. Neither panel is a new holdout.

| Six merchants, both passes | Agreed action and verdict | Full verdict | Useful attempts / all attempts | Needed attempts recovered | Model calls | Model tokens | Projected total with web | Journey p95 with web |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stop immediately | 9/24 | 9 | — | 0/14 | 24 | 8,574 | $0.0177 | 2.73 s |
| Always open | 14/24 | 22 | 14/24 | 14/14 | 24 | 9,085 | $0.5781 | 7.92 s |
| Open if inconclusive | 22/24 | 22 | 14/15 | 14/14 | 39 | 14,111 | $0.3783 | 9.34 s |
| Separate decision and answer | 23/24 | 23 | 14/14 | 14/14 | 48 | 15,931 | $0.3591 | 9.07 s |
| Combined | 24/24 | 24 | 14/14 | 14/14 | 38 | 17,030 | $0.3616 | 9.97 s |
| Combined with web estimate | 23/24 | 23 | 14/14 | 14/14 | 38 | 18,219 | $0.3623 | 9.48 s |

The combined approaches and separate decision all stopped for the right four shopper questions. S2 needs WiFi availability at the accommodation. T2 needs the owner's download allowance. Always opening delayed three questions and missed one. Immediate stopping left 14 answerable questions unresolved. No study arm measured reviewer time, real purchases or shopper outcomes.

**Cricut K2 accounts for the entire apparent gain.** The guide gives incompatible lengths. Reviewers wanted an unresolved fit. The separate call contradicted the claim on pass two. The combined call withheld twice. Giving a web estimate moved the disagreement to pass one. Giving a zero estimate reproduced it on pass two. The claim also asks whether the guide is unambiguous, so contradiction has a defensible interpretation. Excluding K2 leaves all three approaches at 22/22. Split fit and wording in a future study and obtain human adjudication. The primary scores retain K2.

## Earlier failures

| Eight attempts | Matches | Useful / attempted | Needed recovered | Disputed firm answers | Changed across passes |
| --- | ---: | ---: | ---: | ---: | --- |
| Separate | 8/8 | 4/4 | 4/4 | 0 | None |
| Combined | 7/8 | 3/3 | 3/4 | 1 | D1 |
| Combined with web estimate | 8/8 | 4/4 | 4/4 | 0 | None |
| Combined with zero estimate | 5/8 | 2/3 | 2/4 | 2 | A2 |

- **Google C1 and C2.** Every combined variant requested the footnote before rejecting the voice coverage claim. All stopped after the promotion terms for the speed question. A timeout leaves voice coverage unresolved.
- **IKEA D1.** The unpriced call on pass one and both zero-price calls supported eligibility at exactly $35. They accepted the inclusive wording and missed the conflict. Both web-estimate calls looked further and withheld. This is a shopper risk even though the follow-up could not resolve the conflict.
- **Roastworks A2.** A free lookup led to one unnecessary FAQ read on pass one. No variant claimed a specific batch process. Opening on uncertainty alone wasted both A2 lookups and missed D1 on pass one. The potential authority of the offered source matters even when acquisition is free.

Price and delay varied together. Two repeats cannot distinguish a stable response to cost from sampling variation. The web estimate corrected D1 on pass one relative to the unpriced call but lost K2 on pass one. It saved no attempts on the six-merchant panel.

## How the comparison works

The [application](../assurance_lab/commerce/application/cost_study.py) starts after the first lookup. The first evidence, claim and market are fixed. Only the remaining title is offered. The combined call returns a provisional finding with a quote from a visible note and a separate open or stop decision. The quote must match its named note. This checks anchoring, which cannot guarantee entailment. A stop returns that answer immediately. A successful open requires an independently measured answer using the expanded evidence.

The three new conditions used no price instruction, an instruction with zero marginal cost and delay, and the same instruction with a web estimate. We rotated the order and reversed case and condition order for pass two. The protocol binds the model, prompts, schemas, earlier recordings and prices. The offline replay verifies each selected input against its recorded call. The earlier decision, first-only and expanded answers are reused by case and pass. Only the selected trajectory contributes to projected usage. The simple inconclusive-only rule is an exploratory control.

The [host policy](../assurance_lab/commerce/domain/acquisition_cost.py) checks the offer, exact evidence and action. The application rechecks scope before acquiring or delivering an answer and reserves one optional lookup. A malformed combined answer fails without acquiring evidence. Known missing or unaffordable sources are never offered. All methods then reuse the same first-only reading. The fixed public replay uses a no-op permission callback. Project grants, payable provider reservations and live revision checks would be required before using this in a tenant.

Two blind AI reviewers had agreed on action, visible verdict and expanded verdict before the earlier experiment. They did not judge willingness to pay. An ordinary match needs the reference action and expanded verdict. A blocked offer requires stopping and the visible verdict. An attempted timeout retains the original action target and uses the visible verdict. We also score against all evidence in every scenario. A disputed firm answer means a support or contradiction that differs from the visible reference.

## What unavailable evidence costs

If the host knew the source was missing or blocked by budget, no method attempted a lookup. Each matched 23/24 visible decisions on the six-merchant panel, with only 9/24 matching the full verdict. K2 was the one disputed firm answer.

In the timeout stress test every attempted lookup failed after an illustrative six seconds. The host did not retry. It retained an unresolved answer or shopper question and withheld any provisional firm answer on an interrupted path. The separate decision needed a first-only read after failure. The combined call already had one.

| Six merchants, timeouts | Visible verdict | Full verdict | Timeouts | Model calls | Projected total | Journey p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Separate | 23/24 | 9/24 | 14 | 48 | $0.3592 | 10.42 s |
| Combined | 24/24 | 10/24 | 14 | 24 | $0.3522 | 8.60 s |
| Combined with web estimate | 23/24 | 9/24 | 14 | 24 | $0.3528 | 8.75 s |

The combined fallback was defensible on all 24 attempts, yet 14 potentially resolvable questions remained unanswered. Safe failure and successful investigation need separate measures.

## Cost assumptions and actual use

The new run used **96 GPT-6.1 Terra requests**, 38,784 input tokens and 13,323 output tokens. No failed reads. Per-call p95 was 3.897 s. The estimated model cost was $0.105399 at standard uncached [Terra prices](https://developers.openai.com/api/docs/models/gpt-6.1-terra?site_locale=en) of $1 per million input and $5 per million output tokens. Prices were checked on 31 December 2026. No live acquisition, client evidence or automatic release was involved. The invoice and credit balance were not measured.

The [three earlier hosted searches](../web/src/authority-run.json) each used one [web search tool call](https://developers.openai.com/api/docs/pricing) at $10 per thousand plus model tokens. Including the tool, their estimated costs ranged from $0.018946 to $0.023944 and elapsed times from 3.630 to 5.959 seconds. The median proxy is $0.023354 and 4.217 seconds per extra source. A hosted search is only a proxy for obtaining a usable note. Success, relevance and latency will vary. We conservatively reserve the entire amount on timeout. Actual timeout charges are unknown.

The saved-note scenario assumes zero acquisition cost and delay. Always opening then costs $0.017625 in model usage across the 24 attempts, separate decisions $0.032127 and combined calls $0.034670. Holding choices fixed, the combined call offsets its extra model cost versus always opening at about **$0.0017 per lookup** across the ten avoided attempts. At the web estimate, combined saves about 37% versus always opening. Separate decisions cost slightly less still. This arithmetic does not assign a monetary value to a wrong answer.

Journey p95 uses the nearest rank of summed serial model times plus the scenario delay. It excludes the first lookup, queueing outside the measured calls and human review. Controls were recorded in a different session. A latency ranking on 24 paired attempts is provisional.

**Next test.** Use unseen merchant conflicts with precise human labels and vary cost and delay independently. Measure time to a defensible answer, unresolved high-value questions and unsupported decisions. Require repeatable savings without new firm errors before changing defaults.

## Reproduce offline

Commerce owns the [public simulation definition](../assurance_lab/commerce/adapters/cost-study-v1.json). Evaluation independently [pins its digest](../assurance_lab/evaluation/adapters/published-studies.json). This versioned companion file preserves the original protocol, recording and result without editing the recorded calls. The operator view and CLI verify the original result before returning any comparison.

The original call digests sort object keys. To check presentation order too, `ordered_requests` pins the reader arguments reconstructed from the [adaptive recording revision](https://github.com/DG-creative-lab/agent-assurance-lab/commit/bcf7d92) and the [cost recording revision](https://github.com/DG-creative-lab/agent-assurance-lab/commit/873ab87) using saved answers. The digest covers 96 control requests followed by 96 cost requests in scheduled order. Each entry pairs the case, pass and arm with the ordered JSON for the prompt, state, schema and token limit. Replay checks each visited request against this verified schedule.

```sh
python3 -B -m assurance_lab --cost-study
python3 -B -m assurance_lab --cost-study --cost-timeout-ms 30000
python3 -B -m assurance_lab --cost-study --cost-rates 2 10 20000
python3 -B -m assurance_lab --cost-study --cost-overhead-ms 150
python3 -B -m assurance_lab --cost-study --cost-evaluator full-evidence/v1
python3 -B -m unittest tests.test_cost_study tests.test_adaptive tests.test_evaluation_lab
```

| Combined method, six merchants, timeout | Matches | Journey p95 | What changed |
| --- | ---: | ---: | --- |
| Original six seconds | 24/24 | 8,598 ms | Control across two passes |
| Thirty seconds | 24/24 | 32,598 ms | Each interrupted path takes another 24 seconds |
| Full-evidence assessment of the original | 10/24 | 8,598 ms | Fourteen safe fallbacks leave the full question unresolved |

- **Inputs.** `inputs.measured` describes the 96 recorded calls. The control and search recordings have their own digests. `inputs.offered_quote` preserves the web estimate shown in the original prompts. All comparisons reuse those decisions. They cannot predict responses to a different prompt.
- **Projection.** `projection.id` binds the inputs, assumptions, proxy quote and unscored journeys. Each row lists the visited calls in order. Rates are integer millionths of a US dollar per input token, output token and search, respectively. Repricing recomputes the median of the three search costs. The optional serial overhead adds milliseconds per visited model call. The timeout applies once per interrupted acquisition. All money fields, including `usage.model_cost`, are estimates. None authorises spending.
- **Assessment.** `assessment.id` binds the projection, evaluator and scored result. The original `stage-aware/v1` uses the visible verdict on blocked and interrupted paths. `full-evidence/v1` uses the expanded verdict throughout, retaining the same action target. Neither can release a change.

Both evaluators diagnose avoidable uncertainty against what the investigation could resolve. When the source is missing, blocked or times out, the visible evidence determines whether an unresolved answer was avoidable. A voluntary stop can still miss an answer available in the next note. For the combined method, the 14 timeout fallbacks miss the full verdict but all 14 agree with the visible evidence.

Each comparison returns JSON with links to the original projection and assessment. Save the output separately to keep a comparison. Rerun without overrides to return to the original. The public pilot writes no tenant configuration, billing rates or study history. A new published definition needs its own reviewed revision and compatible reader. Unknown rules or a mismatch anywhere in the original 960 rows or summaries stop replay.
