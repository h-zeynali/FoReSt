# Product vision and use cases

## CONFIRMED — why FoReSt exists

FoReSt is a persistent knowledge and execution environment for concurrent personal and professional projects. [Project Knowledge & Agent Independence](project-knowledge.md) lets another person, team or AI continue from durable evidence when the original worker is unavailable.

FoReSt reduces the effort of switching activities. A person should be able to capture something immediately, later find the original, reconstruct why a decision was made and resume work at the right point. Useful answers identify what changed, what remains uncertain and the evidence behind the next action.

The same individual may act as a project contributor, a manager reviewing evidence or a person organizing learning and family time. These are usage perspectives, not separate authorization roles. Knowledge connects people, activities and sources across those perspectives. Access to one source grants no permission to share its contents elsewhere.

## CONFIRMED — first-class scenarios

| ID | Situation | What a useful result shows |
| --- | --- | --- |
| UC-01 | Resume Project A after two weeks on B | Objective, status, work completed, technical details, decisions and reasons, blockers, pending tasks, changes since last session, stopping point and next action. See the [technical pilot](fpga-pilot.md). |
| UC-02 | Recognize a person's name | Relevant conversations, journal notes, shared articles, meetings, interests, events and related people or projects. Cite sources, qualify assumptions and flag uncertain identity matches. |
| UC-03 | Review a company strategy | Compare the earlier strategy, rationale and supporting documents with new evidence. Show conflicts and unanswered questions side by side. |
| UC-04 | Return to a hobby, research, travel or learning | Recover goals, plans, progress, ideas, experience, backlog and a feasible next step. |
| UC-05 | Choose a family activity | Recommend a game from explicitly recorded preferences and past experiences. Explain the evidence without building hidden profiles or making unsupported inferences. |
| UC-06 | Prepare a team review | Show responsibilities, deadlines, dependencies, blockers, work history and discussions. Separate recorded observations from subjective evaluations and leave judgment to the user. |
| UC-07 | Analyze a technical problem or decision | Inspect purpose-specific evidence and an editable prompt. Compare linked responses across providers or accounts using the [AI Request Desk](../workflows/ai-request-workflow.md). |
| UC-08 | Receive an unexpected request | [Capture it](../workflows/quick-capture-workflow.md) without a context switch. Decide later whether to create work, change priority or pause the current session. |
| UC-09 | Balance work, personal development, family and a home purchase | One project list, separate owners, priorities and next actions. Inspect the reason and evidence for each without switching focus. |
| UC-10 | Hand unfinished work to a new person or agent with no prior chat | Scoped knowledge, decisions, state, constraints, acceptance checks and expected output. Reconcile returned evidence before updating shared state. |
| UC-11 | Assess whether a milestone is really done | Compare agreed criteria with the exact revision and test or outcome evidence. Report missing decisions, conflicts, readiness and recommended corrections without changing records. |

## Boundaries

**CONFIRMED** — Preserve originals and user control. FoReSt adds cross-source context. It does not replace professional work-item ownership, require Obsidian, grade people autonomously or act as an unattended AI agent.

**PROPOSED** — For UC-07, [select evidence for the question](../plans/context-selection-assembly.md) and explain each inclusion. UC-01 can contribute selected saved checkpoint fields when the user chooses them.

**PROPOSED** — Deliver [capture and recovery first](../plans/roadmap.md). Measure progress through [observable scenarios](../requirements/acceptance-criteria.md). **DEFERRED** — advanced ranking, additional integrations and device synchronization.
