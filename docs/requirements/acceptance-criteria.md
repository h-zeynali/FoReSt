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
