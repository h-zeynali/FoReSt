# Next steps for the incoming agent

## Establish the baseline

1. Read [AGENTS.md](../AGENTS.md), [README](../README.md), [current state](current-state.md) and [project.json](project.json). Check `git status -sb`, run `git fetch origin` and inspect `git log -5 --oneline origin/main`. The verified handoff baseline is 77c6238. Use the latest verified main as the base for future work.
2. Check open PRs and ownership before editing shared paths. [Draft #33](https://github.com/h-zeynali/FoReSt/pull/33) records the historical P5 handoff at 2e83d7b and overlaps current project-state files. [Issue #28](https://github.com/h-zeynali/FoReSt/issues/28) records an earlier coordination plan. Recheck both before treating them as current assignments.
3. From the repository root, run `uv sync --locked`, `pnpm install --frozen-lockfile` and `pnpm build` as needed. On Windows with Chrome installed, set `$env:FOREST_BROWSER = 'chrome'` and run `uv run --locked pytest tests/test_handoff_return_decisions.py tests/test_handoff_return_review.py -q`. See [full checks](../docs/quick-capture.md#automated-checks) and [the manual walkthrough](../docs/handoff-return-decisions.md#manual-check). Use synthetic data for manual tests.

## Proposed next scope

Wait for the owner's assignment before implementing the application of approved AC-33 changes. Read [the current decision contract](../docs/handoff-return-decisions.md#decision-contract), [return review](../docs/handoff-return-review.md#contract-and-limits) and [execution-state decisions](../docs/execution-state.md#local-api-and-decisions). The next design should specify a separate application operation for an approved Next step or Blocker proposal. Recheck identity, scope, source access, the receipt and live P4 revision. Define how to record and replay the effect once. Keep application, outcome acceptance, knowledge writes and external delivery separate.
