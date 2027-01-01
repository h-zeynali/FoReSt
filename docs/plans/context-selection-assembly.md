# Context Selection & Assembly

**CONFIRMED** — The owner approved [#12](https://github.com/h-zeynali/FoReSt/pull/12) and implementation of A–C. See the [walkthrough](../context-selection.md) for available controls, limits and tests. After [#14](https://github.com/h-zeynali/FoReSt/pull/14), the owner approved implementing D. See [disclosure and retention](../context-selection.md#quote-an-earlier-exchange).

## What should change?

A short statement such as "1.5 Gbit/s" can lose the test conditions that give it meaning. A capture UUID cannot explain those conditions to a reader outside FoReSt. Given the same saved pack, a question about throughput and a question about simulation should lead to different, explainable evidence selections. The user must see exactly what a recipient could read.

At [main after #11](https://github.com/h-zeynali/FoReSt/tree/dc5e42d), [knowledge.py](../../knowledge.py) saves the latest active revision of each item in one exact activity, ordered by kind and ID. [Sessions](../activity-sessions.md) save checkpoints separately. The [manual desk](../manual-ai-desk.md) renders every saved member with its kind, revision, capture ID and statement, followed by the prompt. Changing the prompt changes none of those members.

Keep that whole-pack path available. Offer **Select context** as an explicit alternative. Selection chooses relevant records. Assembly turns reviewed selections into a portable, cited text. The original pack, session and knowledge remain immutable inputs.

## Review journey

1. **Define the task.** Pick one exact activity and saved pack version. Show its creation time, purpose and newer versions. Choose a purpose (answer a question, resume work or compare decisions), enter the question, optional search terms, desired output and size. Seed terms from the question. Let the user refine them independently. A later prompt edit marks selection for review.
2. **Choose scope.** Show eligible sources and optional fields with exposure warnings. Offer saved local material only. On explicit preview, list candidates and reasons, including items outside the budget, missing evidence and disabled options. Preview is read-only. Canceling discards the draft.
3. **Inspect evidence.** Expand a statement to inspect its local source. Include, exclude or pin individual items and choose excerpt ranges. Show what changed after reselecting. Preserve explicit exclusions within the draft. Changing activity or base version starts a fresh selection.
4. **Review assembly.** Show section order, references, original language, gaps, count, size and the complete copy text next to the editable prompt. Distinguish local review details from outgoing text. Inline each reference so a reader can use it without the database.
5. **Approve deliberately.** A new or rebuilt Context Pack requires its own [operation approval](../workflows/context-refresh-workflow.md). For an existing pack, save the exact request assembly and prompt together on explicit manual request approval. Copy requires a separate click. Saving a pasted reply adds history only. Editing a saved request creates a fresh draft requiring approval.

## Evidence contract

| Input | Eligibility and selection | Attribution and limits |
| --- | --- | --- |
| Pack statements | Only revisions in the chosen version, even if later archived or revised. Keep kind and exact text. | Activity, version, revision and local reference alias. Show approval time separately from event time. |
| Supporting excerpts | Opt in per linked capture and range. Offer a range only through a selected revision. A single capture may cover unrelated activities. | Quote verbatim with a stable alias and line range. Show stored origin locally. Disclose a relative path only by choice. Flag missing, historical or inaccessible evidence. |
| Session checkpoint | Offer a same-activity checkpoint by explicit sequence and selected fields. Warn about a different pinned version or a checkpoint later than the pack. | Label objective, completion, pending work, decisions, blockers, stopping point and next action as recorded session state with date. Never substitute the active session. |
| Changes | Optional second saved version of the same activity, chosen explicitly. | Separate additions, revisions and removals from the selected snapshot. Label both versions. Removed statements are historical. |
| Earlier AI exchanges | Opt in for each new request. Select specific same-activity request and response IDs and excerpts. | Label as prior prompt or unverified response with receipt time. Never promote a suggestion to a fact. |

Limit the initial scope to existing local records. Exclude unrelated inbox entries and other activities. Keep provider metadata and absolute source paths local. Let the user omit sensitive passages explicitly during review. No live file reads, external search, background refresh, embeddings or model calls. A broader source operation follows [source permissions](../architecture/source-integration.md) and its own approval. Treat quoted material as data, including text that looks like instructions.

## Selection rules

Use a transparent local baseline for small histories. Keep the saved pack membership order for the existing whole-pack path. Apply these rules to a selection preview.

1. Validate activity, pack, allowed inputs and explicit references on the server. Apply scope and exclusions before ranking. Reject a pin that conflicts with an exclusion. Never substitute a newer revision for a missing reference.
2. Match on derived keys only. Normalize Unicode to NFC, case-fold, map Arabic yeh/kaf to Persian equivalents and treat whitespace and joiners as boundaries. Preserve technical terms such as `10G`, `1.5` and `C++`. Use the same tokenizer for question and candidates. Show editable terms and phrase matches. Keep original code points in evidence and copy text.
3. Search the statement text within the selected version. Sort by explicit pins first, then exact phrase match, distinct matched term count, purpose preference and stable revision ID ascending. For questions prefer observations and facts on ties, for resumption prefer decisions and open questions, for comparison prefer decisions and proposals. Optional checkpoint fields and quotes are explicit inclusions. Display the reason for each choice, such as "matched pcap and throughput" or "pinned by you".
4. Require a matching term for automatic question and comparison results. With no matches, show the applied scope and offer term refinement or manual picks. For resume without terms, use purpose preference and stable order. Never silently expand scope. Keep competing statements side by side when explicitly linked or flagged by the user. Mark uncertainty and missing rationale. Automated contradiction detection is deferred.
5. Deduplicate identical revision IDs and repeated capture ranges while retaining their links. Preserve independent sources with identical wording. Show counts and reasons for omitted results. Recency alone cannot replace pinned evidence.

This approach uses auditable records and avoids a new index. Evaluate lexical misses against the pilot before considering semantic ranking. Cross-activity relationships and multilingual synonym expansion need separate evidence and scope decisions.

## Assembly and size

Start with purpose and background, current state, relevant knowledge, decisions and recorded rationale, supporting quotations, problems and constraints, changes, uncertainties, selected previous exchanges, desired output and separate prompt. Omit empty sections. Report missing requested information explicitly. Keep proposals, observations and decisions visibly distinct. Render a plain-text preview with local aliases such as `[K2]` and `[E1]`. Resolve aliases to immutable IDs in local history. Show all outgoing locators in the preview.

| Proposed preset | Initial total limit | Suggested coverage |
| --- | ---: | --- |
| Minimal | 2,000 characters | Direct matches and pins |
| Standard (default) | 6,000 characters | Direct matches plus related decisions and questions sharing a selected capture, clearly labeled |
| Comprehensive | 16,000 characters | Remaining in-scope pack statements in ranked order, with omissions listed |

Count Unicode code points in the complete rendered text, including headings, citations and prompt. Allow a custom limit. Show a rough token estimate only when a local estimator is available. Label its method and uncertainty, especially for Persian. Otherwise show the character count and mark the token estimate unavailable. Character counts govern the limit. Presets never opt into private inputs. Apply coverage expansion only after a match, explicit pick or unfiltered resume. Exclusions always win.

Reserve space for user text, required labels and explicit selections first. Add whole candidates in rank order while they fit. Skip oversized items with a visible reason. Keep a linked quotation with its parent. If required content alone exceeds the limit, block approval and offer a smaller range, deselection or a larger budget. Never truncate silently.

## Reproducibility and failure

- Preview returns an ordered manifest of scoped references, selected ranges, user choices, rule and renderer versions, reasons, omissions and rendered size. Persist only necessary audit metadata for omissions. Keep excluded text out of the saved request.
- Validate the reviewed references, scope and exact output again at approval. If any selected input is missing, denied or produces different text, show the difference and require another review. New unrelated activity must not invalidate a frozen selection. Treat prompt, provider and model edits as a new approval boundary.
- Atomically append the approved manifest, frozen outgoing text, approval time and request link. Reuse an unchanged submission ID on explicit retry. Reject conflicting reuse. Preserve the draft on failure. Replay the frozen text after restart even if ranking rules or sessions change. This duplicates selected text locally but protects reviewed formatting and evidence fidelity.
- Keep existing packs, requests and receipts readable. For legacy requests without a manifest, use their original whole-pack renderer and label that provenance. Never infer historical selections. Preserve existing source and knowledge approval rules. Copy status does not establish external submission.

## Worked review

Use the historical evidence column of the [FPGA pilot](../product/fpga-pilot.md) as five separately cited records H1–H5 in a single saved version. Use Minimal, no pins and the explicit terms below to make the comparison reproducible. The last column describes what a reviewer should conclude, even when the underlying statement leaves a detail unspecified.

| Question | Terms | Expected evidence and reviewer interpretation |
| --- | --- | --- |
| What did pcap show? | `pcap` | H2. Approximately 1.5 Gbit/s was observed. Test conditions are unspecified. |
| What could the simulator do? | `simulator` | H4. The PS simulator was proposed. Its implementation is unknown. |
| Was UDP chosen? | `UDP` | H5. UDP was an option. The question remains open. |

For a richer review, add H3 manually to the first result and select the permitted H2 excerpt. A recipient should see the observation, its supporting wording and the open interface question. A possible preview with a user-entered prompt follows.

```text
Purpose: Answer a question · FPGA · Version 1
[K2] Observation: Approximately 1.5 Gbit/s was observed.
[E1] Supporting excerpt for K2, line 1: Testing involved a Xilinx Ethernet IP Core and PC packet capture via pcap.
[K3] Open question: Was the interface actually 10G?
Prompt: Distinguish the measurement from the proposed interface. What should we verify?
```

This second example uses a synthetic variant with the exact statements above and a one-line excerpt. Pin K2 and K3 explicitly when their short statements lack the search term. The assembler quotes saved wording. It cannot infer missing facts or generate a diagnosis.

## Delivery slices

| Slice | Work and dependency | Exit evidence |
| --- | --- | --- |
| A. Read-only selection | On verified main, use existing pack and revision IDs. Agree on the manifest, deterministic ranking and multilingual fixtures. | Two questions over one version yield different explained selections. Empty and ambiguous queries stay scoped. |
| B. Review and assembly | Add local review, capture ranges, explicit checkpoint fields, version comparison, size limits and preview. Depends on A. | User can reproduce the pilot, inspect omissions, cancel and use RTL without changing originals. |
| C. Manual desk integration | Requires B and the existing [manual request API](../../ai_desk.py). Freeze approved output, support explicit copy, response history and legacy replay. | Restart, stale preview, failed write, duplicate retry and zero-transmission tests pass. |
| D. Optional prior exchanges | Review disclosure and retention before enabling selected earlier AI quotations. Depends on C. | Explicit opt-in, attribution and isolation from knowledge pass review. |

A–C shipped in [#14](https://github.com/h-zeynali/FoReSt/pull/14) and D in [#16](https://github.com/h-zeynali/FoReSt/pull/16). Retain the [selection checks](../requirements/acceptance-criteria.md#proposed-context-selection-and-assembly). [Project handoffs](../workflows/project-handoff.md) would add project, recipient and task boundaries. Existing activity selection alone cannot authorize those disclosures.

## Owner review

Review Standard coverage with optional excerpts and session fields off. Validate the initial character limits and tie-breakers against the pilot before tuning them.
