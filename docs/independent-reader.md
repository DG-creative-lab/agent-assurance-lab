# Independent evidence validation

[Explore the recorded trial](http://127.0.0.1:8765/#lab/reader) · [Source capture](evidence-quality.md) · [Policy](../assurance_lab/commerce/domain/validator.py) · [Reader](../assurance_lab/commerce/application/validator.py) · [Tests](../tests/test_independent_reader.py)

The source reader answers one question. Does the selected passage support the claim for the stated product and market? It reads the entire supplied passage independently of the analyst’s selected quote. A result applies to that passage. It cannot authenticate a page, establish a sale or resolve facts absent from the supplied text.

For a second passage or a check beyond the original citations, use the [evidence investigation](evidence-sufficiency.md). Its merchant replay is separate from the fictional reader trial.

## In a project

1. In **Sources**, open a saved answer and expand **Review a claim**. Select a self-contained claim including its qualifications. Choose a direct reference and add or select a current page capture. Include relevant conditions and exceptions. The reader accepts at most 8,000 characters of page text and a 1,000-character claim. It never truncates the passage to fit.
2. For a blind comparison, select a source excerpt and **Save claim review** first. Choose **Check independently** on that review. For assistance before you form an opinion, open the independent check directly. Later human reviews are excluded from blind agreement.
3. **Preview offline check** compares the whole passage with the claim literally. **Preview Terra check** shows the inputs and funding before any paid request. **Approve one Terra check** sends the claim, product, market, capture date and saved passage to the configured GPT-6.1 Terra model with the reader instructions and response schema. Review the content for confidential information first. No chat history, original answer context, project instructions, analyst-selected quote or verdict is added. No URL is fetched. The passage itself can contain links, labels or private information supplied by its author.
4. Inspect the outcome and supporting text. A missing fact suggests another source, an ambiguous claim needs clarification, a scope mismatch calls for a variant or market check and conflicting terms require review. Failure to return a valid result is recorded separately. No outcome changes the original capture, scores, knowledge or policy.
5. Open **Validation memory** to compare checks and return to their evidence. The reader counts the first valid assessment per case, policy, model, tool and skill revision. Checks from before version tracking appear separately. The first exposure cutoff applies across versions. The exact claim, citation, answer, source file and revision define a case. Only matching reviews recorded before the first check are eligible. Conflicting earlier verdicts, stale or superseded sources, later reviews, repeats and operational failures are labelled separately. Agreement with an analyst measures consistency with a local opinion. The same analyst may have chosen both the claim and the source.

## Execution limits

The [shared reading procedure](plugins.md#reference-contract-for-reading-a-passage) defaults to the reviewed package. A personal workspace can resolve an [operator-approved revision](skill-lifecycle.md) for a new preview. The demo stays on the package. The preview and receipt identify the tool and, for Terra, the skill version and instruction digest. The short digest shown in the workspace identifies the text sent as instructions. Comparisons use the full digest.

The [project service](../assurance_lab/projects/application.py) issues a five-minute preview bound to the actor, project, revision, evidence and current day. The app verifies access on approval and during execution. The personal workspace uses the private configured OpenAI key when available. The demo uses a one-run key. Preview and literal checks are local. Model approval permits one request without web tools or automatic retry. Replaying the same approved request returns its original receipt. Inspect provider usage before closing an interrupted check.

The reader accepts a constrained reason and a quote. Support or contradiction requires a contiguous verbatim excerpt from the supplied passage. A malformed result, invented passage, missing quote or unrecognised decision fails verification. Exact matching cannot detect every truncated qualification or a misleading selection. Keep a person responsible for final decisions. The agent is independent in context, not an independent organisation or necessarily a different model from the original answer generator.

## Reader isolation and offline controls

The [reader boundary](../assurance_lab/commerce/application/validator.py) snapshots the ordered request, including the instructions, five evidence fields, schema and token limit. The adapter receives its own copy. The host rejects a changed request, detaches the answer and checks its quote against the original passage. The [investigation loop](../assurance_lab/commerce/application/sufficiency.py) also checks each returned assessment before recording the step. A replacement reader cannot choose a file, change the next action or rewrite an earlier answer through a shared object.

In the [#19](https://github.com/DG-creative-lab/agent-assurance-lab/issues/19) reproduction on `96bd0c9`, a mock replaced the authorised passage with invented text and quoted it. The citation check accepted support. The two-source investigation read twice and also reported support. With isolation, the citation check records a failed read and the investigation stops at the first failure for manual review. The receipt retains usage. Repeating that approval returns the receipt without another request. If access is lost during the final write, the saved receipt remains in the project and delivery is denied.

### Interrupted and revoked checks

Both the single citation check and the multi-source investigation check access again after committing a result or closing an interrupted receipt. The [receipt tests](../tests/test_sufficiency.py) cover three distinct outcomes.

| Interruption | What the host keeps |
| --- | --- |
| Access is lost while a read is in progress | Stop before another read and deny delivery. The [local store](../assurance_lab/projects/adapters/directory.py) can mark only the matching pending reservation as discarded. It records elapsed time, attempts and available token counts without opening source files or saving assessments. |
| The evidence or reader changes between passages | Discard the investigation and retain usage from the attempted reads. No second request or decision follows. |
| The process stops before it can finalise the receipt | The pending receipt still needs reconciliation. After checking provider usage, the authorised actor can close it as unknown. Closure never dispatches a request. |

In the one-call revocation and source-change tests, the receipt retained 45 input and 10 output tokens. Those are simulated counts. A fresh preview requires current access, and repeating an approval cannot restart a discarded check.

### Saved comparisons

With saved answers, all 144 serialised model requests matched the control byte for byte, including field order. The literal control, quoted evidence, step sequences and final decisions also matched. The figures below describe the original calls. The offline comparison made no provider requests.

| Saved panel | Calls | Tokens | Recorded call time | Result on both versions |
| --- | ---: | ---: | ---: | --- |
| [Reader challenges](../tests/test_reader_challenges.py) | 60 | 21,193 | 117,124 ms | 58 of 60 provisional matches and 20 insufficient readings. The literal control abstained on all 60. |
| [Repeated readings](../tests/test_merchant_repeats.py) | 64 | 25,666 | 137,628 ms | 14 of 16 cases had the same verdict across all four rounds. |
| [Merchant investigations](../tests/merchant_study.py) | 20 | 7,674 | 41,770 ms | 13 of 14 provisional matches. Seven supported claims, six requests for evidence and one clarification. |

No valid replay added a review or changed a shopper-facing decision. The injected failure adds a review and avoids one unnecessary follow-up. These fixtures cannot measure real shopper outcomes or the frequency of adapter faults. Run the [citation tests](../tests/test_independent_reader.py) and [investigation tests](../tests/test_sufficiency.py) offline with `python3 -B -m unittest tests.test_independent_reader tests.test_sufficiency`.

## First recorded trial · 28 December 2026

The [12 fictional cases](../tests/reader_cases.py) comprise four supported claims, four contradictions and four cases with insufficient evidence. Each case received one fresh OpenAI Responses request. The expected label was withheld. The [saved results](../web/src/reader-run.json) are available in Evaluation lab → Source reader. Replaying them costs no API calls.

| Measure | Literal baseline | GPT-6.1 Terra |
| --- | ---: | ---: |
| Three-way label matches | 6/12 | 11/12 |
| Supported claims identified | 2/4 | 4/4 |
| Contradictions identified | 0/4 | 3/4 |
| Insufficient cases correctly withheld | 4/4 | 4/4 |
| Correct decisive answers / decisive answers | 2/2 | 7/7 |
| Correct decisive answers / cases with a decisive label | 2/8 | 7/8 |
| Provider requests | 0 | 12 |

Terra used 3,399 input tokens and 498 output tokens. Median measured request time was 1.57 seconds. Nearest-rank p95 was 4.64 seconds, the slowest of only twelve calls. The baseline deliberately handles only verbatim whole-passage matches and cannot diagnose contradiction.

The disagreement concerned an all-decaf claim about a trio described as two regular blends and one decaf. We labelled it contradicted. Terra returned insufficient evidence. Retain the disagreement. A follow-up should vary “regular” versus “caffeinated” while keeping blend count, pack size and claim fixed. The set is small and authored by the developer. No saved project citations had human verdicts at the start of the trial. Test against independently labelled merchant cases before delegating any release decision.
