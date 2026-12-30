---
name: evaluate-tess-changes
description: Evaluate adding, simplifying or retiring a Tess decision rule, model or reasoning instruction. Use for behaviour changes, model upgrades and regression reviews in Agent Assurance Lab.
---

# Evaluate a Tess decision change

Start with the shopper or reviewer harm. Identify the decision, its inputs, the measured failure and what would overturn the proposed fix. If the change only affects presentation, run the relevant UI checks and skip the model study.

## Protect the boundary

Trace from the use case through the domain decision and adapter. Keep authorisation, evidence eligibility, exact citation checks, budgets, approvals, output validation, failure handling and the audit trail under host control. Test these invariants on every path, including model skips. A missing permission or unsupported source cannot be repaired with a prompt.

For a replaceable heuristic, state when the model is bypassed. For an instruction, state what error it should prevent. Prefer removing duplicate logic and reusing the operating path for replay. Preserve the old behaviour as a control.

## Make the comparison fair

- Freeze the scope, labelled inputs, split, model ID, prompt and schema fingerprints, rule versions and decision criteria before examining outcomes. Hold related offers together. Keep development examples out of the fresh panel.
- Compare one change at a time with the incumbent and the simplest useful control. For a routing change, reuse each identical read and audit cases the rule skips. For an instruction change, rerun the affected prompt with the model held fixed.
- Keep labels and route decisions out of model inputs. Record label origin, disagreements, omissions and failures. AI agreement cannot establish human adjudication. Count repeated reads separately from cases and offers.
- Use the [governance criteria](../../../docs/substitution-governance.md). Report case IDs for corrections, regressions and flips, missed reviews, false alerts, precision, recall, uncertain or failed reads, requests, tokens and latency. Distinguish projected workload from billed calls. Document any metric you cannot measure.

## Reproduce and decide

For claim triage, run these offline from the checkout root with the project Python interpreter.

```sh
python3 -B -m assurance_lab --substitutions
python3 -B -m assurance_lab --merchant-transfer
python3 -B -m unittest tests.test_substitutions tests.test_merchant_transfer tests.test_hybrid tests.test_architecture
```

For another task, select its own replay and acceptance tests from the [inventory](../../../README.md). An old recording cannot measure a new model. Report missing evidence if no compatible recording exists. Live work needs an authorised provider, data scope and budget. Never send private fixtures by default.

Record a recommendation to keep, simplify, retire or collect evidence, with the limiting cases. A public replay can justify further testing. Production changes need separate qualification, approval and rollback under the [release process](../../../docs/skill-lifecycle.md).
