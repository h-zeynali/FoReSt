# Agent handoff

## Confirmed Requirements

Start with [AGENTS.md](../../AGENTS.md) and follow its reading order, Git inspection and pre-edit summary. Apply the same process after changing accounts or tools. Keep agreed work reviewable and protect unrelated edits.

At session end reconcile these files with the actual working tree. Update changed facts, including blockers and incomplete work.

| File | Handoff content |
| --- | --- |
| [Current state](../../project-state/current-state.md) | Phase, last verified baseline, local versus published work and known issues |
| [Active task](../../project-state/active-task.md) | Scope, completion criteria, unfinished work and approval boundary |
| [Next steps](../../project-state/next-steps.md) | Exact next action, owner and prerequisites |
| [Decision register](../../project-state/decisions-log.md) | Important decisions, status, reasoning, alternatives and links to reviewed replacements |
| [Session log](../../project-state/session-log.md) | Date, agent, completed work, files or journal link, commits, checks and results, blockers and next action |
| [Change journal](../../project-state/change-journal.md) | Files changed, intent, impact and available commit or PR references |

## Proposed Design

Use Git history for commit IDs unavailable until after a document is committed. Record known IDs at the next update. Never describe a local draft as published. If another agent needs uncommitted changes, continue in the same working tree until publication is authorized.

## Open Questions

Escalate conflicting instructions to the owner. Never infer approval from a roadmap entry or a previous agent's recommendation.
