# Capability roadmap

**CONFIRMED** — [PR-000](https://github.com/h-zeynali/FoReSt/pull/1) established the foundation. The first client is [web-based](../architecture/decisions/ADR-005-web-delivery.md). Keep core workflows local. Enforce explicit approvals from the first operation that requires them.

**SUPERSEDED** — The previous source-first PR sequence and desktop preview are replaced by the proposed capture-first sequence. **PROPOSED** — Prioritize a small useful loop: record a request, retrieve the original, connect evidence and resume work. These are dependency-aware priorities, not release dates or implementation authorization.

| Phase | Deliverable and dependency | Exit evidence from [acceptance scenarios](../requirements/acceptance-criteria.md) |
| --- | --- | --- |
| 0. Foundation | PR-000 complete. Keep agent instructions and handoff current. | AC-17: another agent can resume using Git. |
| 1. Web application and capture | After [technical review](https://github.com/h-zeynali/FoReSt/pull/3), build a minimal dashboard, Quick Capture, durable inbox, basic history and settings. | AC-01, AC-02, AC-19: recover exact input after offline restart and handle a failed save. |
| 2. Context core | Use captures as initial evidence. Add entities, relationships, provenance, decisions, events, questions, controlled deterministic builds and pack history. | AC-07, AC-08: open a referenced pack, compare versions and preserve gaps. |
| 3. Local and Obsidian sources | Add registry, selected folders, Markdown reading, checkpoint comparison and scoped refresh proposals. | AC-12, AC-13: inspect approved changes without altering the vault. |
| 4. Context viewer and sessions | Show versions and differences, active objective, stopping point, history and Resume Packets. | AC-06: switch and return to the exact next action. |
| 5. AI Request Desk | Review a pack, edit a prompt, copy manually, capture the pasted answer and review proposed changes. | AC-09, AC-11: retain the request pair without implicit changes. |
| 5a. [Context Selection & Assembly](context-selection-assembly.md) | Owner approved A–D. Follow the [walkthrough](../context-selection.md). Rank evidence within one saved version, review source ranges and checkpoint fields, then freeze approved material. | AC-21 to AC-26, including explicit earlier exchange excerpts. |
| 6. Capture interpretation | Extend existing approvals to classification, entity matches, task proposals and switch evaluation. Begin without AI. | AC-03 to AC-06: finish [UC-08](../workflows/quick-capture-workflow.md) without displacing A automatically. |
| 7. Retrieval improvements | Evaluate relationship and text search, optional Everything, then optional local embeddings and hybrid ranking against known cases. | AC-07, AC-16, AC-20: compare evidence coverage and false matches with the [pilot](../product/fpga-pilot.md) and multilingual cases before indexing. |
| 8. Professional work | Validate Azure DevOps Server 2022 access, project and team metadata, read-only incremental sync, links and enrichment. | AC-14: stable source identities, no external writes. |
| 9. Attention and recovery | Add goals, explainable prioritization, deadlines, personal views, cross-project changes and absence recovery. | AC-05, AC-18: explain re-entry while respecting confirmed priorities. |
| 10. Extensions | Evaluate additional channels, providers, local models, advanced extraction, secure device sync and team evidence views individually. | AC-10, AC-11, AC-20: verify explicit transmission, independent change approval and evidence review. Define sync conflict tests before adoption. |

## Next owner review

[Sessions](../activity-sessions.md) shipped in [#10](https://github.com/h-zeynali/FoReSt/pull/10) and the [manual desk](../manual-ai-desk.md) in [#11](https://github.com/h-zeynali/FoReSt/pull/11). The desk covers AC-09. [Review additions](../manual-ai-desk.md#review-an-addition) exercises AC-11 with separate decisions on proposals and open questions. [Response review](https://github.com/h-zeynali/FoReSt/pull/17) is merged. Phase 6 starts with [editable capture classification](../quick-capture.md#interpret-a-capture) (AC-02 and AC-03). [Local tasks and many-to-many capture links](../tasks.md) cover AC-04. [Interruption review](../activity-sessions.md#review-an-interruption) covers AC-05 with separate priority, scheduling and switch decisions. Entity matching remains open.

Phase 5a [A–D](../context-selection.md) shipped in [#14](https://github.com/h-zeynali/FoReSt/pull/14) and [#16](https://github.com/h-zeynali/FoReSt/pull/16). This lexical baseline uses existing records. Phase 7 still covers broader retrieval and evaluation.

Build basic search, approval, history, privacy and multilingual checks alongside each dependent capability. Phase 6 expands approval UX. It cannot postpone controls needed in phases 2–5. Integrated providers may follow reliable manual history and separate approval testing.

**CONFIRMED** — PR-002 uses the approved web runtime and SQLite. Reorder later phases based on evidence from real recovery tasks. **DEFERRED** — desktop clients, external work-item writes and unattended infrastructure.
