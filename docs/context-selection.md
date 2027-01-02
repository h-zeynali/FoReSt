# Select context for a manual request

Use [the manual desk setup](manual-ai-desk.md) with uv, Node 24 and pnpm 11.25.0. Use a trusted local machine and synthetic data. In PowerShell from the branch root:

```powershell
uv sync --locked
pnpm install --frozen-lockfile
pnpm build
$env:FOREST_DATA_DIR = "$HOME\.forest-selection-demo"
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Reuse the same directory for restart checks. Choose an unused directory for a fresh run.

## Compare two questions over one version

1. Save a single Quick capture with these three lines.

   ```text
   Bench 2 measured 1.5 Gbit/s using pcap.
   A simulator was suggested for command replay.
   Private unrelated note
   ```

2. Choose Add knowledge. Use activity `FPGA`, Observation and statement `pcap measured 1.5 Gbit/s`. Confirm knowledge. Return to Quick capture and use the same capture to add a Proposal with statement `PS simulator for replay`. Confirm, Review build and Approve build. Use the [pack walkthrough](knowledge-context.md) for additional versions.
3. In Sessions, start FPGA with objective `Validate throughput`, next action `Check CRC` and the saved version. In AI Request Desk choose FPGA version 1. The existing whole-pack preview includes both statements. Choose Select context.
4. Enter prompt `What did pcap show?`, set Search terms to `pcap` and Coverage to minimal. Preview selection. Expect the observation with a phrase match. Inspect the omitted proposal. Change the terms to `simulator`, change the prompt to `What could the simulator do?` and update. Expect the proposal, with the old observation removed. Cancel selection. History should have no new request.
5. Select context again. Enter the first prompt and `pcap` terms, plus a Persian sentence with a joiner in Desired output. Use Optional evidence to select the saved checkpoint and only Next action. Preview. Pin the observation, exclude the proposal, expand Inspect capture under the observation and choose Add quotation. Set First line and Last line to 1. Update preview.
6. Expect the observation, its first line, the dated next action, desired output and prompt. The objective, second and third lines and project paths should be absent. Toggle layout direction and Persian date format before reopening the desk to test RTL. Repeated ranges for one capture share one quote.
7. Set Character limit to 30. Update preview. Expect an overflow message and disabled approval. Set 6000, update and review all text. Approve and save locally. Copy reviewed material into a local editor. Check the exact preview, including mixed-direction text. Paste `Verify CRC on bench 2` as a reply and Save response.
8. Stop the server with Ctrl+C, rerun only the last launch command and reload. Reopen the request by ID. The original copy and response must survive. Edit as new request, change the prompt, then cancel. The saved request stays selected.

## Quote an earlier exchange

1. After the first walkthrough, reopen the saved FPGA request. Save a second response, `Private note | Check CRC #7 | unrelated`. Record the first eight characters of its request ID.
2. In Request history choose New manual request. Pick FPGA version 1 and Select context. Enter `Which measurement would test this suggestion?`, set Search terms to `zzmissing` and Provider to `Example B` to simulate changing accounts. No sign-in or provider call occurs.
3. Open Earlier exchanges. Pick the original ID and choose Unverified AI response 2 under Quote from. Inspecting it adds nothing. Click Add selected text without highlighting anything and expect a warning. Highlight just `Check CRC #7` in Source text and click Add selected text. To compare, choose Prior prompt, highlight `pcap` and add it. Preview selection.
4. Check H1 for the exact response excerpt, unverified label, receipt time and original pack version. H2 contains the prior prompt excerpt and approval time. Remove excerpt H2, then Update preview. The first reply, surrounding words, earlier prompt, IDs and provider labels must be absent. A limit of 30 blocks approval without truncation. Restore 6000 and update.
5. Approve and save locally. Copy reviewed material into a local editor. Restart as above. Reopen the new request and compare the saved text. Edit as new request starts with zero earlier excerpts. Cancel and open Excerpt sources (local only) → Open original request H1. Both replies remain attached to the original. Check that Knowledge & context has the same revisions and pack.

