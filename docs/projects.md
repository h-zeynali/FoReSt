# Project registry and shared picker

P1 covers [AC-27](requirements/acceptance-criteria.md#proposed-project-continuity-checks) in navigation and task review. Sessions, context and AI history still use activity names. Give activities distinct names across projects until P2. Assigning a task never switches activity.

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
