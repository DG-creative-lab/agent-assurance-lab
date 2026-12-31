# What should Tess ask an analyst to review?

[Project drafts](http://127.0.0.1:8765/#lab/knowledge/Commerce) · [Operator comparison](http://127.0.0.1:8765/#lab/formation) · [MVP issue #10, item 3](https://github.com/DG-creative-lab/agent-assurance-lab/issues/10) · [Acceptance tests](../tests/test_formation.py)

The [independent follow-up](pattern-generalisation.md) changes how we interpret the original labels. Both blind reviewers accepted a repeated question as evidence of narrow replication. The two prompts made identical pattern selections across three readings.

A shopper asks for a UK plug. The answer points them to a lamp with an EU plug. One incident deserves investigation even if it never happens again. A similar outcome for a second question may warrant a project hypothesis. A copied capture adds no support. If the first selection was recorded incorrectly, recheck the hypothesis and preserve the second incident.

## Project workflow

1. In a project, record an observed answer with public or authorised use. Supply the intended and selected SKUs. Include seller, currency, quoted and landed prices and store visit date when known. Distinguish a research probe from a shopper. A provider response alone rarely identifies a store selection.
2. Open **Evaluation Lab → Knowledge → Tess’s drafts**. Inspect the dates, questions, visible answers, selections and alternative explanation. **Activity** shows the automatic review outcome alongside the observation, including skips. The project runs the checks on save. Opening the page does no work on an external service.
3. **Keep for review** or **Dismiss** with a reason. Both are project-local dispositions. A dismissal closes the suggestion. The underlying observation remains evidence until corrected. A review note cannot rewrite a policy.
4. Under **Reviewed and withdrawn**, open a kept incident and check it against a saved merchant offer. The draft pre-fills a proposal. The analyst chooses exact passages, checks seller, date and variant, edits the statement and records a decision. The belief links back to the draft and its review. A possible pattern requires [separate beliefs from distinct cases](commercial-knowledge.md) to advance.
5. Correct an observation in **Sources** or save a new copy of an offer. Inspect the original, the affected drafts and any linked beliefs. Withdrawn drafts retain their evidence and prior review. Revised beliefs retain their predecessors.

## What runs automatically

The [project application](../assurance_lab/projects/application.py) invokes a [commerce policy](../assurance_lab/commerce/domain/formation.py) through a project-owned port wired in bootstrap. A successful import or approved probe completion and its review share one manifest revision. A repeated delivery of the same attempt creates no second event. Existing projects start with new events. No historical backfill runs. Standalone chats have no project draft queue.

| Event | Offline behaviour |
| --- | --- |
| Missing answer or unknown permission | Skip reasoning over that record. A correction still invalidates dependencies. |
| Different selected SKU | Flag a case. The prices of different products do not establish a same-product increase. |
| Same SKU, higher landed price, same day | Flag a case. A later price or missing SKU is insufficient. Tax, shipping and discounts remain possible explanations. |
| Repeated discrepancy | Require the same origin, market, surface, target, seller, SKU pair, currency and issue type. A known seller, shopper or probe origin, different questions and different dates are required for a possible pattern. Check common sources before generalising. |
| Same question, date, comparison group and stated prices | Suppress the repeat. Only previously flagged incidents can corroborate new ones. |
| Replacement answer | Withdraw drafts that relied on the original. If the reported problem disappears, challenge the old inference. A surviving incident from a withdrawn pair returns for individual review. Missing details cannot prove a fix. |
| Current structured offer replaces a cited belief source | Flag a changed variant or missing quoted passage. Ignore identical copies, unrelated pages and revisions that retain the quote and variant for this extra alert. The existing, more conservative belief status still calls for review on any replacement. A retained phrase can change meaning in context. |

The [project lifecycle](../assurance_lab/projects/domain/formation.py) binds evidence and review records to the tenant and project. Drafts are separate from the planner’s searchable inputs, skill instructions and operator studies. There is no paid lookup, customer notification, merchant action, sharing or automatic activation. The directory and local analyst are pilot infrastructure. Access revocation across hosted workers, historical replay at scale and production permissions remain open.

## Terra diagnostic

[Fixed protocol](../assurance_lab/commerce/application/formation.py) · [Recording](../web/src/formation-run.json) · [Review skill](../assurance_lab/commerce/skills/review-observations/SKILL.md)

Twelve author-labelled snapshots from one fictional lamp family were frozen before the calls. The reference and offline checks were designed together. Nine events warranted review. Each model condition saw the same event, available earlier comparison or correction and output schema, with alternating order. Only the skill text changed. Labels, offline decisions and future events stayed hidden. The model received a broad description of recurrence. It did not receive the precise seller, origin and question criteria. The comparisons test agreement with this provisional review policy. They cannot establish the best policy.

| Condition | Exact decisions | Alerts | Missed | Extra | Alert precision / recall | Calls | Tokens | Call p95 |
| --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| No automatic drafts | 3/12 | 0 | 9 | 0 | undefined / 0% | 0 | 0 | — |
| Offline checks | 12/12 | 9 | 0 | 0 | 100% / 100% | 0 | 0 | — |
| Terra, short prompt | 9/12 | 9 | 0 | 0 | 100% / 100% | 12 | 5,583 | 3.97 s |
| Terra, review skill | 8/12 | 10 | 0 | 1 | 90% / 100% | 12 | 6,824 | 3.51 s |

The first row measures unsolicited suggestions only. The previous manual workflow still allowed analysts to identify problems. There were 24 measured requests, no failed reads and one read per condition per scenario. Nearest-rank p95 is the slowest call here. Tokens measure usage. Billing, reviewer time and actual shopper outcomes were not measured.

Both Terra conditions grouped a research probe with a shopper (05), two sellers (06) and a repeated question (12). Each identified a reason to review, yet only two of their five pattern calls matched the reference. Both correctly challenged a correction that removed the selected SKU (11). The only flip from adding the skill was a regression on the duplicate (02). There were no corrections from the added skill.

**Decision.** Keep the narrow offline pilot. Hold both model routes. The next test should ask blind reviewers whether a shared cause across sellers deserves a separate investigation and whether repeated prompts provide useful replication. Compare explicit scope constraints against the short prompt on independently labelled, dated cases, including legitimate substitutions, price terms and unchanged quotes with reversed meaning. Repeat the reads and audit skipped cases before considering any [substitution](substitution-governance.md).

Run the saved study and event tests offline from the repository root.

```sh
python3 -B -m assurance_lab --formation
python3 -B -m unittest tests.test_formation tests.test_commercial_knowledge tests.test_evaluation_lab
```
