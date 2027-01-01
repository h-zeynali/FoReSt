# Offline return report review

Agent 2 owns [#26](https://github.com/h-zeynali/FoReSt/issues/26) on `feat/handoff-returns` from 4a64685, including [#24](https://github.com/h-zeynali/FoReSt/pull/24) and P2. Agent 1 retains P3, shared state and integration paths. This guide and the PR carry the handoff.

## Design

Implement the [return protocol](../workflows/project-handoff.md#return-or-interrupt-work) with provisional Python values, synthetic inputs and no side effects. This is partial [AC-33](../requirements/acceptance-criteria.md) coverage.

| Step | Review boundary |
| --- | --- |
| P6-B | Keep each worker's report, base, resulting revision, completed work, artifacts, tests, decisions, assumptions, documentation, blockers and next action attributable. A blocked worker may return no changes. |
| P6-C | Compare each proposed value with the worker's expected value and the current value. Separate knowledge from execution even when identifiers match. |
| P6-D | Flag stale bases, intervening edits, missing evidence, competing reports, existing values and repeated submissions. Reject ambiguous identities. |
| P6-E | Preview approve, reject and postpone independently per change. Unselected changes remain pending. A blocked approval produces no effect. |

Prefer exact supplied identifiers and a review of alternatives over last-writer-wins merging. A matching value alone cannot establish that a previous submission was accepted. The caller supplies finalized reports for replay detection. A real store, access rechecks, transaction boundaries, application of changes and durable decision history require separate integration approval.

## Contract and limits

Use [handoff_core.returns](../../handoff_core/returns.py) with the existing `Scope`, `Target` and `Evidence` values. Inputs must be authorized, redacted, in memory and already scoped by the caller. The functions never inspect Git, call a model, access a database, write or share data.

- Supply one snapshot as a mapping from `Field(area, key)` to current text. The keys are the complete permitted field list for this task at the target revision. Use `None` for known absence. Omitted keys cannot be proposed. Only additions and replacements are modeled. Knowledge and execution keys are independent.
- Return reports are ordered and attributable, including blocked reports with no changes. Omitted narrative details are unknown. Include decisions with rationale in the decisions text. Use the resulting revision for attribution and the base for comparison with the current project revision. A worker's completion claim has no effect on acceptance.
- Other projects and tasks are excluded. Out-of-scope proposal fields or citations reject the batch. Cite at least one permitted, current record per change. The existing handoff resolver checks IDs, revision and locators. A citation cannot establish factual accuracy. Inspect contradictory measurements and their applicability separately before making choices.
- Submission IDs are unique within a project and task. Identical repeats collapse in first-seen order. A changed payload under the same ID or contradictory final receipts raises an error. For a corrected report supply a new ID. Each receipt records a previously finalized approval or rejection for one field of the exact report. The caller must supply that history again after a restart. Postponement remains open.
- Rows with a stale base, intervening edit, already-current value, missing evidence or prior decision are ineligible for approval. Resolve stale work against a fresh snapshot. Eligible proposals for one field list matching and competing submissions. Reject every competing alternative explicitly before projecting a choice. Postponing a competitor leaves the conflict open. Approving two matching alternatives blocks both to avoid duplicate effects.
- Pass each decision once, using rows from the same in-memory preview. Rebuilding the preview requires new choices. Outcomes show each row in isolation. Use `effects` for the combined hypothetical changes. Unselected, postponed, rejected and blocked rows contribute nothing. A preview never issues a receipt.

## Reproduce the checks

Use PowerShell at the [PR #27](https://github.com/h-zeynali/FoReSt/pull/27) checkout root with uv and Python 3.13. Initial sync requires cached packages or package access. No server or real data is needed.

```powershell
$env:UV_PROJECT_ENVIRONMENT = Join-Path $env:TEMP 'FoReSt-returns-4a64685-venv'
uv sync --locked
$py = Join-Path $env:UV_PROJECT_ENVIRONMENT 'Scripts\python.exe'
$ruff = Join-Path $env:UV_PROJECT_ENVIRONMENT 'Scripts\ruff.exe'
& $py -B -m pytest -p no:cacheprovider -q tests/test_handoff_core.py tests/test_handoff_returns.py
& $ruff check --no-cache handoff_core tests/test_handoff_core.py tests/test_handoff_returns.py
& $ruff format --check --no-cache handoff_core tests/test_handoff_core.py tests/test_handoff_returns.py
```

### Compare two worker reports

In the same terminal run this synthetic release review. The example uses explicit choices to exercise the protocol. It makes no judgment about which measurement is correct.

```powershell
@'
from dataclasses import replace
from handoff_core import Evidence, Scope, Target
from handoff_core.returns import (
    Change, Field, Receipt, ReturnReport, preview_decisions, preview_returns,
)

base = Target("fpga", "release", "R-10")
scope = Scope(base, ("run", "retest"))
rate = Field("knowledge", "rate")
step = Field("execution", "next")
state = {rate: "1 Gbit/s", step: "Test"}
evidence = (
    Evidence(base, "run", "Current state", "10 Gbit/s", "bench:7"),
    Evidence(base, "retest", "Current state", "9 Gbit/s", "bench:9"),
)
a = ReturnReport(submission="A", worker="Alex", base=base, result_revision="build-1",
    changes=(Change(rate, "1 Gbit/s", "10 Gbit/s", ("run",)),
             Change(step, "Test", "Check CRC", ("run",))))
b = ReturnReport(submission="B", worker="Sam", base=base,
    changes=(Change(rate, "1 Gbit/s", "9 Gbit/s", ("retest",)),))
review = preview_returns(scope, state, (a, b, a), evidence)
x, y = review.knowledge
print("Repeated:", review.repeated)
print("Unresolved:", preview_decisions(review, [(x, "approve")]).knowledge[0].blocked_by)
choices = [(x, "approve"), (y, "reject"), (review.execution[0], "postpone")]
result = preview_decisions(review, choices)
print("Preview:", [(r.change.field.key, r.change.proposed) for r in result.effects])
print("Original:", state[rate], state[step])

history = (Receipt(a, rate, "approve"), Receipt(b, rate, "reject"))
again = preview_returns(scope, state, (a, b), evidence, receipts=history)
print("Replay:", preview_decisions(again, [(again.knowledge[0], "approve")]).effects)
print("Still pending:", again.execution[0].previous)
newer = replace(scope, target=replace(base, revision="R-11"))
print("Later:", preview_returns(newer, state, (a,), evidence).knowledge[0].blockers)
'@ | & $py -B -S -
```

Expect one repeated submission A and `unresolved_conflict` before B is rejected. Only the rate change to 10 Gbit/s appears in the preview. The input values remain 1 Gbit/s and Test. Supplying synthetic final receipts yields an empty replay with no prior decision for the postponed action. Moving to R-11 flags both `stale_base` and `missing_evidence`. Run again in a fresh process for the same output.

For a second case, run `& $py -B -m pytest -p no:cacheprovider -v tests/test_handoff_returns.py -k home_inspection`. Expect one passing test. It projects a roof leak from inspection page 4 while leaving the repair task unselected and excluding the unrelated release.

## Handoff for the shared writer

[Design](https://github.com/h-zeynali/FoReSt/commit/c6c3c80) followed by fcf1b3c for reports and comparisons, aa2fa14 for conflicts and replay, and ccea398 for decision previews. [Tests](../../tests/test_handoff_returns.py) include mixed Persian and English, competing workers, partial replay and a personal project. On Windows all 15 return cases and 13 previous core cases passed. Ruff lint and formatting passed explicitly on both test files and the package. Two independent processes produced the same example output with site packages disabled.

Next action for the reviewer is to run the example at the PR head and verify the alternative rejection rule and receipt assumptions. The shared writer can record the result after review. Future P4 integration needs a scoped snapshot, evidence authorization, transaction-time revision checks and atomic decision history. This preview cannot enforce durable exactly-once writes or confer authority to merge.
