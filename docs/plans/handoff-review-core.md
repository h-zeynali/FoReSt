# Offline handoff and review core

Agent 2 owns [#23](https://github.com/h-zeynali/FoReSt/issues/23) on `feat/handoff-review-core`. The branch advanced from 5b88d63 to 25d146f after [P1](https://github.com/h-zeynali/FoReSt/pull/22) merged. P1 retains the shared records. This document and the PR carry the handoff.

## Design and boundaries

Build three provisional Python functions against the [handoff protocol](../workflows/project-handoff.md). Use immutable local records, explicit ordering, exact opaque IDs and supplied synthetic inputs. Nothing reads files, Git, the clock, a database or a service. Nothing saves, sends, accepts, grants access or applies a change.

1. `prepare_handoff` pins one project, task and revision. It takes already authorized records and a narrower explicit list of permitted evidence IDs. Resolve only exact matches. Reject ambiguous identities. Emit all ten protocol sections in order, preserving evidence IDs and locators, with explicit gaps where information is unavailable.
2. `render_health_prompt` produces editable text separate from the draft. Include goals, revision, date, work, next step, criteria and evidence limits. Keep fixed review instructions separate from quoted untrusted data. Ask for the full read-only report, severity, references, unknowns and corrective actions.
3. `reconcile_findings` checks each criterion against explicitly linked, revision-specific evidence. Distinguish verified, unmet, conflicting, unknown and justified inapplicable. Show missing evidence, next checks and responsibility. A report or a merge cannot establish acceptance.

The caller supplies scoped criteria and explicit evidence relationships. Inferring scope from display names, interpreting arbitrary prose as a test outcome or retrieving the latest record would make the result depend on unreviewed assumptions. A future adapter must validate access and provenance again before disclosure. These local interfaces do not define a storage or interchange schema.

## Verification plan

Exercise a software release and a home inspection without Git. Check exact Unicode including Persian, repeatability, ambiguous identifiers, excluded records, instruction-like evidence, missing information, stale reports, disagreement and unsupported completion claims. Run focused pytest and explicit Ruff checks on the package and test file.

Only partial [AC-32 through AC-35](../requirements/acceptance-criteria.md) coverage is intended. Durable reports, approval and replay, real permissions, concurrent updates, project mappings, application integration and UI remain separate work.

## Using the helpers

All three functions use a single `Scope` for one exact project, task and revision. Supply authorized goals, criteria and permitted IDs separately from the evidence text. Empty permission tuples select nothing. Blank or ambiguous target IDs, duplicate criteria or IDs, required IDs outside the permission list and duplicate in-scope records at the current revision raise errors. Ordering comes from the protocol, then the permitted ID tuple. Unknown sections, empty bodies, missing locators and other tasks or projects cannot supply evidence. A different revision is stale for this review. IDs have no inferred ordering.

- Each draft section contains its evidence records or an explicit gap. The draft also lists missing and stale references. The caller must supply redacted, indivisible excerpts. The helper cannot detect unrelated material inside a permitted excerpt.
- The prompt is a new string. Edit that string separately. JSON quoting separates data from instructions. It cannot guarantee how an external reviewer will behave.
- A criterion states the applicable agreement and required evidence IDs. Each check result concerns the entire criterion. Use separate criteria for independent subchecks. The caller supplies results from reviewed sources, never by promoting a worker's claim. Plain text, merge notes and reports default to no proof. The helpers do not authenticate evidence or participants.
- A review preserves current attributable findings with eligible citations. It flags stale reports separately. Foreign reports, unknown criteria and findings citing unavailable or unrelated checks cannot verify a criterion. Results follow criterion order. A missing agreement stays unknown. An explicit dispute, opposing check results or incompatible cited claims conflict. A recorded failure establishes an unmet criterion even if other evidence is missing.
- Verification requires complete, current passing evidence and corresponding citations. An inapplicable result instead requires a cited exemption in Relevant decisions with its rationale as the text. An empty rationale cannot qualify. The caller is responsible for the validity of that rationale. Review `missing`, `stale`, `next_check` and `criterion.owner` before assessing readiness separately. No status is an acceptance decision.

## Reproduce the checks

Use a fresh checkout of [PR #24](https://github.com/h-zeynali/FoReSt/pull/24) and PowerShell from its root. Use uv with the locked development dependencies and Python 3.13. An initial environment sync needs a populated cache or package access. Neither example requires a running server, Git access, AI account or application data.

```powershell
$env:UV_PROJECT_ENVIRONMENT = Join-Path $env:TEMP 'FoReSt-handoff-23-venv'
uv sync --locked
$py = Join-Path $env:UV_PROJECT_ENVIRONMENT 'Scripts\python.exe'
$ruff = Join-Path $env:UV_PROJECT_ENVIRONMENT 'Scripts\ruff.exe'
& $py -B -m pytest -p no:cacheprovider -q tests/test_handoff_core.py
& $ruff check --no-cache handoff_core tests/test_handoff_core.py
& $ruff format --check --no-cache handoff_core tests/test_handoff_core.py
```

### Release review

```powershell
@'
from dataclasses import replace
from handoff_core import (
    Criterion, Evidence, Finding, Scope, Target,
    prepare_handoff, render_health_prompt, reconcile_findings,
)

target = Target("fpga", "release", "R-18")
rule = Criterion("rate", "Reach 10 Gbit/s", ("bench",), "Test lead")
scope = Scope(target, ("bench",), (rule,), "Validate the link", "2027-01-01", "Ship")
record = Evidence(target, "bench", "Current state", "10 Gbit/s",
                  "run 7, row 3", "rate", "pass")
report = Finding(target, "rate", "Reviewer A", "verified", ("bench",))
draft = prepare_handoff(scope, (record,))
print(len(draft.sections), draft.sections[3].records[0].id)
print(render_health_prompt(scope, (record,)).splitlines()[0])

def inspect(item):
    row, = reconcile_findings(scope, (item,), (report,))
    print(row.status, row.missing, row.stale, row.next_check)

inspect(record)
inspect(replace(record, target=replace(target, revision="R-17")))
inspect(replace(record, target=replace(target, project="other")))
inspect(replace(record, result="context", text="PR merged"))
'@ | & $py -B -S -
```

Expect ten sections, ID `bench`, the prompt heading and a verified check. An older revision gives unknown with `bench` both missing and stale. A different project and a merge note each give unknown with the check missing. Remove `.splitlines()[0]` from the command to print the full prompt. Rerun in a new process and compare the same inputs for identical results.

### Home purchase

```powershell
@'
from handoff_core import Criterion, Evidence, Finding, Scope, Target, reconcile_findings

home = Target("house-A", "inspect", "visit-2")
check = Criterion("roof", "No leaks", ("inspection",), "Inspector")
scope = Scope(home, ("inspection",), (check,))
leak = Evidence(home, "inspection", "Current state", "Leak above kitchen",
                "inspection p4", "roof", "fail")
finding = Finding(home, "roof", "Reviewer B", "unmet", ("inspection",))
row, = reconcile_findings(scope, (leak,), (finding,))
print(row.status, row.evidence[0].locator, row.next_check)
'@ | & $py -B -S -
```

Expect `unmet inspection p4` and a request to correct the failure and repeat the check. Change only the evidence target to `Target("house-B", "inspect", "visit-2")` and print `row.status, row.missing` instead. Expect `unknown ('inspection',)` and no evidence from house B.

## Handoff for the shared state writer

- Agent 2, [PR #24](https://github.com/h-zeynali/FoReSt/pull/24). Design 45a6cb3, ordered draft 69d16ad, prompt bb7a897 and reconciliation a17120c. The implementation and tests are confined to [handoff_core](../../handoff_core/) and [the focused test file](../../tests/test_handoff_core.py). This document is the only guide changed.
- Local Windows verification on Python 3.13 passed all 13 focused tests, Ruff lint and formatting and both examples with site packages disabled. The tests include mixed Persian and English, competing reviewers, stale revisions, unsupported claims and project isolation. [P2](https://github.com/h-zeynali/FoReSt/pull/25) at 08a1c44 shared no changed paths at inspection.
- Next action for the reviewer is to run the two examples at the PR head, inspect the scope and evidence assumptions and seek the owner's separate merge decision. The shared writer can record the verified outcome. Any future mapping from P4 to these provisional records needs its own approved scope. No P1–P5 changes or runtime wiring are included.
