# FoReSt
Focused Retrieval System is for rest of you.
FoReSt is a local-first personal knowledge, context retrieval and activity management system. Its first interface is a browser UI backed by a server.

Return to an activity, see what changed, inspect the evidence and decide what to do next. For example, a project context pack can bring together the last decision, an unresolved issue and the next action without moving the original notes.

## Product and development guide

Use [Knowledge and Context Core](docs/knowledge-context.md) to link local captures to reviewed items and compare immutable activity packs. PR-002 provides Quick Capture and the durable inbox. Follow the [setup, examples and test guide](docs/quick-capture.md). Use [Sources](docs/source-registry.md) to review read-only Markdown and Obsidian folders, edit or suspend access and confirm file moves. Use [Sessions](docs/activity-sessions.md) to pause, switch and recover the exact next action and pinned evidence. AI, indexing and external services are future work.

Read **CONFIRMED** as owner-established requirements, **PROPOSED** as recommendations, **OPEN** as unresolved choices, **DEFERRED** as deliberately postponed and **SUPERSEDED** as replaced guidance. A historical observation is not a current guarantee.

- Start with [vision and eight use cases](docs/product/product-vision.md), [requirements](docs/requirements/requirements.md) and [acceptance scenarios](docs/requirements/acceptance-criteria.md).
- Trace [Quick Capture](docs/workflows/quick-capture-workflow.md), [activity recovery](docs/workflows/activity-resume-workflow.md) and [Context Pack creation](docs/workflows/context-pack-workflow.md) through the [domain model](docs/data-model/domain-model.md).
- Review [architecture](docs/architecture/architecture.md), [components](docs/architecture/component-design.md), [context model](docs/data-model/context-model.md) and [decisions](project-state/decisions-log.md).
- Follow [controlled operations](docs/workflows/context-refresh-workflow.md) and [AI requests](docs/workflows/ai-request-workflow.md).
- Check [current state](project-state/current-state.md), [web delivery decision](docs/architecture/decisions/ADR-005-web-delivery.md) and [roadmap](docs/plans/roadmap.md). The [PR-000 plan](docs/plans/pr-000-proposal.md) is historical.

Coding agents must start with [AGENTS.md](AGENTS.md).

The [technical baseline](docs/plans/technical-baseline.md) records the first web workflow and its approved stack.
