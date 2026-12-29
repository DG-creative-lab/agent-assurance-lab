# How to tell what improved

[System map](learning-system.md) · [Knowledge lifecycle](knowledge-contracts.md) · [Recorded validation study](validation.md) · [Phase gates](roadmap.md)

**Phase 0 design.** A run needs enough lineage to distinguish a new observation, a knowledge revision, a change to how Tess works and a change to the scoring rule. The existing [shortlist protocol](../assurance_lab/experiments/README.md) already pins evidence and evaluators. The local project checker records narrower dependencies. The complete manifest below remains a target.

## Freeze the comparison

Treat the world as partially observable. Pin a sample of observations and how it was obtained. An environment identifier represents recorded conditions only. A query rerun against a live platform is a new observation.

| Manifest component | Pin before comparison |
| --- | --- |
| Run and authority | Tenant, project, investigation, study, assigned trial, attempt, actor, purpose, approval, budget and timestamps |
| Observation sample O | Source revisions, capture channel and date, session conditions, market, mission, assigned population, sampling version, collection failures and known gaps |
| Knowledge K | As-of cutoff, effective date, ecosystem and business revisions, mappings, beliefs, client policies, evidence corpus and eligibility rules |
| Operational harness H | Code and configuration, model requested and served when exposed, prompts, tool contracts, retrieval and compaction versions, context manifest, validator, time and cost limits |
| Evaluation E | Independent protocol, label revision, split, metrics, thresholds, exclusions, selection method, owner, approval and rollback criteria |
| Trace and outcome | Retrieved IDs and order, material omissions, tool attempts and receipts, action or abstention, evidence, predictions, intervention state, follow-up outcomes, latency and usage |

Pin identifiers and permitted references. Keep secrets and unnecessary private material out of traces. Mark unknown versions explicitly. Replays must recheck access. If an input is unavailable, report the missing dependency. Never silently use a newer source.

## Separate learning processes

| Question | Change | Hold fixed | Readout |
| --- | --- | --- | --- |
| Has knowledge improved? | K0 → K1 | O, H, E and the task | Corrected claims and predictions on independent outcomes, new errors and remaining uncertainty |
| Has the harness improved? | H0 → H1 | O, K, E, permissions and comparable resources | Paired task quality, harmful errors, p95 latency and cost |
| Has commerce improved? | Approved merchant intervention | Matched missions, collection protocol, eligibility and scoring. Observe fresh outcomes in treatment and control. | Incremental suitable recommendations, handoffs and direct outcomes. Include unsuitable endorsements. |
| Has the observed population shifted? | O0 → O1 | K, H, E and sampling design where possible | Report changes in coverage and case mix before interpreting performance |
| Has the evaluator changed? | E0 → E1 | Same recorded outputs and sample | Rescore both arms. Preserve both scores and investigate disagreements. |

For a diagnostic replay, run **K0/H0, K1/H0, K0/H1 and K1/H1** on the same eligible observations. Compare each change against the corresponding fixed counterpart. The difference between the two harness gains measures interaction with knowledge. Repeat on a second compatible sample to check stability. If a new tool unlocks unseen evidence, report its coverage gain separately from reasoning on common inputs. Never use later outcomes to construct an earlier prediction. Label retrospective corrections as such.

## Independent task metrics

For each task predeclare the evaluation unit, reference set and matching rule. Precision divides correct emitted positives by all emitted positives. Recall divides matched reference positives by all eligible reference positives. Match one to one. An empty denominator is undefined. A missing reference set makes recall unknown.

| Task | Positive unit | Independent reference |
| --- | --- | --- |
| Retrieval | Retrieved supporting passage at a declared rank cutoff | Adjudicated relevant passages in a fixed corpus |
| Extraction | Correct entity, property, value, unit, scope and date | Annotated facts in eligible evidence |
| Opportunity discovery | Actionable opportunity for a mission and offer | Independently enumerated opportunities on a bounded panel |
| Validation | Flagged defect with correct scope and failure type | Reviewed defects including planted errors and clean controls |
| Prediction | Prespecified beneficial change for a stated outcome window | Independently tested eligible interventions, with untreated or unresolved cases disclosed |

Report unsupported endorsements, helpful exclusions, abstentions, needless questions, correct clarification and resolution after asking separately. Show assigned, observed, adjudicated and unresolved counts by merchant, source, market, risk and time. Include failed attempts and retries in cost and elapsed time. Use assigned trials for denominators. Report the measurement boundary for latency. Distinguish total elapsed time from active computation and waiting for the user. Include uncertainty and repeated samples before generalising.

## Release rule for adaptations

The [assess-passage comparison](skill-lifecycle.md) implements a first local example with synthetic references, bounded optimisation and explicit operator review. The [reader challenge study](reader-challenges.md) measures whether the same reader responds to decisive details and ignores distractions. The [merchant repeatability study](merchant-repeatability.md) separates agreement across reads from human adjudication. The [completeness replay](evidence-completeness.md) tests evidence loss and the effect of skipping repeated text. Independent field decisions remain open.

1. Enforce access, source provenance, business restrictions, truthful representation and shopper safety independently of the optimisation objective. Withhold unsupported claims. Reject a change that violates a hard constraint.
2. Set task-specific precision and recall floors, latency ceilings and a minimum coverage requirement before selection. Among feasible candidates minimise expected inference, tool, retrieval, review and interruption cost per resolved mission. Report unresolved missions and net new harm. If none qualify, retain the incumbent. The [validation lab limits](validation.md) are exploratory defaults for one decision task.
3. Give the validator the requirement and eligible evidence. Exclude the investigator's rationale and hidden labels. Shared models can make correlated errors. Use independent adjudication and counterexamples, including correct exclusions and near-miss variants.
4. Split by source family, merchant, time or mission to prevent leakage. Fit on development only. Evaluate the frozen winner on untouched cases. A failure used to design the next candidate becomes development material. Never use a complaint queue as a representative sample.
5. An independent release owner checks regression results, limits and a fallback version. Deploy within a defined scope only after approval. Monitor drift and restore the prior configuration on a breached gate. Preserve both the failed candidate and the release decision.

The project memory replay counts matches a hypothetical blanket rule would break on existing analyst labels. It has no independent holdout. The [recorded lab](http://127.0.0.1:8765/#lab/validation) compares prompts and policies on fictional cases. Neither path deploys a policy or demonstrates merchant lift.
