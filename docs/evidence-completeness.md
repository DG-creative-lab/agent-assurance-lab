# Where should Tess improve?

[Interactive cycle](http://127.0.0.1:8765/#lab/cycle) · [Explore each decision](http://127.0.0.1:8765/#lab/completeness) · [Study results](../web/src/merchant-completeness.json) · [Tests](../tests/test_evidence_completeness.py)

![The six stages of the operator-led pilot and the proposed learning cycle](skill-cycle.svg)

**Keep the current reader and investigation policy.** A shorter investigation used fewer tokens, but it also removed a human review in every repetition of the availability case. Whether this helped the shopper still needs adjudication.

## What runs today

A project investigation uses [scoped retrieval and stopping rules](evidence-sufficiency.md). A [reading skill](independent-reader.md) guides the model on one passage at a time. Code checks that a decisive quote occurs in that passage. A separate policy chooses the next action. A human operator connects recorded failures to the following studies.

- The [reader comparison](skill-lifecycle.md) starts from a known failure. Manual and GEPA proposals compete on development examples. A single frozen challenger faces the incumbent on paired holdout examples. Quality, resource and regression checks can veto it. An eligible trial still requires local operator approval. The last candidate tied on 12 fictional holdout examples and used more tokens. Version 1.0.0 remains packaged.
- [Challenge cases](reader-challenges.md) test sensitivity to changes in meaning. [Repeatability](merchant-repeatability.md) measures changes on identical input. Two independent reviews and a third decision can establish human reference labels offline. Merchant decisions remain pending.
- This [offline evaluation](../assurance_lab/commerce/application/completeness.py) checks which claim-specific details reached the reader, then inspects the final action and its supporting quotes. It never changes a project, trains the reader, spends provider credits or activates a revision.

## Where to intervene

The proposed cycle routes a failure to the earliest step that could explain it. These are testable hypotheses. The pilot does not autonomously select or deploy repairs.

| Signal | Change to test first | What would distinguish it from a reader error? |
| --- | --- | --- |
| Stock status absent from saved material | Acquisition tool or capture format | Capture the variant and time beside price and stock. Check whether an eligible source now contains the fact. |
| Detail saved but absent from the reader input | Retrieval, ranking or memory compaction | Replay the identical snapshot and reader. Compare the returned spans and measure omissions after compaction. |
| “Classic” and “Original” treated as interchangeable, or 60 assumed to be a capsule count | Product knowledge and evidence requirements | Obtain an attributable definition or unit for the exact product. Repeat with and without that definition. Ask the shopper only for context they own. |
| All required details present but inconsistent within the source | Conflict and escalation policy | Preserve the competing statements. Test that the system withholds a conclusion until a reviewer or authoritative correction resolves them. |
| Same complete evidence produces unstable or adjudicated wrong readings | Reading skill, then model or inference settings in a separate study | Keep evidence and interpretations fixed. Compare one change at a time across repeated reads and untouched merchants. GEPA can propose text. |
| Correct detail appears in the passage but disappears from the quote | Excerpt selection and quote validation | Check whether the quote preserves scope, negation and exceptions. Measure quote adequacy independently of the verdict. |
| Human reviewers disagree | Rubric, terminology or case design | Keep the original votes. Record a third judgement or unresolved status, version any correction and score it separately. |
| Offline gains fail to improve shopper outcomes | Sampling, release criteria or the intervention itself | Roll back harm, collect fresh observations and revise the next protocol. Never lower a threshold to pass a completed run. |

**Proposed operating rule.** Before making a claim, identify the minimum facts needed to resolve it. If a required fact is absent, search approved sources within budget, ask the relevant person or abstain. If applicable statements conflict, retain both and escalate. Use independent human decisions to evaluate errors. Optimise cost only among alternatives meeting the agreed quality and latency constraints. Keep authorisation, project scope, evidence provenance, budget enforcement, independent evaluation and rollback outside the optimiser’s authority.

## What the replay measures

The input is the frozen [merchant panel](../web/src/merchant-repeats.json) and its [64 recorded Terra calls](../web/src/merchant-repeat-run.json). The comparison uses six claims with a short and extended note each, across four recorded rounds. The other four inputs are shown separately. For this experiment each new pair is treated as two excerpts from a single dated source. The short excerpt was constructed to omit evidence. These summaries cannot establish live stock or current terms.

| Selection | All required details present | Decisive with missing details | Human review | Reads | Recorded tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Only short note available | 0/24 | 8/24 | 0/24 | 24 | 8,922 |
| Both notes available, current policy | 24/24 | 0/24 | 8/24 | 48 | 19,016 |
| Experimental removal of repeated text | 24/24 | 0/24 | 4/24 | 24 | 10,094 |

The last two rows use the same available evidence. The first row tests loss of context. Each row reuses the same recorded calls where applicable. Tokens are a replay cost estimate. There were no new API requests. Four repetitions per claim do not create four independent merchant examples.

**Availability.** For Lost Sheep, the short note includes price and a cart button. The extended note adds an unavailable status. In all four rounds the recorded reads disagreed. The existing two-passage policy asked for review. The experimental policy used only the extended read and contradicted the availability claim. This is a change of decision as well as a saving.

**Conflicting evidence.** For Roastworks, reading both the sugarcane and Swiss Water descriptions completed the checklist. The full passage remained internally inconsistent. Both strategies with the full text requested review in all four rounds.

**Excerpt adequacy.** In round one of the Nespresso case, the recorded quote included the separate-code rule but omitted the Royal Mail route. Both strategies using this same read flag the same excerpt once. A reviewer should judge whether it needs the surrounding sentence.

**Earlier splits.** The old units and machine-name notes lack the explicit definitions required by this conservative checklist. Both produced split verdicts. The two controls contain the required details. This association cannot show what caused the splits.

## Method and limits

The [checklists](../assurance_lab/commerce/domain/completeness.py) are retrospective engineering choices, written after reading these examples. Exact spans make missing details reproducible within the frozen notes. They cannot score arbitrary paraphrases or discover new requirements. A complete checklist only establishes that the specified evidence reached the reader. Correctness, authority, currency and consistency are separate questions.

The replay verifies the frozen corpus, recording digest, reader binding, requests, reason codes and quotes. It constructs scoped records on the capture date and passes them through the existing planner and investigation loop. When both notes are available, fixture IDs order the short note first. Each read must match all five input fields and the original round. Only read passages count. A decisive action with complete context also receives an excerpt check against quotes for that action.

The offline alternative applies only to a scoped two-passage plan with no overflow. It requires identical normalised page identity, citation status, capture and review dates, and a full short-text prefix followed by a space. Otherwise it leaves the plan untouched. A shared date alone cannot establish common snapshot identity. Before considering deployment, require reliable snapshot lineage and test cropped exceptions, dynamic inventory, variant switches and independent sources on unseen merchants. Predeclare the required facts and resolve human labels before comparing decisions.

```sh
python3 -B -m assurance_lab --evidence-completeness
python3 -B -m unittest tests.test_evidence_completeness
```

The CLI emits the full offline result. The behavioural test compares that result to the bundled lab data. These published examples remain regression material and cannot qualify a release.
