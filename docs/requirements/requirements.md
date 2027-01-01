# Product requirements

## CONFIRMED — functional requirements

FoReSt helps one person recover relevant context from multiple sources. Its primary outcome is knowing what happened, what remains uncertain and what to do next, with evidence the user can inspect. One owner may coordinate simultaneous projects executed personally, by teams or by AI. Preserve [project continuity](../product/project-knowledge.md) across workers, accounts and tools.

Use [UC-01 through UC-11](../product/product-vision.md) for intent and [acceptance scenarios](acceptance-criteria.md) for observable outcomes.

### Functional boundaries and acceptance checks

| ID | Requirement | Check |
| --- | --- | --- |
| WEB-01 | Browser UX and server with local operation. | AC-19 |
| CAP-01 | Save the immutable original immediately on explicit submission. Classify later. Keep many-to-many links between captures and tasks. | AC-01 to AC-04 |
| ACT-01 | Separate task confirmation, priority and interruption. Show the current activity, next action, explainable recommendations and resume opportunities. | AC-05, AC-06, AC-18 |
| RET-01 | Retrieve concise, time-aware context by subject, relationship, filter or question without relying on AI. | AC-07, AC-20 |
| HIST-01 | Preserve evidence, activity, decision, source, approval and AI histories. Distinguish current claims, earlier states and conflicts. | AC-08 to AC-12, AC-18 |
| SRC-02 | Respect [source authority and permissions](../architecture/source-integration.md), including read-only initial professional synchronization. | AC-12 to AC-14 |
| LF-01 | Core work runs locally with user-controlled storage locations. External services and future secure device sync are optional. | Disconnect the network and recover saved local context. |
| SRC-01 | Reuse configured originals. Require explicit permission for writes, including creating or appending Obsidian notes. | Reading a vault leaves its files unchanged. |
| OPS-01 | Propose refresh, sync, extraction, import, migration, modifications, indexing, embeddings, knowledge updates, context rebuilds and costly or destructive work. | Reject or postpone a proposal and verify the operation never runs. |
| KB-01 | Preserve provenance and distinguish confirmed facts, user statements, observations, decisions, proposals, assumptions and unresolved questions. | Trace a claim to evidence and see any uncertainty. |
| CTX-01 | Build purpose-specific, immutable, referenced pack versions with identifiable differences. Start with simple deterministic rules independent of an LLM. | Compare two versions and inspect the unchanged earlier one. |
| AI-01 | Require explicit approval for every local or remote AI request, including retries. Show context and editable prompt before provider/model selection and approval. | Opening a pack sends nothing. |
| AI-02 | Support integrated execution and manual copy/paste. Keep request and response histories separate and record provider/model when known. | A pasted answer belongs to its original request. |
| AI-03 | Require separate explicit approval to apply AI-derived knowledge. | Saving a response alone leaves knowledge unchanged. |
| PRJ-01 | Every project has a stable ID and a unique name across FoReSt. Use the same searchable list and inline creation at every project selection point. Preserve raw unassigned input. | AC-27, AC-28 |
| PRJ-02 | Maintain four linked project views, versioned decisions, typed relationships, original evidence and machine-readable current state for every active project. | AC-29, AC-30 |
| PRJ-03 | Track responsible owner and assigned worker, scope, dependencies, deliverable and acceptance criteria per task. Distinguish evidence, status and acceptance. | AC-30, AC-31 |
| PRJ-04 | Show portfolio and project dashboards derived from authorized records, with freshness, pending work, latest verified result and next step. | AC-30, AC-31 |
| PRJ-05 | Support a scoped handoff to a human or AI, a return report and separately reviewed updates to durable project knowledge and execution state. | AC-32, AC-33 |
| PRJ-06 | Prepare a project-specific read-only health check. Compare returned findings with prior agreements and evidence before recommending readiness. | AC-34, AC-35 |

### Internationalization across the data lifecycle

| ID | Stage | Required behavior and validation |
| --- | --- | --- |
| I18N-01 | Interface | Default to English resources for navigation, buttons, dialogs, notifications, errors, validation, help, end-user guides, onboarding, tooltips, settings, dashboard, reports, headers and statuses. Avoid hardcoded UI strings. Validate Persian first as an additional language. |
| I18N-02 | Input and storage | Accept Unicode in every field regardless of UI language. Enter Persian in English UI and round-trip mixed text, combining marks and joiners through storage without loss. Keep identifiers, schema and business rules language independent. |
| I18N-03 | Retrieval | Search and filter multilingual records independently of UI locale. Match against derived search forms without rewriting originals. Return original excerpts and references. |
| I18N-04 | Processing | Preserve original language, text and references through extraction, indexing, summarization and export. Keep requested translations separate. Never automatically translate or replace originals. |
| I18N-05 | Display | Separate UI language, layout direction and content direction. Validate English LTR and Persian RTL across forms, lists, tables, grids and filters. Check mixed-direction cells with paths, URLs, identifiers, numbers and punctuation, including copy/paste. |
| I18N-06 | Formatting | Format dates and numbers by locale without changing stored meaning. Switch locales and verify sorting and values remain correct. |

## CONFIRMED — quality and privacy

- SEC-01: Protect credentials in secure storage. Keep secrets out of Git and prevent unauthorized disclosure of personal data. Enforce source grants and require explicit approval for external or destructive actions. Keep an audit trail of scope, actor, decision and outcome.
- REL-01: A successful capture survives a restart. Preserve originals and previously valid history on failed processing. Expose incomplete work to the user.
- UX-01: Accept raw input without mandatory classification. Keep evidence, uncertainty and priority reasons inspectable. Export multilingual content without destroying original text. Validate AC-15 and AC-16.
- Apply SEC-01 and I18N-01 through I18N-06 to project selection, assignments, dashboards, reports and handoffs. Share only explicitly authorized fields. Cross-project links, copied packs and worker changes confer no permissions. FoReSt must remain usable by one person without Git, a team account or an AI provider.

## PROPOSED — design

The [Context Selection & Assembly plan](../plans/context-selection-assembly.md) applies RET-01, CTX-01 and KB-01 to one selected activity version. AI-01 to AI-03 and HIST-01 govern preview, explicit approval and replay. [AC-21 to AC-26](acceptance-criteria.md#proposed-context-selection-and-assembly) test the proposal, including I18N-02 to I18N-05 and scope isolation.

See [architecture](../architecture/architecture.md) for boundaries and [workflows](../workflows/context-refresh-workflow.md) for approval behavior.

## OPEN — decisions

The [decision register](../../project-state/decisions-log.md) tracks unresolved choices. No requirement mandates a specific framework, database or search engine.
