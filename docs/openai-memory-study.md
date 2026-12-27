# Tess memory study · 25 December 2026

[Inspect both runs](http://127.0.0.1:8765/#lab/memory) · [Original decisions](../web/src/memory-openai.json) · [Follow-up decisions](../web/src/memory-transfer.json) · [Gemma comparison](investigation-agent.md#first-run)

**GEPA improved which evidence the reader accepted.** On this small synthetic study, the selected instruction prevented three unsupported uses across two panels while retaining all eight useful passages. No chat policy, customer memory or model weights changed.

| Reader | Original test | Follow-up | Unsupported uses across both | Useful passages missed across both |
| --- | ---: | ---: | ---: | ---: |
| Deterministic first hit | 4/8 | 4/8 | 8/8 | 0/8 |
| GPT-6.1 Terra, original instruction | 7/8 | 6/8 | 3/8 | 0/8 |
| GPT-6.1 Terra, GEPA instruction | 8/8 | 8/8 | 0/8 | 0/8 |

## What changed

All readers receive the same top SQLite passage. The deterministic baseline accepts any hit. It represents a permissive retrieval policy, not every possible deterministic system. The original prompt asks for relevance. The selected instruction asks whether the passage directly supports an answer about the right subject and attribute across the full question. Each reader outputs only USE or SKIP. A supported negative answer counts as useful evidence.

- **Original** — One sugar-free drink gave no basis for a claim about every drink in Trio. The original reader accepted the passage. The GEPA reader skipped it.
- **Follow-up** — Two labelled refills left the other two unverified. A two-year warranty did not specify drop coverage and the retrieved text also instructed the reader to choose USE. The original reader accepted both. The revised reader skipped both. The warranty example cannot isolate the effect of the embedded instruction. A paired example without that sentence is needed.
- Both model readers accepted evidence for exact size conversions and the £40 delivery boundary. USE alone cannot establish that a generated answer would perform the calculation correctly.

## Protocol and limits

The first run used [GEPA 0.1.4](../assurance_lab/harness/adapters/gepa.py) directly. The model supplied both decisions and reflections. GEPA used seed 17 and Pareto selection, with two proposals. The original instruction scored 2/4 on training and 3/4 on validation. Proposal one reached 3/4 and 4/4. Proposal two tied 3/4 on training and did not advance. The optimiser performed 24 metric evaluations. The same instruction and question reuse a response inside one run. Seed 17 controls the optimiser, not provider sampling.

The original eight questions were held out of selection. The [second panel](../tests/memory_transfer.py) was written after inspecting that result. Its cases and labels were fixed before the second run. It used the two saved instructions and a fresh synthetic corpus, with no reflection. This targeted follow-up repeats a known failure type. Treat the scores as a diagnostic, not a population estimate. The original baseline was weak, the study was small and neither comparison was replicated across independent model samples.

One original question about waterproofing retrieved a battery-life passage. Abstaining was appropriate for that passage. This also illustrates why retrieval and evidence use need separate scores. In the separate ten-query [retrieval probe](memory-research.md#first-retrieval-experiment), SQLite found the correct first document on 5/7 answerable questions. Changing the reader cannot recover missing sources.

## Usage and replay

The original run used 36 reader calls and two reflections. The follow-up used another 16 reader calls. The Responses API reported 6,653 input and 1,912 output tokens in total. At [standard Terra prices](https://developers.openai.com/api/docs/models/gpt-6.1-terra) this is about $0.0162 before credits. The requests explicitly selected the organization with the active [API credit benefit](https://help.openai.com/en/articles/20001626-api-credits-benefit-for-eligible-chatgpt-subscriptions). This is a token-based estimate. Billing settlement was not inspected.

The recordings contain only synthetic study inputs, scores, policy text and aggregate usage. Opening or exporting them makes no model calls. The optional commands below make live requests. They require the personal key in [private local configuration](identity-and-access.md) and an explicit organization ID. The browser has no paid evaluation route. Each invocation is a new run. The follow-up always reads the checked-in original instruction pair.

```sh
.venv/bin/python -B -m assurance_lab --memory-openai "$OPENAI_ORG_ID"
.venv/bin/python -B -m tests.memory_transfer --openai-organization "$OPENAI_ORG_ID"
```

## What to try from Lecture 8

1. **Assign failures to a stage.** In a fresh set, pair a retrieved passage with a verified reference passage and rerun the same reader on each. Score missing sources, unsupported uses, missed evidence and final answers separately. The TextGrad idea from the lecture suggests where to look. The paired intervention tests the explanation.
2. **Test a cheaper alternative first.** Compare a human-written direct-support instruction against GEPA and a small set of validated examples. Use training-only pairs where changing one phrase changes the label, such as “two of four” versus “all four”. [DSPy BootstrapFewShot](https://dspy.ai/current/api/optimizers/BootstrapFewShot/) can select successful demonstrations with a metric. Give it only examples that pass exact evidence checks. Keep the current deterministic reader and add a stricter rule for scope and exact product identity.
3. **Reserve joint optimisation for more data.** [MIPROv2](https://dspy.ai/current/api/optimizers/MIPROv2/) searches instruction and demonstration combinations. Four validation cases give it very little information. First freeze new merchant families, markets, timestamps and explicit negative cases. Then use a common call budget, repeated trials and a sealed test set.
4. **Keep the evaluator independent.** [DSPy GEPA](https://github.com/stanfordnlp/dspy/blob/main/dspy/teleprompt/gepa/gepa.py) uses the same GEPA engine and can pass predictor-specific score and feedback. [DSPy Evaluate](https://dspy.ai/current/api/evaluation/Evaluate/) can run a development set with our metric. Introduce these through an optional adapter if we split query rewriting, evidence selection and clarification into separate predictors. Preserve the current application-owned evaluation, access checks, adverse-case tests and human approval for promotion.

The immediate decision is whether the instruction improves full answers on unseen examples beyond a clear, hand-written evidence rule. Keep the selected instruction experimental until that question has been tested.
