# Adding an investigation method

[Home](../README.md) / Plugins

An intelligence area describes a question. A plugin implements a method that can be enabled, versioned and tested independently. A product bundles several methods into a user journey. A skill is guidance used within a method. A tool is a capability mediated by the host.

## What you can do today

1. Create `assurance_lab/plugins/<id>/` with `__init__.py` and `manifest.py`. Use [Recommendation Fit](../assurance_lab/plugins/recommendation_fit/manifest.py) as an example.
2. Declare a stable plugin ID, version, display name and the question the method answers. The current registry accepts one version per ID.
3. Register the manifest in [bootstrap.py](../assurance_lab/bootstrap.py). In the preview data, add the plugin ID to the client's entitlements and the project's enabled settings. Registration alone gives no project access.
4. Extend [the catalogue tests](../tests/test_workspace.py). Verify enabled, disabled and unknown scopes. Run `make check`, `make preview` and the optional `make check-postgres` suite. No workspace policy change should be necessary.

## Local commerce methods

Bootstrap injects [AI Visibility](../assurance_lab/plugins/ai_visibility/domain.py) and [Recommendation Fit](../assurance_lab/plugins/recommendation_fit/domain.py) through [ports owned by commerce](../assurance_lab/commerce/ports.py). The first checks supplied text or complete delivered candidate sets. The second checks the provided wording or explicit catalogue attributes. The same investigation can run with either method disabled. [Tests](../tests/test_commerce.py) exercise both configurations. Server-side authority is checked on each request. The local brief is a download of information already shown in the browser.

## What a hosted executable plugin will need

| Contract | Owner | Required behaviour |
| --- | --- | --- |
| Method definition | Plugin | Declare versioned input and output formats, evidence needs, requested capabilities and supported evaluators |
| Authorised run | Host | Bind actor, tenant, project, trial, plugin version, allowed operations, limits and expiry |
| Observation | Evidence module | Preserve source, time, input revision, completeness and raw evidence reference |
| Assessment | Evaluator | Return finding, limitations, evidence references, rule version and recommended next test |
| Presentation | Web host | Resolve a registered view for that version or show a safe historical summary |

**Example handoff.** AI Visibility records an observed shortlist. The analyst selects that observation for Recommendation Fit. The host resolves its scoped, versioned reference, verifies access and passes only the permitted facts. Recommendation Fit must also accept an independently imported answer. It has no dependency on Visibility's database, prompts or chat history.

Disabling a method stops new runs and automatic recall. Existing records remain readable for authorised reviewers. Never reinterpret old data with new rules silently. Unknown versions require an explicit compatible reader or an unsupported-version message.

Permissions, provenance and cost accounting apply to every method. A later Security plugin can evaluate the behaviour of a simulated agent. It cannot grant itself additional platform privileges.
