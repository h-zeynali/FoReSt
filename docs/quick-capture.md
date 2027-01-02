# Run and test Quick Capture

Use a trusted single-user machine. From the repository root on the current feature branch, install with uv, Node 24 and pnpm 11.25.0. Initial package downloads need network access. The Python pin selects 3.13.

```powershell
uv sync --locked
pnpm install --frozen-lockfile
pnpm build
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8000
```

Open [the local dashboard](http://127.0.0.1:8000). Stop with Ctrl+C. For offline restarts repeat just the last command. On Linux use .venv/bin/python instead. Rebuild after UI changes.

Default storage is ~/.forest/inbox.sqlite3. To isolate test records set `$env:FOREST_DATA_DIR = "$HOME\.forest-demo"` before launch and reuse that directory on restart. Keep the database outside Git. There is no login, encryption at rest or remote access support. Other local processes with access to the account can read the records. Use synthetic data. Raw captures cannot be edited or deleted from this UI.

## Update the web interface after pulling

Run these commands from the FoReSt checkout you use to launch the server. Use your normal data directory.

```powershell
git branch --show-current
git status -sb
git switch main
git pull --ff-only origin main
git log -1 --oneline
uv sync --locked
pnpm install --frozen-lockfile
pnpm build
```

If Git reports local changes or divergence, inspect them before switching or updating. Pull updates the checked-out branch. The Python server serves the generated `dist` directory from its own checkout. Git leaves that directory local, so a successful pull needs a web build to show new controls.

If PowerShell cannot find pnpm, confirm `node --version` and `npx.cmd --version` work in a new terminal with Node 24 enabled. Run `npx.cmd --yes pnpm@11.25.0 install --frozen-lockfile` and `npx.cmd --yes pnpm@11.25.0 build` from the checkout to use the verified version.

Stop the old server, start Uvicorn from the updated checkout using the command above and reload the page. Look for **Linked knowledge** in the main navigation beside **Tasks**. Choose a project under **Change scope** to see its records. If the button is still missing, run `git log -1 --oneline -- web/linked-knowledge.tsx` to check the source and verify the terminal serving the browser uses the same checkout and port.

## Manual checks

1. Submit "Project B: inspect signal classification in the backend and frontend soon." Press Ctrl+Enter or Save capture. Expect one new entry with Quick Capture origin and local time. No deadline, task, model call or session switch occurs.
2. Enter a Persian sentence with a joiner followed by Task #7, C:\\Lab, a URL and a second line. Use the layout button and Persian date format. Check direction, text selection and punctuation. The English interface stays English. Formatting choices reset on reload.
3. Restart the server and browser with Internet disconnected. Verify both entries, newest first. Intentionally resubmitting identical text adds a new item.
4. Stop the server with the page open. Submit "Check cable 17". The draft stays visible. Restart the server without refreshing the page. Press Retry save once. Verify one new entry. Editing a failed draft creates a new submission. Unsubmitted drafts are not persisted across reloads.
5. Whitespace alone disables save. The limit is 50,000 Unicode code points. The inbox displays all entries and currently targets small collections.

## Interpret a capture

Follow the setup above with synthetic data. Optionally start a [Project A session](activity-sessions.md) with next action "Run 10G test".

1. Save "Project B's signal classification display is incorrect. Please inspect both backend and frontend and fix it soon." Verify **Unclassified** in the inbox. The original, time and origin are independent of any later review.
2. Choose **Interpret**. Expect Possible bug, Project B, both backend and frontend, and Investigate and fix. Check the matched words. "soon" is a timing note. The deadline and task match stay unknown. Reported by stays blank because the message does not name a speaker.
3. Enter Manager in Reported by and choose **Defer**. Restart the server with the same data directory and reload. Choose **Continue review** and verify Manager. Change Project B to Project Beta, then **Reject**. Reload and expand **Review history**. The edit is retained in the rejected record. The original still says Project B and remains unclassified.
4. Choose **Interpret** again. The suggestion starts from the original. Select Work request and choose **Confirm classification**. Check that the Project A session and its next action are unchanged. No task, knowledge item, priority, reminder or external write is created. **Revise classification** saves a new confirmation. Cancel discards unsaved edits.
5. Try "10G" with no recognized cues. Select a category manually before confirming. Also try mixed Persian and English text with FPGA, Ethernet and DMA in RTL. Check the stored spelling after reloading.
6. Open the same review in two tabs. Save in one, then attempt a different decision in the other. The stale decision must fail. Copy any unsaved edits before reloading. On a network failure retry the same choice without editing or leaving the page.

This first pass covers native Quick Capture entries. File imports and AI excerpts retain separate evidence workflows. Matching runs in the browser only on a fresh review. It uses a small set of English and Persian cues, the first token after a project marker and selected technical terms. Negation, ambiguous names and longer project names require human review. All saved decisions, including rejected text, remain in local plain-text history. Unsaved fields are lost on navigation.

## Automated checks

```powershell
pnpm build
uv run --locked ruff check forest.py knowledge.py linked_knowledge.py execution_state.py readiness.py dashboard.py handoff_preview.py handoff_delivery.py handoff_returns.py sources.py document_search.py sessions.py ai_desk.py selection.py assembly.py interpretations.py tasks.py projects.py scope.py interruptions.py tests
uv run --locked ruff format --check forest.py knowledge.py linked_knowledge.py execution_state.py readiness.py dashboard.py handoff_preview.py handoff_delivery.py handoff_returns.py sources.py document_search.py sessions.py ai_desk.py selection.py assembly.py interpretations.py tasks.py projects.py scope.py interruptions.py tests
pnpm exec prettier --check web index.html tsconfig.json package.json
$env:FOREST_BROWSER = "chrome"
uv run --locked pytest -q
```

Use installed Chrome as above or leave FOREST_BROWSER unset after running `uv run playwright install chromium`. Tests use temporary directories, lock SQLite, simulate loss of a successful response and restart both browser and server. Checks include [dashboard](dashboard.md), [readiness assessment](readiness-assessment.md), [execution state](execution-state.md), [linked knowledge](linked-knowledge.md), [projects](projects.md), [interruption review](activity-sessions.md#review-an-interruption), [tasks](tasks.md), interpretation, [response review](manual-ai-desk.md#review-an-addition), [context selection](context-selection.md), the [manual desk](manual-ai-desk.md), [sessions](activity-sessions.md), [source lifecycle](source-registry.md) and [knowledge and context](knowledge-context.md).
