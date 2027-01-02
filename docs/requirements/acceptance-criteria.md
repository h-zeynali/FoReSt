# Acceptance scenarios

**CONFIRMED** — The [requirements](requirements.md) and shared handoff obligations govern these scenarios. **PROPOSED** — The following checks operationalize those requirements using synthetic fixtures, controlled clocks and recording adapters. They do not select an implementation or report passing application tests.

| ID | Action and precondition | Observable evidence |
| --- | --- | --- |
| AC-01 | Submit the [manager request](../workflows/quick-capture-workflow.md) from active A with only raw text. | One local inbox record with time and origin is retrievable after restart. No category prompt, provider call or activity change. |
| AC-02 | Edit the interpretation, then reject it and reload. | Original code points, source and capture time are unchanged. Rejection does not delete the original. |
| AC-03 | Present a classification of the same request. | B and both software areas are suggestions. Deadline is unknown. The inbox supports edit, reject and defer. |
| AC-04 | Confirm classification alone, then explicitly create two tasks and link another capture to one. | Task count increases by zero then two. Links resolve in both directions. Zero Azure writes. |
| AC-05 | Accept B while A is active. Decline the suggested switch. | A, its next action and confirmed priority are unchanged. The recommendation has a reason and remains distinct. |
| AC-06 | Pause A, switch to B, restart and return to A. | Recover A's objective, completion, pending work, stopping point, evidence version and next action without adopting B's context. |
| AC-07 | Approve two builds for a known activity with identical inputs and no AI. | Ordered evidence matches. Every included claim has a locator or explicit evidence gap. Check uncertainty with the [pilot](../product/fpga-pilot.md). |
| AC-08 | Add, revise and remove one input each, then approve a rebuild. | Delta identifies each change. Previous content, references and creation time remain unchanged. |
| AC-09 | Copy a manual request, switch external accounts and paste the answer into the original request. | Zero app transmissions. Response and timestamp resolve to the original prompt revision and pack version. |
| AC-10 | Prepare, cancel, then approve one integrated send. Simulate a timeout. | Zero calls before approval, one approved attempt and no retry without new approval, including local models. |
| AC-11 | Store a response and reject a proposed fact, then approve one different change. | Knowledge is identical through rejection. Only the approved change appears, with provenance and approval history. |
| AC-12 | Reject or postpone a scan, then approve a limited refresh with one inaccessible item. | No early reads. Only selected scope is checked. No success checkpoint for failed work, automatic indexing or knowledge update. |
| AC-13 | Read configured Obsidian notes. Decline an append and a migration. | Directory listing and file bytes match the original. No note is created. |
| AC-14 | Run two authorized read-only Azure syncs against repeated and changed work-item IDs. | Stable local identity, retained links and incremental checkpoint. No duplicate record or remote write. |
| AC-15 | Open the English UI, enter Persian, switch layout and inspect forms, filters, lists and tables. | English fallback, intact keyboard order, correct RTL/LTR punctuation and stable path, URL, identifier and digit copy/paste. Check visually and by keyboard. |
| AC-16 | Save mixed text including joiners and combining marks, restart, search both languages, display, process and export. | Original code points and language survive each stage. Locale changes date and number presentation only. |
| AC-17 | Start a different coding agent with a clean checkout and no transcript. | From shared instructions, state and Git it identifies scope, outstanding reviews, decisions, checks and next action without editing another task. |
| AC-18 | Advance two weeks after pausing A. Add a request, changed decision, stale source and overdue commitment. | Recovery separates prior state from changes, risks, unknowns and an explained re-entry suggestion. No silent refresh or reprioritization. |
| AC-19 | Disable Internet access and launch the browser UI with its local server. Simulate a save failure. | UI assets load locally. No outbound traffic. Unsaved input remains available, no false success appears and explicit retry saves once. |
| AC-20 | Request person or strategy context with a conflicting observation and a same-name candidate. | Evidence, assumptions and unresolved identity remain distinct. No automatic judgment, profile merge or destructive replacement. |

