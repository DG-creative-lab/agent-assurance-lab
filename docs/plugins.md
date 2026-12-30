# How Tess uses plugins, skills and tools

[Home](../README.md) / [Architecture](architecture.md) / [Decision 0005](decisions/0005-agent-extensions.md)

Start with the decision an analyst needs to make. **A plugin answers a business question. A skill teaches a procedure. A tool performs an operation. Policy decides whether that operation can run. An evaluator tests how well the procedure works.**

For example, an analyst asks whether the source behind an AI answer supports a product claim. AI Visibility gives access to this workflow. The host selects the procedure, limits the evidence and requests approval. The analyst can run a literal check entirely offline.

## Follow one claim through the system

In [UK shopping question 8](evidence-sufficiency.md#results), the shopper asked whether the Roastworks Taster Trio fits a Vertuo machine. The saved answer also asserted compatibility with Original machines. These are two propositions. Treating the answer as one claim matters here.

```mermaid
flowchart TD
    Analyst["Analyst selects claim and product"] --> Scope["Host checks project, role and AI Visibility"]
    Scope --> Plan["Policy selects eligible dated passages"]
    Plan -->|Missing scope or evidence| Stop["Ask or request evidence offline"]
    Plan -->|Eligible| Consent["Preview exact inputs, funding and limit"]
    Consent -->|Approve| Host["Reserve receipt and check access"]
    Host --> Tool["read-passage/v1 · one passage"]
    Skill["assess-passage · model instructions"] --> Model["Isolated model reader"]
    Tool --> Model
    Tool --> Local["Literal reader"]
    Model --> Judge["Check reason and exact quote"]
    Local --> Decision["Apply stopping rules"]
    Judge --> Decision
    Decision -->|One more authorised source| Recheck["Recheck scope and sources"]
    Recheck --> Tool
    Decision -->|Stop| Record["Save assessment or uncertainty"]
    Record -.-> Eval["Separate evaluation against withheld judgements"]
```

1. **Knowledge.** The [frozen case](../web/src/merchant-cases.json) includes a cited Trio note and an additional note reporting a range-wide warning. The notes were prepared separately from the shopping probe. Their relevance and completeness need scrutiny.
2. **Policy.** The [roster](../assurance_lab/commerce/domain/sufficiency.py) checks product, market, dates and page scope. It orders cited material first, deduplicates passages and allows at most two reads. A single [citation check](../assurance_lab/commerce/domain/validator.py) stays on the selected citation.
3. **Tool and skill.** Each call reads one passage in isolation. The [skill](../assurance_lab/commerce/skills/assess-passage/SKILL.md) asks for every material qualification and an exact quote for decisive outcomes. The tool validates the response. A second source may support the claim while leaving the original citation insufficient.
4. **Result.** In the [recorded run](../web/src/merchant-run.json), the first note lacked machine details. The second excluded Vertuo and referred to classic machines. Terra returned `missing` twice. Tess requested evidence (`collect`). The provisional label was `supports`. The trace cannot identify the reason for the disagreement more precisely.
5. **Learning.** Preserve the disagreement. Test the Vertuo exclusion and Original compatibility separately on new, independently labelled cases. Changing the label, teaching the reader that “classic” always means “Original”, or promoting a new skill from this example alone would confound the experiment.

## When a skill helps

For a new model, test a concise task prompt alongside the same prompt plus a candidate skill. Measure the cases that deterministic rules would have handled without asking the model. In the [hybrid claim study](hybrid-claim-validator.md), one apparent price change involved a different item. The model understood the distinction. The router never asked. A separate extra review appeared only with the longer procedure. Both the routing shortcut and the skill need to earn their place on fresh evidence.

## Decide where a change belongs

| Change | Owner and current example | Boundary |
| --- | --- | --- |
| Enable a new kind of investigation separately | [Plugin manifest](../assurance_lab/contracts.py) and plugin domain. [AI Visibility](../assurance_lab/plugins/ai_visibility/domain.py) checks mentions and supplied candidate sets. [Recommendation Fit](../assurance_lab/plugins/recommendation_fit/domain.py) checks explicit constraints. | Stable ID, version, name and question. Installation, entitlement, project enablement and actor permission are separate. |
| Teach a reusable reasoning procedure | Reviewed skill under its owning module, starting with [assess-passage](../assurance_lab/commerce/skills/assess-passage/SKILL.md) | Text and version only. No client data, credentials, tool grants or release thresholds. |
| Perform an operation or change provider | Consumer [ports](../assurance_lab/commerce/ports.py), application use case and adapter | Declare inputs, validated output, effects, limits, authority, failure behaviour and an audit reference. Provider details stay behind the port. |
| Change evidence sufficiency, budget or permissions | [Commerce decisions](../assurance_lab/commerce/domain/sufficiency.py), [harness limits](../assurance_lab/harness/domain.py) or [workspace policy](../assurance_lab/workspace/domain.py) | Version the affected rule. Recheck authority at execution. Model instructions cannot override it. |
| Correct a product fact or client instruction | [Project knowledge and revisions](knowledge-contracts.md) | Preserve scope, provenance and earlier records. Client policies can constrain work within platform grants. |
| Change how success is measured | [Evaluation design](evaluation.md), independent fixtures and scorer | Freeze evaluation criteria and hold out labels. Keep operating decisions separate from release approval. |

### Who uses a skill?

The two skills under `.agents/skills` help coding agents design tests and evaluate changes. They include development commands and access to scoring criteria. Keep both outside the operating model. Tess can propose a review without seeing its answer key or approving a release.

In the [lesson comparison](lesson-transfer.md), Tess tries [investigate-claim](../assurance_lab/commerce/skills/investigate-claim/SKILL.md) to decide whether another record helps, and [review-observations](../assurance_lab/commerce/skills/review-observations/SKILL.md) to propose what should be remembered and what could disprove it. Both are evaluation-only procedures. A lesson is a revisable proposition supplied separately. This lets us test whether adding it actually helps.

### Current capabilities

| Workflow | Binding today | Effects and authority |
| --- | --- | --- |
| Plan and retrieve | [Planner](../assurance_lab/planning/application.py), [local search](../assurance_lab/harness/adapters/sqlite.py), [suggested checks](../assurance_lab/commerce/domain/routing.py) | Search is local. A live draft can cost money. A suggested check key only proposes a next step. |
| Import and assess | [Commerce](../assurance_lab/commerce/application/__init__.py) receives enabled methods via `Methods` | Supplied evidence can be analysed with either method disabled. Preserve unknowns where candidate evidence is incomplete. |
| Check a public variant | Recommendation Fit gates [Shopify acquisition](active-acquisition.md) | One approved lookup in the personal workspace. It cannot establish the earlier purchase outcome. |
| Generate a research observation | AI Visibility gates [OpenAI Responses and Google probes](research-probes.md) | Approved provider requests with bounded follow-up. The Responses API measures a research probe. Consumer ChatGPT sessions remain a separate surface. |
| Verify a saved claim | AI Visibility gates both [citation checks](independent-reader.md) and [investigations](evidence-sufficiency.md) | Both paths bind the assess-passage skill and versioned passage tool. Neither needs a new plugin. |
| Compare claim revisions | [compare-claim 0.1.0](../assurance_lab/commerce/skills/compare-claim/SKILL.md) and [compare-claim/v1](../assurance_lab/commerce/application/hybrid.py) | Operator evaluation only. The project inbox remains offline. |
| Review, replay and improve | [Validation memory](learning-system.md#working-validation-memory), [merchant replay](../tests/merchant_study.py) and [synthetic GEPA experiments](openai-memory-study.md) | Feedback is local and scoped. Offline replays and optimisation experiments have no authority to change a running procedure. |

## Reference contract for reading a passage

- **Registration.** [Bootstrap](../assurance_lab/bootstrap.py) pairs each approved collection service with its required plugin. The project service checks the actor, project revision and five-minute approval. Only an enabled method and an authorised project user can proceed. Standalone chats cannot run these commands.
- **Input.** The [ReadPassage port](../assurance_lab/commerce/ports.py) accepts product, market, capture date, exact claim and one passage. The model receives those fields, the skill body and the response schema. The host withholds the broader answer, analyst verdict, other passages, prior assessments and evaluation labels.
- **Effect.** [read-passage/v1](../assurance_lab/commerce/application/validator.py) offers a local literal implementation and a model implementation with one request per invocation. Only the latter uses the skill. No web tools or automatic provider retries. Each passage is limited to 8,000 characters. A plan with no sources uses neither tool nor skill.
- **Output.** The model supplies a reason and quote. The domain validates them, requires an anchored quote for support or contradiction and returns an assessment or a failed read. [Continuation](../assurance_lab/commerce/application/sufficiency.py) consumes only this result. Conflict, ambiguity, excess evidence and failure have distinct stopping paths.
- **Receipt.** The [project service](../assurance_lab/projects/application.py) binds plugin, tool, applicable skill name, version and SHA-256 of the instruction text, policy, funding, model and evidence revisions to the plan. It revalidates before execution and on completion. A changed plan requires a new preview. Duplicate approval returns the existing receipt. Check provider usage before closing an interrupted run as unknown.
- **Comparison.** [Reader comparisons](../assurance_lab/projects/domain/reader.py) separate tool, procedure, policy and model revisions. The original exposure cutoff still applies across revisions. An old receipt without a recorded tool version remains in its own group. A digest identifies text but cannot recover it. Retain the matching release in source control.

## Sharing evidence across methods

An analyst can select an observed shortlist for Recommendation Fit or supply an independently imported answer. Resolve scoped, versioned facts under current access. Keep sibling plugin code, private prompts and chat histories out of the handoff. Disabling a method must prevent new runs while preserving authorised access to historical records.

For hosted execution, extend the current catalogue with versioned input and output formats, evidence requirements, requested capabilities and supported evaluators. The host will need a scoped run record with actor, trial, grants, limits and expiry, plus a compatible historical view or an explicit unsupported-version message. These remain requirements for later work.

## Add or revise an extension

1. For a new business method, follow [Recommendation Fit](../assurance_lab/plugins/recommendation_fit/manifest.py). Add a manifest and domain implementation under `assurance_lab/plugins/<id>/`. Register one version per ID in bootstrap, wire the consumer's port and explicitly configure entitlement, project settings and permitted operations. Test disabled, revoked and foreign scopes in the [catalogue](../tests/test_workspace.py) and [commerce](../tests/test_commerce.py) suites. Plugins communicate through scoped evidence references or supplied facts.
2. For reusable instructions, follow the [Agent Skills specification](https://agentskills.io/specification) and the existing example. The [bundled reader](../assurance_lab/harness/adapters/skills.py) accepts a matching directory name, one-line description, quoted three-part `metadata.version` and a nonempty body in that order. Register a fixed resource in bootstrap and include it in [package data](../pyproject.toml). Only the body goes to the model. Project uploads, executable scripts and dynamic discovery are outside this mechanism.
3. For a new operation, define the narrowest typed port at the caller, enforce domain decisions in the use case and inject an implementation at bootstrap. Record whether it reads, transmits, spends or writes. Set the approval, per-run limits, timeout, retry and recovery behaviour before exposing it. Test forged inputs, revocation, malformed results and interrupted execution.
4. For a proposed improvement, preserve the released skill and its replay inputs. Give the candidate a new version. Use historical failures for development and unseen adjudicated cases for selection. Hold scope, evidence, model and budgets fixed when testing the skill. Compare recall, precision, abstention, latency and cost against agreed limits. A replay of recorded responses checks policy and grounding only.
5. Require a reviewer to approve the candidate before changing the binding. Monitor the same measures by version. For the passage reader, follow the [operator release and rollback guide](skill-lifecycle.md). Preserve historical receipts and issue fresh previews after changes.

Run `make check`, `node --test web/tests/*.test.mjs` and `python -B -m tests.merchant_study` offline. The [reader](../tests/test_independent_reader.py) and [investigation](../tests/test_sufficiency.py) tests exercise both paths. Use `make check-postgres` with a disposable cluster for workspace changes.
