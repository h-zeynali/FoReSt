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
