# Logical component responsibilities

## Confirmed Requirements

All components respect [operation approvals](../workflows/context-refresh-workflow.md), source provenance and the [language boundaries](architecture.md#internationalization). No adapter may independently expand access or start processing.

## Proposed Design

| Component | Input and output | Limit |
| --- | --- | --- |
| Source Registry | Configured locations and permissions to source identities and checkpoints | Registration grants no indexing permission |
| Source adapters | Approved scope to references, revisions and excerpts | Restrict writes to explicitly approved targets |
| Operation management | Intent to proposal, user decision and execution record | Stop on scope change |
| Knowledge and provenance | Approved changes to items, relationships and evidence links | Preserve conflicting claims |
| Retrieval | Subject, scope and filters to ordered candidate references | Work without semantic search |
| Context Builder and versioning | Selected evidence and rules to immutable pack and delta | No model calls |
| Session management | Activity and selected version to current working context | Never edit a frozen version |
| AI request management | Pack reference and prompt to request history and linked responses | Manual mode needs no API |
| Provider adapters | Explicitly approved payload to integrated result | No automatic retry |
| Operational storage | Persist identifiers, links, job state, approvals, pack metadata and AI history | No blanket ingestion of originals |
| Presentation and localization | Resource keys, content, direction and locale to user views | Keep display changes out of source data |

### Source options

- Start by considering user-selected local folders, Markdown, other documents and existing project files. Support configured folders in an existing Obsidian vault or a gradually populated dedicated vault. Require separate permission to create or append notes.
- Keep Search Everything behind a replaceable, optional local lookup adapter. Filter matches to configured scope.
- Evaluate Azure DevOps Server 2022 APIs for projects, work items, tasks and team context. The target environment uses Active Directory / Windows authentication. Verify actual endpoints, identity and permissions before designing access.
- If approved later, separate embedding generation from retrieval providers. Prefer local processing. Never index every file by default. AI-based embedding calls also require AI approval.

## Open Questions

See [OQ-02, OQ-05 and OQ-06](../../project-state/decisions-log.md) for storage, retrieval and adapter alternatives.
