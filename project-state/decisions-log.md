# Decision register

## Confirmed Requirements

The owner authorized merging PR #1 only. The shared [development policy](../AGENTS.md) delegates routine execution through PR creation to all agents. Each merge requires its own explicit approval. Development autonomy preserves the [product requirements](../docs/requirements/requirements.md).

2027-01-01 | Owner decision: deliver a browser-based web UI backed by a server. Defer native desktop applications. This supersedes the [Windows desktop recommendation](https://github.com/h-zeynali/FoReSt/blob/3f884bfc1e5cab6b14d17d5c9422fc424ea1c5f5/docs/plans/technical-baseline.md) because the owner wants web UX first. Preserve local-first operation.

## Proposed Design

FastAPI and React are the owner's example pairing. The specific frameworks, deployment beyond the local machine and persistence engine remain undecided.

All four records await review. Their design suggestions are provisional.

- [ADR-001: Local-first operation](../docs/architecture/decisions/ADR-001-local-first.md)
- [ADR-002: Human control of AI and operations](../docs/architecture/decisions/ADR-002-human-in-the-loop.md)
- [ADR-003: Storage boundaries](../docs/architecture/decisions/ADR-003-knowledge-storage.md)
- [ADR-004: Agent-independent workflow](../docs/architecture/decisions/ADR-004-agent-independent-workflow.md)

## Open Questions

| ID | Alternatives | Provisional recommendation and reason |
| --- | --- | --- |
| OQ-01 | Web stack: FastAPI with React or another web implementation | Compare offline operation, integration boundaries, maintenance effort and RTL usability before committing to dependencies. |
| OQ-02 | File records, SQLite or another local database | Evaluate SQLite for operational metadata and history. Keep originals in place to avoid duplication. |
| OQ-03 | Computed, curated or hybrid Canonical Context | Defer a maintained view until repeated recovery tasks show what needs curation. |
| OQ-04 | Versioned source references, retained excerpts or a combination. Structured or readable pack format | Compare replay fidelity, storage and privacy when a source changes or disappears. |
| OQ-05 | Local lexical search, optional Everything lookup or optional semantic providers | Start with scoped retrieval. Assess embedding cost and disclosure before proposing indexing. |
| OQ-06 | Existing, dedicated or multiple vaults. Azure DevOps API access or manual references | Evaluate read-only configured folders first. Verify Windows authentication and API permissions separately. |
| OQ-07 | Device-only data or optional encrypted sync. Different retention, backup, credential and deletion policies | Review sensitive data exposure, recovery, conflict handling and history retention before external transfer. |
| OQ-08 | Individual approvals or explicitly enumerated batches for non-AI operations | Prefer narrow scopes. Bind each AI approval to one reviewed request and require renewed approval after edits. |

Record future decisions with date, owner, rationale and links to superseded records.
