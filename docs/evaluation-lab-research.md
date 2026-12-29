# What Tess can borrow from other products

[Lab proposal](evaluation-lab-design.md) · [Earlier commerce research](market-and-integrations.md) · [Memory experiments](memory-research.md)

## Closest comparisons

This is a review of public product pages and documentation. It describes advertised workflows. It does not establish how competitors implement isolation internally, whether their results hold for our customers or whether a feature is unique to Tess.

| Product and documented behaviour | What to borrow | Boundary for Tess |
| --- | --- | --- |
| [Profound Agents](https://www.tryprofound.com/features/agents) supports schedules, changes to monitored data and manual runs. [Workflow runs](https://docs.tryprofound.com/agents/workflows/workflow-runs) distinguish a reusable workflow from an execution. Its [MCP interface](https://docs.tryprofound.com/mcp/overview) exposes work to external assistants. | Show the definition, trigger, run history and permitted next step together. A user can ask the same question as an automation. | A mention or a traffic signal cannot confirm that the right variant was available. Check what happened after the recommendation. |
| [Scrunch](https://scrunch.com/) and [Agent Pages](https://scrunch.com/platform/agent-experience) connect AI visibility to what agents can access on a site. | Compare what the assistant could see with the merchant record. | An accessible offer, the assistant's actual retrieval and the shopper's destination require separate observations. |
| [Decagon Duet](https://decagon.ai/product/duet) and [Autopilot](https://decagon.ai/blog/autopilot) describe turning production signals into proposed changes, simulating the original failure and a regression set, then handing the change to a person for review. | This is the closest reference for the improvement cycle. Show the original mistake, changed behaviour and collateral regressions on one release record. | A client case can justify investigation without becoming a platform training example. An external shopping assistant is also outside our release control. |
| [Sierra Insights](https://sierra.ai/product/insights) describes proactive review, alerts and experiments on variations in agent behaviour. [Ghostwriter](https://sierra.ai/product/ghostwriter) uses goals and guardrails to look for improvements. | Show a small number of opportunities tied to a declared merchant goal. Let the reviewer inspect the underlying conversation. | Score missed opportunities and needless interruptions independently from the quality of a resulting answer. |
| [Braintrust](https://docs.braintrust.dev/annotate) connects traces, human annotations, datasets and experiments. [Loop](https://docs.braintrust.dev/loop) helps investigate traces and run experiments. [Arize](https://arize.com/docs/ax/evaluate/run-evals-on-traces) recommends understanding failures before automating online checks. | Separate monitoring, curation and controlled comparison. Give an analyst a way to flag a reproducible failure. | Submission starts a permissions and quality review. The label remains provisional and the example stays in its original scope. |
| [Langfuse queues](https://langfuse.com/docs/evaluation/evaluation-methods/annotation-queues) organise review against scoring criteria. Its [agent interface](https://langfuse.com/docs/evaluation/more/agentic-access) offers MCP and CLI access to evaluation operations. [Linear](https://linear.app/docs/agents-in-linear) makes delegation visible alongside a person's work. | Use one case and action history. An AI worker gets a structured projection and the person can still see who delegated what. | Start with read and propose operations. The service checks every action. Tool discovery and hiding a button cannot secure a release. |

**Working product hypothesis.** A merchant will value being able to reconstruct why an external assistant appeared to recommend an unsuitable offer, which observation could settle it, whether an approved intervention helped and which kind of change is justified. The combination is worth testing. Self-improvement, monitoring and agent access already appear in other products.

## Memory and authority

- [OpenClaw's built-in engine](https://docs.openclaw.ai/concepts/memory-builtin) indexes files including Markdown memory into an agent-specific SQLite index. Its documented rebuild behaviour can serve previously indexed results. Tess should retain the recoverable originals and disposable index idea. On a scope or source revision mismatch, use a freshly authorised direct read or report that search is unavailable.
- [LangGraph memory](https://docs.langchain.com/oss/python/langgraph/memory) separates thread state from long-lived namespaced data. [LangMem](https://langchain-ai.github.io/langmem/concepts/conceptual_guide/) describes consolidation and background processing. Use a project namespace, tenant namespace and separately curated shared collection, each with explicit access checks. A namespace is an address.
- [Zep's fact model](https://help.getzep.com/facts) distinguishes when a fact applied from when the system invalidated it. Keep effective time, recording time and replacement history in ordinary versioned records first. Test a graph only if traversing relationships becomes a measured problem.
- The proposed server checks follow [OWASP guidance on authorisation](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html) and [multi-tenant isolation](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html). Use a verified actor, deny by default and check object access on every request. Verify tenant ownership in storage and key caches by scope.

## How the supplied study notes change the design

These are applications of the supplied lecture notes and their lab synthesis. The original private notes stay outside the repository.

| Notes | Design consequence | Test |
| --- | --- | --- |
| Lecture 2, sections on structured outputs and context | Validate the shape of an agent request, its semantic support and its authority separately. Preserve hard constraints outside summaries. | A well-formed recommendation that omits stock status must still disclose the gap. A well-formed approval from an unauthorised actor must fail. |
| Lecture 3, sections 10–12 on corrective retrieval and evaluation | Preserve the sections used, which details reached the reader, the cited quote and the stopping decision. Diagnose ingestion, retrieval, interpretation, behaviour and system cost separately. | Remove the variant status from a capture, from a retrieved chunk and from a quote in separate runs. Each failure should point to a different repair. |
| Lecture 13, sections 4–11 on opportunities and intervention | Detect permitted changes cheaply. Decide whether another observation could change the action. Keep detection, investigation, notification, permission and execution separate. | Replay clean and disputed cases, compare lookup versus waiting, test immediate versus digest notifications, then evaluate later corrections on unseen cases. Measure incremental benefit against an appropriate comparison group. |

## Questions for a design review

Give a client analyst a case without explaining the navigation. Can they identify the shopper's unmet need, when a claim was valid, who asked for the check, what is missing and the cost of the next action? Give a platform reviewer a proposed rule. Can they distinguish a corrected case from a reusable hypothesis and identify the held-out evidence? Give a delegated agent the same case. Does it stop at the same permission boundary and return the same reason? Record mistakes before measuring task time.
