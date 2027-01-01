# 0008 · Migrate the workspace incrementally to strict TypeScript and Vite

[Architecture](../architecture.md) · [Ownership](0006-configuration-ownership.md) · [Access](0007-tenant-access.md) · [Epic 41](https://github.com/DG-creative-lab/agent-assurance-lab/issues/41)

## Context and choice

[Decision 0001](0001-modular-monolith.md) planned React. The initial commit used JSX and esbuild. The small offline pilot needed one Python process and two compiled assets. That simplicity may explain the choice, but the history records no explicit comparison with TypeScript.

Keep React 19, hooks, CSS, icons, hash navigation and Python. Introduce strict TypeScript alongside legacy JavaScript and type-check separately from bundling. Derive response types from runtime schemas. An untrusted response can be malformed even when a caller compiles. An unsupported response must leave the user with a recoverable error and no new decision.

Staying on esbuild would preserve a faster, simpler build and still permit code splitting. Vite adds a development server, React updates during editing and a production asset manifest. It costs extra dependencies and changes how Python serves files. Keep production independent of the dev server. Defer Lab code to improve chat startup and measure the added wait on first Lab use.

## Responsibility map

The app composes features. Features consume shared browser utilities and their own contracts. Shared modules never import features. Cross-feature actions pass through narrow callbacks. Python owns permissions, validation, budget, approval, audit, evidence and replay. No frontend schema can confer authority. A historical revision cannot restore access.

| Baseline source under web | Destination and owner | Check |
| --- | --- | --- |
| src/main.jsx | Web app entry, navigation and workspace lifecycle. Move form, evidence, source and simulation blocks to their respective features. | Project switches and obsolete responses |
| Project, Planner, Identity, Connection, tess.mjs and return.js | Chat, project library, identity and connection components. Emit the callback separately. | Rules planning, key isolation and callback state |
| ProjectReview, ProjectKnowledge, KnowledgeDrafts, beliefEvidence and sourceChange | Project review and knowledge | Correction, history, reference identity and stale revisions |
| Acquisition, Observations, observations.mjs and Probes | Sources and approvals | Retry, duplicate click, failed receipt and cancellation |
| Quality, Investigation, Reader, readerVersions, ClaimCheck, Learning and SystemMap | Evidence and learning | Original citations, unavailable results, retest and exports |
| EvaluationLab, Study, all study-specific Lab views, Routing, Consideration, skillStudy and validation | Evaluation presentation, typed viewer contracts and local simulations | Authorised bookmark, visitor denial, missing recording, exact export |
| index.html, icon.svg, ten stylesheets and commerce/adapters/http.py | Web builds the entry. Python serves only the public build, icon and callback. | Manifest and asset failures, CSP, Host, Origin and MIME types |
| challenge-review.html including embedded review logic | Shared standalone template consumed as text by RepeatLab and Python | Blind offline round trip, no answers embedded |
| 48 JSON files in src | Python archive owners retain the originals pending #33. No client imports. | Replay IDs, unchanged bytes and denied direct reads |
| Seven Node test files and JSX hook | Preserve assertions, move to typed Vitest and React Testing Library tests, plus isolated Playwright journeys | Compare with Python and exercise the built UI |

Source, build settings and lockfile are web-owned, repository-scoped and versioned together in Git. No mutable runtime setting is introduced. Review changes with the owning API module. Record the control and result on each issue. #15 retains priority for integrity, #34 owns verified server metadata and #37 owns broader CI boundaries.

## Sequence and recovery

1. Capture the [control](../frontend-baseline.md), add strict checks for new code and preserve existing Node tests. Add component and isolated browser tests. Revert tooling and lockfile together if parity fails.
2. Switch build and Python asset serving together. Keep only the reviewed production entry and dependencies public. If loading fails, stop the host, rebuild the last known good revision from its lockfile in a clean checkout and restart its matching host. Reopen bookmarks and verify the callback and download.
3. Validate responses, then extract the shell. Migrate feature groups independently behind typed props. Revert a group with its adapter and tests if behaviour changes. Leave projects and recording bytes in place. Never retry an ambiguous write during recovery.
4. Remove mixed-mode support only after reconciling all sources, contracts and assertions. Compare the same inputs, user actions, reviewer work and costs. A hold on the frontend leaves #38 independent.
