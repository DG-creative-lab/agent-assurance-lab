# Engineering Tess

## Architecture and access

Before adding a setting, study, prompt or dataset, follow [decision 0006](docs/decisions/0006-configuration-ownership.md) and the [ownership inventory](docs/configuration-inventory.md). Name the owning module, scope, storage, revision and rollback path. Reuse a reviewed strategy for new data. Keep safety checks and executable behaviour in reviewed code. Avoid adding new hardcoded runtime settings or study fingerprints.

Use consumer-owned ports for dependencies. Only the owning module's adapters write its tables and objects. Wire implementations in bootstrap. Keep frontend paths, deployment credentials and mutable defaults out of domain decisions.

Use the [brand access matrix](docs/decisions/0007-tenant-access.md) when designing hosted features. Test the same person in two brands with colliding project IDs, including a denied operation and a permission change. A stored revision never grants present access. Distinguish planned controls from those the pilot actually enforces.

Before review, use the [configuration checklist](docs/decisions/0006-configuration-ownership.md#review-checklist).

## Decision quality

Every deterministic shortcut and every additional reasoning instruction must periodically justify its continued existence. Recheck on a model, skill or routing change, and when an observed failure challenges an assumption. Compare against removing or simplifying the component. Preserve a reproducible control and report what happens to shoppers, reviewers and workload.

The host always enforces access, evidence scope, provenance, spending, approvals, output validation, safe failure and audit. Keep those protections in every arm.

For changes to Tess's decision behaviour, use [evaluate-tess-changes](.agents/skills/evaluate-tess-changes/SKILL.md) and the [governance criteria](docs/substitution-governance.md). This is guidance for coding agents. Keep it out of Tess's runtime instructions. Follow the [module boundaries](docs/architecture.md), keep the preview offline and use saved replays unless live use is authorised.

When designing clarification, lookup or stopping behaviour, use [design-tess-investigations](.agents/skills/design-tess-investigations/SKILL.md). Test both the sequence of actions and the final outcome. Keep future evidence and labels outside the decision context.
