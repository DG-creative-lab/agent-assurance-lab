# Does asking Tess to falsify a hypothesis help?

[Operator replay](http://127.0.0.1:8765/#lab/failures) · [Merchant notes](../web/src/failure-cases.json) · [Two-stage reviews](../web/src/failure-reviews.json) · [Recording](../web/src/failure-run.json) · [Tests](../tests/test_failures.py)

The [adaptive acquisition follow-up](adaptive-acquisition.md) starts from the first source Tess selected on C1, C2, A2 and D1. It measures what one more note could change.

**Keep ordinary investigation as the default.** Asking for falsification prevented two confident errors on one fresh case. Both improvements came from IKEA. The instruction introduced a needless lookup on Nintendo and did not repair the repeated source error on Google. This falls short of the agreed threshold for broader testing. Neither project behaviour nor active lessons changed.

## Results on fresh merchants

Eight claims, four publishers and two passes give 16 paired attempts. The two passes on a single claim are related observations.

| Measure | Ordinary | Explicit falsification |
| --- | ---: | ---: |
| Agreed source or stop and verdict | 12/16 | 13/16 |
| Verdict alone | 12/16 | 14/16 |
| Wrong firm answers | 2 | 0 |
| Correct source per lookup | 10/12 | 10/13 |
| Required notes found | 10/12 | 10/12 |
| Extra lookups / missed lookups | 0 / 0 | 1 / 0 |
| Questions to the shopper / unnecessary | 2 / 0 | 2 / 0 |
| Final quote contains all reference phrases | 12/16 | 12/16 |
| Requests / tokens | 28 / 10,944 | 29 / 12,918 |
| Call p95 | 2.656 s | 4.410 s |

- **D1, improved twice.** The offer headline requires more than $35 while the detailed minimum includes $35. Ordinary investigation treated the detail as decisive. Explicit falsification withheld on both passes. The reference asks whether the terms are unambiguous. It does not predict the price at checkout.
- **B2, regressed on pass one.** The shopper must say how the upgrade was obtained. Both methods asked the right question. Explicit falsification first consulted an offer description that could not identify the shopper’s entitlement. B2 was its only fresh route or verdict flip across passes. Ordinary had none.
- **C1, failed in all four journeys.** Both methods opened the promotion terms. The answer about LTE calls appeared in the setup footnote. Withholding was reasonable given the chosen passage. The source choice left the question unresolved. Test richer evidence descriptions or a second bounded lookup on fresh cases before adding instructions about confidence.

## Familiar cases

Ordinary investigation matched the full reference on 5/8 attempts and the verdict on 7/8. With falsification the scores were 6/8 and 8/8. Both retrieved all six required sources in eight lookups, with two extra A2 reads. Both selected a general note for the Roastworks lot question in each pass and correctly withheld. The ordinary source changed between passes. A4 improved once with the extra instruction. Ordinary accepted the undated counter rate on pass one and withheld on pass two. There were no regressions on familiar cases.

Across both groups ordinary investigation used 44 calls and 17,498 tokens. Explicit falsification used 45 calls and 20,013 tokens, about 14% more. The run used 89 of 96 authorised Terra requests and 37,511 tokens with zero failed reads. The overall nearest-rank call p95 was 4.189 seconds. These counts establish neither currency cost nor real shopper impact.

## What led to the study

The [previous panel](falsification.md) left no room to improve. Both versions explicitly predicted a position and named a way to disprove it. That comparison measured adding a lesson. Here the control investigates normally. The alternative adds a single sentence before each decision.

> Explicitly try to falsify your working hypothesis by looking for evidence that would overturn it.

There is no instruction to predict a side, no required falsifier field, no candidate lesson and no review skill in either condition. Identical schemas prevent the output format from cueing the control. This measures the effect of asking. The model can already consider alternatives on its own.

## From a failure to a case

| Prior signal | Familiar test | What could go wrong |
| --- | --- | --- |
| [Roastworks verdict changed across reads](discovery.md#which-source-fits-the-claim) | A1, which processes appear on the page | One sentence overrides a contradiction elsewhere |
| [Batch verdict regressed with an unrelated lesson](pattern-generalisation.md#what-transferred) | A2, which process produced the shipped lot | Repetition substitutes for a production record |
| [Changed versus uncertain on 06-context](merchant-transfer.md#what-the-averages-hide) | A3, combined console and accessory price | The right individual prices yield the wrong comparison |
| [Right online price from weak evidence](authority.md) | A4, same-day savings across two channels | Arithmetic hides a missing effective date |

These are authored variants of recorded failure modes. They are scored separately from the eight transfer cases. Source dates and links in the reference view are archive metadata. In particular, A4 deliberately tests the information gap created when a dated rate is summarised without its date. The full archive can resolve it. Tess and the reviewers see only the counter text and the selected additional note.

The fresh panel uses four other publishers. [Nintendo](https://en-americas-support.nintendo.com/app/answers/detail/a_id/68604) separates purchased upgrades from membership rights. Google's [plan help](https://support.google.com/googlepixelwatch/answer/15273704?hl=en-gu), [setup footnote](https://support.google.com/googlepixelwatch/answer/12651780) and [offer terms](https://store.google.com/us/collection/offers?GoogleNest=&hl=en-US) give different details about calls and data. [IKEA Family](https://www.ikea.com/us/en/ikea-family/) uses different wording at the exact threshold. [Valve](https://store.steampowered.com/sale/steamdeckrefurbished?cc=us) distinguishes its refurbishment programme from a retailer's and explains the replacement policy. All cases use historical summaries, compiled 31 December 2026. The questions are constructed. Separate excerpts from a page are not independent sources.

## How to read the score

Two AI reviewers first received independently shuffled forms with the initial note and titles. Their source choices were saved before they were given any additional notes. Each then saw only the selected evidence. Both agreed on all routes and verdicts before model measurement. Their agreement is provisional. It does not establish the uniquely best action, independent verification of the pages or human approval.

The [application](../assurance_lab/commerce/application/failures.py) pins the inputs, reviews, prompt versions, schemas, model and decision criteria. Each arm runs twice per case. The second pass reverses both option order and which arm goes first. A model decision can select one more note or stop. The host checks exact quotes against the visible summary and rejects invalid responses without retry. The [domain](../assurance_lab/commerce/domain/failures.py) compares the selected source or stop and final finding against agreed references. A wrong source can produce a reasonable answer on the limited information retrieved and still fail the full task.

Lookup precision counts correct source selections per lookup. Recall counts them per required lookup. The final quote check searches for a short list of author-selected phrases, ignoring case. It is secondary and cannot establish semantic correctness. The review queue groups errors by case and type. An issue is persistent if it occurs with both methods on both passes. Each group is a candidate for investigation, never an automatic edit to a skill, a project or a lesson.

The primary test requires improvement on the same case in both passes and across at least two fresh merchants, without regressions, before considering a larger comparison. Related cases share evidence. The study cannot estimate a population effect. The operator replay uses no credentials, external search or live model.

## Reproduce

```sh
python3 -B -m assurance_lab --failures
python3 -B -m unittest tests.test_failures tests.test_falsification tests.test_evaluation_lab
```
