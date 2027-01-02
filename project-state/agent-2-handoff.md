# FoReSt handoff for the next agent

## Start here

1. Read [AGENTS.md](../AGENTS.md), [README](../README.md), the [requirements](../docs/requirements/requirements.md) and the [architecture](../docs/architecture/architecture.md). Inspect the worktree and recent history, fetch origin, and recheck the review heads before taking ownership.
2. Use the latest verified remote main as the baseline. At this handoff it is 513ed4db7fc23171248876f952449b2de1424450, the merge of [PR #43](https://github.com/h-zeynali/FoReSt/pull/43). Its tree matches the reviewed head 0409b43 and [main CI passed](https://github.com/h-zeynali/FoReSt/actions/runs/53279377728).
3. [PR #44](https://github.com/h-zeynali/FoReSt/pull/44) is open at fc072cd3d98c86209c35272c390ac808f1d67cfa on feat/entity-pack-discovery. Read its branch versions of [current state](https://github.com/h-zeynali/FoReSt/blob/feat/entity-pack-discovery/project-state/current-state.md), [active task](https://github.com/h-zeynali/FoReSt/blob/feat/entity-pack-discovery/project-state/active-task.md), [next steps](https://github.com/h-zeynali/FoReSt/blob/feat/entity-pack-discovery/project-state/next-steps.md) and [checkpoint](https://github.com/h-zeynali/FoReSt/blob/feat/entity-pack-discovery/project-state/project.json). Only PR #43 has owner approval in this handoff. Keep PR #44 open until it receives its own explicit merge approval.

## Delivered and pending

- **Main** supports [retrieval by a confirmed person or topic across explicitly chosen saved activity packs](../docs/context-selection.md#retrieve-across-activities) in the active scope. It records provenance per evidence item. A request loses visibility in a scope when one of its packs leaves that scope. Reply promotion and exchange reuse for multi-pack requests remain deferred.
- **PR #44** adds a read-only discovery picker starting from a confirmed link. It returns authorized saved versions and counts distinct linked captures. Review opens the chosen version as a draft. It keeps same-name identities separate and does not change the previous draft on cancellation.
- **Next candidate** is evaluation of broader local document retrieval, as described in the [roadmap](../docs/plans/roadmap.md). Wait for the owner's assignment before implementation. This handoff grants no new task ownership.

## Verify the pending review

The PR #44 head passed 118 local tests on Windows with Chrome, document link checks, Ruff, Prettier, build and [PR CI](https://github.com/h-zeynali/FoReSt/actions/runs/53279894014). Use synthetic data for the [manual discovery check](https://github.com/h-zeynali/FoReSt/blob/feat/entity-pack-discovery/docs/context-selection.md#find-packs-by-confirmed-link).

Run the focused checks from a separate checkout of the current review head.

```powershell
uv sync --locked
pnpm install --frozen-lockfile
pnpm build
$env:FOREST_BROWSER = 'chrome'
uv run --locked pytest tests/test_entity_pack_discovery.py tests/test_entity_retrieval.py tests/test_retrieval_evaluation.py -q
```

In the isolated browser workspace, distinguish Alex Morgan in Hardware from Alex Morgan in Facilities. Verify version ordering, removal of an unlinked result and omission of packs outside the active scope. Review the selected pack without approving it and confirm that the original draft and request history stay unchanged. Record the results against the verified PR head.
