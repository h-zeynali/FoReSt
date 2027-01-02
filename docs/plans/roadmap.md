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
| 6a. [Project continuity](#project-continuity) | Extend phases 2–6 with stable project identity, scoped execution, evidence, handoffs and portfolio views. | PRJ-01 through PRJ-06, AC-27 through AC-35. |
| 7. Retrieval improvements | Start with the [retrieval evaluation](../retrieval-evaluation.md) and the [local document baseline](../local-document-retrieval-evaluation.md). [Direct Markdown and TXT search](../local-document-search.md) uses approved checkpoints and includes a manual Everything template. Use the [bilingual lexical baseline](../lexical-retrieval-baseline.md) and [offline E5 Small evaluation](../semantic-retrieval-evaluation.md) to compare retrieval. Both paths qualify for the [Stage 5 offline RRF evaluation](stage-5-hybrid-handoff.md), assigned to Agent 1. | AC-07, AC-16, AC-20: compare evidence coverage and false matches with the [pilot](../product/fpga-pilot.md) and multilingual cases before indexing. |
| 8. Professional work | Validate Azure DevOps Server 2022 access, project and team metadata, read-only incremental sync, links and enrichment. | AC-14: stable source identities, no external writes. |
| 9. Attention and recovery | Add goals, explainable prioritization, deadlines, personal views, cross-project changes and absence recovery. | AC-05, AC-18: explain re-entry while respecting confirmed priorities. |
| 10. Extensions | Evaluate additional channels, providers, local models, advanced extraction, secure device sync and team evidence views individually. | AC-10, AC-11, AC-20: verify explicit transmission, independent change approval and evidence review. Define sync conflict tests before adoption. |

## Delivery history

PR-000 was documentation only. [PR-001](https://github.com/h-zeynali/FoReSt/pull/3) established the technical baseline. GitHub numbers and historical delivery labels are separate. See [the decision register](../../project-state/decisions-log.md) for the later stack approval.

[Sessions](../activity-sessions.md) shipped in [#10](https://github.com/h-zeynali/FoReSt/pull/10) and the [manual desk](../manual-ai-desk.md) in [#11](https://github.com/h-zeynali/FoReSt/pull/11). The desk covers AC-09. [Review additions](../manual-ai-desk.md#review-an-addition) exercises AC-11 with separate decisions on proposals and open questions. [Response review](https://github.com/h-zeynali/FoReSt/pull/17) is merged. Phase 6 starts with [editable capture classification](../quick-capture.md#interpret-a-capture) (AC-02 and AC-03). [Local tasks and many-to-many capture links](../tasks.md) cover AC-04. [Interruption review](../activity-sessions.md#review-an-interruption) covers AC-05 with separate priority, scheduling and switch decisions. [Local person and topic matching](../entity-matching.md) supports reviewed capture links and leaves same-name candidates distinct. Alias resolution, imported-source matching and wider entity retrieval remain open.

Phase 5a [A–D](../context-selection.md) shipped in [#14](https://github.com/h-zeynali/FoReSt/pull/14) and [#16](https://github.com/h-zeynali/FoReSt/pull/16). The [evaluation baseline](../retrieval-evaluation.md) compares text ranking and confirmed-link retrieval within one pack. [Pack discovery](../context-selection.md#find-packs-by-confirmed-link) starts from a confirmed link, and [cross-activity selection](../context-selection.md#retrieve-across-activities) extends the same reviewed links across explicitly chosen saved versions in one scope. The [local document evaluation](../local-document-retrieval-evaluation.md) measures post-import retrieval. Direct discovery covers lexical matching in selected Markdown and TXT checkpoints, including Markdown in Obsidian vaults. Broader document retrieval remains planned.

Build basic search, approval, history, privacy and multilingual checks alongside each dependent capability. Phase 6 expands approval UX. It cannot postpone controls needed in phases 2–5. Integrated providers may follow reliable manual history and separate approval testing.

**CONFIRMED** — PR-002 uses the approved web runtime and SQLite. Reorder later phases based on evidence from real recovery tasks. **DEFERRED** — desktop clients, external work-item writes and unattended infrastructure.

**Coverage limits** — The manual desk accepts only proposals and questions. [Response review tests](../../tests/test_response_review.py) verify that a fact is blocked at submission and a pending proposal can be rejected. This is narrower than the full AC-11 scenario. AC-10 integrated sending, AC-14 professional sync and AC-18 absence analysis remain open. A passing build cannot establish every acceptance scenario.

## Project continuity

**PROPOSED** reviewable PRs within the existing roadmap. P1–P7 are planning labels. GitHub assigns review numbers. The [foundation](pr-000-proposal.md) and [PR-001](technical-baseline.md) are historical. The new direction does not restart them or replace phases 7–10.

| Slice | Build on existing work | Scope and exit checks |
| --- | --- | --- |
| P1. Project registry and picker | PR-002 capture [#6](https://github.com/h-zeynali/FoReSt/pull/6), AC-04 [#19](https://github.com/h-zeynali/FoReSt/pull/19) | PRJ-01. Create, list, rename, select and persist unique projects from task review and navigation. AC-27 for these surfaces. Test collision, retry, RTL, restart, cancellation and raw capture. No automatic migration. |
| P2. Project scope | P1, PR-003 [#7](https://github.com/h-zeynali/FoReSt/pull/7), PR-006 #10 and AC-05 [#20](https://github.com/h-zeynali/FoReSt/pull/20) | PRJ-01. Extend picker and explicit mappings to context, activities, priorities, sessions and requests. Complete AC-27 and AC-28 with same-name isolation and immutable history. |
| P3. Linked knowledge | P2, PR-004 [#8](https://github.com/h-zeynali/FoReSt/pull/8), PR-005 [#9](https://github.com/h-zeynali/FoReSt/pull/9) | PRJ-02. Link requirements, decisions, deliverables and outcome evidence. Resolve dated references in four views. AC-29. |
| P4. Execution state | P3, task history and capture interpretation [#18](https://github.com/h-zeynali/FoReSt/pull/18) | PRJ-02 and PRJ-03. Record scoped assignments, dependencies, criteria, revisioned state and distinct acceptance evidence. AC-30 and the evidence portion of AC-31. |
| P5. Portfolio and dashboard | P4 and existing Sessions | PRJ-04. Show simultaneous projects, current and pending work, status evidence, stale data and next actions. AC-30 and AC-31. |
| P6. Handoff | P4, PR-007 #11, selection #14 and #16, response review #17 | PRJ-05. Generate a scoped handoff, review returns, handle competing updates. Test human-only and manual AI paths. AC-32 and AC-33. Connect the dashboard action after P5. |
| P7. Health and readiness | P6 and approved criteria | PRJ-06. Prepare a read-only review and reconcile findings. AC-34 and AC-35. Exercise FoReSt itself and a personal project without Git. |

**P1 implementation** — [Registry walkthrough](../projects.md) covers navigation and task review. Compare current names by normalized whitespace, Unicode NFC and case folding. Preserve originals. [P2](../projects.md#activity-scope) covers explicit activity mapping and isolation. [P3](../linked-knowledge.md) covers AC-29 with a local four-view graph. [P4](../execution-state.md) covers assignment and evidence checks in AC-30 and AC-31. [P7](../readiness-assessment.md) prepares and compares a manual review from P4. [P5](../dashboard.md) shows portfolio counts, focused activity and dated drill-downs. [P6 handoff delivery](../handoff-delivery.md) covers an approved snapshot and manual copying for a single task. [Worker returns](../handoff-return-review.md) records AC-33 reports and compares proposed execution fields. [Per-change decisions](../handoff-return-decisions.md) are recorded independently. A [separate confirmation](../handoff-return-decisions.md#apply-an-approved-proposal) applies a current, cited Next step or Blocker proposal once. Knowledge changes and stale-base reconciliation beyond a fresh handoff remain open. Keep existing task matching on the backlog. An [optional parallel brief](parallel-handoff-brief.md) isolates preparatory P6–P7 work from integration and grants no authorization by itself.

## Last priority text PDF

**DEFERRED** — Keep this item after all other future features, including new backlog entries. Revisit only when the owner changes its priority or the rest of the backlog is complete.

1. Add an opt-in reader for PDFs with embedded text to the [format catalog](../architecture/source-integration.md#local-document-readers). Define extraction limits and page references first.
2. Reuse the [approved source search and preview](../local-document-search.md). Show the page and matching passage. Verify access and the file fingerprint on preview.
3. Test English and Persian text, page accuracy, changed files and revoked access. Identify image-only pages as unavailable for text search. OCR requires separate scope.
