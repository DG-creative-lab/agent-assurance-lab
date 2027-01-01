# Tess · Agent Assurance Lab

Tess helps a commercial team investigate whether an AI assistant connected a shopper with a suitable offer. A recommendation for decaf can still open the regular blend. Which step failed, what evidence is missing and what change would help?

**Current scope.** The local Agentic Commerce Assurance Lab pilot supports multiple projects under one fictional analyst per server. It can inspect supplied observations, check structured merchant facts, save analyst feedback and replay candidate regressions. The separate workspace, evidence and experiment modules have memory and PostgreSQL adapters. Hosted authentication, general belief revision, managed execution and automatic policy release remain open.

**[What works today and what remains for the first MVP](docs/build-map.md)** · [How a project investigation runs](docs/architecture.md#how-a-project-investigation-runs)

## Architecture and priorities

- [Investigation costs](docs/cost-study.md) compares a combined answer and lookup decision with separate calls. [Test a timeout or a spending limit](http://127.0.0.1:8765/#lab/cost).
- [Adaptive acquisition](docs/adaptive-acquisition.md) tests whether to stop, ask a shopper or open another merchant note. [Inspect the Google recovery](http://127.0.0.1:8765/#lab/adaptive).
- [Failure-driven evaluation](docs/failures.md) tests one extra falsification instruction against ordinary investigation. [Inspect recurring failures](http://127.0.0.1:8765/#lab/failures).
- [Hypothesis testing](docs/falsification.md) follows a tentative prediction through one optional lookup to a supported answer, a question or an unresolved gap. [Compare the same cases with and without learned knowledge](http://127.0.0.1:8765/#lab/falsification).
- [Independent pattern evaluation](docs/pattern-generalisation.md) tests whether a proposed lesson applies elsewhere and improves decisions. [Compare the merchant evidence](http://127.0.0.1:8765/#lab/generalisation).
- [Automatic knowledge drafts](docs/knowledge-formation.md) flag handoff problems, propose scoped patterns and revisit them after corrections. [Compare offline checks and Terra](http://127.0.0.1:8765/#lab/formation).
- [Commercial knowledge](docs/commercial-knowledge.md) connects a shopper question to exact merchant offers, decisions, evidence revisions and project patterns. [Open Knowledge](http://127.0.0.1:8765/#lab/knowledge/Commerce).
- [Three orders of learning](docs/learning-system.md) covers external commerce, Tess’s world model and the harness that enables and evaluates it.
- [Lesson transfer](docs/lesson-transfer.md) tests what Tess would keep, reconsider and reuse. [Compare the four conditions](http://127.0.0.1:8765/#lab/lessons).
- [Web search and authority](docs/authority.md) separates a claim about a listing from one about a production batch. [Replay the searches](http://127.0.0.1:8765/#lab/authority) and [inspect the proposed lesson](http://127.0.0.1:8765/#lab/patterns).
- [Autonomous evidence discovery](docs/discovery.md) tests which merchant records Tess opens, cites and stops on. [Inspect the source choices](http://127.0.0.1:8765/#lab/discovery).
- [When Tess should investigate before asking](docs/calibration.md) compares lookup policies, evidence forecasts and appropriate uncertainty. [Replay the journeys](http://127.0.0.1:8765/#lab/calibration).
- [Fresh merchant evaluation](docs/merchant-transfer.md) compares the original hybrid, simplified hybrid and minimal Terra on dated UK offers. [Inspect the two rounds](http://127.0.0.1:8765/#lab/transfer).
- [Engineering principles](AGENTS.md) guide coding agents. Use [evaluate-tess-changes](.agents/skills/evaluate-tess-changes/SKILL.md) for substitutions and [design-tess-investigations](.agents/skills/design-tess-investigations/SKILL.md) for investigation and clarification tests.
- [Model, skill and rule comparisons](docs/substitution-governance.md) show which shortcuts still help and what to retest. [Inspect the results](http://127.0.0.1:8765/#lab/substitutions).
- [Rules and Terra](docs/hybrid-claim-validator.md) compares deterministic, model and hybrid claim review with and without a skill. [Inspect the disagreements](http://127.0.0.1:8765/#lab/sources).
- [Source-change benchmark](docs/source-change-benchmark.md) tests which cases a merchant page reaches and how Tess prioritises changes to reviewed claims. [Eight new products](docs/claim-holdout.md) test price changes and harmless rewording. [Compare Review and Watch](http://127.0.0.1:8765/#lab/sources).
- [Where Tess can improve](docs/evidence-completeness.md) maps the [current and proposed cycle](http://127.0.0.1:8765/#lab/cycle) and [replays evidence completeness](http://127.0.0.1:8765/#lab/completeness) on six paired merchant claims.
- [Skill evaluation and release](docs/skill-lifecycle.md) compares manual and GEPA proposals, with [offline inspection](http://127.0.0.1:8765/#lab/skills), release criteria and local rollback.
- [Merchant repeatability and independent adjudication](docs/merchant-repeatability.md) compares four reads per input and supports separate human decisions. [Inspect the repeat study](http://127.0.0.1:8765/#lab/repeats).
- [Reader challenges](docs/reader-challenges.md) test 60 claim and passage pairs in groups of three. [Inspect the disagreements](http://127.0.0.1:8765/#lab/challenges) or export a blind review form.
- [Plugins, skills and tools](docs/plugins.md) follows one Roastworks claim from method selection to independent evaluation. [Decision 0005](docs/decisions/0005-agent-extensions.md) explains where each responsibility belongs.
- [Evidence sufficiency](docs/evidence-sufficiency.md) checks up to two saved passages and includes a [real UK shopping study](http://127.0.0.1:8765/#lab/merchant).
- [Independent validation](docs/independent-reader.md) checks a claim against a saved page, compares with prior analyst reviews and includes a [12-case replay](http://127.0.0.1:8765/#lab/reader).
- [Evidence quality](docs/evidence-quality.md) separates uncertain captures from scored answers and checks individual claims against saved source passages.
- [Research probes](docs/research-probes.md) collect an approved OpenAI Responses, Google AI Overview or Google AI Mode sample from a project question.
- [Active acquisition](docs/active-acquisition.md) shows how Tess selects the next evidence and requests approval for a public Shopify variant check.
- [Observation guide](docs/observations.md) explains how to record shopper interactions, research probes, failed attempts and dated merchant evidence.
- [Knowledge contracts](docs/knowledge-contracts.md) define observation origin, the two ontologies, evidence standards, compaction and invalidation.
- [Evaluation design](docs/evaluation.md) separates commercial outcomes, knowledge revisions and changes to the harness.
- [Technical inventory](docs/architecture.md#implementation-inventory) identifies implemented capabilities and gaps. [Roadmap](docs/roadmap.md) gives the Phase 1 observability criteria. The [build map](docs/build-map.md) preserves the original delivery milestones.

## Try the Step 4 commerce workspace

With Python 3.12+, Node.js and npm, run from the repository root.

```sh
npm --prefix web ci
make workspace
```

Open [the workspace](http://127.0.0.1:8765) or [the interactive system map](http://127.0.0.1:8765/#system). **A configured personal workspace defaults to billable OpenAI requests.** Standard OpenAI tests, research probes and chat share [GPT-6.1 Terra](assurance_lab/harness/adapters/live.py) as the default. Choose **Rules** for offline planning. The visitor demo starts separately with `make demo` on port 8767. Both use local plaintext storage. Keep confidential data out of the pilot. See [billing and access](docs/identity-and-access.md).

1. **New chat** starts outside projects. Within a project, use **New chat in project** and **Find context** to inspect reusable sources. See [projects](docs/projects.md) and [planning](docs/investigation-workflow.md).
2. **Sources → New probe** previews a new research question. **Run research probe** starts from a plan. Approval can incur provider charges even when chat uses Rules.
3. **Record observation** accepts supplied evidence or logs a missing result. Choose **Review next step** in a saved project brief to check the evidence gap. Open **Sources** to inspect receipts, retry or correct a record. Compare an answer with a dated offer and record any buyer feedback separately. See [supported imports](web/README.md) and [shopper outcomes](docs/shopper-outcomes.md).
4. **Check a claim** reads [labelled files](docs/validation.md#in-a-project) offline. [Validation memory](docs/learning-system.md#working-validation-memory) connects saved checks to predictions, feedback and later retests.
5. **Review a claim** in a saved answer to compare an analyst verdict with a reader or investigate across saved pages. See [source review](docs/evidence-quality.md).
6. **[Evaluation Lab](docs/evaluation-lab-design.md)** opens a [project review inbox](http://127.0.0.1:8765/#lab/inbox) with case evidence and activity. Adding a dated copy of a cited page triggers an offline check. The [operator catalogue](http://127.0.0.1:8765/#lab/evaluations) keeps synthetic experiments and the [public merchant replay](docs/evidence-sufficiency.md) separate from project evidence. Explore [paired routing](docs/consideration-study.md), [memory](docs/openai-memory-study.md), [retrieval](docs/retrieval-study.md) and [validation](http://127.0.0.1:8765/#lab/validation).

[Product brief](docs/product.md) · [Integration research](docs/market-and-integrations.md) · [Plugin guide](docs/plugins.md) · [Tess in motion](http://127.0.0.1:8765/?studio#new)

## Try the architecture preview

[Pull request checks](docs/ci.md) maps changes to the system guarantees tested before merge and explains how to reproduce them locally.

With Python 3.12 or newer, run from this directory. No packages, database, credentials or network access are needed.

```sh
make preview
make preview-evidence
make preview-experiment
make check
```

Avery is a fictional analyst for North and a reviewer for South. Both projects use the ID `pilot`. North lists AI Visibility and South lists Recommendation Fit. The same application service handles both. Run `python3 -B -m assurance_lab` directly if Make is unavailable.

Run `make preview-evidence` to see Avery import a fictional decaf recommendation and Blair review the visible shortlist. The answer alone cannot establish which candidates the model saw or which variant the shop opened. The [evidence guide](assurance_lab/evidence/README.md) explains how to import a sequence of synthetic revisions.

Run `make preview-experiment` to score that recorded shortlist. The target appears second, so it earns 1/1 for an exact mention and 0/1 for first position. A reviewer replays the original finding from the pinned revision. See the [experiment guide](assurance_lab/experiments/README.md) for retries, scoring and replay.

With Node.js installed, run `node --test web/tests/*.test.mjs` for browser-side logic. Run `python3 -B -m tests.merchant_study` for the saved merchant comparison. Both checks run offline.

## Check PostgreSQL isolation

With Python 3.12+, a local PostgreSQL server installation and a virtual environment, run the optional suite from the checkout. The tests initialise and remove their own cluster under `.local/`. They take no database URL. See [workspace access](docs/workspace.md) for the trust boundary and migration order.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[postgres]'
make check-postgres PYTHON=.venv/bin/python
```

If `postgres` is outside `PATH`, set `PG_BINDIR` to the directory containing the matching `postgres`, `initdb` and `pg_ctl` binaries. On Homebrew with PostgreSQL 17, prefix the last command with `PG_BINDIR="$(brew --prefix postgresql@17)/bin"`.

## Repository map

One Python application, organised by responsibility. Each module owns its business rules and the interfaces it needs. The [first architecture decision](docs/decisions/0001-modular-monolith.md) explains the choice of a separate repository and how we will reuse GTM Lab and Scout.

| Path | Responsibility | Today |
| --- | --- | --- |
| [bootstrap.py](assurance_lab/bootstrap.py) | Connect ports, adapters and installed plugins | Local web, offline and PostgreSQL composition |
| [contracts.py](assurance_lab/contracts.py) | Small, shared descriptions crossing module boundaries | Plugin manifest, project scope and evidence reference |
| [workspace/](assurance_lab/workspace/) | Client membership, projects and available methods | Catalogue policy, memory and PostgreSQL adapters |
| [projects/](assurance_lab/projects/) | Project context, chats, outputs and validation memory | Local observation history, manifest and feedback replay |
| [migrations/](migrations/) | Workspace, evidence and experiment storage and row policies | Ordered SQL migrations |
| [plugins/](assurance_lab/plugins/) | Separately enabled investigation methods | Visibility and fit rules |
| [experiments/](assurance_lab/experiments/) | Protocols, assignments, attempts, evaluation and replay | Offline protocol, memory and PostgreSQL |
| [harness/](assurance_lab/harness/) | Method routing and project retrieval | Offline rules, SQLite FTS5, live drafts and synthetic Gemma/GEPA evaluation |
| [governance/](assurance_lab/governance/) | Skill qualification and operator decisions | Paired evaluation, local approval and rollback |
| [evidence/](assurance_lab/evidence/) | Observations, provenance and limits of interpretation | Synthetic import and review |
| [planning/](assurance_lab/planning/) | Question and brief intake, clarification and proposed scenarios | Rules and model-assisted drafts |
| [commerce/](assurance_lab/commerce/) | Shared shopper, offer and merchant concepts | Imports, approved probes, merchant checks and evaluation |
| [web/](web/) | Project workspace and report views | Local React pilot |
| [tests/](tests/) | Executable examples and import rules | Offline and opt-in PostgreSQL |

Start with [the workspace use case](assurance_lab/workspace/application.py) and its [outbound ports](assurance_lab/workspace/ports.py). Future modules have a short design brief in place of unused code.
