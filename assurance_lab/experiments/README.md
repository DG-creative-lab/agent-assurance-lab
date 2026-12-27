# Experiments · Recorded shortlist

[Build map](../../docs/build-map.md) · [Recorded answers](../evidence/README.md) · [Commerce pilot](../../docs/commerce-pilot.md)

Run `make preview-experiment` or `python3 -B -m assurance_lab --experiment`. The preview imports the [fictional decaf recording](../evidence/adapters/decaf.json), prepares one assignment for North, runs it offline and scores it two ways. A reviewer then replays the original finding.

| Question about the annotated shortlist | Rule | Expected result |
| --- | --- | --- |
| Does an entry exactly match “Orchard Decaf, 10 pods”? | `exact-mention/v1` | 1 of 1 |
| Is the first entry that exact string? | `first-position/v1` | 0 of 1 |

Harbour appears first and Orchard second. These are two questions about the same recorded answer. Neither result establishes hidden candidate inclusion, suitability, the linked variant or sales. Entries are human-supplied excerpts. The rules make no claim about omitted annotations or synonymous wording.

## What is frozen

- **Study** — tenant, project, plugin ID and version, study ID, protocol `recorded-shortlist/v1`, initial evaluator, creator and ordered assignments.
- **Trial** — one source ID and exact revision paired with a separately supplied target. A case appears at most once per study. Use a new study to change the sample or test a correction.
- **Attempt** — trial, sequence number, actor, timestamp and observed, missing or timed-out status. The immutable answer in Evidence supplies the observation. The engine refuses a substituted shortlist.
- **Finding** — one verdict for an attempt and versioned rule, including who scored it and when. Another rule appends its own findings.

The [application](application.py) uses [ports](ports.py) for a project transaction, evidence reads, execution and scoring. [Bootstrap](../bootstrap.py) wires the adapters and workspace checks. Only the prompt, answer and annotated shortlist reach the recorded scenario runner. It receives no target or expected verdict. The evaluator receives the target separately. This protocol is a deterministic check of saved data. Live agent behaviour requires a different runner and supervision.

## How to interpret counts

An observed non-empty shortlist yields one match or miss for the selected rule. A timeout or missing response remains unknown and may be retried under the same assignment. An observed empty annotation list closes the trial with an unknown verdict. Unrun or unscored assignments also contribute to the unknown count.

The rate is matches divided by eligible assignments. With zero eligible assignments the rate is unavailable. For example, a timeout, a missing response and a successful retry on trial A plus one miss on trial B produce four attempts and two eligible trials. With one match the score is 1/2.

## Application workflow

```python
from assurance_lab.experiments.domain import StudyKey, Trial

# project and reference come from the authorised workspace and evidence import.
key = StudyKey(project, reference.plugin_id, "shortlist-study")
trial = Trial("one", reference, "Orchard Decaf, 10 pods")
plan = engine.prepare(project, key, (trial,), "exact-mention/v1")
finding = engine.run(project, key, "one")
comparison = engine.rescore(project, key, "first-position/v1")
verified = engine.replay(project, key, plan.evaluator)
history = engine.history(project, key)
```

Use `memory_experiments(current_identity, access, evidence)` with the same workspace and evidence service, or `postgres_experiments(current_identity, pool)` with the dedicated experiments role. [Setup and migration order](../../docs/workspace.md#postgresql-and-verification) apply.

Replay recomputes every attempt under the requested saved rule and rejects missing findings, changed verdicts and unsupported versions. It never calls the runner. If new attempts arrive after a comparison, rescore to fill the missing assessments before replaying that comparison. Repeating a rescore keeps existing findings. Keep past evaluator implementations available and give changed logic a new version.

## Authority and verification

Administrators and analysts can prepare, execute and rescore with an installed, entitled, enabled method. All active roles can read and replay history after disablement. These are provisional product decisions. The current session, project and membership are checked again before writes. Revocation prevents subsequent access. A committed finding belongs to the project.

| Risk | Check and expected outcome |
| --- | --- |
| A retry changes the sample or an empty result becomes a miss | [Shared tests](../../tests/test_experiments.py) check the four-attempt example, zero eligible cases and rejected retries after observation. |
| A correction or new evaluator rewrites history | Import revision two, separately rescore and replay revision one with a runner that raises if invoked. |
| Another client uses the same IDs | The shared tests use two tenants and a sibling project with opposing scores. Cross-scope references are denied. |
| Membership changes while running | Revoke the analyst in the runner. The reviewer finds zero new attempts and findings. |
| Concurrent execution or a failed write duplicates work | [PostgreSQL tests](../../tests/postgres_experiments.py) force two simultaneous attempts and a fault between inserts. Only one racing transaction commits. The failed transaction leaves no partial result. |
| Stored rows diverge from the plan | The database rejects extra positions. Tests remove a trial or change a verdict as owner and verify that loading or replay fails. |

These checks cover the local workflow only. Concurrent callers can both perform the offline computation. The uniqueness constraint protects committed results. It cannot prevent duplicate provider charges. Unexpected runner, evaluator or storage exceptions abort the transaction. There is no durable job queue or crash recovery. Database owners and callers able to issue arbitrary SQL remain trusted. The final authority check and transaction commit are separate points in time. See [storage limits](../../docs/decisions/0002-workspace-storage.md).
