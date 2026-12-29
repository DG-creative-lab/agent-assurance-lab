# 0005 · Separate investigation methods, procedures and execution

**Accepted for the local pilot.** [Architecture](../architecture.md) · [Developer guide and worked example](../plugins.md)

## Context

The [modular monolith](0001-modular-monolith.md) defines dependency direction. It leaves a second question open. When Tess needs a new ability, which part of the system should change? For example, a citation check and a search across saved sources need the same reading procedure, different stopping rules and separate approvals.

## Decision

Keep the product independent of an agent SDK. Use the [three orders](0004-three-orders.md) to separate knowledge about the world, the mechanism that investigates it and the authority that evaluates changes to that mechanism.

- A **plugin** is a separately enabled, versioned investigation method. Its manifest answers a business question and identifies the method. The host binds its implementation to a consumer-owned port. A plugin can work entirely with deterministic rules.
- A **skill** describes how to reason about a task. Use the [Agent Skills format](https://agentskills.io/specification) for reusable procedures. Tess currently reads a narrow text-only subset of reviewed, bundled files. A method may use multiple skills. A skill can serve several workflows or methods without transferring access between them.
- A **tool** performs one bounded operation through a typed interface. Keep provider credentials, API transports and SDK types in adapters and composition. The application selects allowed inputs and the domain checks the meaning of results. A model may recommend a check. Only the host can dispatch it.
- **Knowledge** belongs to a scope and a time. Preserve provenance and revisions for observations, client guidance, interpretations and feedback. An uploaded document cannot register a skill, grant a tool or change platform rules.
- **Policy** determines what is permitted, what counts as evidence, when to stop and when to ask for help. Keep these decisions in the owning domain. The application enforces them at each relevant boundary.
- An **evaluator** measures a versioned candidate against independent cases and criteria. A working reader can challenge a claim during a run. Evaluating whether that reader deserves release is a separate responsibility.

The **harness** spans orchestration, policy enforcement, model and tool bindings, receipts and evaluation. These responsibilities remain in their owning modules. The Python package named `harness` implements only part of that system. Bootstrap is the composition root.

## Trade-offs

Static registration makes grants and dependencies inspectable in code. Adding an implementation requires review and deployment. The pilot gains no dynamic plugin loading, cross-process isolation or automatic skill discovery. An external tool service or MCP server can later sit behind a port if a second client or a separate trust boundary warrants it. A vendor plugin bundle can package a client integration without defining our tenant model.

Avoid a second configurable workflow engine while the approved paths fit small application services. Keep client-specific facts out of shared procedures. Avoid copying procedures into every plugin and coupling their revisions to plugin releases.

## Consequences

The first implementation covers the [independent reader](../independent-reader.md) and [bounded investigation](../evidence-sufficiency.md). The same reviewed skill and typed tool serve both. Other capabilities keep their current ports. A prompt change alone cannot enable web access, raise the two-passage limit, relabel a case or promote a new version.

Revisit when a workflow needs untrusted code, runtime installation, delegated authority, separately deployed tools or simultaneous serving of multiple revisions. Hosted release still requires tenant isolation, spend controls, independent release approval and monitored rollback.
