# Approve and deliver a handoff manually

An approved package freezes the ten-section [dashboard preview](handoff-preview.md) for a specific project, task and assigned worker. Each task has its own version numbers. The local database retains the exact approved text, recipient, time, revisions and selected evidence references. Use synthetic data for these exercises.

## Set up an isolated trial

From the repository root in PowerShell, use the [local prerequisites](quick-capture.md). Keep this terminal and the same data directory for restarts. Port 8001 allows a second server alongside your regular FoReSt session.

```powershell
uv sync --locked
pnpm install --frozen-lockfile
pnpm build
$env:FOREST_DATA_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8001
```

Open [the trial workspace](http://127.0.0.1:8001/). To restart, rerun only the last command after Ctrl+C. Keep the environment variable unchanged.

## Home inspection

1. Create a Home project. Save a Quick Capture such as "Arrange a visit", choose **Create tasks**, enter "Inspect roof", use **Choose project** to select Home and approve the task.
2. Open the Home scope and **Execution state**. Select Inspect roof and **Assign work**. Set accountable owner Sam, assigned worker Lin, worker type Person, scope "Check roof only", exclusion "No purchase", deliverable "Inspection report", criterion "No water damage" and next step "Call inspector". Confirm the assignment.
3. In **Linked knowledge**, add Evidence named "Roof photos reviewed" with reference "Visit 7". In the record details use **Add link** with relation Supports, select Inspect roof and confirm. See [linked knowledge](linked-knowledge.md) for details.
4. Open **Dashboard**, **View project** for Home, expand **Inspect roof · Pending** and click **Handoff preview**. Select the Visit 7 evidence and **Generate preview**. Read the text and check the recipient and exclusions. Observe that **Approve and save package** stays disabled until you check the review box. Close the preview and reopen before approving to verify there is no version yet.
5. Regenerate, confirm review and click **Approve and save package**. Expect Version 1 under **Approved handoffs**. Nothing has been copied. Click **Open package · Version 1**. Confirm that Lin and the exact reviewed text appear. Click **Copy approved text**. Paste into a disposable local text editor and compare it with the package. Deliver by pasting to the intended channel yourself when ready.
6. Restart the trial server and repeat **Open package · Version 1**. Verify the same text and approval time. Inspect Execution state and Sessions to verify that package approval and copying leave both intact.

## Software team and a second version

1. In a separate Lab project create a linked task "Review DMA retry". Assign a team named Firmware QA. Set scope "Inspect retry behavior on the test bench", exclusion "No production deploy", deliverable "Bench report", criterion "No dropped packets" and next step "Run packet loss test". Link Test result "Baseline CRC passed" with reference "Commit abc1234, run 7".
2. Save an approved package for this task. Verify that Home evidence and previous versions do not appear in the Lab preview or package list.
3. Record a P4 report with the new result and next step "Run again under load", preserving the assignment and selected reference. Generate and approve a fresh preview. Version 2 contains the new next step. Open Version 1 and verify that it retains the old text and shows the earlier-revision notice. A report remains separate from verification and acceptance.
4. In a second tab reassign the task to Firmware Review. Try reopening or copying Version 1 in the first tab. Expect the old package to remain listed with its original recipient while delivery is blocked. Approve a newly generated package for the new worker.

## Stale review and revoked access

- Generate a preview for an assigned task. Revise or unlink a chosen reference in another tab before approval. The old review must fail. Reload the scope and generate again before saving a version.
- Follow the [controlled source trial](source-registry.md) to import an excerpt. Link a scoped observation from that excerpt to a task, approve a package containing it, then disable its source in another tab. The saved version remains in local history. Opening or copying it is blocked and its text is cleared. Generate and approve a new preview omitting that reference. Already copied text cannot be recalled.
- If a save reports that its outcome is unconfirmed, retry the same approval without editing. The same approval ID returns the existing version. Refresh Approved handoffs to check the outcome after closing or reloading. If the browser denies clipboard access, the verified approved text stays selectable for manual copy.

## Local contract

GET and POST `/api/dashboard/{project}/tasks/{task}/handoff/snapshots` list metadata or save an explicitly approved preview. Approval includes a UUID, the current scope stamp, evidence selections and the preview's review stamp. The server regenerates text inside a write transaction and checks the stamp before appending. The client never supplies the stored text. An exact approval retry returns the prior receipt.

GET `/api/dashboard/{project}/tasks/{task}/handoff/snapshots/{id}` returns frozen text after rechecking the task, assignment and selected references under the original project scope. Changed or unavailable references, a new assignment or a changed task revision block disclosure. Other execution changes may mark the package as earlier. The UI repeats the check immediately before a clipboard write. Local storage uses plain text. FoReSt records approval time and intended recipient. It cannot observe an external paste, send or receipt. Use [Worker returns](handoff-return-review.md) to record the returned report and preview differences. Applying changes remains separate.
