# ADR-001: Local-first operation

**Status:** PROPOSED — implementation approach only. Basis: LF-01.

## CONFIRMED — requirements

Local context recovery must survive loss of network access. Users control storage locations.

## PROPOSED — design

Keep local reads independent of optional service adapters. A cloud-only store would break offline recovery.

## OPEN — consequences and review

Offline views can become stale. Secure device sync and conflict rules remain open (OQ-07). See the [decision register](../../../project-state/decisions-log.md).
