# Domain vocabulary and history

## CONFIRMED — distinctions

A capture records what was received. A task represents work the user accepts. An activity is a focus of work that can span tasks and sessions. A goal describes the desired result. A project can group activities. A person, organization or topic can be relevant to several projects. A problem can block work without yet having a solution.

A note preserves authored or referenced material without implying work. A task records a commitment to act, an event records an occurrence, a decision records an adopted choice and a proposal awaits a decision. A capture can support any of them without becoming one automatically. An external note keeps its source identity.

Separate original material, extracted statements, observations, assumptions, AI suggestions and user-confirmed facts. Preserve decisions, rationale, open questions and rejected alternatives. A recorded user statement is evidence that the statement was made. It need not establish the underlying claim.

## PROPOSED — logical relationships, not a schema

| Relationship | Example and rule |
| --- | --- |
| Person participates in project or organization | Distinguish an explicit role from a possible name match. A topic can connect both. |
| Capture gives rise to task | Many to many. Keep the source, exact raw text, capture time and stable identity even after editing an interpretation. |
| Goal motivates activity | Link plans, ideas, tasks and commitments separately. Unspecified deadlines remain unknown. A problem can block several tasks. |
| Event changes activity | Record when the event occurred, if known, separately from when it was recorded. Preserve the earlier state. |
| Decision affects projects | One decision may span projects. Link a later replacement to the earlier rationale and retain both. |
| Source reference supports claim | Track revision, locator, actor and derivation where known. One observation may challenge a prior assumption without erasing it. |
| Session uses pack version | A [Resume Packet](../workflows/activity-resume-workflow.md) preserves the stopping point. A [Context Pack](context-model.md) preserves evidence for a purpose. |
| Manual request uses a reviewed selection | One [assembly](context-model.md#proposed-request-assembly) refers to a base version, ordered revisions and optional checkpoint fields and capture ranges. A response stays linked to its request across later edits. |
| Approval authorizes operation | Link actor, timestamp, scope, decision and outcome to the exact proposal. A separate approval governs each AI transmission and resulting knowledge change. |

For a historical query, distinguish information known at the requested time from later corrections. Represent new, changed, conflicting, superseded and unresolved items explicitly. A missing source does not prove a claim false.

[Local person and topic links](../entity-matching.md) give each directory record a stable ID and attach reviewed associations to original Quick Captures. Create, link and unlink events preserve decisions and provenance. The records express a user-confirmed association, with roles and claims left to separate evidence.

**OPEN** — Alias reconciliation, matching across imported sources, long-term retention, historical evidence storage and conflict resolution. Preserve uncertainty when identity, timestamps or revisions are unavailable.

## Project records

**PROPOSED** logical model for [the project views](../product/project-knowledge.md). The following fields express information needs. No database schema or interchange format is selected.

| Record | Identity, links and invariant |
| --- | --- |
| Project | Stable project ID, globally unique display name within the user's FoReSt collection, status, goals, owner and current state revision. Preserve prior names. Compare names consistently across locales without rewriting original Unicode. |
| Participant and assignment | Distinguish the accountable owner from an assigned person, team or AI. Link participant ID, role, task, permission scope, base revision, start and end. Keep reassignment history. A model label is not an identity or credential. |
| Project state revision | Project ID, revision, predecessor, as-of time, actor, source checkpoints, current milestones and assignments, completed and pending task references, blockers, decisions, open questions, next step and evidence gaps. Unknown values stay explicit. |
| Work and acceptance | Stable task ID, project link, scope and exclusions, dependencies, expected output, criteria, evidence per check, status and acceptance decision. Distinguish due date from review date. Keep the original capture or external ID. |
| Knowledge and change | Stable item ID, type, revision, provenance, validity, actor, recorded time and reason. Link a replacement to the superseded revision. Attach an artifact or outcome, check result and approval where applicable. |
| Typed link | Source and target IDs, relation, project scope, supporting reference and revision history. Navigate either way. Check both endpoints before disclosure. |
| Handoff and assessment | Project and task IDs, base revision, worker, approved pack version, report, evidence, conflicts, decisions and resulting revision if applied. A health finding alone has no execution effect. |

For a software change follow requirement → feature → component → PR → task → test result at a specific commit. For housing follow goal → selection criterion → inspection task → dated report → decision. A missing edge is a gap. Do not invent a software artifact for personal work.

One project may have several activities. Use stable project and activity references for new links. Existing activity names and task labels remain historical evidence. Propose explicit mappings, including leaving a label unresolved. Never infer identity from spelling, rewrite a frozen pack or merge same-name histories. An unassigned capture can be linked later. See [open decisions](../../project-state/decisions-log.md).
