# ADR-004: Agent-independent development

**Status:** CONFIRMED — owner-directed agent independence. Basis: shared handoff instructions.

## CONFIRMED — requirements

GitHub preserves project knowledge across agents and accounts. Every session reads shared instructions and updates state.

## CONFIRMED — shared entry points

Use [shared instructions](../../../AGENTS.md) and lightweight agent entry points. Duplicated rule sets can diverge. The policy covers parallel work and independent execution within owner scope. Merging remains owner-controlled.

## OPEN — consequences and review

Maintaining state takes effort. Review it against Git at every handoff. No additional automation is assumed. See the [decision register](../../../project-state/decisions-log.md).
