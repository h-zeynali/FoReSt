# Project Knowledge & Agent Independence

**CONFIRMED — product direction.** A project can outlive a contributor, chat, model, employer account or tool. Anyone authorized to take over must be able to explain the goal, the evidence for decisions, what is complete, what is blocked and what to do next. Sole responsibility is valid. Sole possession of essential context is a continuity risk.

**Current boundary.** [Projects](../projects.md) supports registration, selection, name history and task links. Free-text labels remain unlinked until selected explicitly. [Activity scope](../projects.md#activity-scope) separates same-name work across projects. [Linked knowledge](../linked-knowledge.md) connects project records, assigned tasks and scoped knowledge across the four views below. [Execution state](../execution-state.md) tracks assignments, criteria, evidence and acceptance on existing project tasks. [Dashboard](../dashboard.md) shows simultaneous projects, task counts, focus, deadlines and dated evidence. [Readiness assessment](../readiness-assessment.md) supports manual independent review. [Manual handoff delivery](../handoff-delivery.md) supports human and AI recipients. [Return application](../handoff-return-decisions.md#apply-an-approved-proposal) supports one reviewed execution field per confirmation.

## Project Knowledge Hub

Show all four views even when evidence is missing. Each reads the same [linked records](../data-model/domain-model.md#project-records). Revising a decision once must preserve its prior revision and make its replacement discoverable from every affected view.

| View | Question | Records and links |
| --- | --- | --- |
| Product Knowledge | What outcome matters and to whom? | Vision, goals, non-goals, people, use cases, features, business rules, scope, constraints and product decisions |
| Architecture & Requirements | How will we achieve it? | Requirements, quality constraints, approach, components, interfaces, data model, ADRs or personal criteria and alternatives |
| Roadmap & Execution | Where are we and who acts next? | Milestones, dependencies, work packages, PRs or other deliverables, sprints when applicable, owners, active, pending and completed tasks, acceptance checks and evidence |
| History & Knowledge Evolution | What changed and why? | Decisions and replacements, discussions, journal, session history, handoffs, unresolved questions, known issues and lessons |

## Portfolio and project dashboard

- Select an existing project from one shared list wherever a project is requested, including navigation, task review, context selection and handoff. Offer inline creation with explicit confirmation, return to the same draft and select the new ID. Show meaningful duplicate errors. Preserve unassigned Quick Capture.
- Across projects show status, responsible party, next action, deadlines, dependencies, risks and last verified time. Many projects can be active while one session has focus. Viewing or assigning work cannot interrupt a session.
- Within one project show the four views, current work, last accepted outcome, next planned work, blockers, pending reviews and changed or missing evidence. Navigate from every status or count to its sources and revision. Separate proposed, reported, merged, verified and accepted outcomes. Show unknown or stale data explicitly. Never infer completion from a merge, elapsed time or a worker's report.
- **Start new agent session** prepares a [reviewable handoff](../workflows/project-handoff.md) for a person, team or AI. It neither contacts a recipient nor grants access. A health check may be requested separately.

## Same pattern, different evidence

| Project | Assignment and outcome | Evidence for the next person |
| --- | --- | --- |
| Corporate software | A developer hands a signal display fix to a teammate | Requirement, component, branch, reviewed diff, failed and passing tests, unresolved deployment decision |
| Personal learning | The owner resumes a course after a break | Goal, exercise attempts, feedback, last completed lesson and next exercise |
| Family learning | Two caregivers coordinate a reading plan | Agreed goals, approved observations, next activity and review date. Keep private family details out of work handoffs |
| Home purchase | The owner delegates a comparison of two homes | Criteria, dated listings, inspection notes, unresolved costs and the next visit. A comparison grants no purchasing authority |

For software, Git is authoritative for versioned project material. For other projects use a durable local project record and authorized originals. A family plan requires no repository, sprint, PR or AI. Recording a teammate or AI as a worker creates no login or sharing permission. See [source authority](../architecture/source-integration.md) and the [delivery plan](../plans/roadmap.md#project-continuity).
