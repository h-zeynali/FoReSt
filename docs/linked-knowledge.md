# Linked knowledge

P3 covers [AC-29](requirements/acceptance-criteria.md#proposed-project-continuity-checks). Use a project's **Linked knowledge** button to answer questions like "Which test supports this requirement, and what decision was in force when we linked it?" References are entered locally. FoReSt does not fetch a PR, run a test or infer acceptance.

## Start a synthetic trial

Use the P3 branch or a revision containing it. From the repository root in PowerShell with [the local prerequisites](quick-capture.md), run the following. Keep the same PowerShell window and data directory for restarts.

```powershell
uv sync --locked
pnpm install --frozen-lockfile
pnpm build
$env:FOREST_DATA_DIR = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8000
```

Open [FoReSt](http://127.0.0.1:8000). **Linked knowledge** in Unassigned prompts for a project. Close it. Use **Change scope** and **+ New project** to create "Lab" and select it. Confirm the scope change. Check **Activity scope · Lab**.

## Trace a software result

1. Save "Check line rate" in Quick capture. Choose **Create tasks**. Enter "Run bench", use **Choose project** to select Lab, then **Review changes** and **Approve changes**. Close Tasks. Typing a project label alone leaves the task outside the graph.
2. Open **Linked knowledge**. In **Execution** select Run bench. Its ID begins with `t:`. The title, status and history come from Tasks. For each row below choose **New record**, select **Record type**, enter the **Statement** and any required reference or rationale, then **Confirm record**. Use invented references.

| Record type | Statement | Reference or rationale |
| --- | --- | --- |
| Requirement | Reach 10G | |
| Feature | Fast transfer | |
| Component | MAC | |
| Pull request | PR 14 | Lab repo, commit abc1234 |
| Test result | Passed | Bench run 7, commit abc1234 |
| Decision | Use fiber | Lower loss on a long run |

3. **History** lists all records. Use **Find records** to select each first item below. Click **Add link**, choose **Relationship** and **Related record**, then **Confirm link**. Repeat for each row.

| Start | Relationship | Related record |
| --- | --- | --- |
| Fast transfer | Implements | Reach 10G |
| MAC | Supports | Fast transfer |
| PR 14 | Implements | MAC |
| Run bench | Depends on | PR 14 |
| Passed | Verifies | Run bench |
| Use fiber | Informs | Reach 10G |

4. Select **Architecture** and Reach 10G. Follow **Implemented by** to Fast transfer, then MAC, PR 14, Run bench and Passed. Inspect the run and commit. Follow the same path back. The relation label reverses. Switching between **Product**, **Architecture**, **Execution** and **History** changes the list but preserves the selected ID, detail and connections. Try RTL layout, Persian dates and a mixed-script statement.
5. On Use fiber select **Replace decision**. Enter "Use copper" and "Short run". Confirm. Check **Revision history** for both dated reasons on one ID. Open **Linked revisions** on the connection. Expect **Earlier revision linked** and the original reason. On Reach 10G the connection now leads to Use copper. To pin the new revision, choose **Remove link**, try **Cancel**, then repeat and **Confirm removal**. Check **Removed links** and add the same relationship again. Both dates survive.
6. Stop with Ctrl+C, repeat only the server command, reload the project URL and check History. Create a second project with **Change scope**. Lab's records must be absent. Return to Lab. Move Run bench out of Lab in Tasks and reopen the graph. The original edge shows **Evidence unavailable**. The moved title and history are hidden.

## Review a source gap and a stale edit

1. In Lab follow the [synthetic source trial](source-registry.md) through importing line 2. On the excerpt choose **Add knowledge**, set activity "Bench", select Observation, enter "Private reading" and **Confirm knowledge**. Select the observation in **Execution** and link it to Reach 10G with **Supports**. Check its capture ID and locator.
2. In another tab [disable the source](source-registry.md#lifecycle-walkthrough) and approve the change. In the first tab try to add a link with the old data. Expect a conflict. **Reload** and inspect Reach 10G. The dated connection remains, with a disabled **Evidence unavailable** endpoint and no private reading, locator or capture ID. Repeat with a concurrent record edit to test stale review. Re-enter the edit only after inspecting the current revision.
3. For an offline retry stop the server with a filled form, try **Confirm record**, restart and retry without editing. Check for one revision. Navigating away, closing or reloading discards unsaved drafts. Reopen or reload to see access changes in another window.

For a non-software example, create Home, add a Goal "Buy a quiet home", a Criterion "Below 40 dB", a registered task "Measure bedroom noise" and Evidence "38 dB" with reference "Visit report, 2027-01-01". Link the evidence to the criterion, the task to the evidence and the criterion to the goal. A decision needs a rationale. No repository is required.

## Local contract and limits

- GET `/api/linked-knowledge` requires the [selected project](projects.md#activity-scope) in X-Forest-Project. The snapshot contains a project name and revision, nodes, links and a review stamp. The stamp detects changes across the small local collection. All four views share this response.
- POST to the same route with X-Forest set to 1, the selected project header, fresh UUID `id`, `approved=true` and the reviewed `stamp`. Action `record` takes kind, text and optional detail (required for decision, pr, test and evidence). Include the existing `record` ID to append a same-kind revision. Action `link` takes source, target and relation. Action `remove` takes the active link sequence in `link`. An identical retry is safe. Stale data, conflicting UUID reuse, duplicate active links and unavailable endpoints return 409. Self-links and missing required fields return 422.
- The first approved write creates an append-only SQLite event table. Manual records (`r:`) retain every revision. Existing scoped knowledge (`k:`) and currently assigned tasks (`t:`) are read through their own histories. Edit these in their original tools. Existing packs remain frozen. An archived knowledge record stays in History and cannot receive new links.
- Each edge pins the two reviewed revisions. Missing project membership or unavailable imported evidence leaves an opaque gap. Task checks include captures attached before assignment. Only in-project task revisions are displayed. Authorization follows the stored source registry and last approved scan. No live file read occurs.
- Trusted single-user, local plain text. The graph cannot recall already displayed data, independent manual copies, original inbox content or frozen history. Use links instead of copying sensitive content into separate records. This slice does not change other views' access policies or implement P4 execution state, dashboard metrics, AI or external sync.

Run [the full checks](quick-capture.md#automated-checks) or, after building with Edge installed, use the focused suite.

```powershell
$env:FOREST_BROWSER = "msedge"
.\.venv\Scripts\python.exe -m pytest -q tests/test_linked_knowledge.py tests/test_linked_browser.py
```
