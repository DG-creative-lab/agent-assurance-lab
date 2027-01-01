# Does a lesson help Tess test a claim?

[Operator replay](http://127.0.0.1:8765/#lab/falsification) · [Discovery study](pattern-generalisation.md) · [Case notes and source links](../web/src/falsification-cases.json) · [Blind reviews](../web/src/falsification-reviews.json) · [Terra recording](../web/src/falsification-run.json)

The [failure-driven follow-up](failures.md) isolates a single instruction to seek disconfirming evidence. It uses a new panel with neither candidate lesson.

**Keep the short instruction. Leave both lessons inactive.** Adding a lesson changed the direction of some early predictions but made no difference to the final decisions. The two conditions used the same number of requests. The lesson used 3,348 additional tokens, about 18% more. The packaged review skill stays available to reproduce earlier experiments.

## What Tess controls

1. Start with a historical shopper claim, one merchant summary and two titles. Set a tentative direction for the claim against its opposite. State an observable fact that would overturn that prediction.
2. Decide whether to open one note, answer now, ask the shopper for a missing personal fact or leave the claim unresolved. A lesson can inform this choice. It cannot serve as evidence.
3. If Tess opens a note, the host reveals only that note. A new request receives the original claim, initial evidence, candidate if present, prediction, proposed disproof and selected evidence. There are no remaining tools. Tess must give a final finding and quote the additional note.
4. The host checks the action, shape, lengths and exact contiguous excerpts. Invalid responses fail the attempt. It records a **reversal** when a decisive verdict opposes the initial prediction. Lack of proof cannot establish the opposite. The meaning of the falsifier and the sufficiency of a quoted passage still need human assessment.

The [application](../assurance_lab/commerce/application/falsification.py) runs this bounded loop through the study reader port. The [domain](../assurance_lab/commerce/domain/falsification.py) controls the visible evidence and scores the completed traces separately. The operator can replay it offline. The [archive](../assurance_lab/evaluation/adapters/archive.py) and bootstrap expose no funded route to the browser. The experiment has no access to project files, external search or lesson activation.

## What changed when Tess received a lesson?

The two proposals were taken verbatim from the short-instruction discoveries labelled `simple-2` in the earlier coffee and mixed panels. Only the proposed relationship, boundary and disproof test enter the lesson condition. A fixed topic assignment pairs the coffee proposal with six capsule cases and the accessory proposal with six hardware cases. Retrieval itself is untested. None of the seven initial publishers supplied the original discovery passages.

| Across two runs on 12 cases | Short instruction | With lesson |
| --- | ---: | ---: |
| Correct source or stop and correct verdict | 24/24 | 24/24 |
| Correct verdict alone | 24/24 | 24/24 |
| Selected lookup precision / recall | 20/20 · 20/20 | 20/20 · 20/20 |
| Wrong firm answers / unnecessary lookups | 0 / 0 | 0 / 0 |
| Ask shopper / missing evidence | 2 / 4 | 2 / 4 |
| Correctly reversed a prediction after reading | 4 | 5 |
| Requests / failed responses | 44 / 0 | 44 / 0 |
| Tokens / nearest-rank call p95 | 18,941 / 3.679 s | 22,289 / 3.808 s |

**Repeatability.** Neither condition changed its selected source or verdict across runs. Each repeat reversed both source order and the order of the two conditions. This checks sensitivity to ordering and sampling together. Repeated reads do not increase the number of distinct cases.

**Generalisability.** A correction counts toward breadth if the same case improves in both runs. Count distinct initial merchants, grouping related cases together. Neither lesson produced a repeated improvement. The four capsule publishers and three hardware publishers cover a small, deliberately chosen set. Several cases share notes and some notes summarise different sections of one page.

**Utility.** A paired win requires a wrong source choice or finding to become fully correct. A loss is the reverse. Both counts were zero. There were no interrupted shoppers beyond the two appropriate model questions in P2 per condition. These are simulated decisions. No shoppers were contacted. No checkout, commercial impact, reviewer time or currency cost was measured.

## Inspect the counterexamples

- **N1 and D1.** In both N1 runs the lesson led to a tentative negative prediction about [Nespresso Decaffeinato](https://www.nespresso.com/uk/order/capsules/vertuo/vertuo-decaffeinato). Tess checked the sleeve against the [POP system](https://www.nespresso.com/uk/eu/choose-your-nespresso-system) and corrected it. For [Dualit 15419](https://www.dualit.com/products/decaf-blend?variant=45338441613623) the lesson moved the first prediction toward the built-in exclusion once. These are the only movements toward or away from the reference among 16 pairs with a required lookup and a decisive label. This exploratory analysis was added after first-round reads. The forced prediction is a test position, never a customer answer.
- **P1, P2 and S1.** The [Pact restrictions](https://support.pactcoffee.com/hc/en-us/articles/4406048264722-Which-machines-are-Pact-coffee-pods-compatible-with) justify checking a known POP but asking for the model when the shopper has supplied none. The [Starbucks sleeve](https://www.starbucksathome.com/gb/products/starbucks-decaf-espresso-nespresso) calls for the other machine family.
- **J1 and J2.** The same [separate controller price](https://store.dji.com/uk/product/dji-rc-n3-remote-controller?set_region=GB) leads to opposite conclusions about the [Neo combo](https://store.dji.com/uk/product/dji-neo-fly-more-combo?set_region=GB) and [entry offer](https://store.dji.com/uk/product/dji-neo?set_region=GB). Both conditions reversed their initial J1 predictions in both runs.
- **T1, T2 and R2.** [Samsung package details](https://www.samsung.com/uk/tablets/galaxy-tab-s10-fe/buy/?modelCode=SM-X520NZSREUB) settle stylus inclusion and explicitly exclude the adapter. The latter needs no further lookup. [reMarkable's compatibility note](https://remarkable.com/products/remarkable-2/markers) distinguishes standard and Plus models.
- **D2 and R1.** Neither the decaf description nor the [tablet package](https://remarkable.com/products/remarkable-2) proves the claimed exact quantity or upgrade surcharge. Both AI reviewers picked coffee details on D2. Technical details was also a plausible title. Accepting either would leave these scores unchanged.

## Limits and reproduction

These are authored questions and paraphrased public notes compiled 31 December 2026. The compilation date does not certify when a page changed or that an offer is still available. Quotes match those summaries. The two AI reviewers received shuffled forms with titles and bodies together and instructions to choose from titles first. They agreed on all twelve routes and verdicts before Terra ran. Only Tess had enforced hiding of the other passages. Reviewers shared the same source summaries and provided no human sign-off or independent page verification.

The study bound prompts, schemas, labels, corpus, proposals, model, schedule and criteria before measurement. Each call required a journal reservation. The 88 requests used 41,230 tokens against a 96-request ceiling. Neither replays nor failures trigger retries. The experiment isolates adding the idea. It cannot establish whether requiring a falsifier improves on simply asking for a source. Test that separately.

The control reached the ceiling. A useful next test would sample ambiguous real failures before comparing lesson conditions, then reserve other merchants for confirmation. Give adjacent variants equally plausible titles, conflicting revisions and evidence that may only resolve part of a question. Compare a plain source request with explicit falsification, then add the lesson separately. Preserve disagreement and the cost of asking the shopper. Require repeated gains on more than one merchant without regressions before broader qualification. Keep project changes subject to [governance](substitution-governance.md).

```sh
python3 -B -m assurance_lab --falsification
python3 -B -m unittest tests.test_falsification tests.test_generalisation tests.test_evaluation_lab
```
