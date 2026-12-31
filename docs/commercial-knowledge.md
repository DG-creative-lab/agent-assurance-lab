# From a shopper question to a revisable decision

[Issue #10, items 1 and 2](https://github.com/DG-creative-lab/agent-assurance-lab/issues/10) · [Local project Knowledge](http://127.0.0.1:8765/#lab/knowledge/Commerce) · [Acceptance tests](../tests/test_commercial_knowledge.py)

The analyst can record why they would act on an answer, see which exact sources supported that decision and inspect what changed. This is a local, supervised workspace for public or sanitised material. The UI makes no model calls, follows no source links and performs no merchant action.

## Try one investigation

1. Save an answer through **Record answer** in a project. A shopper might ask for a pack containing only decaf capsules. The visible response, the analyst's target, surface and capture date belong to that investigation.
2. Open **Evaluation Lab → Knowledge → Record offer**. Enter a brand, product, variant, seller, market, page URL, capture date and last day of eligibility. Paste the exact merchant text. **Current offers** shows the resulting dated records.
3. Choose **Record belief**. Select a question and one or more passages for the same variant and market. Identify supporting and challenging excerpts. Record the action you would take and what evidence could overturn it. A quote proves what a supplied source said. An analyst remains responsible for the interpretation.
4. **Propose pattern** appears when two different cases have current, uncontested beliefs. Specify the common relationship and a way to challenge it. Shared pages are called out. Distinct pages can still be copies. A proposal stays in the project and cannot update an active skill.
5. In **Current offers**, choose **Save new copy**. Retain the seller, market and URL and change the passage, for example to correct the pack contents. Inspect the affected decisions and proposals. Use **Replay original decision** to compare the recorded answer, source, quotes, action and challenge with today's eligibility. Revise explicitly. The earlier entry stays visible. **Activity** identifies the author and revision.

## What the system represents

| Relationship | Identity and meaning |
| --- | --- |
| Question → response | A need belongs to a particular investigation. Keep the question, stated requirement, target, surface, date, origin and visible mention. A missing mention leaves consideration unknown. There is no inference about a hidden shortlist. |
| Brand → product → variant | Exact project-local identifiers supplied by the analyst. The same variant can occur under different sellers and markets. Variants of one product remain distinct. Consistent spelling is required. |
| Seller → dated offer → source revision | An offer identifies variant, seller, normalised market, page and capture day. The file ID and content distinguish revisions on the same day. Prices, terms and availability remain in the quoted passage. |
| Response + merchant excerpts → belief | The analyst asserts the link and its meaning. Preserve the original response fingerprint, offer revisions, exact excerpts, evidence roles, dates, decision and challenge. Display whether the page was cited and whether capture dates agree. An additional source cannot validate a different citation. |
| Beliefs → proposed pattern | Pin each contributing revision. Require two distinct cases as a pilot intake rule. This checks evidence breadth only. It confers no authority to generalise or export. |

All entity IDs include tenant and project. UK and GB share a market identity. URL matching follows the existing page policy, preserving variant parameters and ignoring fragments and UTM tags. The source timeline groups by market, URL and seller. A page switching to another variant puts the original relationship under review. A different URL or seller is a separate observation. There is no automatic identity resolution across redirects, aliases or seller-specific SKUs.

## Reading history and corrections

[Commerce](../assurance_lab/commerce/domain/ontology.py) builds an index from the authorised project's unsuperseded answers and dated files. A structured offer uses the existing web source format with three additional headers, `Brand`, `Variant` and `Seller`. Older files remain usable for citation review. Existing unstructured text cannot establish an offer identity. A newer incomplete copy at the same market and URL can still prompt review.

[Project knowledge](../assurance_lab/projects/domain/beliefs.py) stores immutable decisions and proposed patterns in the project manifest. The [application](../assurance_lab/projects/application.py) checks the project revision and rechecks authority before committing. The [directory adapter](../assurance_lab/projects/adapters/directory.py) writes the underlying files and manifest. No migration or external graph store is needed. Reads recompute a view on demand using the current UTC day. Earlier records retain their initial status and evidence. Replay shows the decision captured then, without rerunning a model.

| Change | What an analyst sees |
| --- | --- |
| Older page arrives late or an identical file is uploaded | A newer capture wins. For the same capture day, upload order breaks ties. A byte-identical duplicate alone keeps earlier decisions intact. |
| Answer corrected or source replaced | The dependent belief needs review. The old answer and original evidence stay available. A reversion after a material correction cannot silently restore the old decision. |
| One support expires | Scope narrows to remaining eligible offers. No remaining support means expiry. A disputed belief with changing evidence needs review. |
| Belief revised, narrowed, expired or challenged | A dependent proposal needs review. A new version requires an explicit analyst decision and links back to its predecessor. |
| No relevant change | Reading creates no events and updates no decisions. |

**Limits.** The personal pilot uses one local analyst identity and directory persistence. Evidence import controls offer recording. Study preparation and AI Visibility control belief and pattern writing. Readers need project evidence access. Standalone chats cannot issue these commands. A project pattern has no route to platform memory. These records do not yet replace the planner's file index, perform cross-source entity resolution or schedule reviews. Changes on a merchant site require a new capture. [Automatic drafts](knowledge-formation.md) now flag specific handoff discrepancies and challenge changed evidence. Hosted permissions, production isolation and governed retrieval remain open.

Run `python3 -B -m unittest tests.test_commercial_knowledge tests.test_evaluation_lab tests.test_architecture` for the offline contracts.
