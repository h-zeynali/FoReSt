# PR-004: Source Registry and controlled local access

Use the [local setup](quick-capture.md). Stop any old server before testing. From the repository root in PowerShell, create isolated synthetic data and rebuild:

```powershell
$demo = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$vault = New-Item -ItemType Directory -Path (Join-Path $demo.FullName 'Notes')
$note = Join-Path $vault.FullName 'pilot.md'
@('Project A','Observed 1.5 Gbit/s','UDP proposed') | Set-Content -Encoding utf8 -LiteralPath $note
$vault.FullName
$env:FOREST_DATA_DIR = Join-Path $demo.FullName 'Records'
pnpm build
.\.venv\Scripts\python.exe -m uvicorn forest:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Reuse the printed Notes path and the same terminal for restarts. A fresh terminal without the override uses your default inbox.

## Manual acceptance

1. **Sources**: enter Pilot, choose Obsidian vault, paste the absolute Notes path on the server and leave Include subfolders off. Register folder. Expect No scans yet. Registration records scope only and does not check existence.
2. **Review scan**: try Reject, Postpone and Perform manually separately. Inspect Activity log. There should be no file results or automatic retries. For manual review inspect the folder yourself. Return to Review scan when ready.
3. **Approve scan**: expect pilot.md marked New. Repeat for Unchanged. The inbox should still be empty. No file contents are stored by a scan.
4. **Read note**: set First line and Last line to 2. Verify only the observation in the excerpt preview. Approve excerpt, then open Quick capture. Check the original line, source ID, path, line range and fingerprint. Repeat the import to verify the same revision and range create no duplicate. Use Add knowledge and confirm separately. Check Original capture in [Knowledge and context](knowledge-context.md).
5. With a preview open, edit the synthetic file in another editor. Approve excerpt. A stale version must be refused. Review and approve a fresh scan for Changed. Rename the file without changing bytes and rescan for Missing and a possible move. No automatic relinking occurs. The original captured evidence remains available.
6. Restart with the same data directory. Verify the registry, decisions and checkpoint are present without scanning. Rename the whole folder and approve another scan. Expect a failed scan and retained prior results. Partial scans keep the last successful file checkpoint for unreadable paths.

## Boundaries

- One local user on a trusted machine. The browser sends the absolute server path. Use small trusted local folders only. Do not select sensitive, shared, remotely mounted or concurrently reorganized trees. No account protection or encryption. Registration is persistent. Editing and removing registrations are not implemented.
- Obsidian is a read-only Markdown folder adapter. No plugin, sync, writes or automatic migration. Only .md files up to 512 KiB each. Dot entries, links, reparse points and multiply linked files are excluded. Recursive scope is opt-in. Markdown is displayed as plain UTF-8 text with optional BOM. No HTML execution or embedded resource fetch.
- An approved scan enumerates the scope and hashes all eligible files on each pass. The delta is incremental, the disk reads are not. Scans are synchronous. SQLite writes can contend during long scans. Paths, timestamps, sizes, digests and operation history are local. Failed checks never replace successful evidence. A move suggestion is a fingerprint match, not proof.
- Read note and Approve excerpt each re-read the file and verify its recorded digest. Excerpts retain original line endings, up to 50,000 characters, with a one-based inclusive range. Identical scope, revision and range reuse the prior capture. A changed file never updates knowledge, packs or existing captures. Review linked captures manually.
- Run the [test commands](quick-capture.md) with synthetic data. Coverage includes refused and stale scans, out-of-scope requests, unchanged originals, partial access, lost paths, repeat imports, stale previews and the browser path through confirmed knowledge.
