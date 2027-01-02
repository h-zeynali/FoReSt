# Change journal

## Bootstrap: ee6de5a

Created only `README.md` on main to establish the common base.

## PR-000: Foundation and agent handoff

- Expanded `README.md` and added `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` and `.gitignore` for navigation and shared working rules.
- Added `docs/requirements/requirements.md`, `docs/architecture/{architecture,component-design}.md`, four [decision records](decisions-log.md) and `docs/data-model/context-model.md` for product and design review.
- Added `docs/workflows/{ai-request,context-refresh,agent-handoff}-workflow.md` and `docs/plans/{pr-000-proposal,roadmap,sprint-001}.md` for operational boundaries and sequencing.
- Added the [six handoff records](../docs/workflows/agent-handoff-workflow.md) under `project-state/` and `recipes/README.md` for agent continuity.

No executable behavior or dependency changes.

## Shared development workflow

After PR #1 merged at `9ffe62f`, updated `AGENTS.md`, `docs/workflows/agent-handoff-workflow.md` and all six project-state records. Replaced the completed PR-000 publication gate with shared decision rules and a repeatable handoff. Claude and Gemini already delegate to AGENTS.md.

## PR-001: Technical baseline

In #3 (`3f884bf`), updated `docs/plans/sprint-001.md` and added `docs/plans/technical-baseline.md`. Compared delivery and persistence options and separated initial shell checks from the later recovery scenario. Handoff records stay in #2 to avoid concurrent edits.

## Web direction and product consolidation

- #2, `docs/autonomous-agent-workflow`, `895a350` and subsequent state updates: AGENTS, handoff and project-state records coordinate separate writers, reviews and unresolved choices.
- #3, `docs/technical-baseline`, `5ef2b48`: [web comparison](https://github.com/h-zeynali/FoReSt/blob/5ef2b48f79b90676cc5b725b134222c70a22864d/docs/plans/technical-baseline.md) and Sprint 001 supersede the desktop preview. The first proposed slice requires durable capture.
- #4, `docs/product-knowledge`, `ad2b5d0`: README, product cases, historical pilot, requirements, acceptance scenarios, architecture and ADRs, domain and context models, user workflows and [roadmap](https://github.com/h-zeynali/FoReSt/blob/ad2b5d09b49c292376c602fc006105c97b4d6ba4/docs/plans/roadmap.md). Use `git show --stat ad2b5d0` for the 22-file inventory.

## Integration and stack review

