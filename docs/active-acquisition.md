# Active observation acquisition

[Phase 1](roadmap.md#phase-1-acceptance-cases) · [Observation history](observations.md) · [Commerce pilot](../web/README.md) · [Acceptance tests](../tests/test_acquisition.py)

**Decision under review.** Can the merchant’s catalogue confirm the terms of the exact variant in a saved investigation? A public read can establish what the store returned for that market and moment. Evidence of a shopper’s destination, satisfaction and purchase comes from separate sources.

## Run one check

1. In the [personal workspace](http://127.0.0.1:8765), open a project and save a permitted answer with **Record observation**. Use a two-letter country code or a recognised market such as UK. For Shopify, use the seller’s myshopify.com domain. Keep private conversations and credentials out of this pilot.
2. Open the saved investigation and choose **Next observation → Review next step**. This step is local. The published example, standalone chats and simulations cannot execute this workflow. The visitor demo can preview a request.
3. Follow the evidence request or confirm missing merchant details. For a past case, **Check today’s listing separately** explicitly changes the question. Identify the store, product handle, numeric variant ID and SKU independently. A mismatched saved identifier requires a correction in Sources.
4. Review the destination, scope and cost before choosing **Approve one read**. Approval means you have permission to read that public listing. Backing out sends nothing. A new lookup always needs another approval.
5. Inspect the result under the original observation or **Sources → Merchant checks**. The brief export includes receipts. Opening, exporting and replaying a saved brief run offline.

## What Tess chooses

The [decision rules](../assurance_lab/commerce/domain/acquisition.py) are deterministic. This first policy uses a qualitative assessment of which source can resolve the gap. It does not assign a probability of success.

| Situation | Next step |
| --- | --- |
| Unconfirmed permission, unresolved request or store access denied today | Pause. Resolve permission or the outstanding receipt first. |
| An observed SKU mismatch or negative buyer feedback | Ask for the actual destination or the unmet need. A separate current catalogue check remains available. |
| An authorised, variant-confirmed file covers the requested date, or a successful read already covers today for this brief | Reuse the saved reference. Confirm timing separately. |
| Historical question without contemporary evidence | Request the merchant’s dated record. Treat a fresh baseline as a separate observation. |
| Incomplete or unsupported identity | Ask only for missing identifiers or request a corrected record. No URL from the answer is followed. |
| Current, identifiable Shopify variant | Offer one read for approval. Check country, handle, exact variant, SKU and currency before retaining evidence. |

An unavailable product, ambiguous match, denial, timeout or malformed response creates no merchant finding. A verified listing that explicitly reports unavailable stock is an observed fact. A same-day option or budget check is coarse. It cannot verify an exact earlier price, shipping, checkout, eligibility for a hidden shortlist or recommendation lift.

## Execution and recovery

The [project application](../assurance_lab/projects/application.py) receives the planner and collector through ports. [Bootstrap](../assurance_lab/bootstrap.py) checks evidence import, study preparation, evidence access and Recommendation Fit. The [commerce use case](../assurance_lab/commerce/application/acquisition.py) receives the fixed [Shopify adapter](../assurance_lab/commerce/adapters/shopify.py). No model or project document can select a transport or grant approval.

All three actions use the existing project POST route, current revision and local session.

| Action | Additional inputs | Effect |
| --- | --- | --- |
| plan-acquisition | artefact, goal (original or current), details for missing identifiers | Local guidance or an expiring preview. No persistent write. |
| approve-acquisition | id from preview and literal approve=true | Reserve a pending receipt, recheck authority, issue at most one request and record the result. |
| close-acquisition | id of an interrupted receipt | Record an unknown outcome without calling the store. An in-flight request cannot be closed. |

A preview expires after five minutes, on restart, UTC day change, source change or project revision change. It is scoped to the project, actor and exact server-held plan. The store sees a fixed GraphQL query for the product handle and country. The adapter inspects up to 100 returned variants locally. It uses a 20-second socket timeout, a 2 MB response limit, no redirects, no provider keys and no automatic retry. The timeout applies to socket operations, not the full duration of the workflow. The paid-call budget is zero.

Each collection/v1 receipt records the basis digest, source brief, actor, approval time, plan, constraints and status. Completed attempts include duration and completion time. A verified result adds the normalised snapshot, source revision and scoped check. The original brief remains immutable. Receipts live in the local plaintext project manifest separately from answer assignments. A correction during collection discards the result. A duplicate approval reopens an existing receipt under current authority.

If access disappears after dispatch, the server stops processing and the reservation may remain pending. After an interruption, reload, inspect the receipt and use **Close interrupted request as unknown** if appropriate. A reservation alone cannot prove that a request reached Shopify. Any fresh attempt requires review.

## Limits and next field test

The [local pilot](projects.md#storage-and-limits) has one fictional analyst and assumes a single server process. A local process can act as that analyst. This is a workflow confirmation, with no hosted proof of human identity or organisational consent. Preview capacity is bounded and unapproved previews may be evicted. The merchant check never makes paid searches. [Research probes](research-probes.md) are separately approved and can incur charges. There is no autonomous polling, checkout or merchant change.

Offline tests use disposable projects and controlled HTTP responses. A separate [fictional storefront check](../web/README.md#step-4b--check-one-shopify-variant) exercises transport only. The next field test needs an authorised real seller and one contemporary shopper or probe capture. Have an independent reviewer identify the last verified step, a plausible alternative and the next useful observation.
