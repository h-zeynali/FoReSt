# ADR-004: Agent-independent development

**Status:** CONFIRMED — owner-directed agent independence. Basis: shared handoff instructions.

## CONFIRMED — requirements

GitHub preserves FoReSt development knowledge across agents, people and accounts. Every session reads shared instructions. Authorized writers maintain state. A read-only audit returns findings without writes. [ADR-006](ADR-006-project-knowledge.md) addresses continuity inside the product.

## CONFIRMED — shared entry points

Use [shared instructions](../../../AGENTS.md) and lightweight agent entry points. Duplicated rule sets can diverge. The policy covers parallel work and independent execution within owner scope. Merging remains owner-controlled.

## OPEN — consequences and review

Maintaining state takes effort. Review it against Git at every handoff. No additional automation is assumed. See the [decision register](../../../project-state/decisions-log.md).
