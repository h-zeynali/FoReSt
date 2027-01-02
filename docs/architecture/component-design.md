# Logical component responsibilities

## CONFIRMED — requirements

All components respect [operation approvals](../workflows/context-refresh-workflow.md), source provenance and the [language boundaries](architecture.md#internationalization). No adapter may independently expand access or start processing.

## PROPOSED — design

| Component | Input and output | Limit |
| --- | --- | --- |
| Web shell and dashboard | Current activity, inbox, evidence and next-action options to browser views | A suggestion cannot change a priority |
| Capture | Explicit submission to immutable original and inbox entry | No inferred commitments |
| Project registry and selector | Unique name and permanent ID to one searchable list for every project field | No guessed mappings or mandatory capture metadata |
| Project knowledge and state | Versioned records, assignments, evidence and typed links to four project views and portfolio | Show conflicts and freshness. A reported result is not acceptance |
| Handoff and health review | Scoped state and criteria to pack, separate prompt, findings and proposed changes | No automatic dispatch, refresh or application of results |
| [Entity review](../entity-matching.md) | Original inbox capture and local names to candidate people or topics and reviewed links | Candidate matching is read-only. Link changes require approval. |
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

### Proposed project contracts

- List and select by ID. Explicit create and rename validate uniqueness on the server in the same transaction. Return the selected identity and revision or a conflict without losing the draft.
- Read a project at a named revision. Return typed references, verification time and gaps. Derive counts from the same authorized scope as drill-downs. Preparing a [handoff](../workflows/project-handoff.md) routes through existing pack and operation controls.
- Submit a reviewed change with project ID, actor, task, expected revision, exact scope and approval ID. Verify references, access and criteria on the server. An identical retry returns the saved result. Changed reuse or stale state requires fresh review. Keep read-only assessments free of writes.
- P1 implements the [registry API](../projects.md#identity-and-api) and validates task assignments under the writer lock. [P2](../projects.md#scope-contract) resolves project-specific activity keys for knowledge, requests, sessions and interruption decisions. State projections, worker assignments and handoff contracts remain proposals.

## OPEN — questions

See [OQ-04 through OQ-06 and OQ-12 through OQ-13](../../project-state/decisions-log.md) for storage, retrieval and project alternatives.
