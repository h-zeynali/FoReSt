# ADR-004: Agent-independent development

**Status:** Proposed for review. Basis: Owner handoff instructions.

## Confirmed Requirements

GitHub preserves project knowledge across agents and accounts. Every session reads shared instructions and updates state.

## Proposed Design

Use shared instructions and lightweight agent entry points. Duplicated rule sets can diverge.

## Consequences and Open Questions

Maintaining state takes effort. Review it against Git at every handoff. No additional automation is assumed. See the [decision register](../../../project-state/decisions-log.md).
