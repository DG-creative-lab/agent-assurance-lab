# Which source should Tess open, and when should she stop?

## Protocol v1

This operator study uses [a frozen library and authored references](../web/src/discovery-cases.json). It is a closed archive experiment. No live customer search, release or cross-project retrieval. The question, UK scope, as-of date and eligible catalogue are visible at the start. The host filters later records, duplicate pages and passages, wrong markets and non-production references. Each card shows a title, publisher hostname, date and source type. Opaque handles change when the card order reverses. Only opening a card exposes its passage. Nothing follows the URL.

Each of ten questions runs twice with the same instructions, reversing the order and remapping the handles. Up to two opens and three decisions per investigation give a cap of 60 calls. No retries. A failed read stops. A decision can support, contradict, ask, withhold or escalate a conflict. The host requires at least one citation for support or contradiction. Asking, withholding and escalating can omit citations. Every citation supplied must quote an opened record exactly. The model declares a reason category for its action.

The reference specifies the expected final action and minimum set of sources. It favours the issuer for its own price and the named reporter for a question about a reported offer. It requires both dated records for a change. For unresolved cases the relevant passage establishes the nature of the gap. This rubric is intentionally strict. A different source can be informative without satisfying it.

- Count complete source sets and excess opens against this reference. Compare first-card and two-card selection by simple word overlap across titles, publisher, kind and date, breaking ties by newer date and then ID. The baseline only retrieves.
- Score the terminal action separately from source coverage and quote coverage. For every final action, including a deferral, the scorer looks for all reference phrases in the corresponding quotes, ignoring case. An action can pass while its quotes fail. Matching phrases alone cannot prove the conclusion. Keep failed and incomplete cases in the denominator.
- Report premature stops, unresolved searches at the cap, additional reads beyond the reference, first-choice and action stability, measured model calls, tokens and per-investigation p95. No release qualification.

## Results on 30 December 2026

[Inspect the source choices](http://127.0.0.1:8765/#lab/discovery) · [Saved Terra calls](../web/src/discovery-run.json) · [Policy](../assurance_lab/commerce/domain/discovery.py) · [Investigation loop](../assurance_lab/commerce/application/discovery.py) · [Behavioural tests](../tests/test_merchant_discovery.py)

**Source selection was stable across the two presentations. One final action differed.** The same ten questions appeared twice. The second reading changed both presentation order and source handles, so the experiment cannot isolate order from ordinary model variation.

| Measure | First order | Reversed |
| --- | ---: | ---: |
| All reference sources opened | 10/10 | 10/10 |
| Keyword ranking, first result only | 7/10 | 7/10 |
| Keyword ranking, first two results | 8/10 | 8/10 |
| Actions matching reference | 9/10 | 10/10 |
| Action and quote checks both passed | 9/10 | 10/10 |
| Stopped after one note | 8 | 8 |
| Used both notes | 2 | 2 |
| Missing required records or unnecessary opens | 0 | 0 |
| Calls | 22 | 22 |
| Input and output tokens | 24,984 | 25,046 |
| Model time p95 per investigation | 6.95 s | 5.41 s |

The funded run used 44 of 60 permitted GPT-6.1 Terra requests, 50,030 tokens in total, with no failed calls. A model decision precedes the first open and follows each new note. The 24 opens were local archive accesses. Timing sums model calls, excludes web retrieval and is effectively the slowest journey with only ten observations per order. Keyword ranking uses no model and produces no verdicts.

### Which source fits the claim?

- For a question about the official UK PS5 Digital Edition RRP, Tess opened [Sony's April notice](https://blog.playstation.com/2025/04/13/ps5-price-to-rise-in-europe-australia-and-new-zealand/). For a question about a temporary EE deal, Tess opened [TechRadar's Cyber Monday report](https://www.techradar.com/live/news/ps5-cyber-monday-deals-live-2025). The [Guardian report](https://www.theguardian.com/business/2025/apr/14/sony-hikes-playstation-5-price-by-25-as-trump-tariffs-bite) was a competing lead. The correct source depends on whose assertion is being tested.
- To verify the £30 accessory reduction, Tess read the [launch prices](https://blog.playstation.com/2023/10/10/new-look-for-ps5-console-this-holiday-season/) and the later update. The second two-record investigation compared the UK Standard small parcel at the counter across [April](https://www.royalmail.com/sites/royalmail.com/files/2025-03/our-prices-april-2025--v1-ta.pdf#page=6) and [October](https://www.royalmail.com/sites/royalmail.com/files/2025-09/our-prices-october-2025-v1-ta.pdf#page=6). For an online price she withheld after finding the counter tariff. No online tariff was in this archive.
- A single [Apple UK notice](https://www.apple.com/uk/newsroom/2025/03/apple-introduces-ipad-air-with-powerful-m3-chip-and-new-magic-keyboard/) distinguished Pro and USB-C education prices. The [RAVE pack selector](https://ravecoffee.co.uk/products/swiss-water-decaf-nespresso-compatible-pods) and [Decaf Coffee Club subscription](https://thedecafcoffeeclub.com/products/the-original-one-pod-gift-subscription) each supplied the numbers for a calculation. The [Grind note](https://grind.co.uk/products/complete-collection-pods) exposed a shopper-owned gap. Sage makes both Original and Vertuo machines, so a model question was appropriate.
- In both readings of the [Roastworks note](https://www.roastworks.co.uk/products/colombia-decaf-nespresso-compatible-capsules), Terra cited the sugarcane and Swiss Water descriptions and flagged conflict. It chose Contradict first and Review second. The original rubric requires Review. Rejecting the word “sole” is defensible if the task is to describe the page. A shopper asking which process actually produced the capsules still needs verification. The [web study](authority.md) keeps these original results and tests the two questions separately.

### What remains uncertain

These are controlled paraphrases of public evidence, including the [dated UK offers](merchant-transfer.md) and the [earlier merchant notes](../web/src/merchant-repeats.json). The dates of the latter denote observations. The records do not establish current stock, current prices or source authenticity.

The references were authored before the run and have no independent human adjudication. Source coverage measures agreement with that selection, not a general trust score. In particular the issuer and the newspaper both report a UK price. Requiring the issuer is a deliberate evaluation preference. All questions have a relevant note, and none requires more than two opens. Test empty catalogues, credible but incompatible first-party records, incomplete dates, close product variants and genuinely insufficient budgets before adopting any new stopping policy. No automatic release.

### Where access is checked

The [Lab](../assurance_lab/evaluation/application.py) checks operator access before reading a recording and again before returning it. The [investigation loop](../assurance_lab/commerce/application/discovery.py) calls an access hook before and after each decision. Both the funded study and the replay pass a no-op hook because the archive is fixed and public. Neither reads private project data.

A project integration would need to bind the authorised project and evidence revisions, enforce funding and use that hook to recheck access and evidence eligibility as the investigation proceeds.

## Verification

Run the saved study offline from the repository root.

```sh
python3 -B -m assurance_lab --discovery
python3 -B -m unittest tests.test_discovery tests.test_merchant_discovery tests.test_evaluation_lab
```

Only the local operator can inspect the replay in the Lab. The separate billable CLI option `--discovery-openai ORG_ID` requires explicit funding. It reserves calls in a local journal before access and refuses to start a second run against that journal. It never requests a merchant URL. Changing the frozen panel or recording invalidates replay.
