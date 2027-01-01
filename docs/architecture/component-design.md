# Logical component responsibilities

## CONFIRMED — requirements

All components respect [operation approvals](../workflows/context-refresh-workflow.md), source provenance and the [language boundaries](architecture.md#internationalization). No adapter may independently expand access or start processing.

## PROPOSED — design

| Component | Input and output | Limit |
| --- | --- | --- |
| Web shell and dashboard | Current activity, inbox, evidence and next-action options to browser views | A suggestion cannot change a priority |
| Capture | Explicit submission to immutable original and inbox entry | No inferred commitments |
| Activity and task management | Goals, confirmed tasks and session progress to resume options | Require a distinct decision to switch |
| History and audit | Events, approvals and revisions to timelines and deltas | Preserve superseded evidence |
| Settings | User locations, locale and preferences to scoped configuration | No implied processing consent |
| Source Registry | Configured locations and permissions to source identities and checkpoints | Registration grants no indexing permission |
| Source adapters | Approved scope to references, revisions and excerpts | Restrict writes to explicitly approved targets |
| Operation management | Intent to proposal, user decision and execution record | Stop on scope change |
| Knowledge and provenance | Approved changes to items, relationships and evidence links | Preserve conflicting claims |
| Retrieval | Subject, scope and filters to ordered candidate references | Work without semantic search |
| Context Builder and versioning | Selected evidence and rules to immutable pack and delta | No model calls |
| [Context selection](../plans/context-selection-assembly.md#selection-rules) | Purpose, terms, pack version and user choices to ordered candidates with reasons | Validate scope before matching. Read existing records only |
| [Request assembly](../plans/context-selection-assembly.md#assembly-and-size) | Reviewed selections to cited text, size, omissions and reproducible manifest | Reject required overflow. Preserve the underlying pack |
| Session management | Activity and selected version to current working context | Never edit a frozen version |
| AI request management | Pack reference, optional approved assembly and separate prompt to history and linked responses | Manual mode needs no API |
| Provider adapters | Explicitly approved payload to integrated result | No automatic retry |
| Operational storage | Persist identifiers, links, job state, approvals, pack metadata and AI history | No blanket ingestion of originals |
| Presentation and localization | Resource keys, content, direction and locale to user views | Keep display changes out of source data |

### Adapter boundaries

- Follow the [source ownership matrix](source-integration.md) for files, vaults, local lookup and work items.
- If approved later, separate embedding generation from retrieval providers. Prefer local processing. Never index every file by default. AI-based embedding calls also require AI approval.

## OPEN — questions

See [OQ-02, OQ-05 and OQ-06](../../project-state/decisions-log.md) for storage, retrieval and adapter alternatives.
