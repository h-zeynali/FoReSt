# Readiness assessment

Use **Readiness assessment** to prepare a read-only review of one assigned task and compare a returned report against the same project, task and revision. It uses [Execution state](execution-state.md), [Linked knowledge](linked-knowledge.md) and the existing [independent review protocol](workflows/project-handoff.md#read-only-health-check-prompt). See AC-34 and AC-35 in the [acceptance scenarios](requirements/acceptance-criteria.md#proposed-project-continuity-checks).

## Start a synthetic trial

Follow the [PowerShell setup](quick-capture.md). After dependency setup, build with `pnpm build` and start the local server from this checkout.

```powershell
$env:FOREST_DATA_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8000
```

Open [FoReSt](http://127.0.0.1:8000). Keep the same data directory for a restart. Work offline after installation.

## Inspect a home

1. Follow [the inspection trial](execution-state.md#try-a-home-inspection) through the assignment of Arrange inspection. In **Readiness assessment**, select the task and choose **Prepare review**. Expect two criteria, no report and no selected decision. The editable prompt includes the task scope, criteria, evidence limits and requested report sections. Copy it manually if a reviewer needs it.
2. In Execution state record the complete report with **Passed** and **Inspector report** for both criteria. Run **Verify checks** and confirm the reason. Leave the owner decision in its pending state. Optionally add a Decision "Inspect before bidding" with rationale "Review roof and wiring" in Linked knowledge.
3. Reopen **Readiness assessment**. Select the decision if you made one and choose **Prepare review**. Check **E1** and **E2** and their dated references. Edit the prompt if needed. Choose **Use report template** to fill the separate review form. Keep project, task and revision as generated. For each finding set claim to `verified`, cite its corresponding ID with `["E1"]` or `["E2"]` and set actual to "Visit 7 covers this check". Click **Compare report**. Expect Verified for both, Ready for next-step review and Owner acceptance pending.
4. Save the returned JSON locally for the remainder of this synthetic trial. Compare an unsupported claim by clearing the first finding's citations. Expect Unknown for that criterion. If you selected a decision, give the first finding claim `conflicting`, cite `["E1","D1"]`, describe the discrepancy in actual and set severity to `high`. Expect Conflicting and a recommendation to inspect the cited decision.
5. Revise Inspector report in Linked knowledge. Compare the earlier report again. Expect a revision conflict and a request to reload. Reopen a preview and expect Evidence changed. Use the earlier token in **Earlier handoff revision** and expect Outdated. Refresh and verify the evidence again in P4 before preparing a replacement review.
6. Restart with the same data directory. Reopen the read-only review and prepare it again. The saved assignment and evidence still resolve. Pending drafts live in the open dialog. Paste a locally retained report with a matching revision to reproduce the comparison. Try mixed Persian and English text and the layout direction control.

## Check a failed software result

1. In a separate Lab project follow the [failed software result](execution-state.md#try-a-failed-software-result) through recording Merged and Failed with the CRC test evidence.
2. Prepare a review of Run 10G. Inspect the failed result and its recorded source. Fill the returned report from the template with claim `unmet`, citations `["E1"]` and actual "CRC failed in run 7". Compare. Expect Unmet.
3. Change only the claim to `verified` and compare. Expect Conflicting and Further review needed. The merge claim cannot establish readiness.
4. Try a report from Home in Lab. Expect a revision or target conflict. For a revoked source use [the source gap example](execution-state.md#failure-and-access-checks). Reopen the review and check that the unavailable reference shows a gap with no original text or locator.

## Local contract

GET `/api/readiness` lists assigned tasks and selectable decisions in the current project. POST `/api/readiness/preview` takes `task`, ordered `decisions` and optional `handoff_revision`. POST `/api/readiness/compare` adds `report` with the exact returned project, task and revision. All calls use the app's local and project headers. Preview and comparison are read operations with no saved assessment. The revision combines the P4 project revision, P3 snapshot and decision selection. Changes elsewhere in the same project may require a new review. When supplied, a handoff token is compared as a reported revision. Runtime handoff delivery and credentials remain outside this slice.

Each finding names a criterion, claim, severity, citations, actual and correction. The app maps citations to reviewed records. A P4 failure is evidence for an unmet criterion. A passing result requires prior P4 verification and current evidence. A reviewer's claim alone leaves it unknown. The P4 runtime has no formal exemptions, so an inapplicable claim cannot satisfy a criterion. A claimed conflict citing a selected decision stays visible for owner review. The stored decision text is never interpreted automatically.

Readiness depends on reconciled criteria, fresh execution evidence, cleared prerequisites and any supplied handoff revision. An omitted handoff or decision is shown as unknown. Acceptance is read independently from P4. Assessment does not change it, start work, scan files or call a model. Copy prompt text and paste the report explicitly. Compare only information the reviewer is authorized to receive.

After building, run the focused checks with `$env:FOREST_BROWSER = "msedge"` and `.\.venv\Scripts\python.exe -m pytest -q tests/test_readiness.py tests/test_readiness_browser.py`. Use the [full checks](quick-capture.md#automated-checks) for integration.
