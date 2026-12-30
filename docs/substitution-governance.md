# Which rules and skills still help Tess?

[Operator comparison](http://127.0.0.1:8765/#lab/substitutions) · [Original claim study](hybrid-claim-validator.md) · [Decision policy](../assurance_lab/governance/domain.py) · [Tests](../tests/test_substitutions.py)

## Standing engineering rule

Every deterministic shortcut and every additional reasoning instruction must periodically justify its continued existence. Revisit it when the model, skill or routing changes or when an incident challenges its assumptions. Keep the host safeguards below in every comparison. Use the [repository engineering skill](../.agents/skills/evaluate-tess-changes/SKILL.md) for the workflow.

The [fresh merchant evaluation](merchant-transfer.md) tested the narrower shortcut twice. It corrected three false alerts but increased uncertain reads. Release stays on hold.

## Decision on the first replay

**Keep project uploads offline. Test a narrower price rule and the short prompt on fresh cases.** The purpose of a shortcut is to avoid a model call when the host can reliably settle the question. A cheaper route can still be the wrong route for a shopper.

These are 56 paired examples from the [frozen Terra recording](../web/src/claim-hybrid.json). The data comprises 32 constructed price comparisons for eight real products and 24 fictional cases. Each model-assisted route below uses the same short prompt. Calls and tokens are estimates from the readings the route would use.

| Route | False alerts | Missed reviews | Calls | Tokens | Decision |
| --- | ---: | ---: | ---: | ---: | --- |
| Original hybrid | 1 | 0 | 30 | 6,847 | Comparison baseline |
| Narrow the changed-price rule | 0 | 0 | 40 | 9,233 | Retest |
| Delegate all apparent changes in value | 0 | 0 | 48 | 11,122 | Retest as a simpler alternative |
| Delegate all retained values | 1 | 0 | 38 | 8,736 | Keep the retained-value shortcut |
| Read everything | 0 | 0 | 56 | 13,011 | Quality reference |

The narrower rule fixed case 45. The revised note described a £15 torch in pence and priced a spare battery at £3. For a single price, the experimental router temporarily substitutes the old amount into the revised sentence and applies the existing same-product and same-terms check. Only a simple restatement passes. Otherwise it asks the model. This check never edits the stored note or the evidence sent to the model. It delegated ten additional cases, including both torch examples. Removing the shortcut altogether delegated eighteen more than the original hybrid. Both choices corrected the same one error. This panel has no independent evidence about the value of the pack-size shortcut.

Removing the extra compare-claim 0.1.0 instructions corrected case 43, where a brewer and its Mini variant were confused. With every case read, the short prompt used 6,312 fewer tokens. This is a candidate for a repeat test. The separate assess-passage 1.0.0 reader has a different task and its [release state](skill-lifecycle.md) is unaffected.

## How to evaluate an upgrade

1. **Fix the task and reference.** Pin the evidence and label digest, model ID, skill version and body digest, short prompt, schema, tool and baseline rule version. The reference recording has an independent digest. Historical replay uses its recorded identity even when the active model changes.
2. **Change one component.** A new model keeps the skill fixed. A revised skill keeps the model fixed and needs both a new version and a new body digest. Changing the task definition, both components at once, or only the version requires a different experiment. A model comparison covers five routes with both prompt variants. A skill revision compares the five routes that actually use it.
3. **Repeat the removal tests per recording.** Measure dropping the extra skill in five routes. With each prompt, narrow or remove the changed-value shortcut and separately remove the retained-value shortcut. The original hybrid always consults the model when an eligible single claim has a missing quote or changed context. Each replay uses the [same routing function](../assurance_lab/commerce/domain/hybrid.py) as the hybrid validator.
4. **Inspect decisions and workload together.** Compare corrected and newly wrong case IDs, extra or avoided calls, failures, uncertain reads, review precision and recall, token usage and call p95. The same claim may be correct with both prompts but wrong because the route skipped it. Compare the full reads too. Hybrid timings describe selected calls, excluding local processing and queue time.
5. **Decide what merits another test.** Hold when a needed review is missed, any previously correct priority regresses, either approach has failed reads, uncertainty grows or candidate p95 exceeds six seconds. Otherwise require at least one corrected priority or 10% fewer tokens. These last two numerical limits reuse the passage pilot values as provisional screening criteria. Tokens are a workload measure and cannot establish financial savings across models.
6. **Keep release separate.** Retest means gather fresh evidence. Every substitution on this public panel has release status Hold. The [governance service](../assurance_lab/governance/application.py) returns a study ID and reasons. It cannot modify the skill journal, change a model default, dismiss a reminder or approve a release. Before adopting a change, use independent, dated cases including unchanged numbers with altered terms, changed numbers for unrelated products, variant ambiguity, omitted evidence and non-price claims. Repeat the reads, audit skipped calls and agree risk and expense limits. Automatic qualification on a fresh substitution panel is still future work.

## Which deterministic checks stay fixed?

| Type | Treatment |
| --- | --- |
| Tenant and role, feature access, spending authority and approval | Always enforced by the host |
| Eligible source revisions, exact citation checks, product and market scope | Always required before a claim is eligible |
| Missing or unresolved bindings and multiple claims | No model delegation in this comparison |
| Structured output, quote anchoring, failure fallback and audit trail | Always checked across model and skill versions |
| Priority from a retained value or apparent price change | Eligible for the specific tests above |

Retire duplicate implementations first. The earlier custom calculation for ignoring the changed-value shortcut now calls the common routing policy. Keep the original policy as a reproducible control. The new scoped comparison is experimental and does not change client reminders. No automatic cleanup process can remove a safeguard.

## Reproduce and compare

Run from the repository root. These commands use the saved public evidence offline.

```sh
python3 -B -m assurance_lab --substitutions
python3 -B -m unittest tests.test_substitutions tests.test_hybrid
```

The operator can compare a complete candidate JSON recording or include it when starting an operator workspace. The visitor demo and remote API cannot select a file. Imported reports are checked for binding changes, order, completeness, usage and anchored quotes. Each call must contain exactly the scheduled request fields, input and output token counts, elapsed milliseconds and result.

Individual calls can match. If every result and measurement for a compared prompt matches the control, the import is rejected. A model comparison checks both prompts separately. A skill revision may reuse the minimal prompt control because only the skill prompt is paired. An import is self-reported and cannot prove who served the model.

```sh
python3 -B -m assurance_lab --substitution-replay .local/challenger.json
python3 -B -m assurance_lab --workspace --challenger .local/challenger.json
```

**Optional paid operation.** Only use the following command for an explicitly funded trial. Choose a compatible OpenAI model that returns its exact requested model ID. For a skill revision, keep the original model ID and first package the reviewed version of compare-claim. The command records both prompts on the fixed panel, up to 112 requests. It uses the existing personal configuration and writes reservations to a separate local journal per binding. A failed or interrupted run requires inspection. There are no automatic retries. The CLI emits the completed recording on standard output.

```sh
python3 -B -m assurance_lab --substitution-openai ORG_ID MODEL_ID > .local/challenger.json
```

Choose a fresh destination for each recording. In the default Lab only Terra is measured. The automated tests exercise model replacement and skill revision with simulated recordings. Neither is evidence of an actual upgrade.
