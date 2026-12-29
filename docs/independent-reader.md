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
