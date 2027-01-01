# Manual AI Request Desk

Use the [local setup](quick-capture.md) on a trusted single-user machine with uv, Node 24 and pnpm 11.25.0. Use synthetic records. From the repository root in PowerShell:

```powershell
uv sync --locked
pnpm install --frozen-lockfile
pnpm build
$env:FOREST_DATA_DIR = "$HOME\.forest-demo-007"
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Reuse this directory on restart. The local SQLite database includes plain text prompts and answers.

## Review and recover a manual request

1. On a fresh database open AI Request Desk. Expect instructions to build a version. Close it. Save "Is the link 10G?" in Quick capture. Choose Add knowledge, activity FPGA, type Open question, statement "10G?". Confirm knowledge, Review build, then Approve build. In Live preview revise the statement to "Confirm interface?" and approve a second build. See [pack walkthrough](knowledge-context.md).
2. Switch layout direction and choose Persian date formatting. Open AI Request Desk, choose FPGA version 1 and inspect the question, revision and capture ID. Expect "10G?" even though version 2 exists. Enter "Check Task #7" followed by a Persian sentence with a joiner, a new line and C:\Lab. Set provider to "Example A" and leave model blank. Close before approval and reopen. Expect no saved request.
3. Select version 1 again, re-enter the prompt and provider, then choose Approve and save locally. Note the request ID. Inspect the frozen prompt and unknown model. Choose Copy reviewed material and paste into a local editor. Expect exactly the preview, excluding provider metadata and raw capture content. If the browser denies clipboard access, select the preview and copy manually. The app never reads the clipboard or contacts a provider.
4. Choose New manual request. Select version 2, change the prompt to "What is unresolved?" and provider to "Example B". Approve it. Simulate an account switch by returning to the first ID in Request history. Paste "Verify transceiver #7" followed by mixed Persian and English text. Switch requests to verify the draft stays with its original ID, return and choose Save response.
5. Stop with Ctrl+C, restart using the last command in the same terminal, reload the browser and reopen the first ID. Check the original prompt, version, provider, approval time, answer and receipt time. The second request has no answer (AC-09). Close the desk and verify both saved versions and revision history are unchanged (AC-11 storage boundary). Applying proposed knowledge is outside this manual workflow.
6. Stop the server with the desk open. Try saving another answer. Expect an unconfirmed save and retained text. Restart without reloading and retry the unchanged answer once. Expect one additional answer. Blank input cannot be saved.

## Decisions and limits

- GET /api/context supplies the ordered immutable revisions. The desk references the saved pack ID instead of duplicating evidence or rebuilding from live items. The copy format includes activity, version, kind, revision, capture locator, statement and prompt. Activity recovery is the existing pack purpose. Keep the database together.
- POST /api/ai-desk records an explicitly approved manual request. Copy is a separate user action so clipboard denial cannot lose the request. Approval time records local intent. External submission remains unknown. Provider and model are optional labels. Editing a new draft requires fresh approval.
- POST /api/ai-desk/{request_id}/responses appends a receipt. GET /api/ai-desk reopens the history. Retrying an unchanged save reuses its UUID. Conflicting reuse is rejected. Intentional new submissions may have identical content. Prompts and responses allow 50,000 Unicode code points each. Only saved records survive closing the desk. Reopen to see changes from other tabs.
- Run `pnpm build`, then `uv run --locked pytest -q tests/test_ai_desk.py tests/test_ai_desk_browser.py` with Playwright Chromium installed or `$env:FOREST_BROWSER = "msedge"` for installed Edge. The browser test substitutes a recording clipboard and checks for external traffic.

## How much context is included?

The default preview copies the whole version with local capture IDs. Choose [Select context](context-selection.md) to review a subset, add exact quotations and checkpoint fields, or compare versions. A saved selection reopens its frozen copy text. Use [Earlier exchanges](context-selection.md#quote-an-earlier-exchange) to quote a passage from a prompt or unverified reply in the same activity. Replies stay with their original request. Each new selection starts with history excluded.
