# ADR-002: Human control of AI and operations

**Status:** PROPOSED — implementation approach only. Basis: AI-01 through AI-03 and OPS-01.

## CONFIRMED — requirements

No AI request may run automatically. Manual and integrated paths preserve history. Applying knowledge changes requires separate approval.

## PROPOSED — design

Use a shared review step before execution. Background model calls would bypass inspection.

## OPEN — consequences and review

Review adds interaction. Approval granularity for non-AI operations remains open (OQ-08). See the [decision register](../../../project-state/decisions-log.md).
