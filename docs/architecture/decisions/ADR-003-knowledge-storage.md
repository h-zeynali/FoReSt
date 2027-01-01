# ADR-003: Knowledge storage boundaries

**Status:** PROPOSED — implementation approach only. Basis: SRC-01 and KB-01.

## CONFIRMED — requirements

Preserve originals at their sources where possible and retain traceable references.

## PROPOSED — design

Consider SQLite for operational records with references to original files. Copying all knowledge into SQLite would duplicate sources and obscure ownership.

## OPEN — consequences and review

References may outlive sources. Storage engine and historical capture remain open (OQ-02 and OQ-04). See the [decision register](../../../project-state/decisions-log.md).
