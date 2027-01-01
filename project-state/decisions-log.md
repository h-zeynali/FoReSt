# Decision register

## Confirmed Requirements

The owner authorized merging PR #1 only. The shared [development policy](../AGENTS.md) delegates routine execution through PR creation to all agents. Each merge requires its own explicit approval. Development autonomy preserves the [product requirements](../docs/requirements/requirements.md).

Assumption: roadmap continuation covers the reversible Sprint 001 comparison and acceptance design. It does not settle the platform or persistence questions below.

## Proposed Design

PR-001 assumes Windows is the first validation environment because of the existing Windows workflow. A C#/.NET and WPF shell with synthetic in-memory data is proposed in [#3](https://github.com/h-zeynali/FoReSt/pull/3). OQ-01 and OQ-02 remain open.

All four records await review. Their design suggestions are provisional.

- [ADR-001: Local-first operation](../docs/architecture/decisions/ADR-001-local-first.md)
- [ADR-002: Human control of AI and operations](../docs/architecture/decisions/ADR-002-human-in-the-loop.md)
- [ADR-003: Storage boundaries](../docs/architecture/decisions/ADR-003-knowledge-storage.md)
- [ADR-004: Agent-independent workflow](../docs/architecture/decisions/ADR-004-agent-independent-workflow.md)

## Open Questions

| ID | Alternatives | Provisional recommendation and reason |
| --- | --- | --- |
| OQ-01 | Desktop, local web or hybrid with different runtimes and localization libraries | Compare offline packaging, Windows access and RTL support before selecting a stack. |
| OQ-02 | File records, SQLite or another local database | Evaluate SQLite for operational metadata and history. Keep originals in place to avoid duplication. |
| OQ-03 | Computed, curated or hybrid Canonical Context | Defer a maintained view until repeated recovery tasks show what needs curation. |
| OQ-04 | Versioned source references, retained excerpts or a combination. Structured or readable pack format | Compare replay fidelity, storage and privacy when a source changes or disappears. |
| OQ-05 | Local lexical search, optional Everything lookup or optional semantic providers | Start with scoped retrieval. Assess embedding cost and disclosure before proposing indexing. |
| OQ-06 | Existing, dedicated or multiple vaults. Azure DevOps API access or manual references | Evaluate read-only configured folders first. Verify Windows authentication and API permissions separately. |
| OQ-07 | Device-only data or optional encrypted sync. Different retention, backup, credential and deletion policies | Review sensitive data exposure, recovery, conflict handling and history retention before external transfer. |
| OQ-08 | Individual approvals or explicitly enumerated batches for non-AI operations | Prefer narrow scopes. Bind each AI approval to one reviewed request and require renewed approval after edits. |

Record future decisions with date, owner, rationale and links to superseded records.
