# Tess · Product delivery map

[Home](../README.md) · [Delivery criteria](roadmap.md) · [Architecture](architecture.md) · [Product brief](product.md)

**Step 4B is in progress.** This page tracks the original product milestones. The [architecture roadmap](roadmap.md) tracks Phase 1, first-order observability. The [observation history](observations.md) is available locally. [Phase 0](learning-system.md) defines the three orders and how to evaluate change.

[Shopper outcomes](shopper-outcomes.md) now guide the merchant checks and controlled experiments. The [local investigation workspace](../web/README.md) accepts supplied observations and keeps evaluation fixtures separate. Next, verify the full journey with a permitted answer, a contemporaneous merchant record and an independent reviewer. See [market research and integration priorities](market-and-integrations.md).

## What the first product will do

A shopper asks for decaf. The assistant recommends a decaf pack. The buying link may open a regular blend. An analyst needs to distinguish a discovery problem, a poor recommendation and a broken handoff. A reviewer needs to see the evidence for each claim.

```mermaid
flowchart TD
    A["0 · Application scaffold"] --> B["1 · Client and project access"]
    B --> C["2 · Saved answer and source revisions"]
    C --> D["3 · Offline experiment and replay"]
    D --> E["4 · Commerce pilot and retest"]
    E --> F["5 · Supervised provider runs"]
    F --> G["6 · Permission checks and attribution"]
    B -.-> H["Before client data · hosted identity, isolation and recovery"]
    H -.-> E
    style E fill:#176052,stroke:#176052,color:#fff
```

The solid path is the product sequence. Hosted readiness is a separate workstream. The pilot can use public or sanitised inputs locally while that work proceeds.

| Step | What a user can do | Status and boundary |
| --- | --- | --- |
| 0 · [Scaffold](decisions/0001-modular-monolith.md) | Start one local application and discover registered methods. | Built. Two first-party plugin descriptions. |
| 1 · [Workspace](workspace.md) | Switch clients and see only the projects and methods allowed by membership. | Local access rules and database checks work. Hosted identity and provisioning remain open. |
| 2 · [Evidence](../assurance_lab/evidence/README.md) | Import a synthetic answer, preserve corrections and see what is missing. | Built for sanitised synthetic recordings. No automated removal of private data. |
| 3 · [Experiment engine](../assurance_lab/experiments/README.md) | Freeze a test, run it offline, retry a missing result, replay a score and compare another rule. | Built for recorded shortlists. No model calls or live transactions. |
| 4 · [Commerce pilot](commerce-pilot.md) | Investigate a supplied answer, compare seller and variant evidence and plan a retest. | Local UI and separate two-category evaluation fixtures built. Live provider validation and merchant review remain open. |
| 5 · [Supervised execution](../assurance_lab/governance/README.md) | Authorise a bounded provider run and reconcile its cost and outcome. | Planned. Requires budgets, expiry, cancellation, receipts and safe recovery after uncertain effects. |
| 6 · [Additional assurance](product.md) | Test changed terms and permission boundaries, then connect claims to verified merchant evidence where available. | Planned. Simulations and verified outcomes must remain distinguishable. |

## Where the first useful pilot ends

**Tess** is the workspace and assistant. Agentic Commerce Assurance Lab is the first product domain. It adds shopper missions, offers and variants to a reusable platform for workspace access, evidence, experiments and supervision.

| Workstream | Built locally | Remaining proof |
| --- | --- | --- |
| [Projects and chats](projects.md) | Local directories, project context, file selection, multiple chats and reusable saved plans and briefs | Check repeat use with merchants. Specify hosted storage, access and retention. |
| [Investigation agent and memory lab](investigation-agent.md) | Standalone chats, [personal and visitor-funded drafts](identity-and-access.md), held-out evidence selection and two GEPA proposals | Check hallucinated sources and numerical reasoning on a larger frozen sample. |
| [Project intelligence](memory-research.md) | Scoped keyword search, optional source selection, automatic method choice and structured context | Measure paraphrase recall, dropped restrictions and unsupported claims before automatic reuse. |
| [Planning](investigation-workflow.md) | Direct observation, question or brief. Guided questions, draft queries, optional listing check and editable export | Test with analysts. Check source revisions and authority before promoting a draft to reusable knowledge. |
| Customer investigation | Published example, manual entry, provider JSON imports, aggregate traffic view, Shopify variant and budget checks, direct feedback labels, brief export and linked retest | Check a permitted answer against dated merchant evidence. Confirm a lead can act without coaching. |
| [Validation memory](learning-system.md#working-validation-memory) | Explicit check snapshots, predictions, feedback, linked retests and scoped replay | Independently adjudicate candidate regressions and track revision history across knowledge and harness changes. |
| Evaluation lab | [Paired routing study](consideration-study.md) with fitted threshold, stage traces, replay and two handoff fixtures | Register the protocol in the experiment engine, review labels independently and run repeated trials before estimating performance. |
| Data supply | Optional Search Console, SerpApi and Shopify commands. Public Ajax records checked for Grind and Roastworks. Storefront GraphQL checked against a fictional store | Validate actual payloads, coverage, terms, pricing, provenance and the merchant connection. |

### Remaining Step 4 decisions

- **4B · Data validation.** Match one permitted search or assistant answer to the actual merchant variant and destination at the same time. Confirm the catalogue fields and the buyer requirement with a second reviewer. The public Shopify demo proves only that the test service responds.
- **4C · Product validation.** Observe a merchant investigating an unfamiliar case. Compare their decision, time to action and interpretation of uncertainty. Run a controlled change with a comparison group and capture regressions. Confirm demand before expanding coverage.

## Before confidential data or managed execution

- Verify hosted sessions and tenant onboarding. Confirm whether external reviewers can see every project in a client workspace.
- Test deployment privileges, database pooling, tenant restore and protected exports. Decide how private evidence is sanitised, retained and deleted.
- Explicit live chat drafts can already bill the connected account. Introduce budgets, approvals and recovery before delegated operations. The separate optional SerpApi command can incur charges with explicit operator opt-in. The current retry policy assumes local work without external effects.

Live purchasing, publishing merchant changes, general-purpose security testing and a public plugin marketplace are outside the first release. The steps describe dependencies and acceptance criteria. No dates or staffing estimates have been set.

## Try the current build

From the repository root with Python 3.12 or newer, run `make preview`, `make preview-evidence` and `make preview-experiment` in order. The three previews show access, evidence and scoring. Each uses a fresh in-memory workspace.

For Step 4, install the web dependencies with `npm --prefix web ci`, then run `make workspace`. The [workspace guide](../web/README.md) covers importing and exporting.
