# ADR-001: Local-first operation

**Status:** Proposed for review. Basis: LF-01.

## Confirmed Requirements

Local context recovery must survive loss of network access. Users control storage locations.

## Proposed Design

Keep local reads independent of optional service adapters. A cloud-only store would break offline recovery.

## Consequences and Open Questions

Offline views can become stale. Secure device sync and conflict rules remain open (OQ-07). See the [decision register](../../../project-state/decisions-log.md).
