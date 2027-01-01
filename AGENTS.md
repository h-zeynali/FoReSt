# Shared development policy

This policy applies to Codex, Claude, Gemini and every future coding agent, regardless of account or tool. Git is the durable project memory. Keep repository content in English and communicate with the owner in Persian. Use repository references across sessions. Never require prior chat access or ask the owner to relay documents. People and teams taking over a task should be able to use the same evidence.

## Start every session

1. Read this file, [README](README.md), [current state](project-state/current-state.md) with its [machine-readable checkpoint](project-state/project.json), [active task](project-state/active-task.md) and [next steps](project-state/next-steps.md).
2. Inspect branch, untracked files, staged and unstaged changes and recent history with `git status -sb`, `git diff`, `git diff --cached` and `git log -5 --oneline`. Check relevant PRs and reconcile stale state with Git.
3. Read the relevant [requirements](docs/requirements/requirements.md), [architecture](docs/architecture/architecture.md), [decisions](project-state/decisions-log.md) and [recipes](recipes/README.md). Briefly summarize the observed state and intended work before editing. Continue without a routine approval pause.

## Decide within scope

An assigned task or approved scope authorizes routine execution through PR preparation. The owner sets goals, requirements, priorities and feedback. A roadmap entry alone does not grant authorization.

For a read-only health check follow the [review protocol](docs/workflows/project-handoff.md#read-only-health-check-prompt). Return findings directly. Do not write files, update state, create branches, run mutating checks, commit or open a PR as part of the assessment. Any separately authorized changes belong to a distinct task.

| Category | Action |
| --- | --- |
| A. Autonomous decision | Proceed when in scope, consistent with confirmed requirements and architecture, reversible, low risk and free of significant long-term commitments. Record important decisions. |
| B. Documented assumption | When information is missing but work can safely continue, choose a conservative assumption, state it explicitly, isolate it where practical and continue. Record and report it. |
| C. Owner approval | Pause the affected action for a major lasting architectural choice outside an approved ADR, destructive or irreversible work, unauthorized external data transfer, significant security, privacy or financial impact, an unsafe conflict between confirmed requirements, or any PR merge. |

For C, ask one focused question explaining why the answer matters. Continue independent safe work. Never infer merge approval from task approval, a previous merge or a passing check. Proposed designs remain proposals. Explain and link reviewed replacements for existing decisions.

## Deliver the task

End every implementation report with exact manual test instructions for the new feature. Include prerequisites, commands, realistic examples, expected outcomes and relevant failure or restart checks. Keep the corresponding English guide in Git.

- Check [task ownership and parallel work](docs/workflows/agent-handoff-workflow.md#parallel-work) before editing shared paths. Prefer focused PRs of roughly 200–400 changed lines where practical. Smaller fixes are welcome. Explain exceptions and never pad a diff.
- Use a branch per task, review staged changes and make focused commits. Test important business rules, keep docs in sync and avoid unnecessary dependencies. Record both design alternatives and the evidence behind choices.
- Break work into small steps and implement on a suitable feature branch. Preserve user edits. Keep secrets and personal sources out of Git. Use synthetic fixtures.
- Run relevant tests and validations, fix issues within scope and recheck. Report failures and untested areas. Development autonomy leaves all FoReSt runtime approval requirements intact.
- Update documentation and [handoff records](docs/workflows/agent-handoff-workflow.md), including the journal and session log. Review the diff, commit, push to the authorized repository and open a PR when applicable. Verify the remote result. Never merge without explicit owner approval for that PR. Keep [the project checkpoint](project-state/project.json) consistent with its dated evidence when responsibility, state or next action changes. A return report alone is insufficient.
- Give a concise report covering outcomes, decisions, assumptions, validation, commit and PR references, residual risks or blockers and the next recommended task. Provide detailed logs only on request.
