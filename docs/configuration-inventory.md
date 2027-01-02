# Configuration migration inventory

[Ownership rules](decisions/0006-configuration-ownership.md) · [Brand access](decisions/0007-tenant-access.md) · [Epic 15](https://github.com/DG-creative-lab/agent-assurance-lab/issues/15)

This is a migration checklist for [baseline 9219dd1](https://github.com/DG-creative-lab/agent-assurance-lab/tree/9219dd1c02c67049e52c001918df67b55b2dee08). It records where each family should move. The application does not load this document. Preserve the baseline when retiring a row and link its replacement and passing test. Existing entries do not authorise new exceptions.

## Owners and migration checks

The owner controls the meaning and writes for its records. Database means scoped PostgreSQL metadata in the hosted design. Objects are immutable private content with a verified version, digest, length and media type. Local adapters must exercise the same contracts offline.

| Family and current example | Owner and scope | Destination and lifecycle | Migration test |
| --- | --- | --- | --- |
| [Membership, assignments and plugins](../assurance_lab/workspace/domain.py) | Workspace · brand, membership period and project | The [hosted boundary](workspace.md#hosted-request-boundary) checks current assignment revisions. Persist grants with effective and revoked times. Keep installed implementations in reviewed code. | [Switch brands, invalidate queued work and revoke while waiting for the writer lock](../tests/test_hosted_access.py). [Check mixed-method chat saves, plan reuse and imports after a method is disabled](../web/tests/hosted.test.tsx). Reuse a pooled connection without carrying over scope. |
| [Instructions, chats and limits](../assurance_lab/projects/application.py) | Projects · brand defaults and project overrides | Database settings revisions, per-turn context and append-only messages. Apply current host ceilings. | Edit twice, restart and reconstruct both turns. Reject concurrent stale updates and excessive writes. |
| [Uploads and artefacts](../assurance_lab/projects/adapters/directory.py) | Projects · project and document revision | Database links to objects. Keep original bytes and normalised text distinct. | Round-trip newlines, replace bytes, interrupt publication and restore one project. Reject content drift. |
| [Recorded observations](../assurance_lab/evidence/domain.py) and [beliefs](../assurance_lab/projects/domain/beliefs.py) | Evidence owns observations. Projects owns its interpretations. Both are scoped to a project. | Append revisions and cross-references in each owner's database. Large bodies use objects. | Correct a source. Retain earlier evidence, review, supporting and conflicting references. |
| [Routing](../assurance_lab/commerce/domain/routing.py), [aliases](../assurance_lab/commerce/domain/vocabulary.py) and [source limits](../assurance_lab/commerce/domain/sufficiency.py) | Commerce · versioned method and market, delegated project choices | Database profiles select reviewed strategies and supported locales. Pin explicit priority and bounds. | Reorder installed methods, disable one, test unknown currency, conflicts and unnecessary shopper questions. |
| [Retrieval](../assurance_lab/harness/domain.py) and [search index](../assurance_lab/harness/adapters/sqlite.py) | Harness · project, profile and eligible snapshot | Database profile for context and ranking. Rebuild disposable indexes on document, scope or chunking changes. | Compare cold and warm rankings, change chunk size and revoke a source. No stale text returns. |
| [Models](../assurance_lab/harness/adapters/live.py), [investigator instructions](../assurance_lab/harness/application.py) and [skills](../assurance_lab/harness/adapters/skills.py) | Harness · approved platform profiles and permitted brand selections | Database profile and immutable text or reviewed package version. Record effective request, served model and schema. | Replay ordered inputs. Check provider allowance separately from requested tokens and actual usage. |
| [Research channels](../assurance_lab/commerce/domain/probes.py) and [store API](../assurance_lab/commerce/adapters/shopify.py) | Commerce integrations · connector version, market and approved project | Database choices select reviewed adapters. Keep allowed hosts and supported API versions in code. | Match approved and executed country, device, tool count and API version. Invalidate changed previews. |
| [Deployment roots](../assurance_lab/bootstrap.py) and [connections](../assurance_lab/harness/adapters/connections.py) | Deployment operator · environment and authorised session | Validated startup profile, credential service and expiring handles. Isolate offline fixtures. | Rotate a credential. Reject expired handles, missing hosted identity and secrets in receipts or exports. |
| [Study designs](../assurance_lab/commerce/application/failures.py), [embedded panels](../assurance_lab/commerce/domain/reader_study.py) and [markets](../assurance_lab/commerce/domain/consideration.py) | Experiments owns protocol revisions in platform or project scope. Commerce owns case semantics. | Database definitions reference immutable archived panels, split assignments, prompts and ordered schedules. | Vary repetition count without code edits. Keep the original 96-call ceiling, 89 calls and blind labels verifiable. |
| [Runs](../assurance_lab/experiments/domain.py) and [journals](../assurance_lab/governance/adapters/ledger.py) | Experiments owns scoped runs and attempts. Governance owns approvals and reservations. | Database events keyed by run and operation. Store large recordings as objects. | Import twice, repeat a protocol with a new run ID and reconcile a lost acknowledgement without redispatch. |
| [Prices and timeouts](../assurance_lab/commerce/domain/acquisition_cost.py) and [release gates](../assurance_lab/governance/domain.py) | Governance owns approved rates and thresholds. Commerce owns study scenarios. | Database versions with units, dates and approval history. Append projections and assessments independently. | Recover 8,598 ms under the original timeout and 32,598 ms under the alternate simulation. Preserve the release decision. |
| [Archive](../assurance_lab/evaluation/adapters/archive.py) and [catalogue](../assurance_lab/evaluation/domain.py) | Evaluation · platform study, version and run | Database descriptors resolve authorised objects or packaged offline controls. Preserve the [published study IDs](../assurance_lab/evaluation/adapters/published-studies.json) and annotations by run. | Replay from an installed package outside the checkout. Verify all assets below, including direct bootstrap reads. Reject a different run with the same gate. |
| [Frontend build and contracts](decisions/0008-frontend.md) | Web · repository and browser session | Reviewed code and lockfile in Git. Rebuild the previous matched host and assets to roll back. | [Control](frontend-baseline.md), offline bookmarks, callback and export comparison. |
| [Study views](../web/src/Study.tsx), [conclusions](../web/src/SkillLab.tsx) and [upload limits](../web/src/features/chat/projectFiles.ts) | Web owns rendering. Each service owns its scoped values. | Render verified server projections. Keep temporary exploration local and labelled. | Compare API, UI and export. Reject altered gates and clear stale results on tenant switch. |

The [local project history](decisions/0003-project-memory.md#local-history-and-integrity) now uses a single versioned manifest with settings revisions and scoped content digests. The [migration tests](../tests/test_project_history.py) cover restart, two projects, interrupted publication and explicit adoption of unverified legacy content. Hosted settings and private object storage remain separate work.

## Frozen fingerprints

The baseline contains **39** lowercase 64-character hexadecimal literals in **19** application Python files. These identify different things, including prompts, labels and prior recordings. Import each by its original meaning and algorithm. Do not regenerate expected values from the file being verified.

[Cost replay](cost-study.md#reproduce-offline) moved its two pins and simulation assumptions to the [Commerce v1 definition](../assurance_lab/commerce/adapters/cost-study-v1.json). Evaluation pins that definition in the [published manifest](../assurance_lab/evaluation/adapters/published-studies.json). The [regression checks](../tests/test_cost_study.py) cover the order of 192 model requests, all 960 paths, repricing, timing and independent rescoring. This leaves 37 of the original literals in 18 Python files.

Paths below are relative to [commerce](../assurance_lab/commerce). Count a nested binding field once.

| Python file | Pinned names | Count |
| --- | --- | ---: |
| `application/adaptive.py` | PROTOCOL, RECORDING | 2 |
| `application/authority.py` | PILOT, SEEDS, RECORDING, CHECKS | 4 |
| `application/calibration.py` | RECORDING | 1 |
| `application/completeness.py` | RECORDING | 1 |
| `application/cost_study.py` | PROTOCOL, RECORDING | 2 |
| `application/discovery.py` | RECORDING | 1 |
| `application/failures.py` | PROTOCOL, RECORDING | 2 |
| `application/falsification.py` | PROTOCOL, RECORDING | 2 |
| `application/formation.py` | PROTOCOL, RECORDING | 2 |
| `application/generalisation.py` | PROTOCOL, COFFEE_PROTOCOL, RECORDING, COFFEE_RECORDING, ASSESSMENTS | 5 |
| `application/lessons.py` | PROTOCOL, RECORDING | 2 |
| `application/merchant_transfer.py` | BINDING.minimal, BINDING.schema | 2 |
| `domain/calibration.py` | CORPUS | 1 |
| `domain/challenges.py` | CORPUS | 1 |
| `domain/discovery.py` | CORPUS | 1 |
| `domain/hybrid_study.py` | CORPUS, RECORDING | 2 |
| `domain/lessons.py` | PANEL, VERSION, TEXT | 3 |
| `domain/merchant_transfer.py` | CORPUS, EVIDENCE, REVIEWS, RECORDING | 4 |
| `domain/repeatability.py` | CORPUS | 1 |

## Archived JSON assets

Each name below is a file stem in [web/src](../web/src) with the suffix `.json`. The [archive map](../assurance_lab/evaluation/adapters/archive.py) references 47 distinct files across 34 entries. [Bootstrap](../assurance_lab/bootstrap.py) also reads `claim-contrasts` directly. Deduplicate shared references by immutable identity while retaining every consumer and its access checks.

| Family | File stems | Count |
| --- | --- | ---: |
| Investigation | adaptive-cases, adaptive-reviews, adaptive-run, cost-run, failure-cases, failure-reviews, failure-run, falsification-cases, falsification-reviews, falsification-run | 10 |
| Discovery and authority | discovery-cases, discovery-run, authority-checks, authority-pilot, authority-run, calibration-cases, calibration-run | 7 |
| Knowledge and transfer | coffee-pattern-run, coffee-reviews, formation-run, lesson-panel, lesson-run, pattern-assessments, pattern-reviews, pattern-run | 8 |
| Claim and source checks | claim-benchmark, claim-contrasts, claim-holdout, claim-hybrid, source-benchmark | 5 |
| Merchant studies | merchant-cases, merchant-completeness, merchant-repeat-run, merchant-repeats, merchant-run, merchant-transfer, merchant-transfer-reviews, merchant-transfer-run | 8 |
| Reading and validation | reader-challenge-run, reader-challenges, reader-run, skill-run, validation-run | 5 |
| Memory and retrieval | memory-openai, memory-run, memory-transfer, retrieval-probe, retrieval-run | 5 |

[Archive migration](https://github.com/DG-creative-lab/agent-assurance-lab/issues/33) must reconcile the original paths, content identities, import results and consumers. Keep offline controls available. Record missing or conflicting files for review before switching readers.
