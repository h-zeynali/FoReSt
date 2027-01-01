# Execution state

Use **Execution state** to see who is responsible, what was assigned, what the worker reported, what evidence supports each check and what the owner actually accepted. P4 covers [AC-30 and the evidence portion of AC-31](requirements/acceptance-criteria.md#proposed-project-continuity-checks). The [Dashboard](dashboard.md) summarizes current acceptance and evidence gaps across projects and links to the dated records.

## Start a local trial

Use the P4 branch or a revision containing it. From the repository root with [the setup prerequisites](quick-capture.md), run in PowerShell. Use synthetic data on a trusted machine. The random directory keeps this trial separate from your usual inbox. Keep this window open for restarts.

```powershell
uv sync --locked
pnpm install --frozen-lockfile
pnpm build
$env:FOREST_DATA_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8000
```

Open [the local app](http://127.0.0.1:8000). After setup, the workflow works offline. There are no external calls or changes to the focused session.

## Try a home inspection

1. Open **Execution state** in Unassigned. Expect a project prompt. Close. Use **Change scope**, **+ New project**, enter Home, then **Create project** and confirm the switch. Check **Activity scope · Home**.
2. Save "Check the inspection" in Quick capture. Choose **Create tasks** and enter "Arrange inspection". Use **Choose project** to select Home explicitly, **Review changes**, **Approve changes**, then close Tasks. A typed label alone cannot attach the task.
3. In **Linked knowledge**, choose **New record**. Set Record type to Evidence, Statement to "Inspector report" and reference to "Visit 7, roof and wiring notes". **Confirm record** and close. See [the evidence guide](linked-knowledge.md) for controlled sources.
4. Open **Execution state**, select Arrange inspection and choose **Assign work**. Use these values.

| Field | Example |
| --- | --- |
| Accountable owner | Alex |
| Assigned worker | Field team |
| Worker type | Team |
| Scope | Inspection only |
| Exclusions | No purchase |
| Expected deliverable | Inspection notes |
| Acceptance criteria | Enter Roof safe and Wiring safe on separate lines |
| Next step | Visit on Monday |

5. **Confirm assignment**. Expect revision 1 in an empty project. Open **Record report**. For Roof safe select Passed and Inspector report. Check the preview. Leave Wiring safe at Unknown with no evidence. Confirm report. Expect revision 2, Missing evidence and Not accepted. Verify checks is unavailable. A failed result also prevents verification.
6. **Record report** again. Select Passed and the report for **both** criteria. Set the next step to "Review visit". Confirm. Inspect **View evidence** for the recorded date, version and reference. Choose **Verify checks**, enter "Both checks covered" and **Confirm verification**. Expect Verified and Not accepted. Choose **Accept outcome**, enter "Visit verified" and **Confirm acceptance**. Expect revision 5 and Accepted. Inspect **Machine-readable state**. The project revision, task ID, assignment, current decision and earlier revisions are available together.
7. **Revise assignment**, change the worker to "Second reviewer" and **Cancel**. Revision 5 remains. Repeat and **Confirm assignment**. Expect revision 6 with a new assignment, no current report and Not accepted. **Earlier revisions** retains Field team, both reports, verification and the prior decision. Try mixed Persian and English, the layout direction button and Persian dates.
8. Stop with Ctrl+C, repeat only the server command, reload the project URL and verify revision 6. Open Family and Learning as separate projects. Assign a reading task to yourself in each. Leave Next step empty and enter "Await book" as Blocker. Each project starts at revision 1. Home remains independent. No Git reference is required.

## Try a failed software result

- In a new Lab project create two explicitly assigned tasks, "Prepare bench" and "Run 10G". In Linked knowledge create a Test result with statement "CRC failed" and reference "Commit abc1234, run 7". In Execution state assign Run 10G with criterion "No CRC errors", dependency Prepare bench and next step "Review run 7". Try making Prepare bench depend on Run 10G. The cycle must fail.
- Record **Merged** progress with **Failed** and the test result. Expect the merge claim, failed check, outstanding dependency and Not accepted together. **Request changes** requires a reason. Correct the test in Linked knowledge and reload Execution state. The earlier reference remains pinned and appears changed. Submit a fresh report after checking the new result. A blocker must be cleared in the new report before verification.
- Assign and separately report, verify and accept Prepare bench with appropriate evidence. Return to Run 10G, verify and accept only after all checks pass. Revise the assignment on Prepare bench. Run 10G now requires review too. After the dependency is accepted again, submit a fresh report on Run 10G and repeat review. Marking a task Done in Tasks never performs any of these actions.

## Failure and access checks

- Use [the source example](linked-knowledge.md#review-a-source-gap-and-a-stale-edit) to create a scoped observation from an imported excerpt. Use the observation as evidence for one passing criterion. Verify and accept. Disable its source, then reopen Execution state or use **Reload**. Expect Evidence unavailable, prior acceptance requiring review and no source text or locator in the current or historical evidence. The decision remains dated. This uses the saved source registry without reading or rescanning the original file.
- Open an assignment in two tabs. Confirm a change in one, then submit the old revision in the other. The stale write must fail. Reload and review before re-entering changes. For an interrupted save, retry without editing. The same approval has at most one effect. Closing, reloading or switching tasks discards unsaved fields.
- Editing a task, including its status, changes the reviewed task revision. Reconfirm the assignment before reporting again. A moved or restricted task leaves a gap in its old project's execution history. Viewing state never moves a task or starts or pauses a session.

## Local API and decisions

GET `/api/execution-state` with `X-Forest: 1` and `X-Forest-Project` set to the registered UUID returns the same JSON as the UI. Revision 0 denotes no approved P4 writes. The project revision advances once per approved event. The separate P3 stamp covers changes to tasks, record revisions and source visibility. The response includes the as-of date of the last P4 change, current tasks, per-task history, evidence options, gaps, waiting dependencies and derived acceptance. A missing assignment stays explicit. A null task is unavailable.

POST to the same route with those headers, a fresh approval UUID in `id`, `approved=true`, task key, `previous` project revision, reviewed `stamp` and one action.

| Action | Required input and effect |
| --- | --- |
| assign | Owner, worker, role (person, team or ai), scope, deliverable and 1–50 distinct criteria. Optional exclusions and same-project task dependencies. Starts a fresh assignment even for a reassignment. |
| report | Progress (reported or merged) and one ordered check per criterion. Each check has result pass, fail or unknown. Pass and fail require an accessible P3 evidence key. The server pins its revision. |
| verify | Owner reason after a report. Requires all checks passing, all evidence current, no blocker and every dependency currently accepted. Pins accepted dependency revisions. |
| accept | Owner reason and a current verified revision. Acceptance is a separate explicit decision. |
| return | Owner reason for requesting changes to a reported outcome. A new report is required for verification. |

Assign and report require a nonblank next_step or blocker. The server serializes writes, rejects stale or conflicting approvals with 409 and rejects invalid fields or dependency cycles with 422. Replaying a successful approval returns the current snapshot. The first write creates the local append-only execution_events table. Assignment and event revisions are project-local. Task and evidence revisions remain in their original stores. P4 dependencies are explicit prerequisites for acceptance. Descriptive P3 links never silently become gates.

Use `accepted` for current validity and the dated action for historical intent. A later source or prerequisite change can invalidate current acceptance without rewriting the decision. Recheck with Reload after changes elsewhere. This local contract targets small collections. It neither contacts workers nor authenticates their labels, grants access, inspects Git, runs tests or interprets evidence text. The local user records the checks and decisions. Independent typed notes, displayed copies and original data retain their existing access behavior. Storage is local plain text. Runtime handoff and independent assessment remain separate.

## Automated checks

After building, with Edge installed, run the focused suite or follow [the full checks](quick-capture.md#automated-checks).

```powershell
$env:FOREST_BROWSER = "msedge"
.\.venv\Scripts\python.exe -m pytest -q tests/test_execution_state.py tests/test_execution_browser.py
```
