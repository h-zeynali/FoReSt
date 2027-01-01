# Activity sessions and Resume Packets

Use [local setup](quick-capture.md) on a trusted machine. In PowerShell, set an isolated directory before starting the server. Keep that terminal for restarts.

```powershell
$env:FOREST_DATA_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
pnpm build
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8000
```

## Switch and return (AC-06)

1. Open [FoReSt](http://127.0.0.1:8000) and choose Sessions. Enter activity FPGA, objective Validate UDP throughput and next action Run 10G test. Start session. A pack is optional. The focus button above Quick capture shows the last saved work. Saving a capture does not switch activities.
2. Enter Completed work = Verified 1.5 Gbit/s, Pending work = Check CRC, Decisions = Use UDP, Problems / blockers = Missing cable. Save progress. Save & pause requires a stopping point. Enter Bench 2, line 17 and pause. Check the packet before continuing.
3. Start Budget with objective Review costs and next action Call vendor. Stop the server with Ctrl+C. Repeat only the server command above and reload. Open the focus button and check Budget. Pause at Page 4.
4. Choose Resume · FPGA. Verify the original stopping point, decisions, pending work and next action. Check Session history for both activities. Switch layout direction and try mixed-direction text including file paths.
5. In two tabs load the active session. Save progress in one and attempt to pause in the older tab. Expect refusal. Copy any unsaved edits before reloading. On a storage failure keep the draft, restore access and retry. A lost response can mean a successful save, so check history before reapplying.

## Evidence check

Follow [Knowledge and Context Core](knowledge-context.md) to create a pack for the exact same activity. Select v1 and save a pause. Revise knowledge and build v2 separately. Reopen Sessions. Inspect Pinned evidence for v1 and the separate newer versions and revisions. Resume should still select v1. Missing context data leaves the saved work readable with a gap. No external files are read or refreshed.

## Review an interruption

Use the isolated setup above. For AC-05, keep the same browser and data directory throughout.

1. In **Sessions**, start Project A with objective "Validate UDP throughput" and next action "Run 10G test". Choose **Review priorities**, select Normal, enter "Reserved bench time" and **Confirm priority**.
2. In Quick capture save "Project B needs a backend review". Choose **Create tasks**. Enter "Check backend logs", project "Project B", select **Commitment** and set yesterday as the due date. **Review changes** and **Approve changes**. Close the dialog. Project A is still active.
3. Choose **Tasks** → **Review switch** on this task. Check the editable destination, then **Compare activities**. Expect "Consider switching" with a deadline explanation. Choose **Continue current activity**. Check A, its next action and Normal priority. **Interruption history** shows the recommendation and the different choice.
4. Select the same **Incoming task**, compare again and choose **Schedule for later**. Today's date cannot be saved. Pick tomorrow and **Save review date**. Restart the server with the same directory and reload. Check **Scheduled reviews** in Sessions. No task date changed. This list has no background notification.
5. Compare again and choose **Switch now**. **Approve switch** stays disabled until A has an objective, next action and stopping point. Set Stopping point to "Bench 2, line 17" and change Next action to "Repeat 10G test". Approve without saving separately. B starts with the task title. The scheduled review clears.
6. In B, enter a stopping point and **Save & pause**. Choose **Resume · Project A**. Check the edited next action, stopping point and priority. A subsequent switch to B offers **Return plan** to resume B's saved work instead of starting fresh.
7. For a conflict test, compare in one tab and edit the task in another. Approval in the first tab must fail without pausing A. Copy unsaved edits before reloading. See [rules and API](workflows/activity-resume-workflow.md#interruption-review).

## Contract and limits

GET /api/sessions returns newest first. POST requires approved=true, previous (latest seq or zero), exact activity and action. Start, save and pause send a packet. Resume copies the latest paused packet on the server. A single SQLite transaction checks the sequence and active activity before appending. A stale operation returns 409. Manual starts require a successful pause. A reviewed task switch commits both steps together. Start creates fresh work even for a known name.

One active session per local database. Saving is explicit. Restart preserves the last committed checkpoint. Unsaved fields do not survive a reload. Session history targets small collections. Reopen Sessions to reload local knowledge. Later revisions use local approval timestamps. No inference about deadlines, priorities, unrelated captures or changes outside the database.

## Session evidence in a request

The [manual desk](manual-ai-desk.md) starts with pack statements. [Select context](context-selection.md) can include specific fields from one explicitly chosen checkpoint. Review the date and any version mismatch before quoting an earlier stopping point.
