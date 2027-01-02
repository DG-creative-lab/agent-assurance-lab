# Pull request checks

[Workflow](../.github/workflows/ci.yml) · [Selection rules](../ci/plan.py) · [Selection tests](../ci/test_plan.py)

## The merge contract

Every pull request into `main` gets one GitHub Actions job named **Tess PR gate**. GitHub tests the proposed merge. A repository ruleset must require a pull request, the successful check from GitHub Actions and an up-to-date branch, with no bypass actors. Human review remains a separate decision. The workflow file alone cannot enforce the ruleset.

The job always tests the selection rules and checks local Markdown links, simple heading anchors and code fences. It then runs the union of the affected suites. A failing step fails the job. The last step checks that every selected suite actually succeeded. The whole job has a 12-minute timeout. A new run supersedes older runs for the same PR. Pushes to main, merge groups and manual runs use every suite.

## Which changes exercise which guarantees?

| Change | Additional checks | Consequence under test |
| --- | --- | --- |
| Root, web or application READMEs and Markdown in docs | None | Contributors can still follow the local documentation. Moving a linked file can break a guide even if no Markdown changed. |
| Web code, assets, tests or npm manifests | Strict TypeScript, ESLint, Prettier, Vitest, asset budgets and Playwright on the production build | Observation states, validation decisions and the client bundle still work. |
| Shopping CSVs in docs, commerce, planning, projects, harness and ordinary Python tests | Offline Python suite and Ruff | Approvals constrain external effects, revocation stops follow-ups, repeat approvals reuse receipts, evidence stays scoped and offline study results remain reproducible. Application skills count as runtime inputs. |
| HTTP adapter, browser test host, blind review template and JSON under web/src | Python and web | Recorded cases are shared by the study replay and the client. |
| Workspace, evidence, experiments, plugins, shared contracts and database test contracts | Python and PostgreSQL | Memory and database adapters uphold the same scope, history and retry rules. Real connections also exercise pooling, rollback, privilege boundaries and concurrent writes. |
| Migrations | PostgreSQL | Apply all migrations to a new private cluster, then exercise the application with restricted roles. |
| Bootstrap, packaging, Makefile, CI, unknown top-level areas or an empty comparison | All suites | Shared dependencies can change several guarantees at once. |

The [selector](../ci/plan.py) uses the checked-out merge and its first parent. A base mismatch expands coverage. A Git error fails the job. NUL-delimited paths and disabled rename detection preserve both sides of a move without a changed-file API limit. Add a selector test when introducing another shared fixture, contract or runtime input.

The Python suite takes seconds locally. Keeping the complete suite for relevant changes protects interactions between modules without maintaining an individual test map. The [workspace contracts](workspace.md#postgresql-and-verification), [claim review](independent-reader.md) and [merchant replay](evidence-sufficiency.md) describe the higher-level behaviours. CI uses mocks and frozen study responses for providers. It cannot establish live model quality, merchant truth or hosted tenant isolation.

## Reproduce locally

Use Python 3.12+, Node 22 and the [disposable PostgreSQL setup](../README.md#check-postgresql-isolation). Run the commands relevant to the change from the repository root.

```sh
python3 -B -m unittest discover -s ci -v
python3 -B ci/docs.py
make check
ruff check assurance_lab tests ci
ruff format --check assurance_lab tests ci
make check-postgres PYTHON=.venv/bin/python
npm --prefix web ci --ignore-scripts --no-audit --no-fund
npm --prefix web run check
npm --prefix web test
npm --prefix web run build
npm --prefix web run check:assets
(cd web && npm exec -- playwright install --only-shell chromium firefox webkit)
npm --prefix web run e2e
```

The [browser checks](../web/README.md#browser-checks) run the full suite in Chromium and repeat the navigation journeys in Firefox and WebKit. The same web step fails on any engine failure. Run `npm --prefix web run e2e -- navigation.spec.ts` after building for a focused comparison.

The documentation check considers files tracked in Git. Stage new linked files before running it. The runner uses the PostgreSQL binaries supplied by Ubuntu 24.04. The fixture creates and removes its own cluster. CI uses no application keys, live database or project files.

## Maintain the gate

Keep the job name stable. To rename it, introduce the new check alongside the old one, observe a successful PR, update the ruleset and then retire the old check. Inspect edits to workflows, selection, dependency pins and test entry points carefully. A required check tied to GitHub Actions identifies the app and name, not an immutable copy of its implementation. A maintainer can still edit repository rules. A skipped workflow or a conflicted merge may leave a required check pending. Resolve the conflict or push a fresh commit without a skip directive.

The design follows [GitHub’s required check guidance](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks) and [Actions security guidance](https://docs.github.com/en/actions/reference/security/secure-use). The job runs on a hosted runner with read-only repository contents, no persisted checkout credentials and actions pinned to commit hashes. Review pins when updating runner and tool versions.

[Cloudflare Workers SDK](https://github.com/cloudflare/workers-sdk/blob/main/.github/workflows/test-and-check.yml) and [Sentry](https://github.com/getsentry/sentry/blob/master/.github/workflows/backend.yml) use selective execution and stable required checks. Tess keeps the same idea in one job while the suites are short. [Google’s presubmit analysis](https://testing.googleblog.com/2018/09/efficacy-presubmit.html) motivates retaining full checks on the integrated branch. If a main run catches a missed dependency, widen selection and add a regression case before narrowing it again.
