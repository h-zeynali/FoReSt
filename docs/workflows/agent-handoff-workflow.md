# Agent handoff

Follow [AGENTS.md](../../AGENTS.md) on every session and account change. Its A/B/C policy governs decisions. Keep tool-specific entry points as links to the shared instructions.

## Resume from Git

Compare the recorded task with the checked-out branch, latest commits, open reviews and local changes. Preserve unrelated edits. If a PR merged since the last session, verify its commit on the target branch before treating the work as integrated. Use the approved scope to select the next unfinished step and proceed without asking the owner to coordinate tools.

Use the [product handoff fields](project-handoff.md#start-a-session) as a checklist for human and AI successors. Git records supply the context for this repository. A runtime pack, model account or FoReSt installation is unnecessary. A read-only review follows the [assessment prompt](project-handoff.md#read-only-health-check-prompt) and leaves all records unchanged.

## Parallel work

1. Claim a bounded task in an issue, PR or active-task entry. Record owner, acceptance checks, base commit, branch, affected paths and dependencies. Inspect existing claims first. Prefer separate files and agree on shared interfaces before concurrent edits.
2. Use a separate checkout or worktree per writer. Branch from the verified base using `docs/<topic>`, `feat/<topic>` or `fix/<topic>`. Do not switch a shared working tree underneath another agent.
3. Keep commits coherent. Stage only owned paths, inspect the staged diff and run relevant checks. Preserve unfinished work in its worktree or an authorized checkpoint branch. Never reset, force-push or discard another agent's edits.
4. Assign one writer to shared project state for concurrent tasks. Other contributors supply branch, commit, test results, assumptions and pending actions in their PRs. The writer reconciles these by task, appends journal and session entries and verifies that links refer to the correct branch. Avoid competing replacements of current state.
5. Before publication, fetch and compare both branches to their common base. If paths overlap, inspect both diffs and reconcile with the other owner. Preserve distinct intent, record the resolution and rerun combined checks. Pause only the conflicting part if confirmed requirements cannot be reconciled.
6. To review another agent's work, check the exact head, scope, dependencies, tests, assumptions and handoff against the agreed criteria. Report actionable findings with paths. Recheck changed heads. Review never grants merge authority.

## Leave a reproducible handoff

Update changed facts before committing. Distinguish local, committed, pushed, open and merged work. Never predict a merge or invent a hash. Use Git history for the commit containing the handoff and record confirmed references at the next update.

| Record | What the next agent needs |
| --- | --- |
| [Current state](../../project-state/current-state.md) | Verified baseline, phase, published versus local work and risks |
| [Project checkpoint](../../project-state/project.json) | Machine-readable development pilot. Identify the verified base, scoped assignment, checks, references and next action. Git versions this file. It cannot certify its own merge. |
| [Active task](../../project-state/active-task.md) | Goal, scope, acceptance criteria, remaining work and approval boundary |
| [Next steps](../../project-state/next-steps.md) | Exact next action, responsible party and prerequisites |
| [Decision register](../../project-state/decisions-log.md) | Important decisions and rationale, assumptions and their limits, unresolved questions and reviewed replacements |
| [Session log](../../project-state/session-log.md) | Date, agent, outcomes, journal reference, commits, checks and results, blockers and next action |
| [Change journal](../../project-state/change-journal.md) | Files changed, intent, impact and known commit or PR references |

For a blocked action, record the missing decision and safe work completed. If publication fails, record the branch, last local commit and retry step. A different machine cannot recover unpushed edits from GitHub.

### Match project records to this repository

Use [product](../product/product-vision.md) and [requirements](../requirements/requirements.md) for intent, [architecture](../architecture/architecture.md), ADRs, [models](../data-model/domain-model.md) and feature API guides for design, [plans](../plans/roadmap.md) and the task claim for execution, and the six state records plus Git for history. Retain the existing paths. Other projects may use equivalent evidence without copying this tree.

When interrupted, record the base, responsible worker, changed paths, pending checks, exact next step and retained local work before yielding if authorized. At return, verify scope and acceptance evidence at the actual head. Record unresolved disagreements. The shared writer reconciles the checkpoint and narrative state in the same change. A later merge or superseding assignment takes precedence over an older snapshot.

## Verify the handoff

A fresh agent should be able to identify the relevant branch, reproduce the checks, distinguish assumptions from approvals and resume without a transcript. Cite paths and PR links in the concise owner report.
