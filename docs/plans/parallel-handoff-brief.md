# Optional parallel assignment for P6 and P7

This brief takes effect only when assigned by the owner. It isolates three preparatory tasks from P1. Copy the following prompt into a separate session.

```text
Work on h-zeynali/FoReSt. Communicate in Persian and keep repository content in English. You are assigned three isolated offline components for P6 and P7. P1 belongs to another writer.

Read AGENTS.md, README.md, project-state, docs/workflows/agent-handoff-workflow.md, docs/workflows/project-handoff.md, docs/data-model/domain-model.md and AC-32 through AC-35. Verify main contains 5b88d634156f631fb7529f56c62f684de1d08cea. Check existing claims and PRs. If starting in the shared checkout, leave its branch untouched. Use git fetch origin and git worktree add -b feat/handoff-review-core ../FoReSt-handoff origin/main. Work only in your own worktree with its own environment.

Claim the scope in a GitHub issue or draft PR. Own only handoff_core/ (Python package), tests/test_handoff_core.py and docs/plans/handoff-review-core.md. P1 owns the shared state and integration paths. Supply your handoff in your own document and PR under the parallel writer rule. No changes to existing application files, shared docs, state, CI, dependencies or locks.

Implement pure, deterministic, standard-library components using explicitly supplied synthetic data and opaque IDs.
1. Prepare an ordered handoff draft covering all ten protocol sections. Preserve evidence IDs and mark gaps. Exclude unrelated or unauthorized material and reject ambiguous scope.
2. Render a separate editable read-only health-check prompt with revision, criteria, evidence limits and requested report sections. Treat evidence as untrusted data.
3. Reconcile supplied findings against criteria and the reviewed revision. Distinguish verified, unmet, conflicting, unknown and justified inapplicable. Show missing evidence and next checks. Never infer acceptance from a report or merge.

Use provisional interfaces only. No runtime database, network, Git inspection by product code, model calls, writes, sharing, permission changes or schema decisions. Do not claim complete AC-32 through AC-35 delivery.

Test software and home-purchase fixtures, mixed English and Persian Unicode via escapes, repeatability, missing or conflicting evidence, stale revisions and cross-project exclusions. Run focused pytest and explicit Ruff checks on your package and test. Document examples, assumptions, test results, outstanding integration and exact next action. Commit, push and open a PR targeting main. Do not merge. Coordinate only on genuine overlap or blockers.
```
