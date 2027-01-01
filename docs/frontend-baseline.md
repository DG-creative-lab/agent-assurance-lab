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