Only requests from the exact same activity appear, across saved versions. Reopen the desk to refresh the list. A quoted response remains unverified even when it reads like an instruction. Review the destination account before pasting. Approval stores another plain text copy of the selected passage with the new request. There is no automatic expiration or redaction.

## Selection and review

### Retrieve by confirmed person or topic

1. In Quick Capture, save “Alex Morgan from Hardware checked the bench calibration” and “Alex Morgan from Facilities inspected the elevator” as separate captures. Open **Review entity links** on each. Create and link Person **Alex Morgan** with detail **Hardware** to the first capture and Person **Alex Morgan** with detail **Facilities** to the second.
2. Add both captures as observations in the same activity in [Knowledge & context](knowledge-context.md) and approve a pack. Open **AI Request Desk**, select this pack and choose **Select context**. Enter “Alex Morgan” as the prompt. Under **Linked person or topic**, select **Person · Alex Morgan · Hardware** and preview. Expect the bench statement with **Confirmed entity link** and its source reference. Switch to **Facilities** to see the elevator statement instead.
3. Add a Topic **10G** link to the Hardware capture. Reopen selection for the same pack and choose **Topic · 10G**. The Hardware statement qualifies even if the statement or query uses different wording. Search terms order the linked results. **All pack statements** returns to the ordinary text selection.
4. Open a filtered preview in one tab. In a second tab, remove the qualifying link from the capture. Approving the old preview must fail. Reopen selection to refresh the list. Previously approved previews retain their saved text and evidence history.

The picker lists only people and topics with current confirmed links on original captures in the selected pack. Entity selection limits statements and quotations to those captures. Choosing a filter resets evidence picks, quotations, checkpoint fields, version comparisons and earlier exchanges. Checkpoints, comparisons and earlier exchanges are available through **All pack statements**. The server rechecks link events during approval. A removal and recreation of the same link requires a new preview. The pack itself remains immutable.

### Retrieve across activities

