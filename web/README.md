# Local investigation workspace

[Home](../README.md) · [Source options and limits](../docs/market-and-integrations.md) · [Evaluation protocol](../docs/commerce-pilot.md)

Run from the repository root with Python 3.12+, Node.js 22.18+ (22.x or 24+) and npm. The install needs registry access or a populated npm cache. After installation the build and Rules mode run offline. A configured personal workspace starts in billable OpenAI mode.

```sh
npm --prefix web ci
make workspace
```

Open [127.0.0.1:8765](http://127.0.0.1:8765). Use `make workspace PYTHON=.venv/bin/python` to choose another interpreter. Stop with Ctrl-C. Restart after changing Python or rebuilding the web app.

The server binds to loopback and supplies one fictional analyst across local projects for eight hours. Any local process can act as this analyst. Chats, knowledge files, plans, briefs, saved checks and feedback persist in plaintext under `.local/projects/` or `.local/demo-projects/`. Unsent edits are temporary. Files go to the local Python process. Live planning sends the request and selected fields, including assumptions, to the chosen provider. Chats do not write to the evidence database. Downloads and CLI exports remain on disk. Links open external sites when clicked. Check URLs and remove sensitive information, including query strings, tokens, account details and private conversations, before importing. Use only authorised, public or sanitised material. Use no confidential client data in this preview.

## Organise a project

Choose **New project** and optionally add labelled context. **New chat** always opens a standalone conversation. Use **New chat in project** to stay in the project. Select the project name to see **Chats**, **Knowledge files** and **Artefacts**. Reopen a thread or select **Use in new chat** on a saved plan. See [the worked example and storage limits](../docs/projects.md).

Use **Find context** before sending a new message to search knowledge files and reusable plan fields. Inspect the result and select a source. **Auto method** chooses a planning emphasis. Expand **How this plan was prepared** on the latest reply to see which fields the planner used. Search uses SQLite FTS5 and keeps a plaintext cache beside each project.

## Explore learning and record feedback

Open [How Tess learns](http://127.0.0.1:8765/#system) outside projects or choose **Validation memory → System map** in a project. Switch between a merchant change, new evidence and a harness change. This fictional comparison illustrates the [architecture](../docs/learning-system.md) and uses no client records.

In a project, open **Check a claim**, supply a product and market and check the [dated file format](../docs/validation.md#in-a-project). **Save to validation memory** can link an observation and a prediction. Add a provisional label under **Project checks**. **Replay checks** highlights changed evidence and possible regressions. [See the workflow and limits](../docs/learning-system.md#working-validation-memory).

## Evaluation Lab

Choose a project in the [review inbox](http://127.0.0.1:8765/#lab/inbox). **Cases** opens the original evidence. **Knowledge** shows the dated merchant file format. Upload a new copy of a cited page to start an offline source check. See **Activity** for results and skipped events. **Acknowledge** clears a reminder without changing a decision.

Only the local operator sees [platform evaluations](http://127.0.0.1:8765/#lab/evaluations). Browse by question, inspect a recording or explicitly start a simulation. The visitor server has no platform grant. See the [access and event contracts](../docs/evaluation-lab-design.md).

## Chat model and memory study

Use the [model picker](../docs/identity-and-access.md) to choose offline Rules or GPT-6.1 Terra. Start the separate visitor workspace with `make demo`. **Evaluations → Which memories support the answer?** contains a recorded run and controls for new synthetic comparisons. See [setup, boundaries and first GEPA results](../docs/investigation-agent.md).

## Plan or start directly

- **Plan investigation** accepts a question or a campaign brief. Choose guided questions, a draft test plan or one query. An exact shopper question stays intact. Labelled lines such as `Market: UK` prefill empty fields. Explicit values take priority. Review all proposed fields, especially after editing a brief. See the [human involvement model](../docs/investigation-workflow.md).
- Try **Load example brief**, open **Check a public Shopify listing**, select **Load Roastworks observation** and click **Review plan**. The hypothetical shopper wants only decaf. The dated public record has no SKU. Review the merchant page for the composition. For a different product, supply the public product page URL without tracking parameters, observation date and saved [Ajax Product JSON](https://shopify.dev/docs/api/ajax/reference/product). The planner never fetches the supplied URL.
- Edit a proposed query and select **Record an observed answer** only after you have a real observation. The question, market and product carry over. The answer must be supplied separately. The method chosen for planning sets the emphasis. The investigation still runs the currently enabled checks. Use **Record observation** to bypass planning.
- **Evaluations → How do search routes change a recommendation?** compares three routes. Change access, delivery capacity or the selection rule. Inspect a regression, export the protocol and trials, then use **Replay file** to reproduce the results locally. [Study design and public merchant checks](../docs/consideration-study.md) explains the denominators and data limits. **Single cases** contains the original interactive examples.

## Try the workflow

1. Inspect the [Which? case](https://www.which.co.uk/news/article/can-you-get-a-good-deal-in-the-sales-using-ai-aJecz4r1AkR4). The date and wording are from a published account and a paraphrase. The difference in reported prices warrants a check. It cannot identify the cause.
2. Choose **Sources** or **Record observation**. Record the origin and permitted use. Supply a product name and one observed answer, or log an unsuccessful attempt with its reason. The [observation guide](../docs/observations.md) covers sampling, corrections and retries. Each JSON file must be under 1.9 MB. Large or malformed reports may require a smaller export.
3. Optionally copy a requirement from the question and corresponding words from the answer. Compare the same seller and currency. Use a leading £, $ or € or a GBP, USD or EUR prefix in the original answer for a price check. Enter amounts as plain decimal numbers. Record the landing date, seller, URL and exact SKU when available. Leave unknowns blank.
4. Inspect the brief and citations. **Plan a retest** opens a checklist. **Record a new observation** creates a linked follow-up. Changes to recorded inputs such as market, seller, intended SKU or model flag a separate comparison. Inspect the timing, terms, actual seller and variant yourself. A match cannot close a case automatically.
5. **Evaluations → Where did a single journey break down?** includes two deliberately imperfect simulated journeys. These do not appear in case history or exports.

## Accepted answer files

- [Profound v2](https://docs.tryprofound.com/rest-api/reports/query-answers-v2) accepts a JSON object with one row in `data`. Include `run_id`, `date`, `region`, `model.name`, `prompt`, `response` and any `citations` as HTTPS URLs. Select a single run in the authorised export. There is no Profound account connection.
- [OpenAI Responses API](https://developers.openai.com/api/docs/guides/tools-web-search) accepts a completed response object with assistant output text. The parser reads URL citations, model, date and ID. Supply the original prompt and market. This is labelled a model test.
- [SerpApi](https://serpapi.com/google-ai-overview-api) accepts a successful Google or Google AI Overview response with overview text blocks. Check the market against the file and supply the original query if missing. The importer reads headings, snippets, nested lists and reference links. Tables, images, product cards and claim-to-citation alignment may be absent. Keep the original file for review.

## Research probes

From a project, start a **New probe** in **Sources** or choose **Run research probe** under a planned question. Preview the exact question, surface, country, funding and request limit before authorising potentially billable use. [Provider comparison, credentials and evidence limits](../docs/research-probes.md) cover Responses, Google AI Overviews and Google AI Mode. The visitor demo uses a separate one-run key for probes and never uses a personal server key.

## Review a claim

Open a saved project answer and select **Review a claim**. Save a [dated source and your verdict](../docs/evidence-quality.md) before a blind [independent check](../docs/independent-reader.md). **Investigate across sources** can check up to two matching saved passages. Review the funding and the text before approving a model request. The text export includes analyst verdicts and merchant receipts. Read independent assessments and investigation results in the project.

**Evaluations → When is the merchant evidence sufficient?** replays selected public research claims. Switch between one and two passages to compare requests and time offline. See [study limits](../docs/evidence-sufficiency.md).

## Active observation acquisition

Open a saved project brief and select **Review next step**. Preview missing merchant details locally. **Approve one read** authorises a single public Shopify catalogue request in the personal workspace. The visitor demo stops at preview. Inspect **Sources → Merchant checks** for results and interruptions. See [what leaves the project and how to recover](../docs/active-acquisition.md).

## Optional one-shot collection

The two search commands below contact external services only when explicitly run. Credentials are entered at the terminal prompt. Use a trusted interactive terminal, a public query and a property you have permission to access. Use fresh filenames to avoid overwriting earlier observations. These adapters have offline contract tests. Account access, provider responses and charges still require validation. There is no scheduled polling, secret storage, in-app billing or automatic retry.

For [Google Search Console](https://developers.google.com/webmaster-tools/v1/searchanalytics/query), supply a short-lived OAuth token with the `webmasters.readonly` scope. Replace the property and dates. Import the output under **Sources → Google Search Console**. It contains the request and up to 100 page rows for web generative AI results. This is an aggregate report with no answer text.

```sh
mkdir -p .local
python3 -B -m assurance_lab.commerce.adapters.search_console sc-domain:example.com 2026-11-01 2026-11-30 > .local/search.json
```

For a **potentially billable** SerpApi query, the flag permits a Google search and at most one immediate request for the Overview. A missing Overview yields no usable case. Check the provider's request history and charges before repeating an uncertain attempt. Import a successful result under **Sources → Google AI Overview**.

```sh
mkdir -p .local
python3 -B -m assurance_lab.commerce.adapters.serpapi 'best decaf pods for Original machines' --country gb --language en --device desktop --allow-billable-search > .local/overview.json
```

## Step 4B · Check one Shopify variant

The optional [Shopify Storefront API](https://shopify.dev/docs/api/storefront/latest) connector makes one read-only GraphQL request. Run it only for a store you are authorised to check. Supply the store's myshopify.com domain, product handle, numeric variant ID and two-letter country code. Use a fresh local filename. No token or cookies are read. Stores that require authentication will need a separate approved connection.

```sh
mkdir -p .local
python3 -B -m assurance_lab.commerce.adapters.shopify example.myshopify.com product-handle 123456789 GB > .local/variant.json
```

The example arguments are placeholders. The adapter requests the first 100 variants, checks the returned country and handle, and requires an exact variant ID. Missing matches, API errors and market changes yield no usable file. It has no checkout, purchase or retry path.

1. Open **Record observation** and record or import the original answer. Use the country code as market, the store domain as seller, the matching intended SKU and the catalogue currency. The brief supports GBP, USD and EUR. Supply the independently known variant ID when available because a store can reuse a SKU. A mismatch blocks the import.
2. Expand **Check the shopper’s needs against Shopify** and attach the file. If the question requests a specific option, copy its value into **Requirement in request** and enter the exact option name, such as Size. Add the shopper's inclusive item budget only if the request states it. Check the currency, meaning and association manually. Shipping, discounts and tax treatment are outside this check.
3. Availability and the recorded constraints are evaluated against the submitted listing. Different dates leave the combined result unknown. A shared UTC date is a coarse screen. Verify timing before relying on a match. Record the actual selected SKU and store price separately. Only label feedback when directly supplied by the buyer.
4. Plan a retest, record one change or a repeat, and collect a fresh file. The brief identifies changed comparison inputs. Both briefs stay in the project. Export a copy for review.

To check transport without merchant credentials, run the following against [Shopify's fictional demo store](https://shopify.dev/docs/storefronts/headless/mock-shop). The demo catalogue may change. The output is marked synthetic and rejected by customer investigations.

```sh
python3 -B -m assurance_lab.commerce.adapters.shopify mock.shop slides 43695710371862 CA
```

For the separate [routing experiment](../docs/shopper-outcomes.md), open **Evaluations → Where did a single journey break down?** and change the headphone budget from £80 to £45. No network access is needed for that experiment.

## Adding a feature

Use `npm --prefix web run check` for type checking, lint and formatting. Write new application code in strict TS or TSX. Start with the response contract, exercise success and failure with fixtures, then type the component and its callers. The source check rejects new untyped application and test files. Run the [CI checks](../docs/ci.md) and compare the [offline baseline](../docs/frontend-baseline.md). See the [migration evidence and rollback rehearsal](../docs/frontend-readiness.md).

Run `npm --prefix web test` for the Vitest helper, contract and component suites. The six helper suites and the Python-backed skill replay and cost projection suites retain their original assertions. Vitest renders the actual TSX components. Use a small synthetic response with explicit fields in a `.test.tsx` file, pass the API as a prop and assert visible results and request order. The setup rejects unplanned fetch calls. Keep real execution settings and private data out of fixtures.

### Browser checks

From `web`, install the pinned engines once with `npm exec -- playwright install --only-shell chromium firefox webkit`. Run `npm run build` before these checks.

| Command | Coverage |
| --- | --- |
| `npm run e2e` | Full Chromium suite and focused Firefox and WebKit journeys |
| `npm run e2e -- navigation.spec.ts` | Keyboard and navigation journeys on all three engines |
| `npm run e2e -- --project=webkit` | WebKit alone. Substitute `firefox` or `chromium` for the other engines. |
| `npm run measure` | Five Chromium comparison samples |

The fixture serves disposable workspaces and demos on loopback ports 18765 and 18767. The development proxy also uses 5173 and 18766. The Python hosts block outbound connections and omit personal configuration. Playwright saves failure traces and screenshots under `.local/browser-results`. Use the project name in the failing test to repeat the same engine.

The [navigation tests](e2e/navigation.spec.ts) exercise both mobile drawers, direct bookmarks, Back and Forward, draft isolation, revoked access, restricted visitor recordings and narrow results tables. Drafts are held in tab memory by tenant, project and chat. Reloading clears them. History contains only the destination.

The [accessibility milestone](https://github.com/DG-creative-lab/agent-assurance-lab/milestone/1) passed 48 local browser checks against the changes integrated with `main` at `e03a9eb`. Chromium passed 32, Firefox passed 8 and WebKit passed 8. Each engine ran the same eight navigation journeys.

An offline Chromium scan with axe-core 4.10.2 at 390 × 844 flagged `scrollable-region-focusable` on both `#lab/lessons` and `#lab/validation`. The repeat scan after the fix reported zero violations on these two pages using the WCAG 2.0 and 2.1 A and AA tags. This was a targeted local scan. The ongoing browser tests check behaviour directly, including left and right scrolling because WebKit originally accepted focus without scrolling.

Before release, check both menus and the Lessons and Validation tables with a physical keyboard and a screen reader on a real device. Confirm focus, spoken names, column announcements and horizontal navigation. Playwright WebKit covers engine behaviour. Safari and iOS still need device checks.

## Frontend development

For optional React hot updates, first build once with `npm run build` in web. Run `npm run dev:host` and `npm run dev` there in separate terminals. Open http://127.0.0.1:5173. This development proxy accepts same-origin JSON calls to the disposable Rules host on 18766. Its temporary projects disappear on shutdown. Keep credentials out of this mode. Test callbacks and access using the production browser checks.

The normal make targets need no Vite process. Python takes a snapshot of the Vite manifest, entry HTML, icon and reachable JS and CSS at startup. Restart after rebuilding. On an incomplete build, run `npm ci` and `npm run build` in web before restarting the matching Python revision. See [rollback](../docs/decisions/0008-frontend.md#sequence-and-recovery).

### API coverage

Use [post](src/shared/api.ts) with a feature-owned Zod Mini schema. Parse unknown input once and derive component types from the output. Keep server-provided export text intact. Set readOnly only for a side-effect-free request. Never automatically retry a write or log credentials.

| Boundary | Contract |
| --- | --- |
| projects, new-project, open and catalogue | [Shell projections](src/app/contracts.ts), including scope consistency on open |
| connect/begin, finish and forget | [Ephemeral connection](src/features/connection/api.ts) |
| Message, planning, upload, project knowledge and review | [Chat](src/features/chat/contracts.ts) and [knowledge](src/features/knowledge/contracts.ts) projections |
| Observation, acquisition, probe and traffic | Source attempts, plans, approvals, usage, receipts and state |
| Evidence, reader and validation | Claim, passage, ordered steps, review, feedback and replay contracts |
| Lab history, release, recording and simulations | [Viewer contracts](src/features/lab/viewer.tsx) and [simulation responses](src/features/lab/simulations.ts) |

[Workspace actions](src/app/contracts.ts) map allowed endpoints to response schemas. The Lab validates recordings inside the deferred viewer so ordinary chat does not load the study schemas. The paired simulation preserves the host JSON for replay, including integral floats.

The sole standalone script is [the independent review template](challenge-review.html). The evaluation team maintains its inline JavaScript for direct offline use and the Python template consumer. Keep the blind packet placeholder and content policy intact. The browser suite downloads the form and saves a draft without network access. The Python suite covers generation and review import. The ESLint configuration remains a Node module. Vite emits browser JavaScript in the ignored dist directory.


### Reading the historical studies

The Lab maps catalogue IDs to reviewed components. Python still decides which studies a visitor may read. The viewers validate the fields they display and reject incomplete joins. They do not establish publication approval or authenticate an archive. The original skill JSON and its verified identifier come from the server.

Some historical viewers retain authored explanations, case names, initial selections and comparisons for a particular panel. Check those against the saved panel before replacing a recording. Cost views show the supplied scenario estimates in microdollars converted to USD. They do not fetch current prices or approve a run. See [versioned projections](../docs/cost-study.md) for measured usage, simulated estimates and separate assessments. Server annotations and archive relocation remain separate work in #34 and #33.
