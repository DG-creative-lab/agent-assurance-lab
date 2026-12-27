# 0003 · Project memory and retrieval

[Architecture](../architecture.md) / Implemented locally. Hosted storage and automatic knowledge revision remain proposals. See the [three-order decision](0004-three-orders.md).

Previously numbered 0002. The [workspace storage decision](0002-workspace-storage.md) retains that number.

## Decision

Keep one durable record for each project. Derive a searchable index from the parts that the analyst can reuse. Assemble a small, inspectable working context for each chat. A source can be relevant to a question and still provide no evidence for the answer.

## Project review memory

**Find context** uses spare slots in its 12-term budget for related English commerce terms supplied by bootstrap. It shows which terms were added. The original question and method routing are unchanged. The top three may be reordered by explicit **Useful** or **Insufficient** ratings. Selecting a rating again clears it. Review writes recheck project access, the current revision and eligible matches before committing. Search remains read-only.

The project manifest stores the judgment and time under a digest of the tenant, project, project instructions, trimmed question, resolved method, policy version, source identity, metadata, body and displayed passage. Matching is exact. No extra plaintext question is written by a rating. The digest is a lookup key and offers no confidentiality guarantee. Expired or inaccessible sources are excluded before lookup. A past rating is a review hint only. It neither attaches a document nor approves evidence. See the [replay and limits](../retrieval-study.md).

| Responsibility | Local pilot | Proposed hosted implementation |
| --- | --- | --- |
| Scope and grants | Workspace policy, fixed local analyst | Verified session plus current tenant, membership, project and method checks. PostgreSQL row policies and transaction-local scope. |
| Official records | Atomic project manifest with chats, latest structured fields and resource references | PostgreSQL metadata, append-only messages, immutable revisions, status, owners, access and review events |
| Original content | Private project directory with uploaded text and JSON artefacts | Private versioned object storage. Use immutable, opaque keys per tenant and project and digests verified on read. |
| Discovery | Project-specific SQLite FTS5 index of eligible files and plan fields | Start with scoped PostgreSQL full-text search. Evaluate semantic retrieval only against measured failures. |
| Current working memory | Bounded fields, selected references, source labels and method decision | Pinned context manifest with source revisions, effective dates, exact policy and model versions, approval references and budget usage |

Keeping the existing [directory store](../../assurance_lab/projects/adapters/directory.py) authoritative avoids a second writable copy of chat history or a destructive local migration. A filesystem scan alone has no ranking and reads the entire collection for each search. SQLite gives the local pilot reproducible ranking without credentials. A vector service would add embedding cost, privacy review and another invalidation path before we have evidence of its value. Opening a project, editing it and replaying saved checks load the project. A single claim lookup reads a scoped file snapshot and loads file bodies lazily. The local index is a relevance experiment, with no claim of faster end-to-end reads.

## Request path

1. Bootstrap verifies the actor and resolves current scope. **Find context** requires evidence access and study preparation. Reject stale project revisions. Use only the selected project snapshot.
2. The [project service](../../assurance_lab/projects/application.py) selects uploaded knowledge files and reusable fields from saved plans. Collapse repeated plan fields to the most recently saved copy. Skip malformed or past ISO review dates. A missing date permits discovery as an unverified assumption. Exclude conversations, recorded answers, investigation briefs and evaluation results.
3. The [SQLite adapter](../../assurance_lab/harness/adapters/sqlite.py) stores metadata, text passages and a snapshot digest in `retrieval.sqlite` in that project’s folder. The digest includes tenant, project, schema, IDs, names, kind, creation time and content. An eligible search against a changed snapshot rebuilds the tables together in one transaction. If it fails, return an error and allow manual selection. The previous index never supplies fallback answers. A missing index regenerates on demand. A corrupt index requires operator recovery.
4. The local policy takes up to 12 distinct literal terms, ignoring common English words. SQLite [FTS5 BM25](https://www.sqlite.org/fts5.html#the_bm25_function) ranks 1,200-character passages with 100 characters of overlap and extra weight on names. Resolve ties by creation time, ID and offset. Return up to three different sources with 220-character excerpts drawn from the authorised snapshot. Show project-default differences. Related words can still mislead. Negation, numerical relations and subtle exclusions require review.
5. Search attaches nothing. An analyst can select one file and one plan. Labels in the current message take priority over the file, the selected plan and project settings, in that order. A new restriction without its own source clears the old attribution. Source contents never choose the method, grant an action or approve a policy. Explicitly pinned files and plans undergo scope and date checks when a chat starts.
6. **Auto method** uses [commerce cues](../../assurance_lab/commerce/domain/routing.py) from the user request. A constraint such as compatibility takes priority over visibility. The fallback is the first enabled method. An explicit available choice overrides routing. Continue the same method in follow-ups. The planner checks the grant again. Ask for a missing field or create a proposed plan. Method routing makes no provider call. An explicitly selected live chat turn can submit planning fields for a billable draft.
7. The current plan’s structured inputs serve as a checkpoint. Subsequent turns consume those fields and the new message without replaying the transcript. Keep source references and the latest field origins, revision, policy, size and prior message count. Limit chat planning to 12,000 characters across field values. Reject oversized context without persisting a partial turn. Manual plan edits replace this working state. This is a character guard for the local planner. A model adapter will need a tokenizer and reserved output and tool budgets.

## Validation memory

[Saving a check](../learning-system.md#working-validation-memory) stores a decision, evidence dependencies and optional prediction in the manifest. Later analyst labels are distinct from passage relevance votes and buyer feedback. Replay compares current evidence with the original dependency fingerprint before using the active label. A project revision protects a write from concurrent changes. It cannot reconstruct a complete historic knowledge state.

## Trust and recovery

The SQLite index contains plaintext copies of source passages. It has the same sensitivity as the folder. Removing a source from eligibility is a logical filter. It does not securely erase old database pages or backups. The pilot trusts a single process, the local filesystem and a fictional analyst. Scope checks protect the application path, with no protection against another process acting as that analyst. No production client data.

For a hosted write, stage the object first, verify its digest and then commit an immutable revision, the project pointer and an indexing event in one scoped PostgreSQL transaction. Use a unique event per revision and retry idempotently. Garbage-collect unreferenced staged blobs after a grace period. Resolve every retrieval hit against current access, revision and status before loading bytes. A stale index can reduce recall, but cannot revive revoked material. Revoke reads immediately on deletion and schedule index, object and backup expiry under a reviewed retention policy. Test restore, access revocation during indexing, mixed tenants, stale caches, failed uploads and interrupted reindexing before onboarding.

[Research, evaluation results and learning proposal](../memory-research.md)
