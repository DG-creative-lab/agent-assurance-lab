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
| Official records | Atomic project manifest with chats, settings history and verified resource references | PostgreSQL metadata, append-only messages, immutable revisions, status, owners, access and review events |
| Original content | Private directory with original UTF-8 uploads and immutable JSON artefacts | Private versioned object storage. Use immutable, opaque keys per tenant and project and digests verified on read. |
| Discovery | Project-specific SQLite FTS5 index of eligible files and plan fields | Start with scoped PostgreSQL full-text search. Evaluate semantic retrieval only against measured failures. |
| Current working memory | Bounded fields, selected references, source labels and method decision | Pinned context manifest with source revisions, effective dates, exact policy and model versions, approval references and budget usage |

Keeping the existing [directory store](../../assurance_lab/projects/adapters/directory.py) authoritative avoids a second writable copy of chat history or a destructive local migration. A filesystem scan alone has no ranking and reads the entire collection for each search. SQLite gives the local pilot reproducible ranking without credentials. A vector service would add embedding cost, privacy review and another invalidation path before we have evidence of its value. Opening a project, editing it and replaying saved checks load the project. A single claim lookup reads a scoped file snapshot and loads file bodies lazily. The local index is a relevance experiment, with no claim of faster end-to-end reads.

## Local history and integrity

Projects owns the `local-project/v2` manifest. Only `project.json` selects the active revision. The [directory adapter](../../assurance_lab/projects/adapters/directory.py) serialises writers in the process and takes an advisory directory lock on POSIX. It compares the expected project revision under that lock. It stages immutable bodies before atomically replacing the manifest. A retry may reuse an identical staged body. A different body at the same key stops the write. A staged object without a manifest reference stays out of reads and search.

- **Settings.** Project creation and every settings save append the name and instructions under that project revision. Each entry links to the previous digest. Open a project's settings and expand **Settings history** to load the revisions. The ordinary project response contains only current settings. A new chat pins its starting settings. Follow-ups and their plans retain that revision because they inherit the chat's working fields. Reviews, new observations, validation decisions and reservations carry their own references. To restore previous defaults, save those values as another revision.
- **Files and artefacts.** Each stored body has a scoped revision, SHA-256 digest, byte length, format and origin. Verification precedes UTF-8 decoding and JSON parsing. Text used for reasoning has LF line endings. Download returns the original upload, including CRLF or CR. Identical uploads have distinct identities. A lazy claim check verifies each file as it consumes it. Full reads verify all referenced bodies, including before search, evidence review and project export. File downloads check the requested file. A changed or missing body stops delivery. Restore the exact bytes from a trusted backup and reload. A reader interrupted by an integrity failure records a discarded receipt with known usage without reading the damaged project again.
- **Authority.** The local pilot checks current evidence access and requires study preparation for settings history and export. Baseline adoption also requires import permission. Sessions are checked again before delivery. The [hosted role and export rules](0007-tenant-access.md) remain future work. Digests detect drift relative to a trusted manifest. Someone who can rewrite both the manifest and bodies is outside the pilot trust boundary.

### Existing projects

Opening an unversioned project returns a warning and counts only. No earlier settings or file contents can be proved. Check the project against a trusted backup before selecting **Start history from current files**. The service rechecks the reviewed snapshot and access, saves the exact previous manifest as `project.legacy.json`, then publishes one new revision without rewriting file or artefact bytes. The current settings and content receive a legacy baseline marker. Old decisions retain unknown settings. There is no automatic upgrade, including during restart.

If publication is interrupted the old manifest remains authoritative. Retry with unchanged files. A different existing backup blocks replacement. For manual recovery, stop the pilot, retain a copy of the entire directory including newer revisions, and restore a matching manifest and bodies together in a separate recovery copy. The backup is never read as an active project. An incomplete or corrupt versioned manifest cannot fall back to legacy verification. See the [history and recovery tests](../../tests/test_project_history.py).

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
