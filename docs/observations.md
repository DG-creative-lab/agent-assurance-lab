# Phase 1 · What did we actually observe?

[Roadmap](roadmap.md#phase-1-acceptance-cases) · [Knowledge contracts](knowledge-contracts.md) · [Import formats](../web/README.md#accepted-answer-files) · [Offline acceptance tests](../tests/test_observations.py)

One shopper needs decaf capsules for an Original machine. Suppose a researcher asks the same question on a real service, times out and then obtains an answer. Tess has one research assignment, two attempts and one answer. The captures establish nothing about the number of real shoppers with this need.

## Try it in a project

1. Choose **Record observation**. Identify the origin and the permission for project review. A question written for an investigation is a **Research probe**, even if the response came from a real service. Keep the origin unknown if the evidence is ambiguous.
2. Under **Sampling and attempt ID**, record how you chose the question and what the sample misses. Keep the generated ID to reimport a manual capture. For a new repetition, start a new record and increment the repetition number.
3. For a captured answer, enter the actual wording or supply a supported export. Check an optional dated Shopify file against the intended seller, country, currency, SKU and separately known variant ID. A matching option can support one requirement. Check decaf and compatibility independently. Only direct shopper feedback can support a satisfaction statement.
4. If collection failed, select the result and record a reason. No answer, assessment, brief or empty chat is created. **Sources → Collection history** shows what happened. **Retry** records the result of another attempt you made. **Correct** appends a replacement for a recording error. Re-enter the complete corrected evidence, including any merchant file. Neither action contacts a provider.
5. To test a change after an observed answer, open the brief and use **Plan a retest**. This creates another assignment linked to the baseline. Keep the question and conditions comparable. A before-and-after pair alone cannot attribute an effect.

## Generate a new observation

The [research probe workflow](research-probes.md) can collect an approved question directly from a project plan. Successful runs create a separate brief. Failed or unanswered attempts keep their own receipts. Inspect provider IDs, timing and usage in Sources. A rerun needs fresh approval.

## Follow up on a saved answer

**Review next step** checks for a gap in the saved evidence and may request a [single approved merchant read](active-acquisition.md). Its receipts appear in **Sources → Merchant checks** and never increase the number of assistant answers.

## Local contract

The project action is `POST /api/p/{project}/observe`. Supply the current project revision, chat ID or null, parent brief ID or null and an observation object. The existing [importers](../assurance_lab/commerce/adapters/imports.py) normalise an answer. The [collection policy](../assurance_lab/projects/domain/observations.py) validates its acquisition metadata. The [application](../assurance_lab/projects/application.py) checks current import authority again before committing.

A fictional missing-attempt payload for a disposable test project follows. Use the actual project revision in tests. Never import fixture results into a client case.

~~~json
{
  "revision": 1,
  "chat": null,
  "parent": null,
  "observation": {
    "kind": "manual",
    "capture": {
      "surface": "ChatGPT",
      "market": "UK",
      "captured": "2026-01-01",
      "question": "Which decaf pods fit my Original machine?"
    },
    "acquisition": {
      "id": "original-1-a",
      "origin": "research_probe",
      "permission": "unknown",
      "frame": "UK machine compatibility questions",
      "inclusion_rule": "Explicit machine and decaf requirements",
      "prompt_family": "original-decaf",
      "repetition": 1,
      "status": "timed_out",
      "reason": "No response within the observation window"
    }
  }
}
~~~

The persisted schema is **`observation/v1`**. Scope comes from the enclosing tenant and project. Each row links to an immutable brief when one exists.

| Dimension | Semantics |
| --- | --- |
| Origin and use | shopper, research_probe or unknown. The purpose is project_review. Permission is public, authorised or unknown, declared separately for the answer and merchant file. These labels record assertions. They grant no new access or reuse rights. |
| Channel and collection | Surface, market, question, provider reference, model and context where available. Manual entry, Profound, SerpApi and Responses imports remain distinguishable. Tracked and API exports cannot be labelled shopper interactions. Missing results use manual logs. |
| Time | captured is a calendar date. source_time retains UTC time where SerpApi or Responses exposes it. A date alone supplies neither an instant nor a timezone. recorded, collector and project revision are server assigned. |
| Sampling | Optional frame, inclusion_rule, prompt_family, limitations, locale and session. Repetition defaults to 1. assignment defaults to the attempt ID. Blank sampling fields remain unknown. |
| Outcome | observed, unavailable, denied, timed_out or failed. Missing results require a reason and exclude evidence. The answer stays in the brief. A missing mention leaves candidate inclusion and purchase unknown. |
| Merchant reference | Separate merchant_reference object with seller, market, variant, collection timestamp, permission and a digest of the normalised snapshot. A conflicting supplied identity is rejected. A missing independent variant ID is flagged. The same calendar day is a coarse comparison against the UTC snapshot date. Even a matching day cannot establish an exact historical price. |
| Other sources | Search Console returns aggregate_report through the separate traffic view and stays outside assignment counts. Simulations remain in Evaluation lab. Provider labels and manual assertions cannot authenticate a source. |

## History and counting rules

- Reimport the same attempt at the current revision with unchanged normalised evidence, comparison and metadata to reopen the existing result. Extra discarded export fields have no effect. Provider imports normally derive an ID from the provider and run reference. An alternate ID cannot duplicate that run. A manual entry with acquisition metadata needs an ID. Older manual clients without metadata create a new unknown-origin record per submission.
- For another try after a missing result, give the new attempt a fresh ID and set `retry_of` to the previous ID. Keep the original surface, market, question, sampling conditions, origin and baseline. A correction uses a fresh ID and `correction_of` instead. It retains the assignment and source identity. Links must target the latest record in that assignment. Correcting an earlier branch of a retry chain is outside this pilot.
- [Coverage](../web/src/observationHistory.ts) uses the latest record per assignment. Attempts include failed tries and exclude superseded revisions. Earlier briefs without the ledger stay outside the counts. The published example and lab fixtures contribute zero. These counts describe logged work only. There is no register of planned but unattempted strata, demand estimate or visibility rate.
- Corrected originals remain accessible as history. They cannot seed a new validation baseline or retest. Existing linked decisions and feedback remain historical and require manual re-review. Automatic invalidation of dependent beliefs is future work.
- The [local directory](projects.md#storage-and-limits) holds the manifest and brief snapshots in plaintext. Reopening them requires no provider. The digest identifies a normalised revision, with no guarantee of authenticity or tamper resistance. The pilot does not archive raw exports or provide hosted isolation, retention controls or independently verified consent.

## Qualification

Run the Python suite with `make check` and the counting tests with `npm --prefix web test -- tests/observations.test.ts`. The disposable decaf case checks one machine option and a budget. It cannot verify composition, a hidden shortlist, a successful handoff or satisfaction. A competing explanation for an omission is a different catalogue or session. The next useful observation is a permitted, contemporaneous capture of the exact seller variant and destination under the same conditions.

**Open gate.** No live matched merchant case or independent adjudication is included. Ask a reviewer to identify the last supported step, a plausible alternative, the next observation and the missing coverage before expanding automation. No collection or model spend is triggered by recording an attempt.
