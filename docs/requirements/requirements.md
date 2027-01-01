# Product requirements

## Confirmed Requirements

FoReSt helps one person recover relevant context from multiple sources. Its primary outcome is knowing what happened, what remains uncertain and what to do next, with evidence the user can inspect.

| Scenario | Useful result |
| --- | --- |
| Resume a project after two weeks away | Status, recent events, decisions, blockers and next actions |
| Encounter a person's name | Relevant meetings, notes, conversations and articles with references |
| Review company strategy | Earlier rationale alongside new evidence and unresolved conflicts |
| Continue a personal activity | Goals, plan, progress and pending tasks |
| Evaluate a team member | Traceable observations separated from interpretations for human review |
| Decide what deserves attention | A future dashboard showing priorities and why they surfaced |

### Functional boundaries and acceptance checks

| ID | Requirement | Check |
| --- | --- | --- |
| LF-01 | Core work runs locally with user-controlled storage locations. External services and future secure device sync are optional. | Disconnect the network and recover saved local context. |
| SRC-01 | Reuse configured originals. Require explicit permission for writes, including creating or appending Obsidian notes. | Reading a vault leaves its files unchanged. |
| OPS-01 | Propose refresh, sync, extraction, import, modifications, indexing, embeddings, knowledge updates, context rebuilds and costly or destructive work. | Reject or postpone a proposal and verify the operation never runs. |
| KB-01 | Preserve provenance and distinguish confirmed facts, user statements, observations, decisions, proposals, assumptions and unresolved questions. | Trace a claim to evidence and see any uncertainty. |
| CTX-01 | Build purpose-specific, immutable, referenced pack versions with identifiable differences. Start with simple deterministic rules independent of an LLM. | Compare two versions and inspect the unchanged earlier one. |
| AI-01 | Require explicit approval for every local or remote AI request, including retries. Show context and editable prompt before provider/model selection and approval. | Opening a pack sends nothing. |
| AI-02 | Support integrated execution and manual copy/paste. Keep request and response histories separate and record provider/model when known. | A pasted answer belongs to its original request. |
| AI-03 | Require separate explicit approval to apply AI-derived knowledge. | Saving a response alone leaves knowledge unchanged. |

### Internationalization across the data lifecycle

| ID | Stage | Required behavior and validation |
| --- | --- | --- |
| I18N-01 | Interface | Default to English resources for navigation, buttons, dialogs, notifications, errors, validation, help, end-user guides, onboarding, tooltips, settings, dashboard, headers and statuses. Avoid hardcoded UI strings. Validate Persian first as an additional language. |
| I18N-02 | Input and storage | Accept Unicode in every field regardless of UI language. Enter Persian in English UI and round-trip mixed text, combining marks and joiners through storage without loss. Keep identifiers, schema and business rules language independent. |
| I18N-03 | Retrieval | Search and filter multilingual records independently of UI locale. Match against derived search forms without rewriting originals. Return original excerpts and references. |
| I18N-04 | Processing | Preserve original language, text and references through extraction, indexing, summarization and export. Keep requested translations separate. Never automatically translate or replace originals. |
| I18N-05 | Display | Separate UI language, layout direction and content direction. Validate English LTR and Persian RTL across forms, lists, tables, grids and filters. Check mixed-direction cells with paths, URLs, identifiers, numbers and punctuation, including copy/paste. |
| I18N-06 | Formatting | Format dates and numbers by locale without changing stored meaning. Switch locales and verify sorting and values remain correct. |

## Proposed Design

See [architecture](../architecture/architecture.md) for boundaries and [workflows](../workflows/context-refresh-workflow.md) for approval behavior.

## Open Questions

The [decision register](../../project-state/decisions-log.md) tracks unresolved choices. No requirement mandates a specific framework, database or search engine.
