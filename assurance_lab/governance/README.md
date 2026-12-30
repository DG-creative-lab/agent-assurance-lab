# Governance · skill qualification pilot

[Study and release guide](../../docs/skill-lifecycle.md) · [Three orders](../../docs/learning-system.md) · [Behavioural tests](../../tests/test_skill_lifecycle.py)

The [domain](domain.py) scores paired reader decisions and enforces release thresholds. The [application](application.py) separates proposal, development selection, held-out evaluation and operator review. It receives [bounded dependencies](ports.py) from [bootstrap](../bootstrap.py). The [SQLite journal](adapters/ledger.py) reserves attempts, preserves the frozen candidate and serialises approvals and rollback.

The [substitution evaluation](../../docs/substitution-governance.md) replays one model, skill or rule change at a time. The published claim panel can recommend a retest only. It has no path to the release journal.

The personal pilot can switch one text-only reader. The demo stays on the packaged version. This mechanism grants no workspace permissions. Shared spend reservation, authenticated separation of duties and recovery for commerce actions remain open. In particular, approval of an offer at one price must never authorise changed terms.

The [public authority study](../../docs/authority.md) projects an inactive lesson history from saved reflections and linked checks. A scope suggestion is a hypothesis. It conveys no data rights, authority to update project memory or permission to change the released reader.
