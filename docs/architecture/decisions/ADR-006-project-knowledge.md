# ADR-006 — Project Knowledge as the Source of Truth

**Status — PROPOSED** for architectural review. [PRJ-01 through PRJ-06](../../requirements/requirements.md) capture the owner's direction. Storage, wire formats and migration remain open.

## Context

[ADR-004](ADR-004-agent-independent-workflow.md) covers development of FoReSt. A person's learning plan or a team's release also needs continuity when the current contributor is unavailable. A transcript alone cannot establish accepted scope, current work or verification.

## Required invariants

1. No essential knowledge lives only with a person, agent, model, account or conversation.
2. Persist significant decisions with rationale, evidence and any superseding decision.
3. Give every active project a machine-readable current state with a verifiable revision.
4. Give each task explicit scope and acceptance criteria. Record responsibility and permitted work.
5. An authorized successor can continue without the previous worker or chat.
6. Trace significant changes to work, actor, evidence and outcome.
7. Maintain durable knowledge, documentation and execution state when work changes.
8. Keep runtime operations and AI under explicit user control regardless of development autonomy.

## Proposed decision and alternatives

Resolve project records by ID across [four views](../../product/project-knowledge.md). Use one versioned set of facts, claims and typed links. Preserve originals at their authorities. Render scoped, immutable handoffs from approved records. The project record governs accepted local plans. Git governs versioned software artifacts. Linked systems retain ownership of their work items. Record disagreements for resolution.

Requiring a code repository for every project would exclude everyday workflows. Independent summaries per worker could diverge without a shared revision. A single mutable summary would lose past rationale. The linked approach requires identity reconciliation, access checks and conflict handling.

## Compatibility

Retain [local operation](ADR-001-local-first.md), [separate approvals](ADR-002-human-in-the-loop.md), [source ownership](ADR-003-knowledge-storage.md) and [browser delivery](ADR-005-web-delivery.md). This extends ADR-004 to the product without creating a runtime agent service. See [open decisions](../../../project-state/decisions-log.md) and the [handoff protocol](../../workflows/project-handoff.md).
