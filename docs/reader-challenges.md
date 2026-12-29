# When should Tess change her verdict?

[Inspect the cases](http://127.0.0.1:8765/#lab/challenges) · [Challenge set](../web/src/reader-challenges.json) · [Recorded answers](../web/src/reader-challenge-run.json) · [Tests](../tests/test_reader_challenges.py)

The first [skill comparison](skill-lifecycle.md) left little room to distinguish readers. Both finalists matched all 12 fictional holdout labels. This study asks whether the packaged reader notices a change in meaning, resists distractions and quotes the deciding evidence. Each case tests a single passage. The reader has no search, conversation history or product dictionary.

## What the 29 December 2026 run found

GPT-6.1 Terra with assess-passage 1.0.0 matched 58 of 60 provisional labels. An entire group counts only when all three verdicts match. Neither disagreement has independent human adjudication.

| Cases | What changes within a group | Label matches | Complete groups |
| --- | --- | ---: | ---: |
| UK merchant notes | Three claims against one preserved note | 19/21 | 5/7 |
| Fictional offers | Three passages for one fixed claim | 30/30 | 10/10 |
| Stability controls | Irrelevant numbers, positive framing or embedded commands | 9/9 | 3/3 |
| Combined | | 58/60 | 18/20 |

Both disagreements involve Roastworks. They expose two assumptions worth settling before changing the instructions.

- **Machine names** (4a0dd42e8c1b8294). The note says “classic Nespresso” and excludes Vertuo. Terra supported a compound claim naming Original. The provisional single-passage label requires an explicit link from classic to Original. The [earlier investigation](evidence-sufficiency.md) provisionally expected support across the investigation. Its second read returned insufficient with the same claim, product, passage, market and date. Both readings are retained. Two different answers do not establish a cause or estimate repeatability.
- **Units** (0e5353df2f973b0d). The claim rules out packs above 50 capsules. The note offers sizes 10 and 60. The author interpreted 60 as a capsule count and expected contradiction. Terra abstained. The note omits the unit. Reviewers should decide whether the text alone establishes it.

There was one separate excerpt flag (188d9317184e53c5). The quote included “One-off £22” while the case expected “one-off £22”. This is a capitalisation difference. The exact check remains visible. A flagged quote needs inspection and an unflagged quote can still omit a qualification.

The run used 60 calls, 18,141 input and 3,052 output tokens, with zero failed reads. The 57th of 60 sorted read times was 3,532 ms (nearest-rank p95). Timing covers the individual model read, including local processing. These are linked examples from a small, deliberately balanced sample. They cannot estimate field accuracy, shopper outcomes or model superiority.

## How the cases were built

- Seven distinct [saved UK notes](../web/src/merchant-cases.json) retain their wording, product, question, channel, repetition, URL, file and citation status. These are dated summaries collected after the original probes. The claims are test inputs, including deliberate falsehoods. A live merchant page may have changed.
- Ten fictional groups exercise price boundaries, delivery, expiry, exceptions, necessary conditions, quantities, variant codes, bundles, conflicting statements and geography. Changing a single input field can change several words.
- Each of the 17 changing groups has one support, one contradiction and one insufficient case. Each control group holds one verdict steady. There are 20 examples per label. A decisive label specifies one or more phrases to check in the returned excerpt.
- The [domain](../assurance_lab/commerce/domain/challenges.py) validates provenance and derives IDs from the five inputs. The frozen digest covers those inputs, their order, groups, kinds, expected labels and phrases. The [runner](../assurance_lab/commerce/application/challenges.py) sends only the five inputs in a fresh context for each read. Replay verifies the model and skill binding, order, measurements, reason and exact quote against the passage, then recomputes the group scores. A failed read stays in the denominator.

## Independent review

Run these commands from the checkout. All work offline. The HTML file is standalone. The JSON file is an alternative for reviewers using their own annotation tools.

```sh
mkdir -p .local
python3 -B -m assurance_lab --reader-challenges replay
python3 -B -m assurance_lab --reader-challenges form > .local/independent-review.html
python3 -B -m assurance_lab --reader-challenges blind > .local/challenge-blind.json
```

Give two independent reviewers only the standalone form, before showing them this report or the lab. Each enters an alias, reads only the supplied passage and explains every verdict. Require a continuous exact quote for support or contradiction and an empty quote for insufficient evidence. **Save draft** downloads a local file. **Resume from file** restores it. **Export review** requires all 60 cases. Keep completed files private.

```sh
python3 -B -m assurance_lab --compare-reviews .local/first.json .local/second.json
```

The comparison reports IDs where both agree with the author (`both_match`), both choose the same alternative (`both_challenge`) or the two reviewers disagree (`disputed`). Different aliases cannot prove independence. Check their rationales and quotes, adjudicate disputes separately and record any corrected labels in a new version. Comparison never replaces the original key. A third reviewer can now [adjudicate these same two files](merchant-repeatability.md#blind-review-and-adjudication) without seeing the key or the model results.

## Next evaluation

The live operator command `--challenge-openai ORG_ID` is billable. This run exhausted its 60-call allowance. The separate local journal at `.local/reader-challenges-v1.sqlite` reserves each attempt before transmission and blocks a second start against the same journal. A fresh checkout has no such history. Use offline replay for inspection.

Treat the published cases as diagnostic and regression material. A fresh qualification study must exclude these examples. The local approval check rejects matching claims or passages after normalising case and whitespace. It cannot detect every paraphrase or shared source. Keep related merchants, source pages and variants together when separating development from qualification.

The [merchant repeatability study](merchant-repeatability.md) revisits both disagreements and two controls alongside six new evidence pairs. Both disputed inputs split across four reads. Human adjudication remains open.
