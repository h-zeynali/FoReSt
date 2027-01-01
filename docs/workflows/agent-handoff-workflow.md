# Agent handoff

Follow [AGENTS.md](../../AGENTS.md) on every session and account change. Its A/B/C policy governs decisions. Keep tool-specific entry points as links to the shared instructions.

## Resume from Git

Compare the recorded task with the checked-out branch, latest commits, open reviews and local changes. Preserve unrelated edits. If a PR merged since the last session, verify its commit on the target branch before treating the work as integrated. Use the approved scope to select the next unfinished step and proceed without asking the owner to coordinate tools.

## Leave a reproducible handoff

Update changed facts before committing. Distinguish local, committed, pushed, open and merged work. Never predict a merge or invent a hash. Use Git history for the commit containing the handoff and record confirmed references at the next update.

| Record | What the next agent needs |
| --- | --- |
| [Current state](../../project-state/current-state.md) | Verified baseline, phase, published versus local work and risks |
| [Active task](../../project-state/active-task.md) | Goal, scope, acceptance criteria, remaining work and approval boundary |
| [Next steps](../../project-state/next-steps.md) | Exact next action, responsible party and prerequisites |
| [Decision register](../../project-state/decisions-log.md) | Important decisions and rationale, assumptions and their limits, unresolved questions and reviewed replacements |
| [Session log](../../project-state/session-log.md) | Date, agent, outcomes, journal reference, commits, checks and results, blockers and next action |
| [Change journal](../../project-state/change-journal.md) | Files changed, intent, impact and known commit or PR references |

For a blocked action, record the missing decision and safe work completed. If publication fails, record the branch, last local commit and retry step. A different machine cannot recover unpushed edits from GitHub.

## Verify the handoff

A fresh agent should be able to identify the relevant branch, reproduce the checks, distinguish assumptions from approvals and resume without a transcript. Cite paths and PR links in the concise owner report.
