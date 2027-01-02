# Bilingual lexical retrieval baseline

Stage 4A runs the production [Sources search](local-document-search.md) and [Context Pack preview](context-selection.md) against labeled synthetic evidence. The two scorecards keep file and pack results independent. They form the starting point for the [local semantic and hybrid evaluation plan](https://chatgpt.com/space/page_357f27da4a8c81918616f52fab6ab4ed).

## Reproduce the baseline

In PowerShell from the repository root, install the [development prerequisites](quick-capture.md) and run the following commands.

~~~powershell
uv sync --locked
uv run --locked python -m evaluation.lexical_baseline
$report = uv run --locked python -m evaluation.lexical_baseline --json | ConvertFrom-Json
$report.sources.cases | Format-Table id, direction, hits_at_k, selected, unexpected
$report.context_pack.cases | Format-Table id, direction, hits_at_k, selected, unexpected
$report.sources.access_checks | ConvertTo-Json
$report.context_pack.access_checks | ConvertTo-Json
uv run --locked pytest tests/test_lexical_baseline.py -q
~~~

After setup the commands run offline in disposable directories. The runner registers synthetic Markdown and TXT files, approves a scan and imports line 2 from each labeled statement. The raw-only file is scanned and left unimported. Approved observations are saved in one pack. The report uses relative paths and line numbers for Sources and the pack version and statement revision for Context Pack. Statement revisions identify the rows in the disposable database. File and pack text, captures and request history are verified at the end. Searches and the deliberate disable operation may update the temporary source audit log.

## Observed results

Sources found 8 of 12 labeled witness candidates in the top three across 12 queries and returned 1 unexpected result overall. Context Pack found 7 of 11 across the same queries and returned 8 unexpected results overall. The counts reflect each path's eligible evidence. The extra Sources witness is the unimported marker.

| Query | Sources | Context Pack |
| --- | --- | --- |
| CRC | Both labeled CRC lines | Both labeled CRC statements |
| CRC 10G | 10G CRC line only | 10G CRC first, then 1G and other partially matching statements |
| FPGA-417 | Receiver line only | Receiver first, plus the partially matching FPGA-471 simulator |
| Alex Morgan | Wrong person first, correct person second | Wrong person first, correct person second |
| oscilloscope, ناپایداری شبکه | Both miss their relevant same-language evidence | Both miss their relevant same-language evidence |
| افت بسته, intermittent disconnects | Both miss their relevant evidence in the other language | Both miss their relevant evidence in the other language |
| inspectionmarker | Line 2 of raw-only.txt | No evidence was imported for this marker |

Each case records the ordered results, count of labeled relevant items in the first three results and rank of the first relevant item. `unexpected` lists all non-relevant returns. `similar` contains pre-labeled distractors for future evaluation. It contributes no credit. The same-name query deliberately leaves its target ambiguous. Only the result for the labeled person counts as relevant.

The file path requires all query tokens on one line and orders matches by path and line. The pack preview ranks partial matches and applies the existing minimal selection policy. A scan refusal or skipped file is recorded separately from a completed search with zero hits. The access checks cover unapproved requests, stale scans, unlisted files, a changed fingerprint, source disable and a different project attempting the pack preview.

Repeat the command in a fresh process to verify stable ranks and references. The tests compare full reports generated in two fresh databases. Assess the bilingual semantic models in stage 4B on the same fixtures, reporting the two paths independently. A correct labeled item recovered in the semantic top three and absent from the lexical top three for the same query qualifies that path for the stage 5 experiment.
