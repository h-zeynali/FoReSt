# Decision register

## CONFIRMED — owner direction

The owner approved PR #1 and subsequently PRs #2–#4. All four are merged. The shared [development policy](../AGENTS.md) delegates routine execution through PR creation to all agents. Each further merge requires explicit approval. Development autonomy preserves the [product requirements](../docs/requirements/requirements.md).

2027-01-01 | Owner decision: deliver a browser-based web UI backed by a server. Preserve local-first operation. See [ADR-005](https://github.com/h-zeynali/FoReSt/blob/ad2b5d09b49c292376c602fc006105c97b4d6ba4/docs/architecture/decisions/ADR-005-web-delivery.md). DEFERRED: native desktop applications. SUPERSEDED: the [Windows desktop recommendation](https://github.com/h-zeynali/FoReSt/blob/3f884bfc1e5cab6b14d17d5c9422fc424ea1c5f5/docs/plans/technical-baseline.md).

The owner requires [shared agent instructions](../docs/architecture/decisions/ADR-004-agent-independent-workflow.md), preservation of raw captures, separate confirmation and interruption choices, and read-only initial professional synchronization. The new FoReSt vault is intended for gradual migration, without automatic edits.

## PR-002 implementation

**CONFIRMED** — 2027-01-01. Owner approved #5 and [PR-002](../docs/plans/technical-baseline.md#approved-stack-for-pr-002), resolving OQ-01 and OQ-02 for this slice. Use a FastAPI modular monolith, React with TypeScript and Vite, and SQLite for durable local capture. Assume one local user and modest write concurrency. No remote access or PR-002 merge authorized.

Use client-generated submission IDs for OQ-10 retries in this slice. Edits start a new submission. Cross-channel deduplication remains open. These records distinguish confirmed constraints from provisional implementation details.

- [ADR-001: Local-first operation](../docs/architecture/decisions/ADR-001-local-first.md)
- [ADR-002: Human control of AI and operations](../docs/architecture/decisions/ADR-002-human-in-the-loop.md)
- [ADR-003: Storage boundaries](../docs/architecture/decisions/ADR-003-knowledge-storage.md)

## OPEN — decisions

| ID | Alternatives | Provisional recommendation and reason |
| --- | --- | --- |
| OQ-03 | Computed, curated or hybrid Canonical Context | Defer a maintained view until repeated recovery tasks show what needs curation. |
| OQ-04 | Versioned source references, retained excerpts or a combination. Structured or readable pack format | Compare replay fidelity, storage and privacy when a source changes or disappears. |
| OQ-05 | Local lexical search, optional Everything lookup or optional semantic providers | Start with scoped retrieval. Assess embedding cost and disclosure before proposing indexing. |
| OQ-06 | Vault mapping during migration, Azure DevOps endpoints and cursor semantics | Start with configured read-only folders. Verify Windows authentication and API permissions separately. |
| OQ-07 | Device-only data or optional encrypted sync. Different retention, backup, credential and deletion policies | Review sensitive data exposure, recovery, conflict handling and history retention before external transfer. |
| OQ-08 | Individual approvals or explicitly enumerated batches for non-AI operations | Prefer narrow scopes. Bind each AI approval to one reviewed request and require renewed approval after edits. |
| OQ-09 | Loopback only or separately authorized remote deployment | Assume one local user for offline testing. Resolve session protection, credential storage and permissions before exposing private data. |
| OQ-10 | Repeated submission or separate intentional capture | Preserve originals. Validate retry behavior before deduplicating across channels. |
| OQ-12 | Map legacy labels individually, in reviewed batches or leave them unresolved | Keep unassigned history readable. Require an explicit mapping and preserve old pack and request scopes. Never merge by name. |
| OQ-13 | Versioned records, Git projections or a hybrid for project state and exchange | Pilot a small Git-tracked checkpoint for development. Evaluate privacy, concurrent writes, redaction and recovery before choosing the runtime format or sharing model. |

Record future decisions with date, owner, rationale and links to superseded records.

## PR-003 scope and assumptions

2027-01-01 | Owner approved merging #6 and implementing PR-003 only. Use immutable native capture IDs and revision references for local activity recovery (bounded OQ-04). External evidence retention remains open. Activity names define exact scopes. Revise by appending and archive without deleting. One activity and one source per item keep the first relationship model reviewable. Reject stale builds rather than refreshing the approved scope.

## PR-004 scope and assumptions

2027-01-01 | Owner approved merging #7 and implementing PR-004. Treat Obsidian as a local Markdown folder, opt into recursion and support bounded UTF-8 previews. Compare content fingerprints with the previous checkpoint and flag possible moves. Keep imported line ranges as explicit immutable captures to reuse knowledge approval. Assume trusted small local folders. No automatic knowledge changes or PR-004 merge.

## PR-005 scope and assumptions

2027-01-01 | Owner approved merging #8 and implementing source lifecycle management. Use reversible archive and disabled restoration to avoid destructive removal or implicit access. Treat a root or recursion edit as a new scope because path and digest alone cannot prove continuity. Keep old evidence immutable. Limit explicit move linking to verified same-scope candidates. No approval to merge PR-005.

## PR-006 scope and assumptions

2027-01-01 | Owner approved merging #9 and implementing sessions. One active activity per local database. Use explicit save and pause before a separate start or resume so a failed checkpoint cannot displace current work. Last saved state survives shutdown. Exact names follow the context core. Packs are optional to allow work without prior knowledge. Resume copies the original pause even if more evidence exists. Priority automation and absence analysis remain outside this slice.

## Manual desk and context selection

2027-01-01 | **CONFIRMED** — The owner approved [#11](https://github.com/h-zeynali/FoReSt/pull/11) and requested [Context Selection & Assembly](../docs/plans/context-selection-assembly.md) as the next design priority. Implementation requires a further owner decision. The merged manual desk uses immutable pack IDs, separate local approval and copy actions, and request-scoped response history. Saving a response grants no knowledge approval.

**PROPOSED** — The owner found the reviewed material insufficient. Whole-pack copying preserves revisions but a local UUID cannot explain a source to an external reader. Start with inspectable lexical selection, optional quoted evidence and a frozen request record. Evaluate replay fidelity versus duplicated local text (OQ-04, OQ-07), lexical misses before considering indexing (OQ-05) and approval invalidation after edits (OQ-08). Presets and prior exchange reuse await review.

## Context Selection & Assembly A–C

2027-01-01 | **CONFIRMED** — Owner approved merging #12 and implementing A–C. The [walkthrough](../docs/context-selection.md) documents the whole-pack fallback and the selection path. D remains outside scope.

- Use derived multilingual keys and stable lexical tie-breaking over exact pack membership. The pcap and simulator examples need different evidence from a single version. The current scale permits direct reads without an index.
- Require explicit quotation ranges and checkpoint fields. One source can contain unrelated material. New imports and scans are separate operations. For historical quotations, conservatively recheck registry scope and availability using stored metadata. Keep relative paths opt-in.
- Freeze the copy text and manifest in an additive table alongside the approved request. Regeneration after ranking changes could alter the reviewed text. Existing requests keep their original renderer. This increases local plain-text storage. Broader retention remains open.
- Apply preset or custom Unicode code point budgets. A provider-independent token estimate is unavailable. The comparison lists revision changes by ID to keep historical text out of the copy unless specifically reviewed.

## Context Selection & Assembly D

2027-01-01 | **CONFIRMED** — The owner approved #14 and implementation of optional earlier exchanges. This extends the A–C boundary above. See [AC-26](../docs/requirements/acceptance-criteria.md#proposed-context-selection-and-assembly).

- Require fresh selection even when editing a saved request. Automatic reuse could expose an answer to another account. Provider and model are private labels in manual mode. Choosing a destination cannot verify a sign-in or submission.
- Resolve exact request and response IDs within one activity. Use original Unicode code point offsets because a single line can contain private text. Store IDs and ranges locally and disclose only the quotation, alias, kind, version and timestamp. Never recursively expand the prior assembly.
- **ASSUMPTION** — Use the existing plain text approval snapshot for exact replay. The desk warns about the retained copy before selection. References alone would make replay depend on all source records. Long-term retention and deletion remain open under OQ-07.
- Cap the selection at 100 distinct ranges for this local workflow. Reserve their full size in the existing budget. Empty lists keep the pre-D snapshot shape for retry compatibility.

## Response review

2027-01-01 | Owner requested the next roadmap implementation. Chose AI-03 and AC-11 to finish the manual workflow before classification. Limit approved additions to proposals and questions. A user selects an exact passage and can edit the statement separately. Do not infer facts, replace items or rebuild packs. Storing pending reviews permits deferral. Rejected reviews remain in plain text for audit. Use the existing capture and revision model in a single transaction to preserve evidence without duplicating unrelated reply content in the inbox.

## Capture Interpretation

2027-01-01 | Owner approved merging #17 and implementing Capture Interpretation. Follow AC-02 and AC-03 first. Use explicit local text cues for native Quick Capture rather than model inference. Project and topic names are suggestions, not entity links. Keep timing as reported text because relative urgency cannot establish a deadline. Record edits with each decision separately from the original. Deferral resumes the edited fields, rejection allows a fresh review and revisions require another confirmation. History is local plain text. No automatic task creation or activity changes.

## Task and Commitment Management

2027-01-01 | Owner approved merging #18 and implementing AC-04. Treat a commitment as an explicit flag on a local task. A confirmed project label may prefill a draft. It is editable and creates no project entity. Due dates are optional calendar days, never inferred from timing notes. Batches require one explicit approval after review and commit atomically. Append capture links and revisions under stable task IDs to preserve provenance. Classification, priority, session changes and external work items remain independent.

## Activity Switching and Interruption Management

2027-01-01 | Owner approved merging #19 and implementing AC-05. Keep task approval, activity priority and switching independent. Use an exact activity name and an editable destination because project labels are not identities. Start with [explicit rules](../docs/workflows/activity-resume-workflow.md#interruption-review) so each suggestion has a reason. Assume one local user and the server's calendar for comparisons and future review dates. Scheduling is a local list only. Commit the outgoing packet, incoming session and decision together because separate writes could strand the user after a failed start.

## Project Knowledge and Agent Independence

2027-01-01 | **CONFIRMED** — Owner approved merging [#20](https://github.com/h-zeynali/FoReSt/pull/20) and directed the product to support continuity across people, teams and AI for concurrent professional and personal projects. Require stable project IDs, unique names, four linked views, explicit work scope, acceptance evidence, durable state, handoffs and read-only assessment. Development autonomy cannot authorize runtime operations.

**PROPOSED** — [ADR-006](../docs/architecture/decisions/ADR-006-project-knowledge.md) complements ADR-004. Reuse local records and external references, retain one focused session across multiple active projects, and start with [P1](../docs/plans/roadmap.md#project-continuity). Keep task matching on the backlog. The [JSON pilot](project.json) is a reversible development convention. No user data migration, storage contract, deployment change or implementation is approved here.

## P1 | Local project identity

2027-01-01 | Owner approved merging #21 and implementing P1. OQ-11 is resolved provisionally for this slice. Compare current names under a single SQLite writer lock using NFC, case folding and collapsed whitespace. This rejects ordinary spelling collisions while preserving original text, accents, script differences and joiners. Exact comparison would permit case-only duplicates. Fuzzy matching could merge different projects. Rename retains UUID and prior names. Historical names are reusable.

Add optional project ID and revision fields only on the first linked task write. Keep legacy labels as evidence without inferring identity. Project creation is independent of task approval. No automatic session migration. OQ-12 and OQ-13 remain open.

## P2 | Project scope

2027-01-01 | Owner approved merging #22 and implementing P2. Use a project ID and exact name to resolve a stable internal activity key. Preserve existing activity keys, versions and approved copies. Unassigned records remain independent. OQ-12 uses a single explicit whole-activity binding with reviewed counts and no automatic merge. The link cannot be undone through this UI. Splitting, undo and batch mapping remain open. Scope is a local organizational filter. Keep a single active session and explicitly pause before cross-project work.

## P3 | Reviewable links

2027-01-01 | Owner assigned P3 to Agent 2. Use a single local append-only event table and a shared view of existing task and knowledge revisions. Duplicating source text across four stores risks inconsistent permissions. Pin both revisions when linking so later edits are discoverable without silently changing the supporting evidence. The review stamp covers the full selected graph, trading occasional extra reviews for a simple stale-write check on small collections. Reuse the registry's stored access check. Hide a task if a source attached before assignment is unavailable. Keep opaque gaps and removal dates for traceability.

Manual references add no authority. The [local contract](../docs/linked-knowledge.md#local-contract-and-limits) leaves external synchronization, runtime acceptance and the wider proposed ADR open. A confirmed relationship expresses user intent only.

## P4 | Execution evidence and acceptance

2027-01-01 | Owner approved merging #29 and implementing P4. One local append-only execution history per project establishes a reviewed sequence across tasks. The P3 stamp guards source and task changes separately. A mutable summary would lose old assignments and evidence. Replaying a historical decision without checking the current references could misstate acceptance. Pin evidence and accepted dependency revisions, then resolve them on each read. A changed task requires a fresh assignment. This is conservative for status-only edits.

Treat P4 task prerequisites as explicit acceptance gates. Existing descriptive P3 links grant no implicit authority. Manual observations and merged reports remain claims until the local owner confirms verification and acceptance separately. Labels for owners, people, teams and AI confer no authentication or access. See the [local contract](../docs/execution-state.md#local-api-and-decisions). The wider interchange and sharing decision in OQ-13 stays open.

## P7 | Local independent review

2027-01-01 | Owner approved merging #30 and implementing P7. Adapt the existing read-only handoff prompt and reconciliation helpers to P4's authoritative criteria and P3 visibility. Bind report comparison to the exact project, task, execution revision, P3 snapshot and decision selection. Use owner-verified current checks for pass evidence. The adapter marks decision disputes for manual review and does not infer a formal exemption from text. The manual path can use an optional earlier revision as a reported handoff reference. Persisting and delivering P6 handoffs requires a separate integration design.

## P5 | Live portfolio projection

2027-01-01 | Owner approved merging #31 and implementing P5. Derive portfolio counts from the existing P4 acceptance predicate and the scoped evidence snapshot. Use a single read transaction for a selected drill-down and the surrounding portfolio so counts agree with the rows. A separate dashboard cache would need its own invalidation rules. Read the local database periodically while the view is visible to show registered source and task changes. Keep the last decision date distinct from the time the dashboard reread its inputs.

Show explicit prior acceptance when current evidence changes. Counts group each task once. Portfolio summaries contain basic work metadata, and the selected project exposes dated evidence. Treat assigned tasks and the one focused session independently. FoReSt does not start a session when changing the dashboard selection or workspace scope.

## P6 dashboard preview

2027-01-01 | Owner assigned the AC-32 preview from #33. Use the dashboard project and task IDs with the current P3 and P4 read snapshot. Include base assignment fields and explicitly selected current direct links or check references. Keep missing or historical evidence out of the text. Require a matching stamp on generation. A preview has no delivery authority or durable approval. Use the separate P7 review contract until an approved snapshot exists.

## P6 local approval and delivery

2027-01-02 | The owner approved merging #34 and implementing local package approval with manual delivery. Freeze the exact reviewed text in SQLite and keep versions per task. Store recipient, underlying revisions and selected reference identities, and bind retries to the same approval ID and payload. On reopen and clipboard copy, require the same project, task revision and assignment with current access to the selected references. Reports may advance the execution revision while the prior text stays frozen. Show this age when reopening. The clipboard action does not attest that an external recipient received anything.

## P6 worker return intake

2027-01-02 | The owner approved merging #35 and assigned durable return intake and read-only comparison. Store the original pasted report and its attributed author against the exact approved package. Keep the handoff's task and execution revisions and derive the base fields from its P4 event. Use explicit Next step and Blocker proposals and approved package citations. Allow delayed reports on a still-scoped task. Display stale, missing and competing results independently of task or knowledge writes. Receiving a report conveys no verification or acceptance.

## P6 individual review receipts

2027-01-02 | The owner approved merging #36 and assigned recording a decision for each return proposal. Append receipts with choice, reason, local client approval ID, time and reviewed revision. Approve and Reject finalize the review of that proposal. Postpone leaves it open. Require a current proposal stamp and reject approval of stale, unsupported or competing proposals. Keep one approval per field at the same task and execution revision. A receipt authorizes no assignment, knowledge, acceptance or application write in this slice.

## P6 application of approved execution proposals

2027-01-02 | Owner assigned the next AC-33 slice. Record application in the existing append-only execution history under the original decision ID. A separate application table would require keeping a receipt and its execution effect synchronized. A confirmed call rechecks the proposal, task revision, citations and unresolved competitors in the same writer transaction. It changes one direction field and preserves the reporting state. Each later application needs approval against the new revision. For verified or accepted outcomes, use the execution review workflow to reopen the task and prepare a fresh handoff. This conservative boundary preserves acceptance and dependency evidence. Wider knowledge changes remain a separate scope.

## Local people and topics

2027-01-02 | Owner assigned local person and topic matching with explicit confirmation. Use stable IDs in one directory for the shared Quick Capture Inbox. Check normalized name phrases in the current capture and support manual search. Same-name records can differ by kind or distinguishing detail. Exact name rules keep suggestions explainable. Automatic extraction and fuzzy matching need evaluation against false matches before adoption. Keep confirmed relationships in an append-only link history and allow removal without rewriting the capture. The directory grants no project membership, access or work assignment.

## Retrieval evaluation baseline

2027-01-02 | Owner assigned an evaluation of known evidence and same-name people. Run the production preview against a disposable database so scope, ranking, budget and provenance checks stay in the exercise. A unit-only ranking example would miss API behavior. Keep the selection strategy unchanged while measuring it. Record relevant and wrong-person results separately, since evidence recall can look complete while the same preview includes an unrelated person. Use the existing FPGA account and labeled synthetic people. A later entity-aware change can use the same cases for comparison.

## Confirmed-link retrieval

The owner assigned retrieval by confirmed person or topic links. Use one explicit entity ID within an authorized pack. Current link events define eligible captures. Search terms order their statements, and explicit exclusions and the existing character budget still apply. Text relevance alone would keep same-name false positives eligible. Keep checkpoints, comparisons and earlier exchanges in the ordinary selection workflow because their evidence has separate provenance. Include link event IDs in the approval stamp so a removed and recreated link requires fresh review.

## Confirmed-link retrieval across activities

The owner assigned retrieval across authorized activity packs. Allow one explicitly chosen saved version per activity within the current scope. Applying this check to both preview and approval prevents a pack ID from bypassing the boundary. Persist pack dependencies in the existing snapshot and recheck all of them before reading history or accepting a reply. This preserves issued snapshots without showing a partial request after a pack moves. Reusing these replies as knowledge or prior exchanges requires a separate design that preserves every pack dependency.

## Pack discovery by confirmed links

The owner assigned discovery by confirmed person or topic. Derive results from saved versions in the current scope and reuse current capture link resolution. Separate people by stable ID, count each linked capture once per pack, and list historical matches newest first within each activity. Return metadata and let the user open a filtered draft. Choosing a discovery result neither approves a request nor replaces the previous draft.

## Local document retrieval baseline

2027-01-02 | The owner approved the evaluation slice. Reuse production source registration, approved import and the existing pack preview inside disposable fixtures. A simulated ranker could miss source and scope behavior. Measure authorized post-import retrieval first and leave direct search and indexing for a separately approved comparison. Track refused quotations separately from frozen, previously approved statements.

## Direct local Markdown search

2027-01-02 | The owner approved direct lexical Markdown and Obsidian search and limited Everything to a copyable template. Reuse the approved source checkpoint and normal fingerprint checks. Reading a selected checkpoint on demand avoids introducing another index with separate invalidation rules. Search results are temporary. Log the operation and file count without query or content. Review and import still need their own actions. Everything results can narrow a search only through the existing relative path boundary.

## Selectable local Markdown and TXT

2027-01-02 | The owner approved Markdown and TXT support with selectable formats and a reader boundary for future PDF and DOCX. New and legacy folder registrations default to Markdown. Obsidian uses Markdown. A changed format selection suspends reads until a fresh scan. Preserve prior locators for deduplication if access is restored. Only offer confirmed moves within the same format so identical bytes do not imply interchangeable evidence locators.

A small reader catalog avoids separate source and UI workflows per extension. UTF-8 readers preserve line endings and apply the existing line citation contract. Future paginated or structured formats need their own locator design and extraction limits before they are exposed in Sources.

## Retrieval priority after PR #47

2027-01-02 | The owner put text PDF search and preview after all other future features. Local semantic retrieval evaluation comes next, with hybrid evaluation conditional on recovering useful missed evidence.

## Stage 4A lexical measurements

2027-01-02 | The owner approved the staged evaluation plan and assigned 4A. Measure Sources and Context Pack through their existing API entry points with shared labeled synthetic documents. An unimported marker is eligible only in Sources. Use the existing lexical behavior as the control, including its false positives. Compare ranked evidence and scope checks without adding nondeterministic timings to the baseline. Stage 4B records model and resource measurements separately.

## Stage 4B semantic evaluation

2027-01-02 | Use the pinned full precision E5 Small ONNX model and one CPU thread in an isolated benchmark environment. Verify artifact hashes and use only already authorized synthetic evidence. Measure raw semantic rankings before tuning a cutoff or blending scores. Disk cache reuse in the experiment is explicit. Both paths meet the stage 5 gate despite technical distractors and higher false positives. A product rollout requires separate evidence and scope.

## Stage 5 RRF evaluation assignment

2027-01-02 | The owner assigned the offline hybrid experiment to Agent 1 on an independent branch. The brief proposes one-based reciprocal rank fusion with k=60 and deterministic evidence identities. Compare all three methods independently on both paths and report regressions. Runtime integration and merge approval remain separate.
