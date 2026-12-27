# What should a project remember?

[Storage decision](decisions/0003-project-memory.md) · [Project walkthrough](projects.md) · [Investigation workflow](investigation-workflow.md)

**Start with a decision the merchant needs to make.** If a shopper needs a pack containing only decaf capsules, remembering that the brand sells decaf is insufficient. Preserve the exact requirement, the variant, the date of the merchant observation and any evidence against suitability. A new campaign should be able to challenge an old assumption.

## Research and implications

| Evidence | Design consequence for this lab |
| --- | --- |
| OpenClaw’s [built-in memory engine](https://docs.openclaw.ai/concepts/memory-builtin) indexes Markdown into SQLite. Its [manager](https://github.com/openclaw/openclaw/blob/main/extensions/memory-core/src/memory/manager.ts) and [hybrid ranking code](https://github.com/openclaw/openclaw/blob/main/extensions/memory-core/src/memory/hybrid.ts) separate indexing from ranking and can combine lexical and vector signals. | Keep originals recoverable and isolate the derived index per client project. A personal workspace's recall defaults need separate review for client work. |
| [OpenClaw compaction](https://docs.openclaw.ai/concepts/compaction) distinguishes saved checkpoints from temporary pruning and can ask a model to write notes first. The [OpenAI session example](https://developers.openai.com/cookbook/examples/agents_sdk/session_memory) explores trimming and compression. [Anthropic's context engineering guidance](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) highlights the risk of discarding important details. | Keep a small exact state plus references. If a model later writes summaries, compare them to the originals, preserve unresolved questions and retain a way to expand the sources. Never silently promote a summary. |
| Stanford’s public [CS329Z memory lecture and syllabus](https://cs329z.stanford.edu/) distinguish working, episodic, semantic and procedural memory. [CS329A](https://cs329a.stanford.edu/) covers self-improving agents. | Working memory is the active task. Episodes are chats, observations and trials. Reviewed facts belong in a versioned knowledge base. Procedures are versioned routing and retrieval policies. Only the first two and a fixed local procedure exist today. These references are public course materials. |
| [LongMemEval](https://arxiv.org/abs/2410.10813) separates extraction, cross-session reasoning, time, updates and abstention. | Evaluate whether a changed SKU displaces an older claim and whether the system admits that no source settles a question. Retrieval recall alone misses both failures. |
| [GEPA](https://arxiv.org/pdf/2507.19457) uses execution traces, language feedback and Pareto selection to evolve prompts. | Optimise the procedures for choosing, compressing and checking context in an offline experiment. The paper supplies a method to test. It establishes no improvement for this project’s memory. |

## Who decides?

| Decision | Deterministic application | Agent proposal | Human decision |
| --- | --- | --- | --- |
| What may be read? | Actor, project, grants, eligible material, date filters, budget | Suggest a search or ask for a missing source | Supply or attach permitted material |
| What is important now? | Preserve the user request, explicit constraints, provenance and unresolved checks | Suggest a method, rank passages, explain ambiguity | Override method, resolve scope or conflicting assumptions |
| What should last? | Keep originals, revisions and references. Restrict changes by permission. | Draft a fact or lesson with citations, counterexamples and expiry | Approve, correct or reject the proposed scope and validity period |
| What may run? | Validate enabled method, cost, allowed tools and exact approval | Propose a bounded experiment and stop conditions | Authorise spending or any external change separately |
| What can improve? | Freeze tests, enforce safety checks, version and roll back procedures | Propose revised instructions after failure analysis | Review regressions and choose whether to release |

The [investigation agent and separate synthetic Gemma/GEPA pilot](investigation-agent.md) now test model proposals and evidence selection alongside fixed rules. Durable fact approval, paid execution and automatic policy release remain outside this pilot.

## First retrieval experiment

Run `make check-memory PYTHON=.venv/bin/python` to reproduce [ten synthetic queries](../tests/memory_eval.py) against four fictional documents. Both strategies see the same source set. Gold labels appear only in scoring. The baseline matches filename terms in fixture order. The candidate searches names and passages.

| Strategy | Correct first result | Correct in first three | Empty when no document answers |
| --- | ---: | ---: | ---: |
| Filename | 2/7 | 2/7 | 2/3 |
| SQLite passages | 5/7 | 5/7 | 1/3 |
| With related terms | 7/7 | 7/7 | 1/3 |

A product code buried in text is recoverable. Literal search misses decaf capsules for a request about decaffeinated pods. The related-term search recovers this match. See the [new retrieval and evidence study](retrieval-study.md). A question about recycling capsules retrieves the product even though the file says nothing about recycling. A delivery document cannot establish an overnight guarantee. These are diagnostic cases designed alongside the system. They do not measure real-world quality. An empty search is only a proxy for abstention. A helpful assistant can retrieve a related source and still refuse to draw an unsupported conclusion.

## Proposed wider GEPA experiment

In the [Gemma run](investigation-agent.md#first-run), neither proposed revision beat the training baseline. In the [OpenAI replication and follow-up](openai-memory-study.md), the first revision improved evidence selection. Both studies test only passage use. The following design covers a wider research programme.

1. Collect consented or synthetic tasks with gold source revisions, prohibited sources, time, required exclusions and acceptable clarifications. Hold out entire merchants, product families and later time periods. Keep this first ten-query probe for development.
2. Compare no retrieval, exact IDs and lexical search, then query expansion and hybrid ranking under equal context budgets. Isolate changes to ranking from changes to the reader. For long chats compare full history, a recent-turn window, structured checkpoints and a cited model summary.
3. Give a reflector sanitised traces with query, eligible source IDs, selected passages, fields retained or lost, observed tool results, elapsed time, cost and evaluator feedback. Example feedback is “Retrieved a mixed pack but dropped the all-decaf condition.” Keep private reasoning, client secrets and test labels out of agent inputs.
4. Let GEPA propose changes only to versioned instructions for query formulation, reranking, compaction and clarification. Keep scope, permissions, evidence rules, budgets, holdouts and evaluation code outside the optimiser. Reject any candidate that leaks another project, drops a mandatory restriction, treats untrusted text as authority or acts without approval.
5. Keep alternatives that excel on different task subsets. Compare held-out source recall, unsupported answers, correct exclusions, fresh evidence, unnecessary clarifications, latency and cost. Require human review, a versioned release and rollback to the prior policy. Preserve negative results.

**Immediate next experiment.** Add a paraphrase set and an unsupported-claim set. Test whether a model can explain why a matching file fails to answer the question before authorising any automatic memory reuse.
