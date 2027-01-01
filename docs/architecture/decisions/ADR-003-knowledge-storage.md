# ADR-003: Knowledge storage boundaries

**Status:** Proposed for review. Basis: SRC-01 and KB-01.

## Confirmed Requirements

Preserve originals at their sources where possible and retain traceable references.

## Proposed Design

Consider SQLite for operational records with references to original files. Copying all knowledge into SQLite would duplicate sources and obscure ownership.

## Consequences and Open Questions

References may outlive sources. Storage engine and historical capture remain open (OQ-02 and OQ-04). See the [decision register](../../../project-state/decisions-log.md).
