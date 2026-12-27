# Evidence · Recorded answers

[Home](../../README.md) · [Workspace access](../../docs/workspace.md) · [Reporting rules](../../docs/commerce-pilot.md)

## Review an answer offline

Run `make preview-evidence`. Avery imports a [fictional answer](adapters/decaf.json) under AI Visibility in North's Pilot project. Blair opens the saved revision as a reviewer. The preview shows the original prompt, answer, visible shortlist and limits on interpretation.

The assistant mentions two decaf packs. The last observable step is its answer. Neither a mention nor an omission establishes which offers reached the model. There is no internal candidate trace, selected variant or verified purchase. The record cannot contribute to an inclusion rate or support a claim about a live sale.

To try additional sanitised synthetic files, start with a copy of the sample. Pass files in revision order. The CLI uses a fresh memory store, prints each distinct revision in input order and discards the store on exit.

```sh
python3 -B -m assurance_lab --evidence assurance_lab/evidence/adapters/decaf.json
```

## Recording contract

The [JSON adapter](adapters/recording.py) accepts a single object per UTF-8 file. Sanitise inputs before import. Validation cannot detect private text or verify the source. Use only synthetic examples.

| Required field | Meaning |
| --- | --- |
| `format` | Exactly `synthetic-answer/v1`. Other formats require a separate reader. |
| `source_id` | Stable case ID of up to 80 lowercase letters, digits, hyphens or underscores, beginning with a letter or digit |
| `revision` | Positive integer starting at 1. A correction takes the next number. |
| `captured_at` | ISO 8601 timestamp with a UTC offset |
| `prompt`, `answer` | Non-empty sanitised text retained with each revision |
| `shortlist` | Ordered verbatim excerpts from the answer. An empty array means no entries were annotated. |

Extra and duplicate fields are rejected. The host supplies project, method, installed version, importer and import time. The [review](domain.py) exposes missing candidate trace and merchant receipt as structured gaps. The reviewer sees those separately from the captured text. Excerpts establish visible wording only. The importer does not score or endorse the recommendation.

## Revision and access rules

[Evidence.import_answer](application.py) returns a reference containing tenant, project, plugin ID, source ID and revision. Repeating an identical import returns the same reference and retains the first importer's details. Changing the contents under that key or skipping a revision fails. Each revision stores its own method version, capture time, prompt, answer and shortlist. The store preserves parsed values rather than original file formatting.

[Evidence.review](application.py) requires both the selected project and an exact reference. It reads that revision without rerunning the plugin. A disabled method blocks new imports and leaves saved history available to active members. The provisional policy allows administrators and analysts to import. All three roles can read. Reading a record does not sign off on it.

[Bootstrap](../bootstrap.py) wires the consumer-owned [transaction port](ports.py) to workspace checks on every call. PostgreSQL uses a dedicated `assurance_evidence` pool at the default READ COMMITTED isolation level. The transaction scopes the verified identity and project, resolves current membership, and reads or appends evidence. Row policies check membership, scope, importer, role, entitlement and enablement on insert. Installation and recording validation are application checks. The runtime role has no update or delete grant.

Provision the unprivileged roles and apply migrations as described in [workspace setup](../../docs/workspace.md#postgresql-and-verification). The [shared tests](../../tests/test_evidence.py) cover both stores. [PostgreSQL tests](../../tests/postgres_evidence.py) also check direct database restrictions and a failed write on a reused connection.

## Limits

The bundled fixture was written for this repository. No live platform, merchant or client data was collected. Production sessions, automatic redaction, source verification, reviewer decisions and export are pending. The [offline engine](../experiments/README.md) replays an assessment against an exact saved answer. A database owner can alter history. The transaction-local settings require a trusted host. A concurrent authority change after the insert statement's snapshot can still race its commit.
