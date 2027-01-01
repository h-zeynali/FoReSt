# Offline return report review

Agent 2 owns [#26](https://github.com/h-zeynali/FoReSt/issues/26) on `feat/handoff-returns` from 4a64685, including [#24](https://github.com/h-zeynali/FoReSt/pull/24) and P2. Agent 1 retains P3, shared state and integration paths. This guide and the PR carry the handoff.

## Design

Implement the [return protocol](../workflows/project-handoff.md#return-or-interrupt-work) with provisional Python values, synthetic inputs and no side effects. This is partial [AC-33](../requirements/acceptance-criteria.md) coverage.

| Step | Review boundary |
| --- | --- |
| P6-B | Keep each worker's report, base, resulting revision, completed work, artifacts, tests, decisions, assumptions, documentation, blockers and next action attributable. A blocked worker may return no changes. |
| P6-C | Compare each proposed value with the worker's expected value and the current value. Separate knowledge from execution even when identifiers match. |
| P6-D | Flag stale bases, intervening edits, missing evidence, competing reports, existing values and repeated submissions. Reject ambiguous identities. |
| P6-E | Preview approve, reject and postpone independently per change. Unselected changes remain pending. A blocked approval produces no effect. |

Prefer exact supplied identifiers and a review of alternatives over last-writer-wins merging. A matching value alone cannot establish that a previous submission was accepted. The caller supplies finalized reports for replay detection. A real store, access rechecks, transaction boundaries, application of changes and durable decision history require separate integration approval.
