# ADR-003: Knowledge storage boundaries

**Status:** PROPOSED — implementation approach only. Basis: SRC-01 and KB-01.

## CONFIRMED — requirements

Preserve originals at their sources where possible and retain traceable references.

## PROPOSED — design

Consider SQLite for operational records with references to original files. Copying all knowledge into SQLite would duplicate sources and obscure ownership.

## OPEN — consequences and review

References may outlive sources. The [approved stack](../../plans/technical-baseline.md#approved-stack-for-pr-002) resolves OQ-02 for the initial application. Broader retention, snapshot fidelity and future storage changes remain open. See [OQ-04 and OQ-07](../../../project-state/decisions-log.md).
