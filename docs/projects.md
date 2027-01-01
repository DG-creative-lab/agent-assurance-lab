# Projects, chats and saved work

A project keeps the work that should still make sense when someone returns next month. A chat holds one conversation. An investigation can start in a chat, produce a brief and lead to another chat exploring a different hypothesis.

## What we borrowed

- [ChatGPT Projects](https://help.openai.com/en/articles/10169521-projects-in-chatgpt) groups chats, files and instructions and lets people save a response as a project source. The useful pattern for us is deliberate reuse of a particular output.
- [Claude Projects](https://support.claude.com/en/articles/9519177-how-can-i-create-and-manage-projects) separates project knowledge and instructions from individual chats. A team should be able to see which facts it is supplying to an investigation.
- [Profound Projects](https://product.tryprofound.com/changelog/meet-the-new-projects-integrate-more-context-and-more-in) groups conversations, context, tasks and outputs around an initiative, with a plan to review. A campaign can span many pieces of work.

## Local project model

| Object | Example | What belongs here |
| --- | --- | --- |
| Client workspace | Coffee merchant | Membership, roles and available methods. This is the tenant boundary. |
| Project | UK decaf launch | Persistent context, files, conversations and saved work for one initiative. A client can have several projects. |
| Chat | Which pods fit my machine? | A request, clarifications, working assumptions and links to outputs. A project can have many independent chats. |
| Campaign | Help shoppers find compatible decaf options | A brief and proposed questions. In this pilot a campaign is a plan that other chats can reuse. There is no campaign scheduler. |
| Investigation | Check the answer against the selected variant | An observed answer, comparison and linked retests. Captured answers create briefs. Missing attempts appear only in [collection history](observations.md). |
| Artefact | A plan or a dated investigation brief | A saved snapshot with a link to the originating chat. Saving an edit adds a version. |
| Knowledge file | Public catalogue notes | A reusable source selected for a specific chat. Uploaded text has no power to change permissions. |

**New chat** opens a blank standalone conversation without any project defaults. **New chat in project** stays inside the current project. See [standalone storage and local agent choices](investigation-agent.md).

[Validation memory](learning-system.md#working-validation-memory) keeps explicitly saved checks and analyst feedback within the project. Standalone chats cannot access those records. The [knowledge design](knowledge-contracts.md) describes future entity revisions and belief management.

## Try a project over three chats

1. Choose **New project**, name it *UK decaf launch*, and enter the context below. Edit it later in **Project settings**.

   ```text
   Product: House Decaf
   Market: UK
   Audience: Original machine owners
   ```

2. Ask “Which capsules suit an Original machine?” in **New chat in project**. The local planner preserves the question, asks about missing fields and saves a proposed plan when ready. Open the plan, review its assumptions and edit a query. **Save plan** keeps another snapshot. Record an answer only if you have an authorised observation.
3. Open **Knowledge files → Add file**. Try a plain text file with `Need: a pack containing only decaf capsules`. Select **Use in chat**, choose **Campaign brief** and describe the goal. Review the exclusion cases, including a mixed pack.
4. Open **Artefacts → Use in new chat** on that campaign plan and ask a different question. The new thread names the source plan. **View chat** goes back to the original reasoning. Compare the two proposed tests before collecting evidence. A plan alone cannot establish that a product was recommended or suitable.

**Record observation** bypasses planning. **Plan investigation** still opens the detailed form. With no active chat, saving a plan or captured answer starts a thread. Empty chats and unsent edits are transient. Select the project name to return to its library. A reload reopens the current chat. After a server restart the project list comes from disk. Earlier tab-only cases have no stored copy to migrate.

## Find project context

Enter a request in **New chat in project** and choose **Find context** before sending. Try “Which decaf capsules fit my machine?” **Auto method** suggests Recommendation Fit. Switch to an enabled method manually if needed. Inspect related passages, dates and differences from project settings. Use **Use file** or **Use plan** to attach a candidate. A word match alone cannot establish a claim. Inspect the original when the excerpt is incomplete. Choose **Useful** or **Insufficient** to remember a review for the same question and source in this project. Select the rating again to clear it. Ratings only reorder eligible matches. They never attach a source or establish a fact.

After sending, open **How this plan was prepared** on the latest reply to see field origins, method choice and the working context budget. The current fields carry into follow-ups. Original messages remain in the thread. Plans and files with a past or invalid review date cannot seed a new chat.

See the [retrieval and compaction decision](decisions/0003-project-memory.md) and [experiments and research](memory-research.md).

## Context and review

The planner enforces fixed rules. A [connected model](identity-and-access.md) can draft proposed checks using the selected context. It accepts a shopper question or campaign brief and can ask for the product, market, shopper need or source. In an existing question chat a plain reply after a complete plan becomes another question. In a complete campaign it updates the shopper need. Use labelled lines to correct specific fields. Use the detailed form for other edits.

For a new chat, defaults come from project context. Nonempty assumptions from an explicitly selected plan override those defaults, then a selected file and finally labelled message fields take priority. Supported labels are `Product`, `Market`, `Audience`, `Need`, `Restriction`, `Source`, `SKU` and `Review_by` (ISO date). Use one label per line or a JSON object with string values. UTF-8 TXT, MD, CSV and JSON files up to 250,000 bytes are supported. Free prose and tabular rows remain available for inspection. There is no semantic retrieval.

The chat keeps its own inputs and pinned references. Changing project settings affects new chats. A new chat based on a plan copies no transcript, answer, listing or finding. Reattach merchant evidence to check a fresh version. Sources and restrictions require human verification. The planner cannot run a provider, grant approval, change client policy or publish. Synthetic study results stay in **Evaluation lab**.

**Next product decision.** Test whether a merchant can return a week later, trace a claim to its source, identify a changed condition and repeat the check. Before automatic reuse, introduce an explicit review action for proposed knowledge, with an owner, evidence, scope and expiry. Promote only facts the reviewer can support. Preserve dissent and exclusions. Track whether the shopper reached a suitable offer even when the brand was correctly left out.

## Storage and limits

The loopback pilot uses one fictional analyst. Every project is visible to anyone who can act as that local analyst. The eight-hour identity expires independently of the files. **Use only public or sanitised material.** There is no hosted authentication, encryption by the app, multi-user sharing, deletion UI, backup or retention policy.

- The [directory adapter](../assurance_lab/projects/adapters/directory.py) uses `.local/projects/local/<project-id>/` for personal projects and `.local/demo-projects/local/<project-id>/` for the visitor server. Names are display labels. Renaming a project leaves its directory intact.
- `project.json` holds the revision, context, chats, current plan inputs, resource metadata, collection history, [merchant receipts](active-acquisition.md), source ratings, saved validation cases and feedback. `files/` holds uploaded knowledge text. `artefacts/` holds plan and brief snapshots, including supplied answer text and normalised data. Treat the whole directory and all exports as sensitive.
- The rebuildable SQLite file `retrieval.sqlite` includes plaintext passages and metadata for eligible project files and plans. Search requires a Python SQLite build with FTS5. Manual selection works independently.
- The application checks project scope and current authority, resolves referenced IDs inside the project and rejects stale edits. The adapter replaces the index atomically after writing new files. A failed write may leave unreferenced files. Use one server process and a trusted local filesystem. The 16 MB project limit includes 250 KB reserved for each pending read. If an edit would use reserved space, retry it after the read finishes. The single claim checker loads eligible file bodies on demand. Opening a project and replaying saved checks load the full project. Reload after a concurrent edit.
- The [workspace](workspace.md) still owns access policy. The proposed local mappings use study preparation for projects, messages and plans, evidence import for files and observations, and evidence access for the full project view. Confirm creation rights, reviewer visibility, retention and audit requirements before hosted use. PostgreSQL catalogue, synthetic evidence and experiment tests do not certify this local store for client isolation.