Merged [#2](https://github.com/h-zeynali/FoReSt/pull/2) at `c0459d2`, [#3](https://github.com/h-zeynali/FoReSt/pull/3) at `a52294e` and [#4](https://github.com/h-zeynali/FoReSt/pull/4) at `a0129c5`. Updated README, the technical baseline and six state records on `docs/pr-002-stack-review` to replace pre-merge instructions and record the proposed stack. No application changes.

## PR-002: Quick Capture

79c2010 adds forest.py, web assets and entry point, dependency manifests and locks, CI and tests. The feature exceeds the usual size preference to keep storage, UI, failure handling and restart coverage reviewable together. The documentation commit updates README, AGENTS, planning records, the manual test guide and all six state files. Check git diff --stat main...feat/quick-capture for the full inventory.

## PR-003: Knowledge and Context Core

- ab5fe0e: knowledge.py, forest.py, tests/test_knowledge.py and CI. Transactional knowledge history, approved pack builds and regression checks.
- f936fad: web/context.tsx, web/context.css, web/main.tsx and tests/test_browser.py. Review, provenance and version comparison. The larger UI diff keeps a complete testable workflow together, including formatting the original capture view inside navigation.
- Documentation: README, both feature guides and six state records.

## PR-004: Source Registry

- b3b8fe9: sources.py, forest.py, CI and tests/test_sources.py. Registry, scan decisions, file checkpoints, controlled preview and excerpt import.
- c13eb59: web/sources.tsx, web/sources.css, main and context views, tests/test_browser.py. Read-only workflow and provenance. The two commits keep API and UI review separate while testing the complete path.
- Documentation: README, local setup, source guide and shared state records.

## PR-004 verification

Added .gitattributes to keep formatted web inputs at LF on checkout, including Windows with core.autocrlf enabled. Updated verification records. No application behavior changes.

## PR-005 | Source lifecycle

- 3fcc35b: sources.py and tests/test_sources.py cover access state, old registry compatibility, checkpoint invalidation and verified move links.
- ec4bfa6: web/sources.tsx, sources.css, main.tsx, context.tsx and tests/test_browser.py cover action review, evidence labels and browser validation.
- README, source and test guides, project-state records. The PR exceeds the usual size target to deliver access enforcement and browser controls together, split into independently reviewable commits.

## PR-006 | Activity Sessions and Resume Packets

- eff0349: sessions.py, forest.py, .github/workflows/checks.yml. Append-only local session history, activity validation and CI coverage.
- fda0dfd: web/main.tsx, web/sessions.tsx, web/sessions.css and tests/test_sessions.py. Active work, evidence history, pause and recovery UI and integration tests.
- README, docs/activity-sessions.md, docs/quick-capture.md and project-state. The diff exceeds the usual size target to exercise the API and browser together across restarts. Review persistence and UI separately.

## PR-007 and Context Selection & Assembly planning

- [#10](https://github.com/h-zeynali/FoReSt/pull/10) merged at 2792c17. [#11](https://github.com/h-zeynali/FoReSt/pull/11) merged at dc5e42d. 5c99ae8 added the manual request API and tests, 92f330b added the desk, browser coverage and guide, a2b01b0 wired the app and 6d675a5 synchronized Sessions.
- f146f0d on docs/context-selection-assembly records the [plan](../docs/plans/context-selection-assembly.md), AC-21 to AC-26 and task ownership. The documentation follow-up reconciles README, roadmap, product examples, requirements, architecture, data models, workflows, guides and handoff. Runtime work awaits owner approval.

## Context Selection & Assembly A–C

Base b1b8619, [claim #13](https://github.com/h-zeynali/FoReSt/issues/13), feat/context-selection-assembly.

- 3995911 adds deterministic selection and multilingual ordering tests.
- 20a0103 adds assembly.py, a read-only preview in ai_desk.py, budget and reference checks, test coverage and CI scope.
- c1fbd50 adds transactional snapshot persistence, revalidation, legacy replay and stale access tests.
- 35005af integrates review in web/ai-desk.tsx, context-review.tsx and CSS, shares desk-api.ts and covers the RTL browser path.
- Guides and project-state record the approved scope and [verification steps](../docs/context-selection.md). The combined PR exceeds the usual size target to deliver a single testable manual workflow. Review the independent ranking, preview, approval and browser commits in order.

## 2027-01-01 | Earlier exchanges

Merged [#14](https://github.com/h-zeynali/FoReSt/pull/14) at a33a17f. [Claim #15](https://github.com/h-zeynali/FoReSt/issues/15) tracks feat/prior-exchanges from that base.

- ec1ca44 adds scoped quotation resolution and approval checks in assembly.py and ai_desk.py with tests/test_exchanges.py.
- cb80f03 adds web/prior-exchanges.tsx, integrates the review, history and desk types, and tests the RTL browser path in tests/test_exchanges_browser.py.
- The guide, plan, acceptance checks and handoff describe selection and disclosure. The PR exceeds the usual size target to keep the API, consent UI and regression tests together for end-to-end review.

## Response review

- Reviewed #16 at 0382a75 including ec1ca44 and cb80f03. The main merge was 0611014.
- 614f373: ai_desk.py and assembly.py add immutable proposals, final decisions and unverified evidence labels.
- bc9517c: web/response-review.tsx, ai-desk UI and CSS, desk types, prior exchange offsets, main, context, context-review and source labels. tests/test_response_review.py covers isolation, restart, rollback, quotation and RTL. The cross-view evidence checks and browser tests extend the usual diff target.
- README, manual desk and setup guides, roadmap and project-state record the walkthrough and remaining scope.

## Capture Interpretation

- eeae9f5: interpretations.py, forest.py and CI add guarded, append-only classification records.
- c71eba1: web/interpretation.tsx and CSS, main.tsx and en.ts add explicit review and remove an incorrect idle message during active sessions.
- 4a62632: tests/test_interpretations.py covers decision conflicts, retries, original preservation and mixed-direction browser workflows.
- README, quick capture guide, workflow, roadmap and project-state handoff. This exceeds the usual size target to cover the full approval path across storage and UI with restart tests. Review each layer independently.

## AC-04 | Tasks and commitments

- 8246bd6: tasks.py, forest.py and CI cover task events, approval retries and link integrity.
- c148166: web/tasks.tsx, web/tasks.css and web/main.tsx add draft review, task filters, bidirectional navigation and history.
- d96ed97: tests/test_tasks.py exercises the API and RTL browser workflow, including rollback and a lost response.
- README, docs/tasks.md, setup, workflow, roadmap and project-state record the walkthrough and limits. The diff exceeds the usual size target to test both sides of the link together with approval and revision controls. Review API, UI and tests by commit.

## AC-05 | Activity switching and interruptions

- b3cac55: interruptions.py, sessions.py, forest.py and CI add review, independent priority history, approval retries and atomic switching.
- a3b61da: web/interruptions.tsx, sessions.tsx, sessions.css, main.tsx and tasks.tsx add comparison, scheduling and return plans.
- 85c4c74: tests/test_interruptions.py checks refusal, priority protection, stale state, rollback, version pins and RTL return.
- README, session and task guides, setup checks, workflow, roadmap and project-state record the boundaries and walkthrough. The combined change exceeds the usual review target to exercise both sides of the transactional switch through the UI. Review by commit.

## PK-DOCS | Project Knowledge and Agent Independence

- 480b6b0 updates README, product vision, the Project Knowledge Hub, requirements, acceptance checks and current task limitations. UC-09 through UC-11 map to PRJ-01 through PRJ-06 and AC-27 through AC-35.
- 3a6b4b6 updates architecture, components, source boundaries, ADRs, models, workflows and plans. ADR-006 and P1–P7 are proposals.
- The handoff commit updates AGENTS.md, the development handoff workflow and project-state, including a Git-versioned project.json pilot. No application code, schema, dependencies or historical PR numbering changed.

## P1 | Project registry

- b6c7533 adds projects.py, task references and validation, server routing and CI checks.
- 8131582 adds web/projects.tsx and projects.css and connects the picker to tasks.tsx.
- 42e279d adds tests/test_projects.py covering API, concurrency, retries, history and RTL.
- Guides, roadmap, optional parallel assignment, component boundaries and shared state document AC-27 coverage. Review by commit. The change exceeds the usual size target to test both task and navigation workflows against the same registry.

## P2 | Identity mapping

- 8f70db2 adds scope.py, server routing, CI and project checks in knowledge, assembly, AI desk, sessions and interruptions.
- 620293c adds the shared scope control and mapping review to web navigation, tasks and affected API clients.
- f1eaf64 covers API isolation, history preservation, refusal and RTL in tests/test_scope.py.
- Guides, roadmap, acceptance coverage and shared state document AC-27 and AC-28. Review by commit. The change spans the same identity boundary across APIs and browser history, exceeding the normal size target.

## P3 | Linked knowledge

- Verified #25 (df74dda), #24 (4a64685) and #27 (35f8447) in main. Only P3 under [#28](https://github.com/h-zeynali/FoReSt/issues/28) is in this assignment.
- 86c1010 adds linked_knowledge.py, forest.py routing, API regressions and CI coverage.
- da87c25 adds the web views and navigation, styling and a mobile RTL browser scenario with a server restart.
- [User guide](../docs/linked-knowledge.md), project and setup guides, roadmap, product boundary, acceptance notes and shared checkpoint describe the same AC-29 flow. Review by commit. The end-to-end feature spans storage, a browser editor and regression tests beyond the usual line target.

## P4 | Execution state

- Merged approved [#29](https://github.com/h-zeynali/FoReSt/pull/29) at cb8e9a4. Verified local main, origin/main and the approved 7b88d86 tree.
- 7031e63 adds execution_state.py, routing in forest.py, CI checks and API regressions. Reuses the authorized project graph and existing task history.
- 752af32 adds the execution state UI, navigation, RTL browser coverage, concurrent writer and changed-task checks.
- [User guide](../docs/execution-state.md), linked product and test guides, roadmap, acceptance coverage and the shared checkpoint document AC-30 and the evidence portion of AC-31. The end-to-end API, browser workflow and regression tests exceed the normal line target. Review by commit.

## P7 | Readiness assessment

- Merged approved [#30](https://github.com/h-zeynali/FoReSt/pull/30) at 14574ba. Verified main, origin/main and the approved b5402ec tree.
- aaa7114 adds the scoped adapter, read-only routes, reused P3/P4 snapshot, CI checks and regressions.
- ea59f4e adds the manual browser workflow and RTL test. The complete API and browser flow exceed the normal line target. Review by commit.
- [User guide](../docs/readiness-assessment.md), [update instructions](../docs/quick-capture.md#update-the-web-interface-after-pulling), roadmap, acceptance coverage and shared checkpoint document AC-34 and AC-35.

## P5 | Project dashboard

- Merged approved [#31](https://github.com/h-zeynali/FoReSt/pull/31) at 7a103dd. Verified main, origin/main and the approved 19754be tree.
- 4697108 adds the local portfolio API, scope-aware dated drill-down, focused session, deadlines and regression tests.
- 06173a1 adds the dashboard UI, shared scope navigation and browser tests for mixed-script review, evidence updates and session isolation.
- The [walkthrough](../docs/dashboard.md), roadmap, requirements and shared checkpoint describe the two-project and source-gap scenarios. The browser workflow and regressions exceed the usual line target. Review the API, UI and documentation commits individually.

## P5 integration and agent transition

- Merged approved [#32](https://github.com/h-zeynali/FoReSt/pull/32) at 2e83d7b and verified local main, origin/main and the approved ae9bf7b tree.
- The P5 handoff proposed a scoped P6 preview. The later P6 reviews implement that proposal. Historical local worktrees were clean and already in the merged history.

## P6 | Dashboard handoff preview

- 0772f7c adds the read-only preview and reusable handoff draft assembly with scoped P3 and P4 input checks.
- bfc0c9d adds the dashboard entry, text and scope review, and API and browser scenarios.
- Guides and state describe the chosen contract and follow-on work. Review server and browser commits separately because the change tests both the scope boundary and the end-user path.

## P6 | Local approval and manual delivery

- 62a8277 adds immutable approval storage, retry protection and a scoped read with assignment and evidence checks.
- 38d2e97 connects review confirmation, per-task package history and manual clipboard action, with API and RTL browser tests.
- Guides and state describe the manual trials and the separate planned AC-33 work. The server and browser changes are separated for review because the approval and access rechecks span both.

## P6 | Worker return intake and comparison

- 0ecd964 adds package-bound storage and a query-only comparison using the offline return core.
- a592640 adds Dashboard intake, return history and API and RTL browser tests. Tests cover identity, replay, stale and competing reports and missing references.
- Guides and state describe proposed next decisions and how to repeat the verification. Separate server and UI review to cover both data scope and task workflow.

## P6 | Per-proposal decisions

- 714e4d8 persists one explicit review decision per action with scoped retry and conflict checks. The receipt is separate from task state.
- bbe535b adds per-proposal Dashboard controls and history. Tests cover independent fields, replay, stale and competing approvals, concurrent writes and RTL.
- Guides and state describe the manual trials and pending application work. Server and UI commits are separate to keep the larger integration reviewable.

## Agent handoff after PR #37

- Merged approved [#37](https://github.com/h-zeynali/FoReSt/pull/37) as 77c6238. The merged tree matches 70403e2. Local main and origin/main matched after fast-forward.
- Refreshed the checkpoint and startup pointers. The source code for P6 decision review is already integrated. Applying decisions remains unassigned. Historical branches and [draft #33](https://github.com/h-zeynali/FoReSt/pull/33) are preserved.

## P6 | Apply one approved return proposal

- Merged [#38](https://github.com/h-zeynali/FoReSt/pull/38) at f5017aa and verified its tree against a883820. Draft #33 remains a historical record with unresolved documentation conflicts.
- 8131525 adds separate confirmation in Dashboard and a transaction-bound application path in handoff_returns.py. Reuse execution_state.py to append an attributed revision. API and browser tests cover cancellation, replay, current evidence, conflicts and reviewed outcomes.
- The application walkthrough, roadmap and checkpoint describe the current limits and the next proposed scope. The total review includes API, UI, replay tests and handoff updates, so it exceeds the normal size target.

## Local people and topics

- Merged [#39](https://github.com/h-zeynali/FoReSt/pull/39) at 77b92fd and verified its tree against bfd548e. Local main and origin/main matched.
- 2fc6dad adds a local directory and capture link history in entities.py, the Inbox panel in web/entities.tsx and API and browser checks in tests/test_entities.py. The review spans UI, transactional persistence and tests for ambiguous names, stale writes and retry. This makes the patch larger than the normal size target.
- The [manual guide](../docs/entity-matching.md), architecture and acceptance notes describe supported behavior and limits. Retrieval evaluation remains separate.

## Retrieval evaluation and product walkthrough

- Merged approved [#40](https://github.com/h-zeynali/FoReSt/pull/40) at 4151683. The conflict with #33 touched only four shared project-state files. Reconciliation 291e3a1 preserves both handoff histories and leaves the reviewed application files identical to d60ff57.
- 09f5d31 adds the disposable retrieval runner, nine preview cases and regression coverage. It measures ordering, expected and wrong-person evidence, preserved references and cross-project denial without changing production ranking.
- The [product guide](../docs/product/forest-in-practice.md) supplies a short introduction, five present-day demos and planned outcomes. The [evaluation guide](../docs/retrieval-evaluation.md) records the current same-name limitation and an Inbox-to-preview manual check.

## Confirmed-link retrieval

- Merged [#41](https://github.com/h-zeynali/FoReSt/pull/41) at 38a2815 and verified its tree against d529197.
- Added the scoped person or topic picker, current link filtering and approval rechecks. Extended the benchmark with linked name and topic cases and added API and browser regression coverage.
- Updated the [manual walkthrough](../docs/context-selection.md#retrieve-by-confirmed-person-or-topic) and roadmap boundary. Cross-pack retrieval remains a separate candidate.

## Confirmed-link retrieval across activities

- Merged approved [#42](https://github.com/h-zeynali/FoReSt/pull/42) at cdb1032 and verified its tree against 033918e.
- Extended the picker and assembly to explicit authorized pack selections, with per-statement pack attribution and dependency-based checks for saved history. Added browser and API regressions for a second activity and scope changes.
- Updated the [cross-activity walkthrough](../docs/context-selection.md#retrieve-across-activities) and documented the boundaries on reply reuse.

## Discovery by confirmed links

- Merged approved [#43](https://github.com/h-zeynali/FoReSt/pull/43) at 513ed4d and verified its tree against 0409b43.
- Added read-only discovery endpoints, a desk picker and direct entry into filtered review. Tests cover same-name identities, current links, version ordering, capture counts and project isolation.
- Updated the [discovery walkthrough](../docs/context-selection.md#find-packs-by-confirmed-link), acceptance criteria and roadmap.

## Local document retrieval evaluation

- Verified [#44](https://github.com/h-zeynali/FoReSt/pull/44) on main at 79dda46. The tree matches fc072cd.
- Add a disposable local document scorecard and regression tests. Reuse the production source and Context Pack APIs and the existing scorecard logic. No runtime retrieval changes.
- Document the [observed limitations and reproducible trial](../docs/local-document-retrieval-evaluation.md). Keep direct discovery beyond the evaluated post-import workflow as a separate task.

## Direct local document search

- Verified [#45](https://github.com/h-zeynali/FoReSt/pull/45) on main at 88863b5. The tree matches 5d12d0a.
- Added the bounded source search route and line matches using the existing source registry and fingerprint review. Tests cover refusal, scope, result bounds, file changes and separate import.
- Added the Sources search panel, line preselection and manual Everything template. Added the [manual workflow](../docs/local-document-search.md), updated roadmap, source and acceptance notes and reconciled the shared state. The API, UI and regression coverage together exceed the normal line target.

## Selectable local document formats

- Verified [#46](https://github.com/h-zeynali/FoReSt/pull/46) on main at 2b640f4 with the reviewed tree at 0ffde86.
- Added per-source selection of Markdown and TXT for local folders. Reused the approved scan, fingerprint and import safeguards with a shared reader and format catalog. Updated the manual Everything template to reflect the selected formats.
- Added integration and browser coverage and documented the [TXT trial](../docs/local-document-search.md#search-a-plain-text-folder) and [reader extension point](../docs/architecture/source-integration.md#local-document-readers).

## Retrieval priorities

2027-01-02 | Reconciled [#47](https://github.com/h-zeynali/FoReSt/pull/47) and the project checkpoint. Added [text PDF](../docs/plans/roadmap.md#last-priority-text-pdf) at the end of the backlog.

## Stage 4A bilingual lexical baseline

2027-01-02 | Verified the merge of [#48](https://github.com/h-zeynali/FoReSt/pull/48) at 01b35bc and added the [repeatable lexical report](../docs/lexical-retrieval-baseline.md) for Sources and Context Pack. The synthetic cases expose same-language and cross-language misses, unrelated partial matches, and the difference between scanned text and saved evidence.

## Stage 4B offline semantic evaluation

2027-01-02 | Verified the merge of [#49](https://github.com/h-zeynali/FoReSt/pull/49) at 04d9f9a. Ran pinned E5 Small on CPU in a separate environment. [Results and reproduction](../docs/semantic-retrieval-evaluation.md) show four recovered cases in each path and additional false positives.

## Stage 5 hybrid handoff

2027-01-02 | Verified #50 on main at 3f97741. Added the Agent 1 assignment, updated the roadmap and project checkpoint, and recorded the separate evaluation and review boundaries. The brief covers both Sources and Context Pack and retains PDF as last priority.
