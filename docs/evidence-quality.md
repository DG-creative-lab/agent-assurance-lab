# Evidence quality and acquisition reliability

[Probe workflow](research-probes.md) · [Claim checks against project records](validation.md) · [Quality tests](../tests/test_evidence_quality.py) · [Replay measurements](uk-shopping-quality.csv)

Tess keeps three decisions separate. Did the collector obtain an admissible answer? Which of the returned links could be evidence? Does a saved passage support a specific claim? A successful fetch settles only the first question.

## Review a held answer

Open **Sources → Needs review** in a project. A new OpenAI probe can enter the queue when the response completed, one search completed and exactly one additional event is still marked searching or in progress. The usual response, text, citation, duplicate and size checks still apply. The collector retains the normalised answer and links on the receipt, without the provider envelope. Incomplete responses, extra completed searches, explicit tool failures and empty answers do not qualify.

- **Inspect held answer** shows the captured text. The original attempt stays failed for coverage. There is no mention score, investigation brief, knowledge file or learning example.
- **Keep excluded** closes the review. **Mark for retest** adds the item to a separate list. Either decision records the analyst and time. Neither calls the provider. **Reuse question** opens a new preview that requires fresh approval.
- Only a future capture can populate this queue. Earlier failed attempts discarded the answer text. Their event counts alone cannot reconstruct the text, establish absence or tell us whether a reviewer would have accepted it.

The pilot deliberately has no promotion action. Changing the threshold requires a separate evaluation on retained material, including an independent source check and a comparison of false acceptances. The current user can review their own acquisition. Independent sign-off is still a production requirement to design.

## Review one claim

The [independent reader](independent-reader.md) can now check the same claim using a fresh model context or a literal baseline. Save the analyst review first to keep the comparison blind.

1. In **Sources**, choose **Open answer**. **Flagged links** lists probes with references set aside. In the answer, compare the cleaned reading view with **Original Google text**. Tess removes only known product-viewer and highlighting labels for Google, preserves the stored capture and uses the cleaned version for new mention checks. It leaves OpenAI citation offsets intact.
2. Open **Evidence quality → Review a claim**. Select exact words in the answer, choose one candidate reference and inspect the original page yourself. Search navigation and staging hosts remain visible separately. Candidate means eligible for inspection. No external page is fetched by the checker.
3. Choose a matching web capture or use **Add source text**. Saving an authorised excerpt makes it a searchable project knowledge file. Check the date, product and variant. Share only material you may store. To prepare the same record offline, upload a TXT file with headers, one blank line and the relevant passage.

```text
Record: web
Source: https://example.org/pods?variant=2
Market: GB
Product: Harbour mixed pack
Captured: 2026-12-20
Review_by: 2027-01-20

This pack includes regular and decaf pods.
```

4. Select an exact passage and record **Supports**, **Contradicts** or **Insufficient evidence**. For a claim that all pods are decaf the sample passage is contradictory. For a claim about how many pods are included it is insufficient. Each saved review is a dated analyst judgement. Multiple reviews remain visible, even if they conflict.

Tess checks the answer excerpt, eligible citation, project file, URL, market, capture date, review deadline and passage membership. Page lookup, citation review and multi-source investigations use the same market aliases as probes. For example, `UK`, `United Kingdom` and `GB` match without rewriting the original records. URL matching ignores fragments and UTM tags while preserving variant parameters. A missing or expired snapshot cannot support a new decision. Expiry is evaluated again on project load and review submission. Reviews retain the source and answer revisions and travel with the brief export. A source excerpt can be accurately transcribed yet refer to a different variant. The analyst must check product identity, currency, terms, timing and meaning. The software neither authenticates a pasted page nor infers truth from text overlap.

The project service checks revision and access on write. Both review actions require the enabled AI Visibility method with evidence viewing, import and study preparation permissions. Neither action accepts an actor supplied by the browser. Neither overwrites a capture or changes the original score. Only explicit knowledge files participate in retrieval. Recorded judgements are not automatically training labels.

## Replay of the December UK study

The [original comparison](uk-shopping-comparison.md) attempted 80 observations and retained 65 answers. We ran the quality projection on the saved 65 without sending another query. The four Terra exclusions and eleven Mini exclusions remain unknown. No historical reviewer decisions were invented.

| Check | Result |
| --- | ---: |
| Google answers with at least one known marker removed | 40 of 40 |
| Saved mention outcomes changed on replay | 0 of 65 |
| Candidate links | 213 |
| Google navigation links set aside | 44 |
| Staging links set aside | 1 |

The 258 links are counted across answers. They can repeat between captures. None of the 213 candidate links gets an automatic endorsement. Run `python -m tests.quality_audit` to reconcile the redacted per-answer measurements with both benchmark exports. The aggregate check does not need original answer text. Local rules and review workflows are exercised by `python -m unittest tests.test_evidence_quality`.

### Mixed-pack discovery test

For question 3, all four retained Google answers omitted Roastworks. The four OpenAI attempts were excluded. For question 7, seven of eight answers were retained and all seven mentioned the product that the question named. These questions differ in wording, specificity and task. Mentioning a prompted brand cannot establish spontaneous discovery or a recommendation.

The next controlled comparison can hold country, machine, need and task constant. Start with “I want a mixed pack of regular and decaf pods for Nespresso Original. What can I buy in the UK?” In the paired prompt append only “Please also consider Roastworks.” Repeat the pair with an all-decaf need as a negative control for the Trio. Randomise order within each surface, start fresh sessions and archive failures. Predefine separate outcomes for mention, explicit recommendation, verified compatibility, blend composition and destination. Have a reviewer check the linked product variant before seeing the prompt condition. Count rejection of a mixed pack for an all-decaf shopper as a good outcome. This comparison has not been run.
