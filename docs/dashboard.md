# Project dashboard

Use **Dashboard** for a portfolio of registered projects and a drill-down to dated task and evidence records. The browser reads the [project registry](projects.md), [linked evidence](linked-knowledge.md), [execution state](execution-state.md) and [Sessions](activity-sessions.md). Review AC-30 and AC-31 under [acceptance scenarios](requirements/acceptance-criteria.md#proposed-project-continuity-checks).

## Start a synthetic trial

Use the P5 branch or a revision containing it. In PowerShell, run from the FoReSt checkout with the [local prerequisites](quick-capture.md). Keep this window and data directory for a restart.

```powershell
uv sync --locked
pnpm install --frozen-lockfile
pnpm build
$env:FOREST_DATA_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8000
```

Open [the local app](http://127.0.0.1:8000). If PowerShell cannot find pnpm, use [the update instructions](quick-capture.md#update-the-web-interface-after-pulling).

## Compare two projects

1. In Home, follow [the inspection](execution-state.md#try-a-home-inspection) through verifying and accepting Arrange inspection. Stop before reassigning it. Add a task "Book electrical check" in Home with a due date of your choice. Assign it in Execution state with the next step "Call electrician" and Arrange inspection as its dependency.
2. In Lab follow the [failed software result](execution-state.md#try-a-failed-software-result) through recording Merged and Failed on Run 10G. For the simplest count test, use just Run 10G without a prerequisite. Start a Lab [session](activity-sessions.md) with next action "Retest CRC". Optionally register Family and Learning with no tasks.
3. In **Dashboard** expect **In focus** to show Lab, Home to show one Accepted and one Pending, and Lab to show one Needs review and zero Accepted. Read Home's next action, worker, nearest open deadline and latest verified and accepted results. Family and Learning appear with zero counts. Try **Find projects** and clear the search.
4. Click Lab's **Needs review** count and expand Run 10G. Inspect the reported Merged status, failed check, revision and **View evidence** citation. Return to the portfolio. Click Home's Accepted count and expand Arrange inspection. Inspect its dated verification and acceptance. **Open project workspace** selects Home using the existing scope confirmation. Open **Linked knowledge**, **Execution state** or **Readiness assessment** there for the corresponding workflow. The Lab session remains in focus.

## Check changed or unavailable evidence

1. Open a second tab under Home with the dashboard closed. In the first tab open Home's Accepted list on the dashboard. In the second tab revise Inspector report in Linked knowledge. Return to the first tab. Focusing it or waiting for the next visible-tab update refreshes saved local records. The Accepted count drops, the Needs review count rises and the dated acceptance decision remains available. The drill-down shows the pinned revision and Evidence changed.
2. For a revoked source, use an imported observation as the evidence before review and acceptance. Follow [the source gap walkthrough](linked-knowledge.md#review-a-source-gap-and-a-stale-edit) to disable it. The Dashboard shows Evidence unavailable and hides the text, locator and capture ID. The dashboard reads the stored source registry, so this check requires no file scan.
3. Restart the server with the same data directory. Reopen Dashboard and verify the source gap, previous decision and focused session. Check the locale and RTL layout with mixed-script project and task titles. Select **Reload** to retry if the local API becomes unavailable.

## Read model

- Each task belongs to one count. **Accepted** uses current P4 acceptance. **Blocked** includes an explicit blocker, task blocked status or an unaccepted dependency. **Needs review** covers reports, changes requested and stale or missing execution evidence. **Pending** covers other accessible work. **Unavailable** is an opaque task gap. Task status and reported merge appear separately.
- The next action uses the nearest dated task with an actionable next step. If no such action exists, it can surface a blocker. An unknown value remains visible. Deadlines are calendar days in the browser's locale. Current verification, previous acceptance and report times come from persisted events.
- GET `/api/dashboard` returns the portfolio and focused session. Supply `selected` with a registered project UUID to include that project's detail in the same SQLite snapshot. GET `/api/dashboard/{project}` returns just the requested project details. These read routes follow the existing trusted local app boundary. They exclude unassigned tasks and preserve the P3/P4 evidence restrictions.
- The open dashboard reads on focus and every 12 seconds while visible. All values come from the local database. No source scan, session switch or execution approval is triggered. This view targets small local collections. P6 handoff delivery is a separate workflow.

After building with [the local setup](quick-capture.md), run `.\.venv\Scripts\python.exe -m pytest -q tests/test_dashboard.py tests/test_dashboard_browser.py`. Set `$env:FOREST_BROWSER = "msedge"` before the run to use installed Edge.

Open [Handoff preview](handoff-preview.md) in an assigned task's details to inspect the proposed handoff and select linked evidence.

After reviewing the text, approve a [local package](handoff-delivery.md) and open it to copy the saved version.

Open [Worker returns](handoff-return-review.md) to record a report against an approved package and compare proposed next steps or blockers with current state.

Record a decision on each proposal and [confirm application](handoff-return-decisions.md#apply-an-approved-proposal) separately to update the task direction.
