# Decision register

## CONFIRMED — owner direction

The owner approved PR #1 and subsequently PRs #2–#4. All four are merged. The shared [development policy](../AGENTS.md) delegates routine execution through PR creation to all agents. Each further merge requires explicit approval. Development autonomy preserves the [product requirements](../docs/requirements/requirements.md).

2027-01-01 | Owner decision: deliver a browser-based web UI backed by a server. Preserve local-first operation. See [ADR-005](https://github.com/h-zeynali/FoReSt/blob/ad2b5d09b49c292376c602fc006105c97b4d6ba4/docs/architecture/decisions/ADR-005-web-delivery.md). DEFERRED: native desktop applications. SUPERSEDED: the [Windows desktop recommendation](https://github.com/h-zeynali/FoReSt/blob/3f884bfc1e5cab6b14d17d5c9422fc424ea1c5f5/docs/plans/technical-baseline.md).

The owner requires [shared agent instructions](../docs/architecture/decisions/ADR-004-agent-independent-workflow.md), preservation of raw captures, separate confirmation and interruption choices, and read-only initial professional synchronization. The new FoReSt vault is intended for gradual migration, without automatic edits.

## PROPOSED — alternatives

2027-01-01 | [PR-002 stack recommendation](../docs/plans/technical-baseline.md#proposed-stack-for-pr-002): FastAPI, React with TypeScript and SQLite. Assumes a single local user and modest write concurrency. OQ-01 and OQ-02 remain open pending owner review.

These records distinguish confirmed constraints from provisional implementation details.

- [ADR-001: Local-first operation](../docs/architecture/decisions/ADR-001-local-first.md)
- [ADR-002: Human control of AI and operations](../docs/architecture/decisions/ADR-002-human-in-the-loop.md)
- [ADR-003: Storage boundaries](../docs/architecture/decisions/ADR-003-knowledge-storage.md)

## OPEN — decisions

| ID | Alternatives | Provisional recommendation and reason |
| --- | --- | --- |
| OQ-01 | Web stack: FastAPI with React or another web implementation | Compare offline operation, integration boundaries, maintenance effort and RTL usability before committing to dependencies. |
| OQ-02 | File records, SQLite or another local database | Evaluate SQLite for operational metadata and history. Keep originals in place to avoid duplication. |
| OQ-03 | Computed, curated or hybrid Canonical Context | Defer a maintained view until repeated recovery tasks show what needs curation. |
| OQ-04 | Versioned source references, retained excerpts or a combination. Structured or readable pack format | Compare replay fidelity, storage and privacy when a source changes or disappears. |
| OQ-05 | Local lexical search, optional Everything lookup or optional semantic providers | Start with scoped retrieval. Assess embedding cost and disclosure before proposing indexing. |
| OQ-06 | Vault mapping during migration, Azure DevOps endpoints and cursor semantics | Start with configured read-only folders. Verify Windows authentication and API permissions separately. |
| OQ-07 | Device-only data or optional encrypted sync. Different retention, backup, credential and deletion policies | Review sensitive data exposure, recovery, conflict handling and history retention before external transfer. |
| OQ-08 | Individual approvals or explicitly enumerated batches for non-AI operations | Prefer narrow scopes. Bind each AI approval to one reviewed request and require renewed approval after edits. |
| OQ-09 | Loopback only or separately authorized remote deployment | Assume one local user for offline testing. Resolve session protection, credential storage and permissions before exposing private data. |
| OQ-10 | Repeated submission or separate intentional capture | Preserve originals. Validate retry behavior before deduplicating across channels. |

Record future decisions with date, owner, rationale and links to superseded records.
