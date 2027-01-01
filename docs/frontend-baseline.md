# Frontend control and comparison protocol

[Decision 0008](decisions/0008-frontend.md) · [Issue 42](https://github.com/DG-creative-lab/agent-assurance-lab/issues/42)

## Control

Use a clean checkout of `06cebe0c66252ed655a184409783296a91926ad5`. The web tree matches the review at `96bd0c9`. Local measurements used Darwin arm64, Node 25.8.2, npm 11.11.1, Python 3.14.3, React 19.3.1 and esbuild 0.27.7. CI uses Node 22 and Python 3.12. Compare like environments. Never import a personal .env.local or reuse real projects.

```sh
cd web
npm ci --ignore-scripts --no-audit --no-fund
node --test tests/*.test.mjs
npm run build
wc -c dist/main.js dist/main.css
wc -l src/*.jsx src/*.mjs
```

All 32 tests passed. The 45 JSX and seven MJS modules total 14,861 lines. Chat eagerly loads 590,134 bytes of minified JavaScript and 44,800 bytes of CSS. These are file sizes. The experimental 380,543-byte split from the review is a target for comparison, not a measured latency.

Measure the build command in package.json directly from web with Node performance.now around child_process.execFileSync. Exclude npm startup. Use five fresh processes after install. For the warm control use esbuild.context with the same options, rebuild once and time five unchanged rebuilds. Dispose afterwards. On this machine fresh builds took 361.7, 151.4, 157.8, 146.6 and 149.5 ms (median 151.4). Warm rebuilds took 60.5, 60.5, 58.9, 59.3 and 60.0 ms (median 60.0). An unchanged rebuild is a lower bound on developer feedback. Record type checking and actual edit-to-visible latency separately.

## Browser protocol

Use Playwright 1.58.2 and headless Chromium 145.0.7632.6 on loopback at 1280 × 800 with no throttling. Use a disposable Python project root and no credentials. Run five fresh browser contexts and one warm repeat per context. Keep the host cache policy unchanged. Record median and range of navigation to visible, enabled chat, open project and first rendered Reader study. Include shared modules, preload requests, styles, encoded and decoded bytes and request counts. Compare like runs on the same machine. Retain traces only for synthetic failures.

Before optimisation, set a ceiling of 500,000 initial JS bytes and 50,000 CSS bytes for the split build. Allow no study recording requests during chat. Investigate a median regression above 20% and 50 ms on any journey before accepting it. Repeat noisy samples and record a hold or explanation. Only deterministic byte budgets belong in CI. Record the first Lab cost separately even if startup improves.

## Parity checks

- In Rules mode open standalone chat, create a disposable project, send a project message, search context, save a plan and reopen it. Compare inputs, action order and user steps.
- Verify file correction, citations, retest, memory, unknown outcomes, explicit approvals and a denied or delayed result. Expect zero external requests, zero billable work and identical decisions.
- Check bookmarks, keyboard focus, narrow (390 × 844) and desktop layouts, the connection return with fake state, operator recording access, visitor denial and exact verified export bytes. Check the blind form independently.
- Exercise an Admin and User membership for one person with colliding project IDs, denied write and revocation using fixtures. Only a verified hosted session, scoped database and real permission change can establish hosted enforcement. See [decision 0007](decisions/0007-tenant-access.md).

## Browser control before Vite

Use `npm --prefix web run measure` after the production build. This pre-switch control includes the explicit HTML text import and ESM package declaration from #45. It serves 590,226 JS bytes (+92 versus the original), 44,800 CSS bytes and 635,626 asset transfer bytes including headers. No recording was requested until the Reader bookmark. Playwright measured five contexts, loading a fresh document at each bookmark in sequence, followed by a repeat within the same context. Times include the automation check for visible, enabled controls. Repeat means repeat navigation under the host's no-store policy.

| Document | First median and range (ms) | Repeat median and range (ms) | Resource requests |
| --- | --- | --- | --- |
| Chat | 111 (104–192) | 56 (39–58) | 4 |
| Commerce project | 65 (50–71) | 56 (55–60) | 4 |
| Reader | 64 (57–65) | 56 (56–58) | 6 |

Opening a bookmark starts a new document. Directly editing the hash while the workspace is mounted did not navigate in this control. Do not count an already visible chat as a newly opened project.

## First split build

On the same local protocol after #50, chat requested 383,156 JS bytes and 35,734 CSS bytes. Asset transfer was 419,490 bytes. The Reader bookmark loaded 571,236 JS bytes and 44,621 CSS bytes in total, with two extra resource requests. The first attempt to defer the entire route took 838 ms to display Reader in a smoke test. For direct Lab links the app now fetches the viewer code alongside project discovery. Permission checks still precede access to recordings.

| Document | First median and range (ms) | Repeat median and range (ms) |
| --- | --- | --- |
| Chat | 97 (92–282) | 60 (59–74) |
| Commerce project | 65 (50–102) | 63 (59–67) |
| Reader | 84 (80–259) | 73 (69–78) |

The first sample was noisy. The Lab pays a median 20 ms on the first open and 17 ms on repeat compared with the pre-switch control. Retain one Lab chunk for now. Splitting each viewer separately would introduce further loading steps. Recheck after converting the viewers.

## Final production comparison (#60)

Control `06cebe0` and candidate `ae526b7` with the #60 measurement and build checks, on the machine above. Vite 8.4.6. Five runs per revision, median and min–max in milliseconds. Timing includes browser automation and local host variability.

| Journey or feedback | Control | Candidate |
| --- | --- | --- |
| Chat, first | 151 (143–317) | 128 (111–261) |
| Commerce, first | 63 (62–71) | 66 (63–71) |
| Reader, first | 70 (64–78) | 97 (91–103) |
| Chat, repeat | 63 (61–69) | 73 (69–77) |
| Commerce, repeat | 62 (60–64) | 63 (63–74) |
| Reader, repeat | 62 (59–64) | 74 (71–141) |
| Production build | 150.3 (144.7–211) | 290.6 (282.2–419.5) |
| Type check | No equivalent | 8,993 (4,490–11,414) |
| Edit to updated label | 311 (303.9–423.2) | 100.6 (49.3–213) |

| Loaded assets | JS raw | JS transfer | CSS raw | CSS transfer | Resource requests |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original chat or project | 590,134 | 590,434 | 44,800 | 45,100 | 4 |
| Original Reader | 590,134 | 590,434 | 44,800 | 45,100 | 6 |
| New chat or project | 395,735 | 396,035 | 35,734 | 36,034 | 4 |
| New Reader | 623,214 | 623,814 | 44,646 | 45,246 | 8 |

Bytes include headers only in the transfer columns. Loopback serves these files uncompressed. Counts exclude the document. The original single script and stylesheet become one initial script and stylesheet, with zero static chunk imports, extra shared chunks or HTML module preloads. Project discovery precedes open. On a Lab bookmark the deferred script (227,479 bytes) and CSS (8,912 bytes) load alongside discovery. Lab imports the already loaded workspace. Catalogue access precedes the single Reader recording. Neither ordinary chat nor project open loads a recording or Lab chunk. The connection callback has its own entry. The build rejects imported source JSON. Project data comes from the host.

Startup JS fell 32.9%. It is 15,192 bytes above the exploratory split. The production shell includes error recovery and runtime checks for untrusted responses. The first split already included core validation. Subsequent typed features and contracts added a net 12,579 initial bytes. This is a combined change, not an isolated cost estimate for the validator. Keep the checks. Reader adds two requests and 27 ms on first use. No browser median crossed both investigation limits. Keep type checking separate from hot edits. Recheck Reader on representative networks before hosted rollout.

### Reproduction

1. Use separate clean directories. Install from each lockfile and build each revision as above. In the candidate run `npm --prefix web run check:assets` and `npm --prefix web run measure`. The CI gate follows static imports and HTML references, checks the two raw byte ceilings and requires a deferred Lab entry.
2. For the original app, copy only the candidate's `web/e2e/host.py` into the same path under the control. In a disposable copy of the candidate Playwright config change the workspace server's working directory to the control root. Keep the candidate test and browser. Run the same measure command. Compare the resource logs and each manifest with the output files. Keep ports free and start fresh hosts.
3. Time production build commands as above and candidate `./node_modules/.bin/tsc --noEmit` separately. To reproduce the edit comparison use disposable sources, an open standalone chat and the same Chromium. Change the visible “Standalone chats” label five times. Time from file write to the new text in the page on an animation frame. Rebuild and reload the original each time. Use the [development proxy](../web/README.md) and React refresh for the candidate. Restore sources and rebuild before further tests.

## Integration check after the cost projection update

[PR 62](https://github.com/DG-creative-lab/agent-assurance-lab/pull/62) reached main during migration. Repeated the same five-run browser protocol against `dfb3e07` and the integrated `aacacfd` build. All 33 control tests passed. The additional cost details and checks live in the deferred Lab. The earlier build and edit timings above predate this integration.

| Journey | Main first (ms) | Candidate first (ms) | Main repeat (ms) | Candidate repeat (ms) |
| --- | --- | --- | --- | --- |
| Chat | 158 (151–287) | 117 (110–145) | 66 (60–69) | 69 (67–70) |
| Commerce | 68 (63–70) | 70 (62–72) | 62 (59–66) | 65 (62–77) |
| Reader | 70 (67–84) | 92 (89–105) | 62 (60–64) | 73 (68–82) |

Main loads 591,153 JS bytes (591,453 transferred) on every route. Initial JS remains 395,735 bytes (396,035 transferred), a 33.1% reduction. Reader loads another 228,850 JS bytes for 624,585 total (625,185 transferred). CSS sizes and request counts match the previous table. The app keeps the smaller initial load at a median 22 ms first Reader cost on loopback. The samples do not predict internet or provider latency.
