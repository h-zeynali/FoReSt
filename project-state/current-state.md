# Current state

Verified origin/main at 35f8447 with [PR #27](https://github.com/h-zeynali/FoReSt/pull/27) merged and [CI](https://github.com/h-zeynali/FoReSt/actions/runs/53198449530) passing. Main includes [P2](https://github.com/h-zeynali/FoReSt/pull/25), [offline handoff and review helpers](https://github.com/h-zeynali/FoReSt/pull/24) and [return previews](../docs/plans/handoff-returns.md). The helpers have no runtime integration. Reconcile newer reviews against the [development checkpoint](project.json).

| Roadmap | Working today | Still open |
| --- | --- | --- |
| 0–2 | Local web UI, Unicode inbox, knowledge revisions and versioned packs | Richer relationships, entity resolution and broader settings |
| 3–4 | Controlled Markdown and Obsidian reads, lifecycle, checkpoints and sessions | More formats, absence analysis and attention planning |
| 5–5a | Manual requests, scoped lexical selection, earlier exchanges, frozen copies and separately approved additions | Integrated sending needs separate scope. |
| 6–10 | Native capture classification, local tasks, capture links, [interruption decisions](../docs/activity-sessions.md#review-an-interruption) and confirmed activity priorities | [Project continuity](../docs/plans/roadmap.md#project-continuity), entity matching, broader retrieval, Azure DevOps, attention planning and optional sync |

Trusted single-user operation. Sensitive material including proposals remains local in plain text. No automatic AI calls.

P1 and [P2](../docs/projects.md#activity-scope) provide project identities, explicit task links and separate activity histories. Inbox, sources and task lists remain shared.

[P3](../docs/linked-knowledge.md) on feat/linked-knowledge adds a local graph over scoped knowledge, assigned tasks and manually entered records. Review the four views, pinned revisions and missing evidence handling before integration. Refresh the graph after changes elsewhere. Manual references are unverified. P4 remains pending.
