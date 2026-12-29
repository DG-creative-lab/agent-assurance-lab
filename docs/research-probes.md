# Research probes for AI answers

[Phase 1](roadmap.md) · [Observation schema](observations.md) · [Merchant check](active-acquisition.md) · [Controlled tests](../tests/test_probes.py)

Tess can collect a new answer for a question in an investigation plan. The analyst approves the exact wording and one surface. The result describes how that surface responded under the recorded conditions. Natural shopper demand, a hidden shortlist, an endorsement and a purchase each require separate evidence.

See [evidence quality and the review queue](evidence-quality.md) for excluded answers, clean Google text, source eligibility and claim reviews. A completed OpenAI answer with one completed search and one unresolved extra event stays on a failed receipt for review. It contributes no mention score.

## Try a probe

1. Open a project in the [personal workspace](http://127.0.0.1:8765). Choose **Plan investigation** and **Run research probe** under a proposed question, **Sources → New probe**, or **Probe this question** in a saved brief. Standalone chats and the published example have no probe button.
2. Use public text. For example, ask “Which decaf pods fit an Original machine?” Set the country to GB and score a product or brand locally. If you name the target in the question, Tess flags the run as prompted. This is a literal text check and can miss aliases.
3. **Preview probe** stays local. Review the exact question, country, source, conditions, funding and request limit. The chosen chat model and Rules setting do not select or pay for a probe. **Approve one probe** separately authorises potentially billable traffic. Leaving the preview sends no provider request.
4. Open **Sources → Research probes** to inspect the receipt. Successful answers also open an investigation brief. **Reuse question** keeps the prompt for another surface or repetition. Every execution needs a new approval. An interrupted receipt should be checked against provider usage before closing it as unknown. Closing never repeats the request.
5. Use **Review next step** in the resulting brief for an independently scoped [merchant check](active-acquisition.md). A merchant read cannot explain why a model omitted an offer. Keep a dated checkout or landing capture separate.

A new question contains only the analyst-approved text and public market settings. No hidden brand instruction, files, prior messages, previous provider conversation or merchant observation is sent. Anything copied into the question will leave the project. Google probes use English, desktop and country targeting. An OpenAI probe gives the search tool an approximate country. Neither identifies a particular shopper's session or guarantees a city.

## Surface and cost contract

| Channel | Acquisition and accounting | Evidence limits |
| --- | --- | --- |
| OpenAI Responses | One [Responses request](https://developers.openai.com/api/reference/resources/responses/methods/create) using GPT-6.1 Terra (`gpt-6.1-terra`), low reasoning effort, store=false, at most 1,800 output tokens and one required [web search](https://developers.openai.com/api/docs/guides/tools-web-search). Retain returned model, source ID, time, text, URL annotations and available usage. | A model API sample. An incomplete response or missing completed search fails verification. No personal ChatGPT memory, UI or shopping controls are reproduced. |
| Google AI Overview | One fresh Google search through SerpApi. If the result contains a [short-lived page token](https://serpapi.com/google-ai-overview-api) without text, use it immediately for one detail call. [Both calls can count](https://serpapi.com/blog/understanding-ai-overview-data-from-serpapi/). Preserve both IDs when returned. | A search snapshot with an optional generated section. Organic links, a token alone or absent supported text cannot establish a missing brand. |
| Google AI Mode | One fresh [Google AI Mode](https://serpapi.com/google-ai-mode-api) search through SerpApi. No follow-up conversation. | A distinct generated-answer surface. Web-only quick results are unanswered for this study. |

The initial Google response and any Overview follow-up must agree with the requested engine for that step and the original query, country, language and device whenever those settings are returned. The follow-up may omit settings. A mismatched continuation token or conflicting settings fail the attempt without scoring the answer. The standalone SerpApi export applies the same checks.

The Google adapters request a cache bypass and extract supported headings, snippets, lists and reference links. Tables, shopping widgets and source-to-claim associations may be missing. The target check is literal and case insensitive. Inspect the wording before interpreting a mention. A missing answer never receives a visibility score.

Chat, research probes and standard OpenAI evaluations share the [Terra default](../assurance_lab/harness/adapters/live.py). Bootstrap supplies the model when previewing a probe. The approved request keeps that model and the capture records the model returned by the provider. There is no automatic fallback to a different model.

Check [OpenAI pricing](https://developers.openai.com/api/docs/pricing), credit expiry, usage and retention terms before approval. Account for model tokens and search charges. The first benchmark's cost estimates apply only to its original model. Request counts alone cannot establish a charge.

## Why direct SerpApi for the pilot

| Candidate | Evidence and trade-off |
| --- | --- |
| [SerpApi](https://serpapi.com/pricing) | Advertises 250 searches monthly on Free and 1,000 on Starter at $25/month. Existing Tess parser, explicit token follow-up and separate Mode engine make it the lowest-effort starting point. In the two-call Overview case the free allowance covers at most 125 such runs if unused elsewhere. |
| [Oxylabs](https://oxylabs.io/products/web-data) | Offers a trial of up to 2,000 results. [Billing depends on target and features](https://oxylabs.io/blog/feature-based-billing). Its [Google Search](https://oxylabs.io/products/web-api/scrape/serp/google) and [AI Mode](https://oxylabs.io/products/web-api/scrape/serp/google-ai-mode) routes merit a matched trial. Confirm eligible targets, parsing and actual trial credits first. |
| [DataForSEO](https://dataforseo.com/pricing/google-serp/google-ai-mode-serp-api) | Advertises AI Mode from $1.20 per thousand at the queued tier. Compare latency and [Overview retrieval](https://docs.dataforseo.com/v3/serp/google/organic/live/advanced/) separately. A headline queue price does not measure cost per usable answer. |

[SerpApi MCP](https://serpapi.com/integrations/mcp) exists. MCP provides tool discovery and a common invocation interface. It still uses provider credentials and quota. The direct API gives this small collector explicit control over selected fields, continuation tokens, the second request, errors and evidence provenance. If Tess later serves several agent clients, expose a narrow preview tool and a receipt lookup through MCP. Keep execution authority in the project service. Never give a model a generic billed search tool with an unbounded loop.

## ChatGPT, Profound and accounts

[OpenAI distinguishes custom GPTs in ChatGPT from API applications](https://help.openai.com/en/articles/8554407-gpts-in-chatgpt). [Logged-out access](https://help.openai.com/en/articles/9125172-the-chatgpt-home-page) depends on location and network. It does not establish automation permission. The consumer terms for [Europe and the UK](https://openai.com/policies/eu-terms-of-use/) and [other regions](https://openai.com/policies/row-terms-of-use/) restrict automated extraction and account sharing. Tess uses no consumer login, browser bot, shared account, session cookies or automated ChatGPT harvesting.

[Profound describes browser-based tracking](https://www.tryprofound.com/articles/profound-vs-athenahq) separately from [panel-based prompt volume estimation](https://www.tryprofound.com/engineering/how-we-turn-raw-panel-data-into-prompt-volumes). These are vendor statements. The cited pages do not establish its login state, specific platform agreements or permission for Tess to repeat its methods. Use a permitted human observation or a licensed export with documented collection conditions for consumer-surface evidence. Tess already accepts individual Profound runs. Keep panel estimates, rerun prompts and actual shopper interactions separate.

| Environment | Account choice |
| --- | --- |
| Developer loopback | The personal server can use existing owner-only configuration. OPENAI_API_KEY funds Responses. Optional SERPAPI_API_KEY supplies the 64-character hexadecimal SerpApi key in the same private .env.local file. Set `SERPAPI_FREE_ONLY=1` alongside the personal search key for free-only operation. Restart after changes. No key is required for preview. |
| Visitor on their own trusted machine | The demo ignores personal credentials. A one-run provider key can be entered at approval on a trusted local instance. A missing personal configuration also uses this path. The browser passes it to the local server in a header. Keys stay out of receipts. This is separate from the chat connection. For a shared or hosted demo, use offline replays until identity and per-visitor isolation are in place. |
| Production proposal | Use dedicated server-side [API projects and service accounts](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform) for the application, with separate environments, tenant quotas, a secrets manager and a charge ledger. Arrange licensed search access and redistribution rights. Use approved delegated connections where supported. Avoid collecting customers' raw keys on a hosted service. Review [key safety](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety) and [service restrictions](https://openai.com/policies/services-agreement/). |

With free-only mode on, the local server checks the [SerpApi Account API](https://serpapi.com/account-api) on approval before each Google probe. An active free plan must have enough monthly searches for the maximum number of requests, excluding extra credits. If the check fails, Tess sends no question. The receipt counts the account check separately. This is a point-in-time check, not a quota reservation. It does not govern visitor keys or standalone CLI tools.

SerpApi receives the key in the server-to-provider query string. Keep request logs and intermediary tracing off or redacted. The loopback pilot has one fictional analyst and local plaintext storage. Other local processes can reach it. Approval here records a user interaction. Hosted proof of authority, budget reservation, contractual permissions and independent billing reconciliation remain open.

## Implementation and evaluation

The [domain policy](../assurance_lab/commerce/domain/probes.py) fixes the channel and limits. [Bootstrap](../assurance_lab/bootstrap.py) checks the project and enabled AI Visibility method, binds credentials only on approval and wires [direct adapters](../assurance_lab/commerce/adapters/probes.py). The [collector](../assurance_lab/commerce/application/probes.py) checks authority before each request. The [project service](../assurance_lab/projects/application.py) shares the merchant reservation and recovery mechanism.

The project routes plan-probe, approve-probe and close-probe use the current project revision. Preview binds actor, scope, question, target, chat, market, channel and funding for five minutes or until a revision, date or process change. Approval stores a pending probe/v1 receipt before dispatch. A repeated approval retrieves the same receipt. A completed attempt creates an observation/v1 research probe and, only for an answer, a normalised brief. No raw envelope or page token is retained. Repetitions count the same channel, country and exact question within one project. A new probe is a new assignment. Unresolved pending or closed-unknown receipts remain visible separately from completed observation counts.

The [first benchmark](uk-shopping-benchmark.md) used GPT-5.4 mini. The [matched follow-up](uk-shopping-comparison.md) repeated the ten questions twice with Terra and both Google surfaces. Keep the original model, collection window and rejected requests visible. Any later study of consumer UI agreement needs separate permitted captures and independent review.
