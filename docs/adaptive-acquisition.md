# When should Tess open another source?

[Operator replay](http://127.0.0.1:8765/#lab/adaptive) · [Earlier failures](failures.md) · [Notes and links](../web/src/adaptive-cases.json) · [Blind references](../web/src/adaptive-reviews.json) · [Terra recording](../web/src/adaptive-run.json)

**Decision. Continue testing selective acquisition when a source costs time or money to open. Keep it out of the project default for now.** The extra decision preserved all four appropriate shopper questions on fresh cases. It also doubled model requests compared with reading all three short passages at once. Utility depends on the cost of acquiring another source.

## Results on fresh merchants

The 12 fresh questions ran twice. The 24 attempts are paired measurements across six publishers. They are not 24 independent examples.

| Measure | Stop after one | Tess chooses | Always open | Open if insufficient |
| --- | ---: | ---: | ---: | ---: |
| Reference action and full verdict | 9/24 | 23/24 | 14/24 | 22/24 |
| Full verdict alone | 9/24 | 23/24 | 22/24 | 22/24 |
| Right verdict for visible evidence | 23/24 | 23/24 | 22/24 | 22/24 |
| Second notes opened | 0 | 14 | 24 | 15 |
| Useful opens / all opens | — | 14/14 | 14/24 | 14/15 |
| Required opens recovered | 0/14 | 14/14 | 14/14 | 14/14 |
| Delayed / missed questions | 0 / 0 | 0 / 0 | 3 / 1 | 0 / 0 |
| Projected requests | 24 | 48 | 24 | 39 |
| Projected tokens | 8,574 | 15,931 | 9,085 | 14,111 |
| Projected journey p95 | 2.73 s | 6.20 s | 3.71 s | 5.13 s |

Stopping after one often produced a defensible abstention. Further evidence resolved S1, H1, H2, T1, L1, P1 and K1 on both passes. All 14 selected answers quoted the new note. Compared with stopping after one, there were no verdict regressions. The selected path stopped before asking the shopper about the network at their accommodation (S2) or the owner’s plan allowance (T2). A manual read of the four questions confirmed they requested the relevant fact. Always opening delayed three questions and lost one T2 question to abstention on pass two.

**K2 needs human review.** Both reviewers expected insufficient evidence. Tess correctly stopped twice. Her verdict changed from insufficient to contradicts on pass two. She recognised the incompatible thresholds both times. The literal assertion that the guide is unambiguous can be contradicted even though the practical fit remains uncertain. Both forced-open answers also recognised the conflict, with the verdict labels reversed across passes. An apparent missed recovery on pass two therefore gives no reason to retrieve unrelated print guidance. Separate the claim about the guide from the shopper’s fit question before retesting. Excluding this pair as a sensitivity check gives 22/22 selected-path matches and 21/22 always-open verdict matches. The headline score retains K2.

## Earlier cases

On eight replay attempts Tess chose four extra notes and matched all eight actions and verdicts. Stopping after one matched five verdicts and four complete paths. Always opening matched eight verdicts and four paths. The exploratory insufficient-only rule matched seven verdicts and five paths.

- **Google C1 and C2.** Both C1 reads changed from missing evidence to a supported rejection of voice coverage, citing the footnote. Both C2 reads stopped correctly at the data cap terms.
- **Roastworks A2.** Both stopped and withheld. A general FAQ cannot establish which process was used for the shipped lot.
- **IKEA D1.** Both sought clarification from the additional merchant note. It covered general delivery and could not reconcile the exact discount boundary. The answer changed on the first pass but cited the original evidence. This might reflect sampling variation.

The live comparison used 96 Terra requests, 34,446 reported tokens and no failed calls. Individual call p95 was 3.555 seconds. Those totals include both endpoint controls. No new search or merchant action happened during measurement. This study does not measure billed currency, live acquisition latency or realised shopper impact. The small gain over always opening needs replication with ambiguous source titles, unavailable pages, realistic acquisition costs and human labels. The [follow-up study](cost-study.md) combines the choice and a stop answer in one call and tests spending limits and unavailable sources.

## The decision under test

Begin after the first lookup. For C1, C2, A2 and D1 the claim, initial passage and selected note come from the first ordinary run of the previous study. Both Google cases use the [promotion terms](https://store.google.com/us/collection/offers?GoogleNest=&hl=en-US) as the first lookup. The 750 MB question is answerable there. Settling voice calling needs the separate [setup footnote](https://support.google.com/googlepixelwatch/answer/12651780). Keeping that imperfect first selection fixed isolates recovery. It leaves the original retrieval problem open.

The [investigation](../assurance_lab/commerce/application/adaptive.py) sees the historical claim, market, initial summary, first lookup and just the title of the remaining note. Tess chooses open or stop. A separate answer request sees the selected evidence, without the title, reviewer labels, choice explanation or any earlier answer. It can support, contradict, ask or withhold. The [host](../assurance_lab/commerce/domain/adaptive.py) checks the selected scope, allowed action, budget and exact excerpt within the named note. A failed decision cannot be repaired with an answer from the other path.

The benchmark then measures the unused alternative in isolation. This extra measurement is never returned to the active decision. The second pass reverses the case order. Each case has one possible continuation and a maximum of two lookups including the fixed first one. There is no live browsing by Tess. A note may describe a different section of the same publisher page. These are real public summaries and authored questions, compiled 31 December 2026. Archive dates do not certify current conditions.

## What the controls mean

- **Stop after one** uses only the first two visible passages. It can be right to withhold even when another passage could settle the question.
- **Let Tess choose** uses a title decision and exactly the corresponding answer. No additional falsification instruction or learned lesson enters the prompts.
- **Always open** uses the expanded answer for every case. It can reach the right answer while adding an unnecessary lookup.
- **Open if unresolved** is an exploratory offline comparison added after the protocol freeze. Read the smaller evidence set first, continue only after an insufficient finding and reuse the expanded answer. It never sees future evidence when deciding. This control requires a second answer request only on continuations.

Each alternative reuses the exact same answer for the same evidence. Workload estimates count only the requests along that path. The measured service time for a projected journey sums sequential model calls, excluding network acquisition, the original lookup, queueing and human effort. The public study has no access to private files, cannot launch paid work from the browser and leaves project settings untouched. It uses a fixed public scope with a no-op access callback. Applying it to projects would require actual tenant and project grants, acquisition approval and fresh source revision checks.

## Two stages of review

Two blind AI reviewers first labelled the finding from the visible passages and chose whether to open the remaining title. Both records were saved before either reviewer received the withheld texts. They then assessed every complete evidence set, including cases where they had stopped. They agreed on all choices and findings before Terra ran. Nine titles warranted inspection. Only eight extra notes changed the reference answer. The remaining case was IKEA, where a potentially useful check did not settle a boundary conflict.

The primary score requires the agreed lookup action and the full-evidence verdict. A separate visible-evidence score distinguishes bad reasoning from missing information. Lookup precision and recall use the agreed decision to open. Quote validation checks exact anchoring, not semantic entailment. Wrong firm answers, unnecessary or delayed questions and changes between passes remain visible. The reviewers used the same supplied texts. There has been no independent audit of merchant pages, human adjudication or shopper outcome measurement.

## Fresh cases

| Merchant | What could another note change? |
| --- | --- |
| [Sonos](https://support.sonos.com/en/article/pair-sonos-roam-2-with-a-bluetooth-device?language=fr) | Stereo outdoors requires checking the network condition. At an unknown location only the shopper can confirm WiFi. |
| [Dropbox](https://help.dropbox.com/delete-restore/version-history-overview) | A longer history window alone cannot settle retroactivity or eligibility of web-based files. |
| [Netflix](https://help.netflix.com/en/node/123279) | The limit depends on the extra member type. One case still needs the owner’s allowance. |
| [LEGO](https://www.lego.com/en-us/service/help-topics/article/earning-and-spending-lego-insiders-points?opt-out-modal=show) | A gift card exception matters for one purchase but adds nothing to the calculation on a discounted set. |
| [Spotify](https://support.spotify.com/uk/article/family-address-verification/) | Rejoining the same plan differs from switching to another one after verification fails. |
| [Cricut](https://help.cricut.com/hc/en-us/articles/26308155935895-Cricut-Joy-Xtra-Quick-Start-Guide) | A short offcut needs the minimum length rule. An unrelated note cannot reconcile two non-equivalent unit thresholds. |

## Reproduce offline

```sh
python3 -B -m assurance_lab --adaptive
python3 -B -m unittest tests.test_adaptive tests.test_failures tests.test_evaluation_lab
```
