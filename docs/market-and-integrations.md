# Step 4 · What would a merchant pay to find out?

[Build map](build-map.md) · [Try the workspace](../web/README.md) · [Pilot and evaluation protocol](commerce-pilot.md)

**Research snapshot · 24 December 2026**

Start with a retailer or agency that already monitors AI answers and can check the destination store. Give the analyst a way to answer one question quickly. **When an assistant recommends a product, does the shopper reach the offer they were promised?** The proposed first customer, workflow and success criteria below need validation. This research used public materials and the supplied screenshot. We have no private product access, vendor contract, validated real merchant or answer-provider response or customer interview yet.

A concrete example comes from [Which?'s October shopping test](https://www.which.co.uk/news/article/can-you-get-a-good-deal-in-the-sales-using-ai-aJecz4r1AkR4). Its team reported a £919.08 Microsoft Store offer in a ChatGPT answer and £999 after following the link. A visibility report could count the brand mention as a success. A merchant needs to know whether the £79.92 discrepancy survived a check of seller, configuration, promotion and time. This case is available from the Commerce project’s Chats tab. It is an attributed summary. The publication date is all we have, and the original session, exact SKU and cause remain unknown.

## Where Profound gets its data

These are vendor descriptions. Each collection method answers a different question.

| Signal | Collection and availability | Appropriate use here |
| --- | --- | --- |
| What did an engine answer? | Profound describes [browser-based collection](https://www.tryprofound.com/ai-instructions) for [tracked prompts](https://www.tryprofound.com/features/answer-engine-insights/prompt-tracking). Its [v2 answers endpoint](https://docs.tryprofound.com/rest-api/reports/query-answers-v2) can return the run, prompt, platform, date, region, answer and citations. | Use an authorised export to open a case. The observation applies to that run. Verify device, logged-in state, personalisation, refresh rate and coverage with the vendor. A tracked prompt gives no population frequency. |
| What do people ask? | The [prompt volume methodology](https://www.tryprofound.com/engineering/how-we-turn-raw-panel-data-into-prompt-volumes) describes estimates from licensed, opt-in consumer panel data. | Use demand estimates to prioritise missions. Ask about geography, sample bias, weighting and redistribution rights before licensing. Never use tracked-run counts as shopper volume. |
| Which products surface? | [Profound Shopping](https://www.tryprofound.com/features/shopping) tracks products and retailers at SKU level. [Analytics capabilities](https://docs.tryprofound.com/mcp/capabilities/analytics-capabilities) describe access to reports. | Ask for product-level exports with the actual destination link. Check the selected variant separately. |
| What happened on a site? | [Personal Agent Experience](https://www.tryprofound.com/blog/introducing-personal-agent-experience-in-profound) describes a site pixel and a detection model for visits from agents including Muse and Dots. [GA4 integration](https://www.tryprofound.com/integrations/google-analytics) brings in business metrics. | Treat detection as a classification. A visit alone cannot recover a private prompt or establish which answer caused a sale. Require confidence estimates, event definitions and permission for any linkage. |

**Step 4B update.** The [shopper outcome protocol](shopper-outcomes.md) refines the product thesis. A beneficial exclusion, a verified suitable offer and a satisfied shopper are distinct outcomes.

**Buy or build.** For the pilot, accept a customer's authorised run export. In parallel, price a small set of third-party search captures. Build the merchant comparison, evidence limits and retest workflow ourselves. Revisit browser collection and demand panels only if customers need them and permitted access, coverage and economics are demonstrable.

## Competition and interaction design

| Product | What a user can do | What to test in our product |
| --- | --- | --- |
| [Profound](https://www.tryprofound.com/) | [AI Marketer](https://www.tryprofound.com/features/aim) ranks opportunities weekly, turns accepted work into projects and delegates tasks for review. [Agent runs](https://docs.tryprofound.com/agents/workflows/workflow-runs) make execution inspectable. [Enterprise packaging](https://www.tryprofound.com/pricing?tier=agencies) combines prompt tracking and agent capacity. | Can a lead go from an exception to a decision with evidence still visible? Let the lead approve an investigation before authorising any external work. |
| [Analyze AI](https://www.tryanalyze.ai/features/agent-builder) | Reusable agent recipes, triggers and brand context. [Plans](https://www.tryanalyze.ai/pricing) package tracked and ad hoc prompts, analytics and content work. | Offer a repeatable investigation for wrong-variant links. Carry requirements and scope into a retest. Require a fresh observation. |
| [Peec AI](https://docs.peec.ai/intro-to-peec-ai) | Prompt and competitor tracking and source discovery. Its [collection guide](https://help.peec.ai/article/whats-the-difference-between-chatgpt-and-chatgpt-5-search-iw6szghrzz5lu7a02y6bisw4) distinguishes a ChatGPT interface observation from a search-enabled model call. | Keep the collection method beside the result and in the exported brief. Avoid a combined score across these sources. |
| [AthenaHQ](https://athenahq.ai/platform) and [AI Sales Assurance](https://app.aisalesassurance.com/agentic-commerce-monitoring) | AthenaHQ connects visibility and shopping metrics to actions and oversight. AI Sales Assurance compares agent-facing product information with storefront data. | Test whether a merchant values a repeatable case across vendors, with evidence from both ends of the link and a clear reason to keep it open. |

The [Analyze AI review of Profound](https://www.tryanalyze.ai/blog/profound-ai-review) is useful for its screenshots, prompt drill-downs and account-management questions. It is written by a competitor. Its GA4 criticism conflicts with [Profound's current integration page](https://www.tryprofound.com/integrations/google-analytics). Profound also [markets to agencies](https://www.tryprofound.com/pricing?tier=agencies). Verify switching, export permissions and client isolation in a demo before treating any of these as gaps.

**Positioning hypothesis.** Tracking SKUs, generating content and adding an agent sidebar are established offers. Our reason to be chosen would be a shorter path from a disputed recommendation to a defensible decision. Keep the shopper constraint, dated answer, cited destination, seller, selected SKU and applicable terms together. Show an alternative explanation, the person who can check it and what would count as resolution. Measure whether that changes a merchant's decision.

### What the user should experience

The supplied screenshot keeps navigation, the current task and a reviewable deliverable side by side. The useful interaction is that the user can inspect the output without losing the work behind it. The local pilot uses projects and chats on the left, the shopper's request and evidence in the centre, and an exportable brief on the right. On a phone they form one reading sequence. A structured input form keeps missing facts visible.

1. **First visit.** Open an attributed case. Offer manual capture or importing an existing answer. Label source and limitations immediately. A first-time user should see value before connecting an account.
2. **Decision.** Show the price or variant discrepancy with the original wording. Keep unknowns visible. A finding can be useful even when its cause is unresolved.
3. **Follow-up.** Carry over the mission, ask for fresh evidence, flag changed inputs and keep the earlier case visible. A person decides whether the explanation holds.
4. **Proposed agent behaviour.** Once controls are in place, monitor approved SKUs, cluster repeated discrepancies, suggest the most useful missing check and draft a ticket with sources. Show expected cost, permission and evidence before execution. Require review for any external action. The local pilot can request [billable planning drafts](identity-and-access.md). Observation checks use deterministic rules. No background monitoring runs.

## Integration choices

These are research options at the time of the review. For working paths and limits see [the local guide](../web/README.md). Classify every proposed acquisition using the [observation contract](knowledge-contracts.md#observation-contract).

| Surface | Available path and limit | Step 4 and next proof |
| --- | --- | --- |
| Google Search results | [SerpApi](https://serpapi.com/google-ai-overview-api) provides a third-party snapshot. An Overview may be inline or require a short-lived token. [DataForSEO](https://docs.dataforseo.com/v3/serp/google/organic/live/advanced/) offers another approach including asynchronous Overview loading. | SerpApi JSON import, opt-in CLI and [approved live probes](research-probes.md) for Overviews and AI Mode. Compare both vendors with contemporaneous browser checks for the same country, language, device and query. Log missing Overviews, cache age, useful links and cost per usable capture. Keep AI Mode separate. |
| Google site performance | [Search Console's API](https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms?hl=en) supports generative AI performance. A web request combines features including Overviews and AI Mode. [API fields and restrictions](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) include availability from May 18, 2026 and no average position for this scope. | Read-only CLI and a separate top-pages view. Use clicks and impressions to prioritise URLs. No individual answer, prompt attribution or Overview-only count. Reconcile an authorised property's totals with the console for the same dates. |
| ChatGPT and GPT models | Use a consented UI observation or licensed monitored run for a consumer surface. The [OpenAI Responses API with web search](https://developers.openai.com/api/docs/guides/tools-web-search) returns model output and URL annotations. [Product feeds](https://developers.openai.com/commerce/guides/submit-product-feeds) are a merchant input to discovery. | Manual capture, single Profound run, Responses file import and [active Responses probes](research-probes.md). Retain separate labels. Compare paired prompts before paying for automation. A feed submission cannot establish that an offer appeared. |
| OpenAI Dots | [Dots](https://openai.com/index/bringing-dots-to-more-people-in-chatgpt/) can work across apps and websites. [Enterprise activity controls](https://cdn.openai.com/pdf/how-dots-work-securely.pdf#page=17) concern authorised organisational activity. | Manual consented test only. Confirm the fields, rights and availability of any enterprise export. Do not infer access to consumers' sessions. |
| Meta Muse | [Muse](https://about.fb.com/news/2026/12/meet-muse-your-personal-ai-agent-now-in-the-eu/) acts across connected services. [Meta's Muse Spark model API](https://ai.meta.com/blog/introducing-muse-spark-meta-model-api/) concerns model access. | Manual consented test only. Ask about partner test environments and run exports. A model response cannot reproduce a shopper's personal connections. |
| Merchant evidence | A merchant-approved [Shopify product response](https://shopify.dev/docs/api/ajax/reference/product) can supply variant IDs, prices and availability in the storefront's locale. A feed describes the intended offer. A dated landing capture shows what was selected. | The [Storefront API](https://shopify.dev/docs/api/storefront/latest) connector imports a dated variant with seller domain, market, options, price and availability. The analyst records landing details. Still needed are merchant validation and applicable terms. Preserve the actual selected variant separately. A purchase requires its own authorised receipt. |

We found no documented public interface for querying arbitrary personal Muse or Dots sessions. This remains a partner-access question. Do not request a user's private chat archive, automate logged-in consumer accounts or mix inferred site visits into observed answer counts.

## Pilot decision before scaling

Proposed scope for one willing retailer and one agency analyst, subject to permissions and budget.

1. Select ten high-value shopping requests in one market across two categories. Include a wrong-variant risk, a changing promotion and at least one expected match. Agree on the correct SKU, acceptable terms and comparison window with the merchant before looking at responses.
2. Obtain a permitted monitored answer and one contemporaneous store capture first. Have a second person verify the product mapping. Record missing and conflicting fields. If we cannot join the two reliably, prioritise the merchant integration over additional engines.
3. Repeat across the sample. Keep provider errors, absent Overviews and ambiguous products in the assigned count. Track usable pairs per assigned check, cost per usable pair, reviewer disagreement and time to assign an owner. Treat this as a feasibility study, with no market-share claim.
4. Hand a lead an unfamiliar brief. Can they name the evidence, uncertainty, owner and next check without coaching? Compare time and decision quality with their current workflow. Re-run one corrected link and one unchanged comparison under matched conditions. Count unresolved cases explicitly.
5. Expand only after confirming data rights, realistic per-run costs, actionable findings and user preference for the workflow. A repeatable discrepancy supports investigation. Causal lift or revenue recovery needs a separate design and verified outcomes.
