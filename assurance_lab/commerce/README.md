# Commerce investigations and evaluations

[Local workspace](../../web/README.md) · [Pilot](../../docs/commerce-pilot.md) · [Source research](../../docs/market-and-integrations.md)

The [composition root](../bootstrap.py) binds a project, rechecks its current actor and enabled methods per request, and injects method functions through [commerce ports](ports.py). The workspace module stays independent of products.

- **Investigate** takes a supplied answer and a comparison. AI Visibility checks a literal target with word boundaries. Recommendation Fit compares one analyst-selected requirement excerpt to the reported wording, ignoring case. Both can run independently. The commerce domain checks prices using decimals and compares exact variant identifiers. These checks cannot verify semantics, source authenticity, seller identity, hidden candidates or purchases.
- **Evaluate** runs a replaceable selector with only a mission and delivered offers. The default offline fixture ignores device compatibility. The evaluator has expected attributes and checks inclusion, fit and simulated variant selection. A fixed subset approximates retrieval. It does not perform a source search. These examples exercise the rules without estimating live agent performance.
- **Traffic** accepts a specific Search Console report separately from the answer endpoints. The optional search, traffic and Shopify CLI adapters collect files outside the web application. Project briefs can also request a [single approved Shopify read](../../docs/active-acquisition.md).

[Step 4B](../../docs/shopper-outcomes.md) adds a country-specific Shopify variant snapshot to a supplied answer. An analyst links the intended SKU and store. Recommendation Fit is required to check the variant. The selector experiment has its own endpoint, requires both methods and accepts only a synthetic budget. The selector gets the delivered alternatives and the evaluator has the full market for comparison.

The [paired protocol](../../docs/consideration-study.md) supports export and deterministic replay. The [Ajax product importer](adapters/public_product.py) supplies listing context for draft plans and does not infer currency or shopper selection.

The commerce checks remain stateless. The separate [project module](../../docs/projects.md) saves chats, plans, normalised briefs and [explicit validation memory](../../docs/learning-system.md#working-validation-memory) on local disk. The [property checker](domain/validation.py) requires structured current records. A successful check establishes consistency with those records. Step 2 and Step 3 retain their synthetic-only storage and replay contracts. The [observation ledger](../../docs/observations.md) records attempts and merchant revisions locally. Hosted investigations still require scoped export, retention and access tests. Before performance claims, register a separate replayable commerce protocol with independent labels and complete trial accounting.
