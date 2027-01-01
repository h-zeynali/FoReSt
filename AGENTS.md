# Shared instructions for coding agents

GitHub is the durable record of code, design, decisions and project state. A chat may contain new owner instructions. Record approved changes in the repository so the next agent can work without that chat. Keep repository content in English and communicate with the owner in Persian.

## Start every session

1. Read this file, then [README](README.md).
2. Read [current state](project-state/current-state.md), [active task](project-state/active-task.md) and [next steps](project-state/next-steps.md), in order.
3. Inspect the branch, working tree, untracked files and recent commits with `git status -sb`, `git diff`, `git diff --cached` and `git log -5 --oneline`.
4. Read the relevant requirements, decisions and recipes. Summarize the observed state and proposed task to the owner before editing.

## Work within approval

- Keep changes small and on the agreed feature branch. Preserve user edits. Resolve conflicts in scope or decisions with the owner before overwriting anything.
- Treat confirmed requirements as constraints. Proposed designs and open questions confer no permission to implement. Record significant decisions and explain any reviewed replacement with a link to its predecessor.
- Keep secrets, private source material and runtime data out of Git. Use synthetic examples.
- Check affected documentation and run relevant tests for code. Report omissions and failures.
- PR-000 is documentation only. Wait for explicit owner approval before committing its documentation or opening a PR. Implementation requires approved foundations and a separately agreed task. Never merge without explicit owner approval.

## End every session

Follow the [handoff checklist](docs/workflows/agent-handoff-workflow.md). Leave an exact next action, even when blocked. Distinguish local edits, commits, pushes and merged work.
