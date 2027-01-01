# Knowledge and Context Core

Follow [local setup](quick-capture.md). After switching branches, stop any old server, run `pnpm build` and restart the Python server. For an isolated example use PowerShell in the repository root:

```powershell
$env:FOREST_DATA_DIR = "$HOME\.forest-demo-003"
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Reuse this directory on restart. The default inbox remains available by starting in a fresh terminal without the override. Use synthetic data on this single-user, unencrypted, loopback-only service.

## Reproduce the [historical pilot](product/fpga-pilot.md)

1. Save one Quick Capture: "Observed 1.5 Gbit/s. UDP proposed. Is the interface 10G?" This alone creates no knowledge.
2. Select Add knowledge. Use activity FPGA, type Proposal and statement "UDP". Expand Original capture to check the source. Cancel once and verify no new knowledge. Repeat and select Confirm knowledge.
3. Return to Quick capture. Use Add knowledge on the same record for FPGA, Open question, "10G?". Confirm. The Live preview has two items. Their types express uncertainty. Confirmation records the user's interpretation without converting it into a fact.
4. Review build, then Cancel. Saved versions remains unchanged. Review build again and Approve build. Version 1 contains two items with expandable original evidence. To check AC-07, optionally repeat from Live preview with no changes and compare for No changes.
5. In Live preview, Revise the question to "Confirm interface?" and confirm the revision. Archive the UDP proposal and confirm. From the same capture add Observation "1.5 Gbit/s" under FPGA. Review and approve another build. Expect Added, Revised and Removed relative to the preceding version (AC-08).
6. Select Version 1 and No comparison. The proposal and initial question are intact. Reopen after restarting the server and browser. Switch layout and date format. Check source text, timestamps and versions.
7. For a stale preview test, open two tabs for FPGA. Begin Review build in one, confirm a revision in the other, then approve in the first. Expect rejection and no extra version. Reload and review before retrying.

## Limits and invariants

- Within each [project scope](projects.md#activity-scope), activity names are exact and case-sensitive with outer whitespace trimmed. Each item cites one local capture. Several items can cite the same capture. Kind and statement are revisable. Source and activity remain fixed. Archive is permanent for this item, retains its history and excludes it from later builds.
- A live preview is a read of current revisions. A build requires explicit approval of that exact ordered set and previous pack version. No AI, scanning, external writing or automatic rebuild. A saved version can be empty after all items are archived.
- The API reads history at GET /api/context. POST /api/context/items and POST /api/context/packs require explicit approval. The first approved write adds tables in the existing SQLite file without converting captures. Revisions and pack membership are append-only through the API. Versioning relies on immutable local records, not external links. Keep the whole database together.
- A delta describes the displayed version relative to Compare with. Removed items are comparison evidence and do not count toward the displayed version. Activity recovery is the only purpose in this slice. No general entity graph, search, restore, export or draft persistence. Small histories are loaded in memory. Reload to reconcile after an uncertain result.

## Using a version in a request

Open the [manual desk](manual-ai-desk.md) and choose a saved version to review its statements. [Select context](context-selection.md) lets two questions use different subsets of that same version. A selected subset belongs to the individual request. Comparing pack versions still compares the full saved memberships.
