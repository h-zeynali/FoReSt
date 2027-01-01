# PR-000: Project foundation and agent handoff

Historical scope completed in [PR #1](https://github.com/h-zeynali/FoReSt/pull/1). The bootstrap exception and pre-commit gate applied only to PR-000. Use [shared instructions](../../AGENTS.md) for subsequent work.

## Confirmed Requirements

The owner approved preparation of a documentation-only change. Bootstrap an empty main with a minimal README, then prepare all foundation content on `docs/project-foundation`. Report the draft and wait for explicit approval before committing it and opening a PR targeting main. Never merge without separate explicit approval.

## Proposed Design

Review the 26-file deliverable in this order. Each topic has one primary reference.

| Review area | Deliverables and acceptance |
| --- | --- |
| Entry points | README routes readers to the foundation. AGENTS defines the session contract. Claude and Gemini defer to it. Ignore local secrets and data. |
| Product | [Requirements](../requirements/requirements.md) connect six recovery scenarios to testable constraints, including multilingual behavior at every stage. |
| Boundaries | [Architecture](../architecture/architecture.md), component design and four [ADRs](../../project-state/decisions-log.md) separate source ownership, approvals, operational state and agent responsibilities. |
| Context | [Model](../data-model/context-model.md) distinguishes evidence, knowledge, sessions, versioned packs, prompts, requests and responses. |
| Workflows | Trace a rejected refresh, an approved rebuild, a manually pasted answer and an integrated response. Verify no path silently changes knowledge. |
| Continuity | Follow the [handoff](../workflows/agent-handoff-workflow.md) through six state files. Check that the [recipe guide](../../recipes/README.md) claims no unproven conventions. |
| Planning | Review this proposal, [roadmap](roadmap.md) and [first sprint](sprint-001.md) without authorizing future work. |

Validate file inventory, English text, local links, Git diff, terminology and consistency of approval boundaries. Exclude source code, schemas, APIs, UI, frameworks, integrations, indexing and localization implementation. Report checks, open choices, branch and commit status. After approval, verify the remote base, commit the reviewed files, publish the branch and report the PR link and commit hash.

## Open Questions

Use the [decision register](../../project-state/decisions-log.md) for alternatives. Approval to prepare this draft does not settle those choices.
