# Frontend migration readiness

[Migration epic #41](https://github.com/DG-creative-lab/agent-assurance-lab/issues/41) · [Decision](decisions/0008-frontend.md) · [Measurements](frontend-baseline.md#integration-check-after-the-cost-projection-update) · [Local commands](ci.md#reproduce-locally)

**Ready for code review of the offline workspace and demo.** Keep the epic open for pull request review and hosted CI. This decision leaves [#38](https://github.com/DG-creative-lab/agent-assurance-lab/issues/38) unchanged. It grants no live execution, hosted access or deployment approval.

Compared with main `dfb3e07`, the integrated build `aacacfd` sends 195,418 fewer initial JS bytes. On this machine chat was usable 41 ms earlier and the first Reader view arrived 22 ms later at the median of five runs. The build and strict checks take longer than the old bundle command. Keep the type check out of the hot edit loop. Recheck Reader on typical networks before extending this conclusion to hosted use.

## Local evidence

A clean local clone installed locked dependencies from cache with lifecycle scripts disabled and used Playwright's Chromium shell. Rules and demo sessions ran on loopback with synthetic data and no personal keys. Node 25.8.2, Python 3.12 for backend checks, Python 3.14 for the browser host and PostgreSQL 17.5. CI uses Node 22.

| Check | Result |
| --- | --- |
| Application, tests and tooling | Strict TypeScript, ESLint, Prettier and source checks passed. Vite build and initial asset budgets passed. |
| [Component and contract tests](../web/tests) | 77 passed, including all 22 recorded viewers and the separate measured and projected usage test from #62. |
| [Chromium journeys](../web/e2e/workspace.spec.ts) and [development proxy](../web/e2e/development.spec.ts) | 20 passed. Includes keyboard and narrow layout exercises, missing and delayed assets, interrupted approval, failed send, invalid recording and delayed chat delivery. |
| Python and CI | 431 application tests, 31 disposable PostgreSQL tests and four CI selection tests passed. Ruff checks passed. No change to domain code, study inputs or scoring relative to main. |
| Control | 33 original Node tests passed. Nine browser journeys passed unchanged against both builds. |

The shared journeys covered chat, project lookup, save, rename and reuse, operator export, visitor denial, callback, HTTP boundaries, file and planning controls, the brief and memory workflow, blind review and explicit simulation start. They used the same actions and required no extra reviewer step. The saved findings, evidence references and unknown shopper feedback in the exported brief were identical. The verified skill study retained the original decision and evidence. This comparison samples workflows and does not independently recalculate every displayed historical metric.

The interrupted probe test used a synthetic preview, edit, second preview and one deliberately disconnected approval. No automatic retry followed. The paired simulation required an explicit start and replayed the original numeric JSON. Offline replay, permission, reservation and audit checks ran in the server suites. The quoted historical provider usage is recorded data. The rehearsal made zero live provider calls and incurred no new provider charges.

## Work sequence

Local commits identify each review unit. PR links and remote CI results are pending. For recovery before integration, restore a feature with its contracts and tests. Across the Vite switch use the full matched build procedure below.

| Issue | Commit | Evidence or change |
| --- | --- | --- |
| [#42](https://github.com/DG-creative-lab/agent-assurance-lab/issues/42) | `200f757` | Original build, history, ownership, constraints and control protocol |
| [#43](https://github.com/DG-creative-lab/agent-assurance-lab/issues/43) | `f2628c5` | Strict compiler, lint and formatting checks. A bad type failed compilation. |
| [#45](https://github.com/DG-creative-lab/agent-assurance-lab/issues/45) | `163b04b` | Vitest and real component rendering alongside the control tests |
| [#46](https://github.com/DG-creative-lab/agent-assurance-lab/issues/46) | `b79fef4` | Disposable offline host, browser journeys and timing protocol |
| [#47](https://github.com/DG-creative-lab/agent-assurance-lab/issues/47) | `cd0e613` | Vite entries, Python asset snapshot, callback, stale build and proxy checks |
| [#48](https://github.com/DG-creative-lab/agent-assurance-lab/issues/48) | `c7b2094` | Validated responses, ambiguous writes, conflicts and redacted failures |
| [#49](https://github.com/DG-creative-lab/agent-assurance-lab/issues/49) | `aa155c4` | Typed entry, navigation, tenant and revision checks |
| [#50](https://github.com/DG-creative-lab/agent-assurance-lab/issues/50) | `8592560` | Deferred Lab, draft recovery and direct bookmarks |
| [#51](https://github.com/DG-creative-lab/agent-assurance-lab/issues/51) | `c8a8401` | Chat, library, planner, identity and connection controls |
| [#52](https://github.com/DG-creative-lab/agent-assurance-lab/issues/52) | `d5c1e54` | Dated offers, corrections and original evidence history |
| [#53](https://github.com/DG-creative-lab/agent-assurance-lab/issues/53) | `7f38b28` | Observation imports, receipts and approval sequence |
| [#54](https://github.com/DG-creative-lab/agent-assurance-lab/issues/54) | `fe01d19` | Brief, evidence, reader, retest and memory |
| [#55](https://github.com/DG-creative-lab/agent-assurance-lab/issues/55) | `54ea1b3` | Typed viewer registry, unavailable Reader and verified study bytes |
| [#56](https://github.com/DG-creative-lab/agent-assurance-lab/issues/56) | `a075403` | Merchant, source and challenge viewers and independent review form |
| [#57](https://github.com/DG-creative-lab/agent-assurance-lab/issues/57) | `74abd5f`, `aacacfd` | Historical comparisons, projected rates and assessment linkage |
| [#58](https://github.com/DG-creative-lab/agent-assurance-lab/issues/58) | `182404e` | Remaining viewers and simulation export and replay |
| [#59](https://github.com/DG-creative-lab/agent-assurance-lab/issues/59) | `ae526b7` | Typed source and tests, mixed mode removed. A stale documentation link failed the check. |
| [#60](https://github.com/DG-creative-lab/agent-assurance-lab/issues/60) | `14a1099` | Initial JS and CSS budgets. A 515,735-byte test entry failed the gate. |
| [#61](https://github.com/DG-creative-lab/agent-assurance-lab/issues/61) | `dd354d2`, `63a8dd1` | Brand fixture, interrupted navigation, plan reuse and the recovery record below |

## Restore and verify

1. Stop the host. Preserve the project directory and any unsent work separately. Check the last receipt before repeating an interrupted operation. Use a disposable copy for rehearsal. Never start two hosts against the same data.
2. In a separate clean checkout restore `dfb3e07`, including Python, frontend, templates and lockfile. Omit personal credentials and .env.local. Run `npm --prefix web ci --ignore-scripts --no-audit --no-fund` with a populated cache or install before disconnecting. Put the disposable project copy under .local/projects. Run `make workspace`. It builds the matching frontend and starts the Python host on 8765.
3. Reopen the stored Commerce chat bookmark. Check the revision and content, open the published Surface Pro case and export its brief. Open the skills bookmark and export the verified study. Compare files byte for byte. Stop the host, repeat from the candidate checkout and confirm that no operation ran twice.
4. Separately run `make demo` on 8767 with its own disposable store. The skills bookmark must be unavailable, with no recording request. Stop the demo. Hold the change if state, approvals, access, assets or export bytes differ unexpectedly.

| Actual run | Saved revision | Observed writes |
| --- | ---: | --- |
| Main, send “Compare UK decaf coffee” | 2 | One Rules message |
| Candidate, reopen and save plan | 3 | One save |
| Main restored, reopen saved chat | 3 | None |
| Candidate restored, reopen saved chat | 3 | None |

All four runs loaded the matching assets and returned the same 1,204-byte brief and 32,569-byte study. Each operator visit requested the study once after catalogue discovery. Both restores returned the full saved project state unchanged. The visitor requested only project discovery, open and catalogue.

## Remaining responsibilities

- **Access maintainers** own the [hosted controls](decisions/0007-tenant-access.md). The [browser client fixture](../web/tests/navigation.test.ts) uses the same person as Admin in North and User in South, with colliding IDs. A delayed North reply cannot replace South state. South and a demoted North membership cannot write. The real database suite exercises existing pilot permissions. Hosted identity, assignments and current authority on delivery remain separate work under #22–24.
- **Web and evaluation maintainers** own follow-up checks for authored historical explanations, the [standalone review script](../web/challenge-review.html), archive ownership and verified annotations. See the [viewer limitations](../web/README.md#reading-the-historical-studies). The client cannot grant access or verify an archive by itself.
- **Reviewers** should confirm Node 22 CI, inspect visual and keyboard behaviour on the supported devices, and link the PR and evidence to the issues before closure. The local run covered Chromium and synthetic connections. It does not certify every assistive technology, provider or browser.
