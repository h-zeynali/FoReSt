# Current state

Verified main and origin/main at 2e83d7b after [PR #32](https://github.com/h-zeynali/FoReSt/pull/32) merged. The tree matches ae9bf7b. See [main CI](https://github.com/h-zeynali/FoReSt/actions/runs/53217120897). Main includes [P2](https://github.com/h-zeynali/FoReSt/pull/25), [offline handoff and review helpers](https://github.com/h-zeynali/FoReSt/pull/24) and [return previews](../docs/plans/handoff-returns.md). The helpers have no runtime integration. Reconcile newer reviews against the [development checkpoint](project.json).

| Roadmap | Working today | Still open |
| --- | --- | --- |
| 0–2 | Local web UI, Unicode inbox, knowledge revisions and versioned packs | Richer relationships, entity resolution and broader settings |
| 3–4 | Controlled Markdown and Obsidian reads, lifecycle, checkpoints and sessions | More formats, absence analysis and attention planning |
| 5–5a | Manual requests, scoped lexical selection, earlier exchanges, frozen copies and separately approved additions | Integrated sending needs separate scope. |
| 6–10 | Native capture classification, local tasks, capture links, [interruption decisions](../docs/activity-sessions.md#review-an-interruption) and confirmed activity priorities | [Project continuity](../docs/plans/roadmap.md#project-continuity), entity matching, broader retrieval, Azure DevOps, attention planning and optional sync |

Trusted single-user operation. Sensitive material including proposals remains local in plain text. No automatic AI calls.

P1 and [P2](../docs/projects.md#activity-scope) provide project identities, explicit task links and separate activity histories. Inbox, sources and task lists remain shared.

[P3](../docs/linked-knowledge.md) provides the integrated local graph and dated references. [P4](../docs/execution-state.md) adds integrated assignments, prerequisites, per-criterion evidence and separate owner acceptance. [P7](../docs/readiness-assessment.md) prepares and compares a manual review. [P5](../docs/dashboard.md) adds portfolio counts, focus, deadlines and evidence drill-down. Runtime handoff delivery remains pending. The [agent transition](active-task.md) and [next steps](next-steps.md) identify where to resume.
