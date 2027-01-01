# Tasks and commitments

Use [local setup](quick-capture.md) on a trusted machine. To test with an empty inbox, set `$env:FOREST_DATA_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())` before starting the server. Keep that PowerShell window for restarts. Use only synthetic examples.

## Two tasks from one capture

1. Start a [session](activity-sessions.md) for Project A with next action "Run 10G test". In Quick capture save "Project B's signal classification display is incorrect. Please inspect both backend and frontend and fix it soon."
2. Choose **Interpret** and **Confirm classification**. Open **Tasks** and verify the list is still empty. Close it. On the original capture choose **Create tasks**. The confirmed project is an editable default. A classification is optional. "Soon" supplies no due date.
3. Enter "Investigate backend classification". Select **Commitment** and choose yesterday in **Due date**. Click **Add another task**. Enter "Correct frontend display" and leave the date empty. Both tasks should show Project B.
4. Choose **Review changes**. Inspect the original and both drafts. **Back** allows edits. **Close** discards unsaved work. Only **Approve changes** commits the batch. Expect two open tasks, one overdue commitment and one without a date. The Project A session remains active.
5. Close the dialog. Save "Reproduced on build 42" as another capture. On that entry choose **Link task**, select the backend task and review and approve. Open **Linked captures (2)** to inspect both original texts, times, IDs and origins. The frontend task still has one capture. No third task was created.
6. In the inbox, open the backend task by its title from either capture. Choose **Edit task**, set Status to Done and review the before and after values. Approve. Inspect **Change history** for creation, linking and revision. In **Tasks**, the Commitment filter still includes this task. Overdue excludes it.
7. Restart the server with the same data directory and reload. Check both directions of the links. Try editing the same task in two tabs. Approve a change in one, then submit the stale review in the other. The stale edit must fail. Reload before reviewing the latest version.

## Behavior and limits

A commitment is a user-marked task. Project can be a text label or an explicit link to a registered project. A due date is an optional calendar day. The overdue filter compares unfinished tasks against the browser's local day when the view renders. Day display uses the selected locale. Task approval never infers deadlines, changes priorities, switches sessions or writes externally. Use [Review switch](activity-sessions.md#review-an-interruption) on an unfinished task for a separate decision. Reopening a completed task uses the same edit flow.

Open [Execution state](execution-state.md) in the task's project to assign work, record evidence or review acceptance. A Done status does not establish acceptance. Reconfirm the assignment after changing the underlying task revision.

Use [Choose project](projects.md) to link a stable ID or create one inline. **Unassign** clears the link in the draft. A matching text label alone cannot establish identity. Approving a project name never approves a task. For interruption review, open the matching [activity scope](projects.md#activity-scope).

This version targets small local collections. Records and history are plain text. Use a page reload to see another tab's changes. Links are additive. Deletion, unlinking and automatic entity matching are outside this slice. No source file is read when a stored capture is displayed.

## API and verification

GET /api/tasks returns events newest first. Group by task ID for the current state and use non-null capture IDs across the history for evidence links. POST /api/tasks accepts an approval UUID in id, approved=true and one action.

- create takes a capture ID and 1–50 tasks. Each requires a title. Project, status, commitment flag and ISO calendar due date are optional. All drafts commit or roll back together.
- edit takes a task ID, previous event sequence and replacement fields. The UI sends the complete reviewed fields.
- link takes a task ID, previous event sequence and a capture ID. A capture can be linked once per task.

Retry an uncertain save with the same approval ID and unchanged payload. Changed ID reuse, stale edits and duplicate links return 409. Deliberately approving a fresh batch creates new tasks even with identical titles. See [automated checks](quick-capture.md#automated-checks) and tests/test_tasks.py.
