# Local document retrieval evaluation

This phase 7 benchmark measures the existing Context Pack preview after authorized import. It uses a temporary SQLite database, a synthetic Markdown folder and a synthetic Obsidian vault. It neither needs a running server nor reads configured personal folders. It runs offline after dependencies are installed. This is evaluation coverage for the retrieval and source-boundary aspects of AC-07, AC-16 and AC-20.

## Run the evaluation

From the repository root with the [local prerequisites](quick-capture.md), run in PowerShell.

```powershell
uv sync --locked
uv run --locked python -m evaluation.local_documents
$report = uv run --locked python -m evaluation.local_documents --json | ConvertFrom-Json
$report.cases | Format-Table id, hits_at_k, selected, missing_at_k, wrong_person
$report.provenance
$report.revoked_quote
uv run --locked pytest tests/test_local_document_evaluation.py tests/test_retrieval_evaluation.py -q
```

The runner uses [production source approvals](source-registry.md), imports line 2 from each selected note, approves observations and builds the scoped packs. All classification and approval inputs are fixture data. The expected relevant statements are labeled before queries run. The report uses stable labels and never prints absolute paths, arbitrary document content or random IDs.

| Case | Interpret the output |
| --- | --- |
| same-name | Searching Alex Morgan finds the Hardware note and also returns the unrelated Facilities note. The latter is counted as a wrong-person hit. |
| reviewed-name | Pin Hardware and exclude Facilities. Only Hardware remains. |
| mixed-script | Arabic forms of Persian yeh and kaf plus the 10G term retrieve the Persian Obsidian observation. The source characters and CRLF excerpt remain intact. |
| synonym-gap | Searching oscilloscope misses Hardware even though the fixture labels its bench scope as relevant. |
| unimported-line | A marker exists on line 1 but only line 2 was imported. No linked statement is returned for the marker. |

Two cross-project requests return `404 pack_missing`. The quote check verifies the capture ID, original source filename, digest, imported line number and exact quote. The quote range in assembly is relative to the saved capture, so quoted line 1 corresponds to original file line 2. Disabling the vault produces `409 source_unavailable` for the quote. The existing approved observation still appears as a frozen pack statement. The two results are reported separately. Source bytes, captures, packs and request history stay unchanged during evaluation. Disabling the temporary source is the deliberate registry change.

## Reproduce the result in the web app

1. Start the server with an [isolated data directory](handoff-delivery.md#set-up-an-isolated-trial). In a temporary folder, make `Hardware.md` and `Facilities.md`. Put `raw-only-marker` on line 1 of both. Put `Alex Morgan Hardware calibrated the bench scope.` on line 2 of Hardware. Put `Alex Morgan Facilities checked the elevator.` on line 2 of Facilities.
2. In [Sources](source-registry.md#manual-acceptance), register and approve a scan of that folder and import only line 2 of each note. In Knowledge & context, add an Observation from each capture and approve a Demonstration activity pack.
3. In AI Request Desk, choose the saved version and open selection review. Use Minimal coverage and Search terms `Alex Morgan`. Expect both sources. Pin Hardware, exclude Facilities and preview. Expect only Hardware. Clear both overrides and search `oscilloscope`. Expect no selected statement. The note says bench scope.
4. Clear the query, attach a quotation of capture line 1 from Hardware and opt in to its source path. Preview and check the quote. Disable the source in another tab without rescanning. Reopen selection from the same saved pack and try the quote again. Preview must refuse the quote. An ordinary preview without an excerpt still shows the previously approved observation.

## What this benchmark can decide

The result measures post-import retrieval from saved packs. It cannot measure direct discovery of excerpts or unimported documents. It provides reproducible failure cases before any comparison of wider retrieval strategies. It makes no production changes and gives no basis to choose an index or claim wider coverage.
