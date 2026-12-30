# How much judgement should Tess delegate?

[Open Rules and Terra](http://127.0.0.1:8765/#lab/sources) · [Routing policy](../assurance_lab/commerce/domain/hybrid.py) · [Validator](../assurance_lab/commerce/application/hybrid.py) · [Candidate skill](../assurance_lab/commerce/skills/compare-claim/SKILL.md) · [Recording](../web/src/claim-hybrid.json)

**30 December 2026 · Evaluation only.** Keep the short-prompt model as the reference for quality. Test the short-prompt hybrid as a lower-cost candidate. Keep the extra procedure experimental. Real project uploads still run offline and every reminder remains visible.

## Decide what belongs in code

| Layer | Responsibility | What a model upgrade should trigger |
| --- | --- | --- |
| Host policy | Enforce tenant and project scope, actor authority, access to exact revisions, approved funding, maximum calls and append-only history. Keep possible URL matches out of claim validation. | Repeat invariants for every provider. Capability increases confer no additional authority. |
| Tools | Retrieve an allowed snapshot, parse a decimal, compare quantities with known units, validate a structured result and verify a quote occurs in the new text. | Keep verifiable operations available. Test the tool contract independently of the prompt. |
| Routing | Decide whether a deterministic comparison is sufficient or the model should read the context. | Treat each shortcut as a hypothesis. Measure mistakes among bypassed calls as well as those delegated. |
| Model and optional skill | Interpret what the price belongs to, which exclusion applies and whether the new evidence still supports this particular claim. | Start with the shortest clear task. Add a versioned procedure only where it improves outcomes on fresh examples. Try removing it again after an upgrade. |
| Evaluation and governance | Define relevance and costs, withhold reference labels, audit mistakes, approve releases and roll back. | Compare the old and new models with the same inputs, both with and without the skill, before changing any release. |

An exact quotation establishes that words occur in a source. Deciding whether those words support the claim still requires judgement. Likewise the numeric comparison £3 ≠ £15 is straightforward. Deciding whether the £3 refers to the torch or its battery is the hard part.

## Experiment

The [price study](claim-holdout.md) contributes 32 constructed revisions from eight public products. Twelve [fictional pairs](../web/src/claim-contrasts.json) contribute 24 new cases covering membership, quantity, subscription, variants, delivery, compatibility, unrelated amounts, lost evidence, timing, corrections, embedded commands and cancellation. Each pair contains a harmless edit and a change or gap requiring attention. The resulting 28 Review and 28 Watch labels describe the priority a reviewer should see. They are author judgements. No independent human adjudication was performed.

We fixed the panel digest, schedule and [two instructions](../assurance_lab/commerce/application/hybrid.py) before running Terra. Each example models one previously supported claim with an exact citation and a prior passage equal to the claim. We replay the existing claim policy on that binding. Both model conditions see the same five fields in a fresh context — product, market, claim, previous note and revised note. The host withholds the expected label, rule decision, case ID, family and other reads. We balance call order across pairs. The short prompt defines the task, uncertainty, untrusted input and output contract. The other condition appends compare-claim 0.1.0. The existing assess-passage reader is unchanged.

The model returns same, changed or uncertain. A decisive result requires an exact, nonempty excerpt from the revised note. Only validated same can suggest Watch. Uncertainty and invalid answers stay in Review. A provider interruption or missing usage stops the paid study without retry. A missing, unresolved or multi-claim binding cannot initiate a hybrid call. The primary hybrid delegates a missing or reworded quote and a retained quote with changed context. It keeps the existing priority on apparent value changes and retained values.

## Results

| Approach | Review precision | Recall | False alerts | Misses | Calls | Input + output tokens | Call p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rules | 58.3% | 100% | 20 | 0 | 0 | 0 | — |
| Terra, short prompt | 100% | 100% | 0 | 0 | 56 | 13,011 | 1.916 s |
| Terra, with skill | 96.6% | 100% | 1 | 0 | 56 | 19,323 | 2.613 s |
| Hybrid, short prompt | 96.6% | 100% | 1 | 0 | 30 | 6,847 | 1.673 s |
| Hybrid, with skill | 93.3% | 100% | 2 | 0 | 30 | 10,278 | 2.734 s |

The two full Terra conditions used 112 real requests, 28,272 input tokens and 4,062 output tokens. Both hybrids reuse those model results on the 30 cases their router selects. Their counts and token totals estimate what each would use independently. Token counts are a cost proxy. Nearest-rank p95 covers measured model calls only. Differences in one run do not establish a latency advantage. Each model condition recorded one uncertain case and zero failed reads. Both routed the missing waterproofing evidence to Review. Recall measures appropriate escalation, including that abstention.

On the public price examples all four model-assisted approaches chose the expected priority 32 times. The hybrid needed eight reads for those cases. All differences between model approaches occurred on fictional evidence.

### Two failure modes

- **Firth filter, case 43.** The update confirms A2 and A3 compatibility and excludes A3 Mini. The short prompt retained the claim. With the skill, Terra reported a change. This one paired observation cannot distinguish a systematic instruction effect from model variation.
- **Glen torch, case 45.** The claim says £15. The update says 1500 pence for the torch and £3 for a spare battery. Both Terra reads recognised the equivalent price. The rule extracted the battery price and the hybrid never consulted Terra. An apparent number change can be a mistake about which item is being measured.

After inspecting Glen we replayed a variant delegating every apparent value change as well. It matched all 56 labels using 48 short-prompt reads and 11,122 tokens. This removes one false alert at the cost of 18 extra reads on this panel. The result is exploratory. It cannot qualify the revised route for release.

The [substitution replay](substitution-governance.md) now also tests a narrower version of that shortcut. It matches the same 56 priorities with 40 calls. Both alternatives were designed after seeing the torch example.

## What would justify a change?

A perfect score on a repeated template gives little information about unseen failure modes. Keep these cases for regression. Collect dated edits with independent labels, including cases with unchanged digits and new restrictions, multiple prices, combinations of claims, conflicting sources and edits unrelated to the decision. Sample cases the router would skip. Measure harmful Watch decisions, unnecessary reviews, failures, uncertainty, human time, latency and spend by slice. Agree acceptable risk and interruption costs with the operator before selecting a threshold.

Use the least expensive approach that meets the agreed quality and latency constraints. Repeat the reads and compare decisions per product family. Require evidence that the skill or shortcut helps enough to justify keeping it. Keep fallback behaviour, instructions, model, routing policy and release decisions separately versioned. A new model may retire a skill without changing any permission or evidence requirement.

## Reproduce

Run `python3 -B -m assurance_lab --hybrid-replay` and `python3 -B -m unittest tests.test_hybrid` offline. The [scorer](../assurance_lab/commerce/domain/hybrid_study.py) checks the frozen corpus. The host pins the complete public recording including its historical model and skill binding. Replay checks pair order, positive usage and quotes. The app serves the comparison only through the authorised operator recording route.

The separate `--hybrid-openai ORG_ID` command is billable. It uses the private personal configuration, reserves each request before transmission, and refuses a second start in the same local journal. The 112-call study has already finished. No project history, customer files, search provider, release or acknowledgement enters the live study.
