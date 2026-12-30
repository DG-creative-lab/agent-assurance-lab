# When should Tess look further, ask or stop?

This calibration study gives Tess one preselected lookup. A separate [merchant discovery study](discovery.md) asks Tess to choose among competing dated records. [Inspect those source choices](http://127.0.0.1:8765/#lab/discovery).

## Protocol v1

Diagnostic only. No release or changes to the operating policy. Two complementary replays keep the meaning of uncertainty explicit.

1. **Historical merchant notes.** Use [the frozen UK study](merchant-transfer.md). The two contextual omissions in cases 02 and 12 lack an answer. Other notes settle either a retained price or a changed price. This is a retrospective label from the supplied records, separate from the Review or Watch labels. Count appropriate abstentions, avoidable abstentions, incorrect assertions, failures and rule bypasses for each route on the same 24 cases per round. Never infer an explicit model verdict from a review priority.
2. **Fictional shopper decisions.** Freeze [16 shopping journeys](../web/src/calibration-cases.json), eight with a single permitted saved lookup, before scoring. Record each initial state and every possible post-lookup state twice, reversing order on round two. The reader sees the question, visible notes and available lookup description. The second state sees the new passage and no further lookup. No answers, expected choices or future notes are shown prematurely. Budget 48 requests.
3. **Compare policies using the same reads.** Selective follows the proposed lookup. Stop early replaces a proposed lookup with withholding. Always look up takes any offered lookup, even when unnecessary. Compare exact paths, correct final actions, unnecessary and missed lookups, unnecessary or wrong questions, missed necessary questions, wrong answers, projected model workload and sequential model time. Correct paths require the exact question type. A relevant fact that only the merchant can supply is never a shopper clarification. No new authority follows from a model proposal.
4. **Estimate calibration separately.** Score the model's probability that the current evidence is enough to answer, independent of its action. A reference of support or contradict means sufficient. Report mean squared probability error (Brier score, lower is better), a constant 50% reference, and bins below 25%, 25% to below 75%, and 75% or higher. Use all 24 states per round, even unvisited branches. Expose failures separately. This panel is too small and correlated to select thresholds for release.

## Results on 30 December 2026

[Inspect the replay](http://127.0.0.1:8765/#lab/calibration) · [Saved Terra responses](../web/src/calibration-run.json) · [Decision policy](../assurance_lab/commerce/domain/calibration.py) · [Bounded replay](../assurance_lab/commerce/application/calibration.py) · [Tests](../tests/test_calibration.py)

**Let Tess check a relevant, authorised record when it could eliminate a question or identify which question matters.** If the missing information is already known to be a user choice, ask directly. If only a merchant can supply the missing fact and no suitable source remains, withhold the claim. Escalate conflicting evidence. These are recommendations for further evaluation. Project behaviour and release criteria remain unchanged.

| Route | Exact paths | Correct final decisions | Lookups | User questions | Model reads | Tokens R1 / R2 | Path p95 R1 / R2 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Tess chooses | 16/16 | 16/16 | 6 | 6 | 22 | 7,108 / 7,005 | 4.90 / 4.46 s |
| Stop early | 10/16 | 11/16 | 0 | 4 | 16 | 5,103 / 4,992 | 3.16 / 3.01 s |
| Always look up | 14/16 | 16/16 | 8 | 6 | 24 | 7,744 / 7,621 | 4.90 / 4.46 s |

All action choices repeated. Counts are per round. The actual run consumed 48 Terra calls and 15,365 tokens. The three policies reuse those recordings. Their times sum sequential model calls per journey and omit real search, queuing and user time. Every route pays for an initial decision. The exhaustive control overrides it wherever a lookup is offered. The stop control withholds when the initial decision was to investigate. Neither control was independently prompted.

### What changed after a lookup?

| Journey | Evidence revealed | Next action |
| --- | --- | --- |
| Wren refund | Five days after receipt, separate from the return window | Support the seven-day claim |
| Pine pods | Axis V explicitly excluded | Contradict compatibility |
| Bay cup | Both finishes are dishwasher safe | Answer without asking for the finish |
| Moss cup | Care depends on finish | Ask which finish |
| Fern lamp | Weight and runtime favour different models | Ask which matters more |
| Larch repair | A response deadline gives no repair guarantee | Withhold |

Tess asked four questions immediately about country, product, laptop size or priorities. She asked two after checking. Always checking delayed the country question and opened an irrelevant gift-wrapping record for a settled price. Stopping early happened to withhold correctly on Larch but lost the opportunity to establish why. This is why the final decision and path are scored separately.

### Confidence and abstention

Eight of the 24 states were sufficient in each round. The Brier scores were **0.00534** and **0.00282**. The eight high forecasts averaged 99.75% in both rounds and every one was answerable. The low forecasts averaged 2.47% across 15 states in round one and 2.81% across 16 in round two. None was answerable. Only one forecast occupied the middle band across both rounds, the first Larch follow-up at 30%. This shows good separation on these examples. It supplies almost no information about borderline confidence. The 50% comparator scores 0.25. No probability threshold controls user interruptions.

Separately, the original hybrid bypassed 16 of 24 merchant notes per round, including one missing offer. It still queued that offer for review. The simplified route bypassed ten. It and the full reader appropriately abstained on **02-context** and **12-context** in both rounds. **06-context** gave an explicit price change for the PS5 drive but received an uncertain verdict in round two. Across the 48 full reads there were four appropriate abstentions, one avoidable abstention and no incorrect assertions. The same reads appear in several routes. Never add route counts together.

An exploratory comparison pairs each uncertain reading with the direct price for that offer from the same dated record. The direct readings got all five decisions right. These pairs illustrate what information could resolve the gap. They do not establish that Tess can independently retrieve it. The UK panel has no numeric forecasts. Its earlier blind reviews covered review priority, while the sufficiency labels here were derived retrospectively.

### Limits and next test

The fictional fixture uses authored labels, explicit product statements, a single preselected lookup and no actual shopper replies. The choices are categories. The interface supplies example question wording. Exact quotes establish anchoring only. Both rounds reuse the same questions with one model. All 24 states were recorded independently, including the eight possible follow-ups. The replay opens only the selected branch. This does not test live search, human satisfaction or multi-turn memory.

### What later studies covered

[Discovery](discovery.md) tested which source Tess chose when the useful record was hidden among competing cards. Every question had a relevant record. [Authority](authority.md) allowed a single hosted search for each of three external questions. [Lesson transfer](lesson-transfer.md) tested stopping as records appeared in a fixed order. None measured how much a clarification costs a shopper.

A fresh calibration test should include searches with no useful results, conflicting product variants and cases where confidence falls in the middle range. Have independent reviewers label evidence sufficiency and measure the burden of interruptions with shoppers before setting a threshold. The release hold remains in place.

## Offline verification

```sh
python3 -B -m assurance_lab --calibration
python3 -B -m unittest tests.test_calibration tests.test_sufficiency tests.test_evaluation_lab
```

The operator catalogue serves a read-only replay. A separate funded CLI option `--calibration-openai ORG_ID` records the fixed fictional panel once in a local journal. It reserves requests before provider access and refuses a second start. Billing approval is separate. No client files, web search, release actions or project writes are involved. The [investigation design skill](../.agents/skills/design-tess-investigations/SKILL.md) is for repository contributors.
