# 0001 · Start with one modular application

[Architecture](../architecture.md) / Accepted for the initial scaffold

## Context

GTM Lab has a useful client investigation workflow, hosted workspace storage, retrieval studies and evaluation fixtures. Its host assumes a single Visibility plugin in several places. Scout has stronger operator supervision, permission checks, approval states and recovery contracts. Its execution model carries experiment-specific and SQLite-specific assumptions.

## Decision

Start a separate sibling repository. Preserve the two working applications as references. Reuse their best tested behaviours incrementally, beginning with their expected outcomes and fixtures. Keep one deployable Python application, ports owned by the consuming module and an explicit composition root. Plan a React workspace and PostgreSQL storage.

Agent Assurance Lab is the platform. Agentic Commerce Assurance Lab is its first product. Domain-specific rules live in commerce and the plugins. Limit initial plugins to first-party code registered at build time.

## Alternatives and consequences

Evolving GTM Lab directly would reduce initial duplication but mix platform changes with an existing demo. Importing Scout wholesale would couple investigations to its execution lifecycle. Combining two runtimes would leave conflicting sources of authority for approvals and trials.

The new repository requires parity checks. It should run without either parent checkout. For each migration, document the originating revision, bring only approved fixtures and narrowly needed code, then verify the same business decision and uncertainty handling. Never copy local databases, credentials or private client observations.

Review references are GTM Lab `ce6080a` and Scout `e755a2c`. The [roadmap](../roadmap.md) records the first transfers. Revisit process isolation if untrusted plugins become necessary. Add dedicated workers when measured job duration, concurrency or restart requirements justify them.
