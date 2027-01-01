# Next steps

## Resume from main

1. Read [AGENTS.md](../AGENTS.md), the [verified checkpoint](project.json) and any open PRs and claims. In the primary checkout run `git status -sb`, `git fetch origin` and `git log -5 --oneline origin/main`. The P5 handoff was verified at 2e83d7b after #32. Use the latest verified main as the base for new work. Follow the [parallel-work policy](../docs/workflows/agent-handoff-workflow.md#parallel-work).
2. Confirm the new scope with the owner. At handoff no P6 or P7 integration work was under development. The [historical coordination notice](https://github.com/h-zeynali/FoReSt/issues/28) predates the new assignment. The P5 handoff branch records these notes separately from main.

## Proposed first P6 slice

Design the scoped handoff preview and approval contract for [AC-32](../docs/requirements/acceptance-criteria.md#proposed-project-continuity-checks). Start from the dashboard's selected project and task. Use explicit evidence selection, the current P3 and P4 revisions, and the ten sections of the [handoff protocol](../docs/workflows/project-handoff.md#start-a-session). Show exactly what a worker would receive, visible omissions and unavailable references. Test a software project and a personal project, cross-project evidence exclusion, changed scope and evidence revocation. Keep preview read-only.

Use these existing components as authoritative inputs.

| Area | Entry point |
| --- | --- |
| Identity and evidence | [Project scope](../docs/projects.md#activity-scope) and [P3 linked knowledge](../docs/linked-knowledge.md) |
| Execution and acceptance | [P4 local API](../docs/execution-state.md#local-api-and-decisions) |
| Dashboard entry | [P5 project selection and read model](../docs/dashboard.md#read-model) |
| P6 draft and return algorithms | [Offline handoff core](../docs/plans/handoff-review-core.md) and [offline return comparison](../docs/plans/handoff-returns.md) |
| Readiness review | [P7 local contract](../docs/readiness-assessment.md#local-contract) |

## Follow-on integration

- After the preview contract is reviewed, propose approved local snapshot storage, access rechecks and manual delivery. A task assignment does not authorize distribution or give the worker access.
- For AC-33, design durable attributed returns and explicit comparison against the live P4 base. Recheck permissions and conflicts before applying any individually approved changes. Preserve replay protection. Review persistence and write boundaries before enabling effects.
- Connect P7 to an approved P6 snapshot once that contract exists. Keep readiness advisory and acceptance under the P4 owner's explicit decision. Each follow-on needs its own approved scope.
