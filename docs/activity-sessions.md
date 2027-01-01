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

## Contract and limits

GET /api/sessions returns newest first. POST requires approved=true, previous (latest seq or zero), exact activity and action. Start, save and pause send a packet. Resume copies the latest paused packet on the server. A single SQLite transaction checks the sequence and active activity before appending. A stale operation returns 409. Save & pause must succeed before starting another activity. Start creates fresh work even for a known name.

One active session per local database. Saving is explicit. Restart preserves the last committed checkpoint. Unsaved fields do not survive a reload. Session history targets small collections. Reopen Sessions to reload local knowledge. Later revisions use local approval timestamps. No inference about deadlines, priorities, unrelated captures or changes outside the database.

## Session evidence in a request

The current [manual desk](manual-ai-desk.md) uses pack statements. The [proposed checkpoint option](plans/context-selection-assembly.md#evidence-contract) would allow selected fields from one explicitly chosen checkpoint. Review the date and any version mismatch before quoting an earlier stopping point.
