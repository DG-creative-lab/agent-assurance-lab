# Retrieval and evidence selection · 25 December 2026

[Explore the recorded study](http://127.0.0.1:8765/#lab/retrieval) · [Question panel](../tests/retrieval_cases.py) · [Decisions](../web/src/retrieval-run.json) · [Follow-up](../web/src/retrieval-probe.json)

## Can Tess find the passage and tell when it answers the question?

Four fictional collections contain 33 short passages. We labelled one adequate source for each of 16 questions and required abstention for eight others. These are new diagnostic examples designed alongside the vocabulary. They are neither a blind merchant benchmark nor an estimate of real shopper outcomes.

Search uses the same project-scoped SQLite adapter as Find context, limited to three sources and 220 characters per excerpt. All fixture passages fit. Literal search found the labelled source first on 13/16 and in the top three on 14/16. With a small [English vocabulary](../assurance_lab/commerce/domain/vocabulary.py), these became 15/16 and 16/16. Both retrieved candidates on all eight unsupported questions. The earlier [development probe](memory-research.md#first-retrieval-experiment) improved from 5/7 to 7/7 first hits, with no change to empty results on unsupported queries (1/3).

| Strategy | Correct decisions | Absent source | Overlooked source | Wrong selections |
| --- | ---: | ---: | ---: | ---: |
| Literal, accept first hit | 13/24 | 2 | 1 | 11 |
| Expanded, term coverage | 10/24 | 0 | 10 | 5 |
| Literal, frozen GEPA | 21/24 | 2 | 1 | 0 |
| Expanded, frozen GEPA | 22/24 | 0 | 2 | 0 |
| Expanded, hand-written instruction | 23/24 | 0 | 1 | 0 |
| Expanded, hand-written instruction + four labelled examples | 23/24 | 0 | 1 | 0 |

A wrong selection can also be a search or reader miss. Skipping is correct when no complete source exists. A passage that establishes a negative answer is useful. The coverage control chooses the highest fraction of distinct query keywords found in the passage, breaking ties by rank, and skips below 50%. The reader gets the question and numbered passages in rank order. The evaluator holds the source IDs and labels separately. The reader never sees project data, gold labels, search scores or a previous answer. Ranking can still influence the reader.

The model was GPT-6.1 Terra with low reasoning effort. We reused the [previous GEPA instruction](openai-memory-study.md) without retraining, and used four separate training examples for the few-shot arm. All model conditions share an instruction wrapper for numbered passage selection. Identical requests share a response, so the two GEPA conditions are paired and dependent. One observation per input cannot establish that the hand-written rule is superior. None of these policies was promoted to project chat.

## Why question scope matters

“Return” found a refunds policy via expansion. “Repair” found a tent servicing note. Every model strategy skipped that note. The question omitted the product, and servicing might exclude repairs. Keep the original score for reproducibility and flag this label for independent review before training. The Irish shipping fee also exposed context sensitivity.

We held the expanded candidate list fixed and changed the question, the available passages, or both in a [post-hoc check](../tests/retrieval_probe.py). The GEPA reader accepted the Irish fee when given the reference alone or the merchant in the question. It skipped the tent note throughout. The manual reader accepted it only with the clarified question and the full list. Single observations cannot separate model variation from a true context effect. The next evaluation should distinguish insufficient evidence from ambiguous requests and score an explicit clarification action.

## What we adapted from the supplied Greptile lesson

- **Independent validation.** Give the reader the original requirement and evidence. Evaluate the selected passage independently. This is separation of inputs and scoring, not a claim that errors from one model are statistically independent.
- **Project knowledge.** Store explicit usefulness judgments separately from factual claims. They change review order inside the current top three only. They cannot resurrect a missing source, change an entitlement or train a global reader. See the [storage decision](decisions/0003-project-memory.md).
- **Integrity and reuse.** [Replay](../tests/review_replay.py) injected scripted ratings into four disposable projects. All 64 passage judgments appeared again after restarting. Adding an unrelated file left 63 visible because the ranked set changed. Replacing a file on disk now blocks retrieval in all four projects. Restoring the original bytes recovers all 63 visible ratings. The earlier pilot let replacement text through with the rating removed. The [versioned manifest](decisions/0003-project-memory.md#local-history-and-integrity) rejects the entire damaged snapshot. This measures reuse and integrity. Reviewer time and inference costs were not measured.
- **Limits.** A stale judgment can remain stored and become visible again if identical dependencies return. New conflicting documents do not automatically invalidate a still-matching rating. A reviewer must compare them. The local analyst is shared on this machine. Hosted use needs attributable review history, revocation, conflict policy and retention controls.

## Reproduce

The first three commands are offline. The last two are optional live runs billed to the specified organization. The second live command reuses the checked-in original observations.

```sh
make check-memory PYTHON=.venv/bin/python
.venv/bin/python -B -m tests.retrieval_eval
.venv/bin/python -B -m tests.review_replay
.venv/bin/python -B -m tests.retrieval_eval --openai-organization "$OPENAI_ORG_ID"
.venv/bin/python -B -m tests.retrieval_probe --openai-organization "$OPENAI_ORG_ID"
```

The recorded run used 77 unique study calls and 12 follow-up calls, 19,321 input tokens and 3,549 output tokens. Running both commands again is a new experiment and can consume additional credits. Viewing and exporting snapshots in the browser is offline with respect to model providers.
