# When should Tess ask?

The [calibration replay](calibration.md) separates necessary questions, useful lookups and avoidable uncertainty. [Open the operator study](http://127.0.0.1:8765/#lab/calibration).

[Open the recorded lab](http://127.0.0.1:8765/#lab/validation) · [Fictional cases](../tests/validation_cases.py) · [Recorded decisions](../web/src/validation-run.json) · [Replay policy](../web/src/validation.mjs)

**Ask for a decision the user owns. Look for a fact an authorised source can settle. Withhold a claim when evidence runs out or conflicts.** An explicit negative can be a useful answer. In the [retrieval study](retrieval-study.md), a source about servicing looked relevant to repair time. A high retrieval score could not settle whether those are the same service.

## In a project

Open **Check a claim** under the composer on a project page or at the end of a project chat. Chat planning fields can prefill scope. Review them before checking. On the project page, enter scope directly. Leave the proposed value empty for a lookup. The checker is local and read-only even with a paid chat engine selected. It never runs as an invisible second billable chat request.

Under **Knowledge files**, upload one plain text record per file. Here is a fictional example.

```text
Record: merchant
Product: Alder
Market: UK
SKU: A1
Source: UK store terms
Review_by: 2027-03-01
Price: GBP 49
Shipping_fee: GBP 4
Return_days: 30
Refund_days: 5
Service_days: 3
Repair_days: 7
```

Use only supported fields. Omit unsupported facts. Omit SKU only for a product-wide term. A web snapshot uses `Record: web` and a source reference. No URL is fetched. Use one unambiguous brand and product name in Product, one market, calendar days and a three-letter uppercase currency with at most two decimals. Price and shipping fee are separate. The checker assumes comparable seller, conditions, unit and time basis. Avoid mixing sellers, working days, order-dependent discounts or conditional policies. Source, record type and review date are user assertions. A match establishes consistency within these files. Authentication, coverage, effective dates and real-world truth still require independent verification.

| Input | Authority in this slice |
| --- | --- |
| Project, product, market, SKU, shopper need | Project access controls scope. User and plan fields guide the check. A shopper priority is a user decision in the study. |
| Merchant knowledge and saved web capture | Only explicitly labelled, current files can support a property. Citations carry file ID, name, origin, field, value, scope and review date. |
| Assistant interaction | A draft can motivate a claim. A draft, plan or another model’s vote supplies no factual evidence. |
| User interaction | A selection resolves scope. Relevance votes from Find context remain separate from truth judgments. |
| Evaluation | Fictional labels, disagreements and errors stay outside client projects. |

[Project application](../assurance_lab/projects/application.py) checks the revision before and after the read. Bootstrap checks project permissions on both sides. The [domain check](../assurance_lab/commerce/domain/validation.py) reads no file bodies before product and market are known. It scans at most 64 files, independently of top-three search rankings. Larger projects stop before scanning. Invalid, duplicated-field, unrecognised and past-review records are excluded and counted. Review dates include the named UTC day. Product and market match ignoring case, SKU is exact.

If a product-wide term and all relevant variants agree, there is no SKU question. Variant-only coverage or an exception prompts one question. A specified SKU needs its own record. A conflicting product-wide term then blocks the answer. Missing evidence, incomparable currencies and same-scope conflicts withhold the claim. A consistent differing value contradicts it. This pilot has no external lookup, proof of source authenticity or automatic review of free-form agent output. Standalone chats cannot query project evidence.

The [offline probe](../tests/validation_local.py) varied one scope or evidence condition at a time in a disposable project. All 16 expected decisions passed. Repeating each 20 times gave p95 **0.697 ms** for 320 in-process dispatch calls with zero to three small files. This excludes browser, HTTP and user time. These are authored regression checks on structured data, a different task from interpreting passages below.

## Two blind readings of the same question

The [runner](../tests/validation_eval.py) used GPT-6.1 Terra with low reasoning effort, once per prompt on 12 development and 20 held-out cases. Each request saw only the fictional question, scope, passages and a possible lookup. The order alternated. Neither reader saw the expected action, split, the other answer or its reasoning. Shared model, evidence and instructions mean errors can be correlated. Search selects an action. No tool actually ran and there was no follow-up conversation.

Provisional limits are 95% citation precision, 90% citation recall, 80% recall each for the right clarification and the right lookup, and p95 at most six seconds. Precision counts exact correct citations over all attempted citations. Recall divides exact successes by the number of labelled opportunities in each category. A wrong question counts as both an unnecessary ask and a miss. A wrong source similarly hurts both citation metrics. An undefined rate cannot qualify. Among feasible policies on development, minimise mean estimated inference cost, then extra questions, then total mistakes. If none qualify, select nothing. The lab displays held-out results separately. Changing limits after inspection is exploratory.

| Policy | Development | Held out | Citation precision | Citation recall | Held-out calls | p95 | Est. USD / 1k decisions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Assistant | 11/12 | 19/20 | 6/7 | 6/6 | 20 | 1.43 s | 0.394 |
| Blind validator alone | 10/12 | 20/20 | 6/6 | 6/6 | 20 | 1.55 s | 0.399 |
| Check proposed citations | 11/12 | 20/20 | 6/6 | 6/6 | 27 | 2.90 s | 0.539 |
| Check every decision | 10/12 | 20/20 | 6/6 | 6/6 | 40 | 3.29 s | 0.793 |
| Assistant plus variant rule | 12/12 | 19/20 | 6/7 | 6/6 | 20 | 1.43 s | 0.394 |

Each policy got 5/5 clarifications and 5/5 lookups on the held-out set, with zero unnecessary questions. Four cases required withholding. The assistant wrongly used a 21-day return window to answer how long a refund takes. Both two-pass policies withheld on disagreement. In development both readers cited the same handset passage despite variant-dependent answers. The validator also wanted to search for repair time before identifying the product. These labels favour asking before lookup and resolving a single variant over giving a conditional answer. A reviewer should test both alternatives with users.

The variant rule was written after observing the development error. It flags wording about multiple versions without an explicit selection. It was the only development qualifier and **failed held-out precision at 85.7%**. This was an authored diagnostic with known examples, small denominators and one sample per prompt. None of the policies qualifies on both splits. The perfect held-out validator score alone gives no basis for deployment. Checking only citations used 13 fewer requests than checking everything in the held-out replay. It still missed a shared error in development.

Each row reuses the same observations. Counts and costs are estimates of running that policy alone. Times use nearest-rank p95, summing measured request durations for sequential pairs. End-to-end search, later tools, delay from questions, and the cost of bad advice are excluded. The run consumed **64 requests**, 14,200 input and 2,165 output tokens. At [standard uncached text rates](https://developers.openai.com/api/docs/models/gpt-6.1-terra) of $1 and $5 per million respectively, the estimate is $0.025025 before credits. This is not a billing statement.

## Improvement loop

[Validation memory](learning-system.md#working-validation-memory) now saves selected checks and their feedback on explicit request. Reading and replaying checks remains offline.

1. Use disagreements and shared mistakes as review candidates. Preserve scope, source revision, decision, correction and eventual shopper outcome separately. Public performance metrics alone cannot establish that the shopper found a suitable option.
2. Change one dependency and replay. Vary the SKU while holding price fixed, change the applicable policy while preserving wording, or supply a refund term alongside the return window. Keep failed cases as regressions. This slice added separate service, repair, return and refund properties.
3. Fit the least expensive feasible policy on development. Evaluate on newly collected, independently labelled product and merchant families. Track user time, unnecessary interruptions, wrong confident answers, resolution after asking, and cost per resolved need. Estimate uncertainty and monitor drift by market and source type.
4. Require review before changing a policy, especially access, spending or publication. The lab reselects among fixed policies locally. Continuous learning from project data, policy deployment and cross-client training remain outside this pilot.

## Reproduce offline

```sh
make check PYTHON=.venv/bin/python
.venv/bin/python -B -m tests.validation_local
node --test web/tests/*.test.mjs
npm --prefix web run build
```

The lab replays the committed synthetic snapshot without a key. The separate live runner requires an explicit organisation, uses a locked per-run journal, reserves each attempt before calling and stops on unresolved attempts. A new journal would allow up to 64 additional billable calls and requires a separate budget.