1. Use the [isolated workspace](handoff-delivery.md#set-up-an-isolated-trial). In one project, save “Alex Morgan from Hardware checked the bench calibration” and “A follow-up confirmed the new timing.” Link both captures to the **same existing** Hardware person in **Review entity links**. Save “Alex Morgan from Facilities inspected the elevator” separately and link it to a distinct Facilities person.
2. Record the calibration and elevator observations in **Inspection**, and the timing observation in **Follow-up**. Approve a pack for each activity. In **AI Request Desk**, select the Inspection pack, open **Select context**, expand **Additional activity packs** and check **Follow-up**. Select **Person · Alex Morgan · Hardware** and preview. Expect evidence from Inspection and Follow-up, each with its activity and version. The elevator observation stays outside the result.
3. Uncheck Follow-up and preview again. Expect only the calibration observation. Recheck Follow-up, preview and save. Reopen the request and compare the saved material with the review. Repeat with Topic **10G** by linking the same two captures to that topic.
4. For a scope check, run the exercise in **Unassigned** and approve a two-pack request. Move Follow-up to another project through the explicit [activity mapping review](projects.md#activity-scope). Reopen the desk. The two-pack request is unavailable in both scopes while its packs are split. An old open preview cannot be approved after the move.

Choose one saved version per activity within the current project or Unassigned scope. The original pack and up to nine additional packs share one character budget. Search terms order eligible statements. Each selected statement in the multi-pack copy shows its activity, pack ID and version. Changing the selected packs clears evidence picks and requires a new review. The server validates every pack at approval and rechecks access when loading frozen requests or accepting replies. Manually pasted replies stay with the reviewed request. Quoting these exchanges into another request and promoting their replies into knowledge are deferred until those workflows can carry the full pack scope.

### Find packs by confirmed link

1. In the [isolated workspace](handoff-delivery.md#set-up-an-isolated-trial), make two saved versions of **Bench** with a capture linked to **Alex Morgan · Hardware**. Make another activity pack for a capture linked to the distinct **Alex Morgan · Facilities** record. Link the Bench capture to the topic **10G** as well. If a link is still just a suggestion in Quick Capture, confirm it explicitly.
2. Open **AI Request Desk** on **New manual request** and expand **Find packs by confirmed link**. Choose **Person · Alex Morgan · Hardware** and select **Find matching packs**. Expect both Bench versions, newest first within Bench, with the creation date and linked capture count. Switch to **Facilities** to find its pack instead. Selecting **Topic · 10G** finds the Bench versions through the topic link.
3. Use **Review pack** beside a Bench version. The normal selection review opens with that exact version and the chosen identity. Preview and check the matching statements. **Additional activity packs** remains available for explicitly adding other activities. Cancel to leave the prior draft as it was.
4. Remove the Hardware link and run **Find matching packs** again. Versions supported only by that link disappear. Refresh linked people and topics to update the identity list. A link removed after discovery is rechecked by the normal preview and approval. To test scope, create a matching version in another project and verify it appears only after switching to that project.

Discovery returns metadata for saved versions in the current project or Unassigned scope. Only current confirmed links on captures referenced by a pack qualify. Each capture counts once per pack even when several statements reference it. Discovery lists historical versions when they still have matching evidence. It opens a draft for review and uses the existing preview and approval workflow for any saved request.

- The purpose changes tie-breaking. Automatic selection searches statement text within the chosen version. Search terms initially follow the prompt. After editing them, Use prompt terms restores that link. Clear terms for an unfiltered Resume work request. No match leaves manual choices available. Review [ranking and presets](plans/context-selection-assembly.md#selection-rules).
- Include reserves space. Pin also moves the statement ahead of automatic results. Exclude removes its quotes. Mark both sides of a disputed claim as Competing claim. The text retains their original kinds. An exact shared capture can expand Standard results to related decisions and questions. Comprehensive considers other pack statements only after a match, manual pick or unfiltered resume.
- Inspect capture shows stored local text. Ranges count from 1 within that capture, including imported excerpts. Each quote requires a parent revision. Historical relative paths are opt-in. Access to disabled, archived, missing or suspended source scopes blocks new quotations. No scan or disk read occurs. Reopen the desk to see newly saved data.
- Checkpoint fields can come from an earlier or later moment. Check the time and pinned version warnings. Compare from version lists revision IDs added, revised and removed from the comparison version to the chosen version. Inspect the statements in Knowledge & context. A comparison does not silently copy old statement text.
- The budget counts Unicode code points in the complete outgoing text. An edited limit overrides the preset until coverage changes. The limit accepts 1–1,000,000 characters. There is no local token estimator. Review omitted candidates before approval.
- A preview is temporary. Editing invalidates approval eligibility. If a save fails, leave the desk open and retry with unchanged inputs. A changed or unavailable source requires another preview. Remove the affected quote or review access separately. Saving locally never sends the text, reads the clipboard or updates knowledge.

## API and verification

POST `/api/ai-desk/preview` takes pack ID, prompt, optional provider/model and selection. It returns material, a manifest of choices and decisions, a review stamp and a blocked flag. POST `/api/ai-desk` accepts the same inputs plus request UUID, approval and stamp. The server checks the material in the write transaction. An unchanged retry returns the saved snapshot. Requests without selection continue to use the whole pack. The SQLite database retains the reviewed text in plain text. An optional `selection.exchanges` list accepts up to 100 distinct ranges in display order. Each needs a request UUID in `request_id`, a matching response UUID in `response_id` (explicit null for a prompt), and zero-based Unicode code point offsets `start` inclusive and `end` exclusive in the original text. CRLF counts as two. A selection can stand alone when no pack statements match. Blank, duplicate, unavailable or out-of-scope ranges fail review. H1 maps to the first range in the local manifest. Renderer 2 marks requests with these excerpts. Empty selections preserve the original renderer and stamp format.

For installed Edge use `$env:FOREST_BROWSER = "msedge"`. Alternatively install Playwright Chromium with `uv run --locked playwright install chromium`. After building, run `uv run --locked pytest -q`. Selection coverage includes [AC-21 through AC-26](requirements/acceptance-criteria.md#proposed-context-selection-and-assembly), denial of newly revoked quotes, restart, duplicate submission, unchanged knowledge, RTL and a recording clipboard.
