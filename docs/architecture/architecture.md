# Architecture overview

## Confirmed Requirements

[Requirements](../requirements/requirements.md) govern every component. Core retrieval must work offline. The user controls storage locations and authorizes processing. Keep external integrations optional and replaceable. No source event, timer or AI output may bypass approval.

| Boundary | Invariant |
| --- | --- |
| Originals | Files, notes and work items remain authoritative at their sources wherever possible. |
| Operational records | Track identities, relationships, checkpoints, jobs, approvals and history separately from original content. |
| Derived material | Preserve evidence and pack versions. Rebuilding an index cannot replace historical evidence. |
| AI | Separate request approval, response storage and knowledge change approval. Local models have the same approval rules as cloud models. |

### Internationalization

Carry Unicode text and available language metadata from input and adapters through storage, extraction, search, pack assembly and rendering. Leave unknown languages unknown. Keep originals distinct from normalized search keys, summaries and translations. Return source excerpts in their original language.

Resolve English-default resource strings separately from content. Use independent layout direction, per-value direction and formatting locale. Support RTL and LTR in forms, filters, lists, tables and grids. Isolate technical tokens in mixed text without changing the underlying string. Format dates and numbers at presentation time. Validate the full [I18N lifecycle](../requirements/requirements.md#internationalization-across-the-data-lifecycle) with Persian RTL and English LTR before expanding languages.

## Proposed Design

Route user intent through [logical components](component-design.md). An approved source operation yields references and candidate changes. Approved knowledge feeds deterministic selection for a requested pack. A session can inspect that pack without invoking AI.

Keep adapters outside the core. A disabled adapter leaves existing references visible with unavailable evidence clearly marked. Allow a future secure sync adapter to propose scoped changes without requiring an account for local use.

## Open Questions

[OQ-01 through OQ-08](../../project-state/decisions-log.md) cover deployment, persistence, retention, search, integration and synchronization. These boundaries prescribe no process topology.
