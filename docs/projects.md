# Project registry and shared picker

P1 covers [AC-27](requirements/acceptance-criteria.md#proposed-project-continuity-checks) in navigation and task review. P2 extends the picker to [activity scope](#activity-scope). Assigning a task never switches activity. [Linked knowledge](linked-knowledge.md) uses the selected project to trace decisions, evidence and work. [Execution state](execution-state.md) reviews the selected project's tasks without changing the focused session.

## Manual check

Follow [local setup](quick-capture.md). After switching branches run `pnpm build`. For an isolated trial in PowerShell, set `$env:FOREST_DATA_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())` once before starting the server. Keep that window for restarts.

1. Save "Check property listing" in Quick capture without assigning a project. Choose **Create tasks** and enter "Arrange inspection". Type "Home Search" into Project. This is a label only. Choose **Choose project**, then **+ New project**. Cancel and close the picker. Verify the draft survives and nothing was created.
2. Repeat and select **Create project**. The project is saved immediately and selected in the draft. The task still needs **Review changes** and **Approve changes**. Approve and close Tasks.
3. Open **Projects**, search for "home", select Home Search and record its ID. Check the linked task. **Rename project** to "Home Search 2027" and **Save new name**. Verify the same ID and both names under **Name history**.
4. Choose **Back to projects** and try to create "HOME   SEARCH 2027". The duplicate must fail. Cancel and close. Restart the server using the same directory and reload. Open Tasks. The current task shows the new name and **Change history** retains the old one.
5. In **Edit task**, choose **Unassign** then **Choose project**. Search and select the existing project. Review. Rename that project in a second tab before approving the task. Approval must fail. Go back, reselect the renamed project, review and approve.
6. Try an English and Persian name with digits and a joiner in RTL. Create a second task with the same text label but no selection. Only explicitly linked tasks appear under the project. Changing or clearing an assignment needs task approval. Closing an unsaved draft does not undo a separately approved project creation.

## Identity and API

GET /api/projects returns approved events newest first. The first per project_id is current. POST /api/projects requires approved=true, a client UUID in id and name (1–120 characters). Create omits project_id and starts at previous=0. Rename supplies the stable project_id and latest event seq in previous. An unchanged retry returns the same project ID and current history. Stale revisions, conflicting approval reuse and duplicate current names return 409.

The local registry compares current names using Unicode NFC, case folding and collapsed whitespace under the SQLite writer lock. Preserve original spelling for display. Internal joiners, script differences and accents remain significant. Old names remain in history and may be reused. No fuzzy matching or automatic label migration. The registry targets small trusted local collections. Reload for other tabs' changes.

Task create and edit may supply project_id, project_revision (the selected seq) and the exact name in project. The server verifies all three together. A registered assignment requires explicit null project_id to detach. The first linked write adds two nullable columns without mapping existing labels. Link-capture events preserve the original assignment. Resolve current names by ID for display and retain recorded names for history. See [automated checks](quick-capture.md#automated-checks) and tests/test_projects.py.

## Activity scope

Choose **Change scope** above the main navigation. Select an existing project or create one inline. Confirm reloading this tab after saving drafts. The project ID stays in the URL across reloads. **Open unassigned** returns to the original workspace. Selecting a project for viewing never assigns a capture or switches an active session.

Knowledge, versions, session packets, priorities, and request and reply history use the selected project and exact activity name. One session can be active across the local database. Use **Return to active scope** and save a pause there before starting elsewhere. Task interruption review requires the task's current project scope. Inbox, sources and task lists remain shared. This is organizational separation on a trusted single-user machine, not access control.

### Try AC-27 and AC-28

1. Use the isolated setup above. Create Home and Work. Under Home, save "Inspect roof" in Quick capture. Choose **Add knowledge**, enter activity Review, select Proposal, enter "Ask for roof report" and **Confirm knowledge**. **Review build** and **Approve build**. In Sessions start Review with next action "Call inspector", set a priority and pause with a stopping point.
2. Repeat in Work using Review and "Check release tests". Expect an independent v1, no Home priority or checkpoint, and a separate [request history](manual-ai-desk.md). Save a manual request for Work without sending it. Reopen Home. Confirm only Home evidence appears and resume restores "Call inspector". Pause again.
3. In Unassigned, save a distinct Legacy activity and pack. In Home, choose **Map existing activity**, select Legacy, **Review mapping**, then **Cancel**. Verify the old pack remains in Unassigned. Repeat and **Confirm mapping**. After reload, its original version appears in Home only. A mapping into a same-name destination must fail. Try changing the history in another tab before confirming. Reopen the mapping after a conflict.

### Scope contract

Send X-Forest-Project with a registered UUID on context, session, interruption and AI desk requests. Omission selects unassigned records only. The server resolves exact names to stable internal keys under the write lock. Existing foreign keys and version references remain unchanged. Other projects cannot supply packs, comparisons, exchanges or checkpoints for this scope.

GET /api/activity-scope returns unassigned names and impact counts. GET /api/activity-scope/active identifies the scope holding focus. POST /api/activity-scope requires an approved mapping with activity, project_id, project_revision, project name in project and reviewed counts. It binds the entire existing activity once. Pause first. Changed counts, stale project revision and collisions require review. The binding is permanent in this version. The original unassigned name stays reserved. No automatic split or merge. Prior interruption records follow the originating activity. Task labels require separate assignment. Reload other tabs after changes.