[Local person and topic review](../entity-matching.md#manual-check) covers AC-20's same-name ambiguity at capture time. [Pack discovery](../context-selection.md#find-packs-by-confirmed-link) finds saved versions by identity and project scope. [Confirmed-link retrieval](../context-selection.md#retrieve-across-activities) uses explicitly chosen activity packs with provenance checks. The [retrieval evaluation](../retrieval-evaluation.md) compares text matching and confirmed-link retrieval for AC-07, AC-16 and AC-20. Broader person and strategy context retrieval remains open.

## Proposed Context Selection and Assembly

These checks extend AC-07–09, AC-11, AC-15–16 and AC-19–20 for the [proposed design](../plans/context-selection-assembly.md). [Selection tests](../context-selection.md#api-and-verification) cover A–D, including the [history walkthrough](../context-selection.md#quote-an-earlier-exchange). Use synthetic data and a recording clipboard.

| ID | Exercise | Observable result |
| --- | --- | --- |
| AC-21 | Run the [pilot comparison](../plans/context-selection-assembly.md#worked-review) twice offline with fixed terms and version. Then ask for an absent term and repeat in a second activity with the same keywords. | H2, H4 and H5 win their respective queries. Order, reasons and preview repeat. Unknown terms show a gap. No unrelated activity enters the output. |
| AC-22 | Pin a decision, exclude another match, select one line from a shared capture and one field from a later checkpoint. Try a foreign revision and an out-of-range line. | Only reviewed text and aliases appear. Show time and version mismatch. Reject invalid references. No source reads, path leaks or background work. |
| AC-23 | Switch presets and set a limit one character below the required text. Include duplicate references, distinct sources with equal wording and a conflicting proposal. | Show size and omissions. Required overflow blocks approval. Each repeated reference is quoted once. Keep independent evidence, uncertainties and proposal labels. |
| AC-24 | Mix Persian joiners, Arabic letter variants, combining marks, C++ and 10G. Toggle RTL and locale. Edit terms and inspect the preview by keyboard. | Matching uses derived keys. Original text, punctuation and copy order survive. Show why each result qualified. |
| AC-25 | Cancel, edit the prompt, simulate denied evidence before approval, lose a successful save response and retry. Restart with newer knowledge, then reopen a pre-selection request. | Cancellation leaves no record. Changed or denied material needs review. Retry saves once. Each history entry reproduces its original material. Only explicit copy writes the clipboard. No app transmission or knowledge edits. |
| AC-26 | Select part of one earlier response and simulate changing accounts using a different provider label. | Only the chosen excerpt appears with provenance and an unverified label. The original request retains its responses. |

The [local document benchmark](../local-document-retrieval-evaluation.md) exercises post-import coverage, mistaken matches, scope and quote provenance for the retrieval and source-boundary aspects of AC-07, AC-16 and AC-20. [Direct local search](../local-document-search.md) covers scoped lexical discovery, changed and revoked sources, and line-level provenance before separately approved import. The existing benchmark measures post-import retrieval.

## Proposed project continuity checks

Use [UC-09 through UC-11](../product/product-vision.md) with synthetic projects. Apply AC-17 above to FoReSt development separately. [P1](../projects.md) exercises AC-27 for navigation and tasks and keeps legacy labels unassigned. [P2](../projects.md#activity-scope) extends selection and tests AC-28. [P3](../linked-knowledge.md) exercises AC-29. [P4](../execution-state.md) exercises AC-30 and the evidence portion of AC-31. [P7](../readiness-assessment.md) exercises the manual review and reconciliation paths for AC-34 and AC-35. [P5](../dashboard.md) exercises the AC-30 and AC-31 portfolio and dashboard paths. Integrated handoff delivery remains planned.

| ID | Exercise | Observable result |
| --- | --- | --- |
| AC-27 | Create a mixed-direction project inline during task review. Rename, restart and select it from navigation and context. Race two identical names. | One stable ID resolves everywhere. One duplicate attempt fails visibly. Draft, original text, links and historical names survive. |
| AC-28 | Save raw input without a project. Try to associate old labels and two activities both named Review with different projects. Cancel a proposed mapping. | No forced project, auto-creation or silent merge. Originals and prior packs stay intact. Explicit links isolate retrieval, session recovery, priorities and request history by project. |
| AC-29 | Trace a requirement to a feature, component, PR, task and test in both directions. Replace a decision and revoke access to one source. | All four views resolve the same IDs. Prior rationale and dated references survive. Show a gap without disclosing denied content. |
| AC-30 | Open software, family, learning and housing projects offline. Reassign a scoped task and check the machine-readable state. | Each project has one current revision, owners, workers, dependencies, criteria and a next step or explicit blocker. Non-software work needs no Git. The focused session is unchanged. |
| AC-31 | Merge a PR with a failing check or receive an inspection report missing a criterion. Disconnect the source. | Dashboard distinguishes reported progress from acceptance. Counts trace to dated evidence. Stale or incomplete work stays visible without a refresh. |
| AC-32 | Give a new worker only an approved project handoff. Try to include unrelated family evidence and change the AI destination. | Worker can name scope, rationale, checks and next action without chat. No unrelated evidence, calls or permission transfer. Changed requests require fresh approval. |
| AC-33 | Two workers return different results against the same base. Reject one change, accept another and replay the submission. | Reports remain attributable. Stale edits require reconciliation. Only approved changes affect knowledge and execution history, once. |
| AC-34 | Prepare a read-only review at a known revision with a missing decision, outdated handoff and failed check. | Report gives severity, precise references, expected and actual state, corrective action and explicit unknowns. No mutation, automatic scan, AI call, branch, commit or PR. |
| AC-35 | Compare the returned report with conflicting agreements and an unsupported claim of completion. | Identify verified work, omissions, contradictions, needed corrections and next-step readiness per criterion. No automatic acceptance or correction. |

The [P6 dashboard preview](../handoff-preview.md) exercises the preview portion of AC-32, including explicit evidence selection, project isolation, stale revisions and source revocation. [Approved manual delivery](../handoff-delivery.md) adds frozen text, approval retry, reopen and access rechecks. [AC-33 return intake](../handoff-return-review.md) supports durable reports, stale bases and read-only comparison. [Per-change review](../handoff-return-decisions.md) records durable approval, rejection or postponement. [Confirmed application](../handoff-return-decisions.md#apply-an-approved-proposal) demonstrates the once-only effect on execution direction. Applying knowledge changes remains open.
