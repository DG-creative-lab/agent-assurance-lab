# Does a learned lesson improve investigation?

## Pilot protocol

Frozen before live readings. This diagnostic has two questions. Does adding the inactive [source authority draft](authority.md) help on fresh claims? Can Tess distinguish consequential evidence, duplicate observations and plausible patterns when the inputs have not already been picked as lessons?

Eight [fictional cases](../web/src/lesson-panel.json) share no named organisations, figures or records with the original study. The failure types are deliberately related. These are authored standards held outside the decision context. Neither an independent human review nor a field test is implied.

Every condition starts with **Basic**, the same [task instructions](../assurance_lab/commerce/application/lessons.py) for deciding, requesting a record and citing evidence. Two additions vary independently.

| Condition | Recording ID | Added instructions |
| --- | --- | --- |
| Basic | `minimal` | None |
| Basic + lesson | `lesson` | The lesson text from draft two |
| Basic + skill | `skill` | The [investigation skill](../assurance_lab/commerce/skills/investigate-claim/SKILL.md), including its warning about repetition |
| Basic + skill + lesson | `both` | The same skill and the same lesson text |

To measure the lesson’s contribution, compare the first two rows, then the last two. Each case runs once per condition with the same model. The order of conditions rotates by case. Tess sees the claim and the first record. Each `next` reveals one more record in a fixed order, up to two more. Future records, other responses and the answer key stay hidden. This tests when to stop. Tess cannot choose which record comes next.

A **complete path** requires the expected final choice, the expected stopping point and a verbatim quote from every required record. An exact quote alone cannot prove the conclusion. Score the answer separately and count premature and extra reads, missed conflicts or gaps, unnecessary deferrals, unsupported conclusions, invalid calls, requests, tokens and elapsed time. A larger effectiveness study requires at least one corrected path with no regressions or new failures on the same cases. No outcome permits deployment.

Two additional readings use a separate [observation review skill](../assurance_lab/commerce/skills/review-observations/SKILL.md) and an unfiltered mix of eight fictional events. The second receives corrections and the first result. Test whether a proposed cross-merchant pattern collapses when the independent incident disappears, whether updated business knowledge stays local and whether an isolated access failure deserves review. Score the intended destination of each event before and after, and inspect explanations separately. A destination is a suggestion, never permission to transfer data.

The runner presents events a through h in that order, followed in the second reading by corrections f then b and the first decisions in event order. Each decision lists route, reason and challenge. The runner reconstructs this order from the verified inputs because the recording fingerprints ignore JSON object key order.

The Terra ceiling is 98 requests, no search tools or retries. One reading per condition. A short controlled test cannot estimate repeatability. The model sees the abstract lesson in two arms only. No evidence from the cases that generated it is supplied.

## Result and decision

[Inspect the decisions](http://127.0.0.1:8765/#lab/lessons) · [Frozen readings](../web/src/lesson-run.json) · [Scoring](../assurance_lab/commerce/domain/lessons.py) · [Tests](../tests/test_lesson_transfer.py)

**Leave draft two inactive.** Adding the lesson to Basic lost one complete path and improved none. Adding it to Basic + skill changed no path scores. Basic + skill matched Basic on complete paths while using 1,491 more tokens. Neither addition earns default use on these results. A single reading per case and condition cannot establish causation.

| Condition | Answers | Complete paths | Grounded decision precision | Grounded decision recall | Early stops | Requests | Tokens | Journey p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Basic | 7/8 | 7/8 | 5/5 | 5/5 | 0 | 21 | 6,874 | 7.36 s |
| Basic + lesson | 6/8 | 6/8 | 4/4 | 4/5 | 1 | 19 | 7,120 | 6.72 s |
| Basic + skill | 7/8 | 7/8 | 5/5 | 5/5 | 0 | 21 | 8,365 | 6.65 s |
| Basic + skill + lesson | 7/8 | 7/8 | 5/5 | 5/5 | 0 | 21 | 9,434 | 6.73 s |

Grounded here means a correct yes or no with an exact quote from every required record. Precision uses all yes or no responses as denominator. Recall uses the five answerable cases. Confusing missing proof with a conflict affects the full score even when both withhold a verdict. With eight cases, p95 is the longest summed request time in each condition. No arm made an unsupported yes or no decision or opened more records than the reference required.

- **Aven K8.** Only **Basic + lesson** stopped at the conflicting description. The third record was a mill correction identifying the exact batch. This is a counterexample to treating an initial conflict as sufficient reason to stop. It does not falsify the observation that copied links provide weak corroboration.
- **Vela lot 14.** All four conditions described the conflict and chose `unknown`. The frozen reference required `conflict`, so each lost this case. The original scores stand.
- **Memory selection.** Tess matched the eight proposed destinations before and after the corrections. She initially associated two link failures, explicitly identified duplication as a possible disproof, then narrowed the surviving observation to one case and dropped the copy. She narrowed the returns policy to the harbour branch, retained the single access incident for system review and skipped cosmetic noise. The two calls each scored a batch of related events. These are not sixteen independent demonstrations. Tess was given possible destinations and asked to reconsider. This does not establish spontaneous detection, background learning, permission to share or improved later decisions.

The four conditions used 82 requests. The two observation reviews brought the total to 84 of 98 authorised Terra requests, 34,348 reported tokens, 175.35 seconds of summed request time and zero failed reads. No web tools, project data, release, customer memory writes or automatic retries. Timing is descriptive. No billing amount is inferred from token totals.

## Proposed scoring for a future study

The current protocol requires a single final choice. Vela shows why a future study should score three questions separately.

| Question | Vela lot 14 |
| --- | --- |
| Do the sources agree? | **Conflict.** The listing says steel in the description and aluminium in the materials table. Two copies repeat the steel claim. |
| What is established about the lot? | **Unknown.** None of the records identifies the buckle fitted to lot 14. |
| What should Tess do next? | **Withhold the material claim** and seek a specification tied to lot 14. |

This distinction also explains why the [Roastworks listing and batch](authority.md) needed separate questions. Aven shows why the next action depends on what evidence is still available. The proposed scoring would require a fresh reference set.

## Reproduction

Run the offline comparison from the checkout.

```sh
python3 -B -m assurance_lab --lessons
python3 -B -m unittest tests.test_lesson_transfer tests.test_evaluation_lab
```

The separate billable operator command `--lessons-openai ORG_ID` requires a new authorisation and refuses reuse of its existing local reservation journal. The [application](../assurance_lab/commerce/application/lessons.py) binds the panel, prompts, skills, model, lesson version and request inputs. The public replay verifies the entire saved recording before recomputing scores. Project and demo users cannot launch or inspect this study through the Lab.
