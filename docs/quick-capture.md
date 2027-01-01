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

## Manual checks

1. Submit "Project B: inspect signal classification in the backend and frontend soon." Press Ctrl+Enter or Save capture. Expect one new entry with Quick Capture origin and local time. No deadline, task, model call or session switch occurs.
2. Enter a Persian sentence with a joiner followed by Task #7, C:\\Lab, a URL and a second line. Use the layout button and Persian date format. Check direction, text selection and punctuation. The English interface stays English. Formatting choices reset on reload.
3. Restart the server and browser with Internet disconnected. Verify both entries, newest first. Intentionally resubmitting identical text adds a new item.
4. Stop the server with the page open. Submit "Check cable 17". The draft stays visible. Restart the server without refreshing the page. Press Retry save once. Verify one new entry. Editing a failed draft creates a new submission. Unsubmitted drafts are not persisted across reloads.
5. Whitespace alone disables save. The limit is 50,000 Unicode code points. The inbox displays all entries and currently targets small collections.

## Automated checks

```powershell
pnpm build
uv run --locked ruff check forest.py knowledge.py sources.py sessions.py ai_desk.py selection.py assembly.py tests
uv run --locked ruff format --check forest.py knowledge.py sources.py sessions.py ai_desk.py selection.py assembly.py tests
pnpm exec prettier --check web index.html tsconfig.json package.json
$env:FOREST_BROWSER = "chrome"
uv run --locked pytest -q
```

Use installed Chrome as above or leave FOREST_BROWSER unset after running `uv run playwright install chromium`. Tests use temporary directories, lock SQLite, simulate loss of a successful response and restart both browser and server. Expect 29 passing tests including [response review](manual-ai-desk.md#review-an-addition), [context selection](context-selection.md), the [manual desk](manual-ai-desk.md), [sessions](activity-sessions.md), [source lifecycle](source-registry.md) and [knowledge and context](knowledge-context.md).
