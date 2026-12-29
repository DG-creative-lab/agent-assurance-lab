# Harness · local project intelligence

[Decision 0005](../../docs/decisions/0005-agent-extensions.md) describes the harness across the application. This package provides routing, retrieval, model adapters and a [loader for bundled skills](adapters/skills.py). The [worked example](../../docs/plugins.md) shows where commerce owns reading policy and projects owns approvals.

[Policy](domain.py) bounds lexical queries, selects among enabled methods using injected rules and limits working context. The [retrieval use case](application.py) resolves ranked IDs against the authorised snapshot through a [search port](ports.py). Bootstrap wires the [SQLite adapter](adapters/sqlite.py), commerce rules, access checks and project actions.

[Live drafts](adapters/live.py) use the configured personal or visitor connection. The [Ollama adapter](adapters/ollama.py) supports local model work. The acting agent can propose a check key. The [claim checker](../commerce/domain/validation.py) uses dated project files independently. The [GEPA adapter](adapters/gepa.py) optimises an isolated synthetic reader. These operations belong to 3A. Candidate evaluation belongs to the separate 3B responsibility in the [learning architecture](../../docs/learning-system.md). See [protocol and results](../../docs/investigation-agent.md). Before supervised execution, supply explicit grants, model and tool ports, time and request limits, receipts and recovery. Keep evaluation labels away from the acting agent.

[Storage decision](../../docs/decisions/0003-project-memory.md) · [Retrieval evaluation](../../docs/memory-research.md)
