# Architecture overview

## CONFIRMED — system boundary

The [browser interface and server](decisions/ADR-005-web-delivery.md) must support local operation without an Internet connection. Local server traffic is distinct from optional external transmission.

[Requirements](../requirements/requirements.md) govern every component. Core retrieval must work offline. The user controls storage locations and authorizes processing. Keep external integrations optional and replaceable. No source event, timer or AI output may bypass approval.

| Boundary | Invariant |
| --- | --- |
| Originals | Files, notes and work items remain authoritative at their sources wherever possible. |
| Native captures | The original entered in FoReSt needs durable local storage. A derived classification cannot replace it. |
| Operational records | Track identities, relationships, checkpoints, jobs, approvals and history separately from original content. |
| Derived material | Preserve evidence and pack versions. Rebuilding an index cannot replace historical evidence. |
| AI | Separate request approval, response storage and knowledge change approval. Local models have the same approval rules as cloud models. |
| Project continuity | [PRJ-01 through PRJ-06](../requirements/requirements.md) require durable identity, linked knowledge, execution state and evidence across workers. An assignment never delegates user consent. |

### Internationalization

Carry Unicode text and available language metadata from input and adapters through storage, extraction, search, pack assembly and rendering. Leave unknown languages unknown. Keep originals distinct from normalized search keys, summaries and translations. Return source excerpts in their original language.

Resolve English-default resource strings separately from content. Use independent layout direction, per-value direction and formatting locale. Support RTL and LTR in forms, filters, lists, tables and grids. Isolate technical tokens in mixed text without changing the underlying string. Format dates and numbers at presentation time. Validate the full [I18N lifecycle](../requirements/requirements.md#internationalization-across-the-data-lifecycle) with Persian RTL and English LTR before expanding languages.

## PROPOSED — responsibilities

Start with a modular monolith. The browser presents the dashboard and previews intended changes. The server validates scope and approvals, owns persistence and mediates [source access](source-integration.md). Keep derived indexes, extracted candidates, summaries and pack snapshots distinct from operational records. Rebuildable indexes have different retention needs from immutable history.

Treat client input as untrusted. Keep credentials server-side. Check access on each operation, limit logs to needed audit metadata and exclude private payloads from diagnostics. Test denied paths, denied writes and unauthorized requests with synthetic records.

Route user intent through [logical components](component-design.md). An approved source operation yields references and candidate changes. Approved knowledge feeds deterministic selection for a requested pack. A session can inspect that pack without invoking AI.

Keep adapters outside the core. A disabled adapter leaves existing references visible with unavailable evidence clearly marked. Allow a future secure sync adapter to propose scoped changes without requiring an account for local use.

### Project knowledge and execution

[ADR-006](decisions/ADR-006-project-knowledge.md) proposes extending existing logical components in the local server. Resolve one project ID and authorized scope before retrieval. Read approved revisions, task state and source checkpoints consistently. Derive the portfolio, four views, handoff and review inputs from that same state. Keep presentation, deterministic selection, evidence capture and approved writes separate.

A return report is evidence. Compare its base with the current project revision, recheck permissions and preview each effect. Commit authorized local changes with references and audit history together. Reject stale or conflicting writes and preserve earlier versions. An external refresh or write uses its own proposal and result. Never imply a transaction spans Git, a vault and local storage.

The repository is the first [development pilot](../../project-state/current-state.md). The runtime remains single-user. Model future workers as recorded participants. No shared login, background agent, automatic repository access, new database or Canonical Context is assumed.

### Proposed request assembly

Within the existing monolith, [selection and assembly](../plans/context-selection-assembly.md) read immutable local inputs on demand. The browser presents reasons, exclusions and exact output. The server verifies eligible references and approved text before appending request history. Selection needs no new index or provider. Later source operations keep their separate approval boundary.

## OPEN — deployment and security

The [initial stack](../plans/technical-baseline.md#approved-stack-for-pr-002) resolves OQ-01 and OQ-02 for PR-002. [Remaining decisions](../../project-state/decisions-log.md) cover retention, search, integration, sync and project identity. Evaluate browser session protection, credential store, encryption, backup, deletion and redaction before using real private data. Remote access needs a separate authorization and security review.
