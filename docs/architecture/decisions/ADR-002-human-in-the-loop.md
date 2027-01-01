# ADR-002: Human control of AI and operations

**Status:** Proposed for review. Basis: AI-01 through AI-03 and OPS-01.

## Confirmed Requirements

No AI request may run automatically. Manual and integrated paths preserve history. Applying knowledge changes requires separate approval.

## Proposed Design

Use a shared review step before execution. Background model calls would bypass inspection.

## Consequences and Open Questions

Review adds interaction. Approval granularity for non-AI operations remains open (OQ-08). See the [decision register](../../../project-state/decisions-log.md).
