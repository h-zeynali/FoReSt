# FoReSt
Focused Retrieval System is for rest of you.
FoReSt is a local-first personal knowledge, context retrieval and activity management system. Its first interface is a browser UI backed by a server. The [product direction](docs/product/project-knowledge.md) extends this foundation to a persistent knowledge and execution environment across work, learning, family and personal projects.

Return to an activity, see what changed, inspect the evidence and decide what to do next. For example, a project context pack can bring together the last decision, an unresolved issue and the next action without moving the original notes.

See [FoReSt in practice](docs/product/forest-in-practice.md) for demo stories and the problems the roadmap is intended to address.

## Product and development guide

Start with [setup and Quick Capture](docs/quick-capture.md) to save originals to the local inbox. [Interpret a capture](docs/quick-capture.md#interpret-a-capture) to review local suggestions without switching activities.

- [Person and topic matching](docs/entity-matching.md) suggests local matches and lets you confirm links to original captures.

- [Dashboard](docs/dashboard.md) shows project work, deadlines and dated evidence next to the focused session.
- [Worker return decisions](docs/handoff-return-decisions.md) records independent reviews and applies approved task direction with a separate confirmation.
- [Readiness assessment](docs/readiness-assessment.md) prepares a read-only review and compares returned findings with dated evidence and criteria.
- [Execution state](docs/execution-state.md) tracks assignments, dependencies, reviewed evidence and owner acceptance for each project task.
- [Linked knowledge](docs/linked-knowledge.md) traces a requirement to a test and back, preserves decision rationale and flags unavailable evidence across four project views.
- [Activity scope](docs/projects.md#activity-scope) separates same-name activities by project across packs, sessions, priorities and the manual desk.
- [Projects](docs/projects.md) lets you register and rename projects, browse linked tasks and choose or create a project inside a task draft.
- [Tasks and commitments](docs/tasks.md) lets you turn a capture into one or more reviewed tasks, link supporting captures and track due dates and history.
- [Knowledge and Context Core](docs/knowledge-context.md) links captures to reviewed items and compares immutable activity packs.
- [Sources](docs/source-registry.md) supports read-only local folders with selected Markdown and plain-text formats, plus Obsidian vaults, access changes and confirmed file moves.
- [Sessions](docs/activity-sessions.md) lets you [review interruptions](docs/activity-sessions.md#review-an-interruption), pause and recover the exact next action and pinned evidence.
- [Manual AI Request Desk](docs/manual-ai-desk.md) lets you review a saved version, approve a separate prompt, copy the material and reopen pasted replies.
- [Review a response](docs/manual-ai-desk.md#review-an-addition) to accept a sourced proposal or open question without modifying existing packs.
- [Select context](docs/context-selection.md) ranks evidence for a question and lets you add reviewed quotations, checkpoint fields, version changes and [excerpts from earlier exchanges](docs/context-selection.md#quote-an-earlier-exchange) before manual copy.
- [Search local documents](docs/local-document-search.md) finds lines in approved Markdown, plain-text and Obsidian sources and supplies a manual Everything query template.
- [Evaluate local documents](docs/local-document-retrieval-evaluation.md) measures retrieval over authorized Markdown and Obsidian excerpts and distinguishes quote revocation from saved pack statements.
- [Stage 5 hybrid handoff](docs/plans/stage-5-hybrid-handoff.md) assigns a separate offline RRF comparison for both retrieval paths.
- [Offline E5 Small evaluation](docs/semantic-retrieval-evaluation.md) compares bilingual semantic retrieval with the lexical baseline and measures CPU and cache costs.
- [Bilingual lexical baseline](docs/lexical-retrieval-baseline.md) compares Sources and Context Pack on the same labeled English and Persian cases.
- [Evaluate retrieval](docs/retrieval-evaluation.md) measures known evidence coverage and exposes wrong-person hits with a disposable local benchmark.

Read **CONFIRMED** as owner-established requirements, **PROPOSED** as recommendations, **OPEN** as unresolved choices, **DEFERRED** as deliberately postponed and **SUPERSEDED** as replaced guidance. A historical observation is not a current guarantee.

- Start with [vision and use cases](docs/product/product-vision.md), [requirements](docs/requirements/requirements.md) and [acceptance scenarios](docs/requirements/acceptance-criteria.md).
- Trace [Quick Capture](docs/workflows/quick-capture-workflow.md), [activity recovery](docs/workflows/activity-resume-workflow.md) and [Context Pack creation](docs/workflows/context-pack-workflow.md) through the [domain model](docs/data-model/domain-model.md).
- Review [architecture](docs/architecture/architecture.md), [components](docs/architecture/component-design.md), [context model](docs/data-model/context-model.md) and [decisions](project-state/decisions-log.md).
- Follow [controlled operations](docs/workflows/context-refresh-workflow.md) and [AI requests](docs/workflows/ai-request-workflow.md).
- Check [current state](project-state/current-state.md), [web delivery decision](docs/architecture/decisions/ADR-005-web-delivery.md) and [roadmap](docs/plans/roadmap.md). The [PR-000 plan](docs/plans/pr-000-proposal.md) is historical.

Coding agents must start with [AGENTS.md](AGENTS.md) and the [current handoff](project-state/next-steps.md).

The [technical baseline](docs/plans/technical-baseline.md) records the first web workflow and its approved stack.
