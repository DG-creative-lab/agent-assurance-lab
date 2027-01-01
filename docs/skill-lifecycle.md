# Evaluating and releasing a reading skill

[Evaluations → Skill governance](http://127.0.0.1:8765/#lab/skills) · [Recorded comparison](../web/src/skill-run.json) · [Procedure](../assurance_lab/commerce/skills/assess-passage/SKILL.md) · [Tests](../tests/test_skill_lifecycle.py)

See the [cycle map and intervention guide](evidence-completeness.md) for the steps surrounding the reader, including when to test a retrieval change or resolve a missing definition before editing skill instructions.

## Model, skill and routing changes

The [substitution study](substitution-governance.md) compares an optional skill, a replacement model and two deterministic shortcuts in claim review. Its public cases can nominate a retest only. The passage qualification process below retains its own journal and release controls.

## Decision on 29 December 2026

**Keep assess-passage 1.0.0.** The second GEPA proposal matched the packaged reader on 12 fictional holdout cases and used 8.3% more tokens per read. Neither reader made a false decisive statement. Both correctly abstained four times.

| Held-out result | Packaged 1.0.0 | GEPA proposal 2 |
| --- | ---: | ---: |
| Matches | 12/12 | 12/12 |
| Support precision and recall | 4/4 and 4/4 | 4/4 and 4/4 |
| Contradiction precision and recall | 4/4 and 4/4 | 4/4 and 4/4 |
| Decisive coverage | 8/12 | 8/12 |
| p95 read time | 3,162 ms | 1,951 ms |
| Mean input plus output tokens | 316.7 | 342.9 |

The 59 GPT-6.1 Terra requests comprised nine training reads, two reflections, 24 development reads and 24 paired holdout reads. They consumed 18,180 input and 2,438 output tokens in total. The elapsed times cover timed calls, including structured output handling, with no automatic retries. Nearest-rank p95 is the maximum in a twelve-case panel. The apparent speed difference needs repeated measurements. Token volume is a cost proxy. It gives neither invoiced spend nor the relative prices of input and output tokens.

The labels are developer-authored, balanced by construction and hidden from the acting reader. Cases are short and share reasoning patterns across splits. These results establish behaviour on the chosen examples only. They cannot show improved merchant outcomes, settle the [Roastworks disagreement](evidence-sufficiency.md#results) or establish a general GEPA advantage.

## From feedback to a frozen challenger

1. **Define a failure.** The [earlier reader trial](independent-reader.md) exposed a missed counterexample to an all-decaf claim. The merchant study raised an ambiguous compatibility claim. We translated these into fictional tasks about quantifiers, missing conditions, variants and exceptions. No client passages or project feedback entered this run.
2. **Freeze the experiment.** The [case catalogue](../assurance_lab/commerce/domain/reader_study.py) separates three training, six development and twelve holdout examples. Each split balances support, contradiction and insufficient evidence. Check for repeated products, claims, passages and case IDs. Pin the corpus, instruction digest, tool, reader policy, model, limits and protocol revision before the first request.
3. **Generate alternatives.** The packaged text stays intact. A hand-written rule asks the reader to check each component separately. The [GEPA adapter](../assurance_lab/harness/adapters/gepa.py) uses seed 17, up to 32 metric evaluations and two reflections to propose additional guidance. Each distinct arm and case is read once and reused for repeat scoring. The acting reader gets only product, market, date, claim and passage. Reflection learns from training feedback.
4. **Select on development.** GEPA's own search retained the seed. For a separate comparison, Tess considered every distinct proposal and the manual revision. Prefer feasible challengers, fewer wrong decisive answers, more matches and lower mean token usage, in that order. Resolve a remaining tie by arm ID. All four matched 6/6. Mean token use was 319.0 for the original, 369.0 for manual, 372.7 for GEPA 1 and 341.2 for GEPA 2. Freeze the chosen alternative before any holdout read. An infeasible finalist is diagnostic only.
5. **Test once.** Pair the incumbent and frozen challenger on identical cases, alternating which runs first. Keep other challengers out. Recompute outcomes from reason and anchored quote on replay. Preserve the distinction between an unsupported answer, a correct abstention and an operational failure.
6. **Make a release decision.** The evaluator may recommend review. A separate operator records the exact study ID and reason. Released instructions use the existing reader and approvals. Neither a prompt nor an optimiser can add a tool, change project permissions or raise a budget.

## Pilot release criteria

These are initial engineering choices for this reader, set before the run. See the [executable policy](../assurance_lab/governance/domain.py). A different task or trade-off requires a new protocol.

- On development and holdout, require 100% precision and at least 75% recall separately for support and contradiction. Undefined denominators fail. Require at least 50% decisive coverage, no false decisive claims, no failed candidate reads, p95 at most 6 seconds and mean usage at most 800 tokens.
- Require complete, paired evidence. Any new error on a previously correct holdout case blocks promotion. An invalid baseline also blocks promotion.
- Require more correct holdout decisions or at least 10% fewer tokens with quality preserved. Lower latency alone cannot promote the candidate.
- Published examples become regression material. A subsequent attempt using even one known holdout claim or passage is ineligible for a fresh release. Exact normalised comparisons cannot detect every paraphrase. A reviewer must also check family and time leakage.

## Reproduce, review and roll back

Use the following commands from the source checkout. Both work without a model or GEPA.

```sh
python3 -B -m assurance_lab --skill-replay
python3 -B -m assurance_lab --skill-release status
```

Replay and the [operator comparison](../web/src/SkillLab.jsx) check the same public recording. [Governance](../assurance_lab/governance/application.py) compares the ordered panel, reconstructs the selection, scores and gate, and checks the report ID against the [published study IDs](../assurance_lab/evaluation/adapters/published-studies.json). This offline metadata comes from the reviewed control. Never refresh it from a failed replay. A change to training telemetry can preserve the gate while identifying a different run.

For `skills`, the operator endpoint returns the verified report ID in `studyId` and one server-serialised snapshot in `studyJson`. The [view](../web/src/skillStudy.mjs) parses that text for display and the export button saves it unchanged. Re-encoding it in JavaScript can turn `1.0` into `1` and change the report ID. Neither action contacts a provider.

A missing or inconsistent recording makes the comparison unavailable. Unknown or incomplete decisions offer no recommendation or export. See the [CLI and access tests](../tests/test_evaluation_lab.py), [rendering and export replay tests](../web/tests/skillLab.test.mjs) and [archive inventory](evaluation-lab-design.md#what-each-recording-verifies).

Status inspects the private operator journal at `.local/passage-study-v1.sqlite`. A fresh checkout has no local trial. Downloading the recording cannot make it eligible for activation.

The optional `--skill-study-openai ORG_ID` command is billable and requires the private development configuration and the optional `memory` extra. The study uses fixed fictional cases only. It reserves each request before transmission and stops at 60 attempts including reflection. The same local journal rejects a second start. After interruption inspect the recorded reservations and provider usage. No approval, retry or resumption follows automatically. The public v1 holdout is exhausted. For a new qualification round, preserve the existing artefacts, author an unseen panel, version the protocol and journal, and declare the next release version before running it.

Only an eligible local study can use these commands. Replace the placeholders with the full ID from status, the actual reviewer's name and a decision record.

```sh
python3 -B -m assurance_lab --skill-release approve --study-id "$STUDY_ID" --reviewer "$REVIEWER" --reason "$RATIONALE"
python3 -B -m assurance_lab --skill-release rollback --study-id "$STUDY_ID" --reviewer "$REVIEWER" --reason "$INCIDENT"
```

The [local journal](../assurance_lab/governance/adapters/ledger.py) serialises decisions. The service replays the expected event sequence, including the pre-holdout freeze. Only one approval can win. Rollback restores the packaged text, keeps both events and prevents reactivation of that trial. The approval and rollback paths were exercised with controlled fixtures. The actual Terra candidate remained on hold.

The pilot supports one transition from 1.0.0 to 1.1.0 and back for all projects on the personal server. The demo always uses the package. New model previews resolve the active revision. A binding change invalidates a pending preview and triggers revalidation of a running investigation. An already sent request can still incur charges. Prior receipts retain their original versions.

## Monitor and learn

In **Validation memory → Independent evidence checks**, inspect each revision separately. The project view shows agreement with prior analyst opinions, unsuccessful checks, p95 time and mean tokens for assessed single-passage checks. It flags disagreement, operational failures or a resource overrun for human inspection. If any assessed read lacks a positive integer count for either input or output tokens, the mean stays unknown and the revision is flagged for inspection. Project time includes application work, so compare trends within that boundary. A warning never switches the reader automatically.

The operator is trusted on the local machine. Reviewer names are self-reported. SQLite serialises changes but cannot protect the journal from its file owner. Hosted release needs authenticated independent reviewers, tenant-scoped deployment, tamper-resistant records, budget reconciliation, staged rollout and monitoring on independently adjudicated outcomes. The [60-case challenge study](reader-challenges.md) now tests evidence changes, claim changes and distracting details. It needs independent adjudication. Keep every related group together when designing a fresh qualification panel.
