# Search authorized local documents

Open **Sources** and expand **Search source text** on a registered local folder or Obsidian vault with an approved scan. Search covers one selected source in the existing local Sources registry. You can find a line before creating an Inbox capture or a Context Pack. This slice covers scoped lexical discovery under RET-01.

## Try the workflow

1. Use the [isolated setup](handoff-delivery.md#set-up-an-isolated-trial). Create a synthetic folder such as C:\Lab Notes with two notes. In bench.md put "Calibration log" on line 1 and "کریمی confirmed the 10G link" on line 2. In facilities.md put "Facilities confirmed 1G". Register the folder in **Sources**, choose **Review scan**, then **Approve scan**.
2. Expand **Search source text**, enter 10G and click **Approve search**. Expect only bench.md, line 2. Try كريمي 10G with Arabic variants of the Persian letters. Expect the same line with its original spelling. Terms must appear together on the same line. The search uses the same token normalization as pack retrieval.
3. Click **Review matching line**. The ordinary note preview opens with lines 2–2 selected. Inspect the passage. **Approve excerpt** imports only the selected lines. Open Quick Capture to verify the text, original source reference, line number and digest. Leave the review before approving to keep the Inbox unchanged.
4. Edit bench.md or add new.md after the scan. Search again. The edited file counts as skipped and new.md is outside the checkpoint. Approve a new scan to search the current versions. If a file changes after the search, opening its matching line or importing it requires a current scan and review.
5. Disable the source and verify the search control is unavailable. Re-enable, approve a fresh scan and retry. Existing captures retain their original text and provenance.

## Search a plain-text folder

Use the same isolated setup. Save `lab-log.txt` as UTF-8 with optional BOM and Windows line endings. Put “Calibration log” on line 1 and “کریمی confirmed the 10G link” on line 2. Add `alternate.md` containing “10G backup”. In **Sources** choose **Local folder**, select **Plain text (.txt)** and clear **Markdown (.md)**. Register the folder, review the scan and approve it. Search for `10G` and expect only `lab-log.txt`, line 2. Review that line, approve the excerpt and open **Quick capture** to check the original text and the relative path, line range and fingerprint.

Repeat the import to verify that Quick Capture has one copy. Restart the server with the same data directory and reopen **Sources** to verify the format and scan are retained. Try editing the text file after the scan or changing the format selection under **Edit source**. A stale preview cannot be imported. Approve a new scan to search the current scope. Select both formats to find both files. Existing captures retain their original text and locators.

## Use the Everything query template

On a Windows source, expand **Everything query template**, copy the displayed text yourself and paste it into Everything with regex mode off. A source limited to C:\Lab Notes gives this query:

~~~text
parent:"C:\Lab Notes" ext:md
~~~

For a source including subfolders, the template uses the folder path with a trailing backslash:

~~~text
"C:\Lab Notes\" ext:md
~~~

The suffix follows the source formats, for example `ext:txt` for TXT or `ext:md;txt` for a mixed folder. Add a filename fragment such as bench if useful. See the [Everything guide](https://www.voidtools.com/support/everything/searching/#search-drives-and-folders) and [search functions](https://www.voidtools.com/support/everything/search_functions/). In FoReSt, use the result's path relative to the registered folder in **Exact relative file path (optional)**, for example Measurements/bench.md. Search it inside the same source. The underlying file must appear in that source's approved checkpoint. Everything may report a newer file, a stale path or an out-of-scope result. Review a new scan if an eligible file has changed. The template runs no external process and shares no FoReSt search words.

## Access and limits

- **Approve search** authorizes reading eligible Markdown files in one source against the last approved generation and the recorded fingerprints. There is no recursive filesystem enumeration during search. The approved scan determines whether nested files are in scope. The Sources registry follows the existing trusted local workspace model.
- Search reads at most 24 files and returns at most 50 line matches in relative path and line order. It reports skipped and limited work. A result snippet is at most 500 characters. Open **Review matching line** for the complete original line and adjacent context. The exact path field narrows a large source without expanding scope.
- Search appends an activity-log event with a file count. It stores neither the query nor the result text. File bytes, Inbox, Knowledge and Context Packs remain unchanged during search. Import is a separate confirmation with its own generation and fingerprint check.
- POST /api/sources/{source-id}/search accepts approved, generation, query and optional path. The path must be a checkpoint key and never becomes the root of a read. No index, optional SDK, additional formats or semantic ranking are introduced here.
