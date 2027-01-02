# Evaluate retrieval with known evidence

Use this benchmark to check which statements the current Context Pack preview retrieves, which important evidence it misses and when it returns a different person with the same name. The runner creates a temporary local database, uses the production capture, knowledge, project, entity and preview APIs, then removes the fixture database. It runs offline with synthetic and historical examples from the repository. No running web server is required.

## Run and inspect the baseline

Run these commands from the FoReSt checkout with the [development prerequisites](quick-capture.md).

```powershell
uv sync --locked
uv run --locked python -m evaluation.retrieval
$report = uv run --locked python -m evaluation.retrieval --json | ConvertFrom-Json
$report.cases | Where-Object { $_.id -in @("same-name", "qualified-name", "reviewed-name") } | Format-List
uv run --locked pytest tests/test_retrieval_evaluation.py -q
```

| Case | Expected result and how to interpret it |
| --- | --- |
| `fpga-resume` | All five historical evidence labels appear. The exercise supplies the H1 through H5 labels from the [FPGA pilot](product/fpga-pilot.md). |
| `fpga-measurement` | Selecting `pcap` returns H2, an observation with unspecified measurement conditions. |
| `fpga-simulator` and `fpga-protocol` | `simulator` returns H4 and `UDP` returns H5. Their original Proposal labels and source references survive. |
| `missing-evidence` | `zzmissing` yields no selected statement. The preview is blocked for approval. |
| `same-name` | The question is about Alex Morgan in Hardware. `Alex Morgan` retrieves Facilities first, then Hardware. The result marks Facilities as a wrong-person hit even though the expected evidence was found. |
| `qualified-name` | `Alex Morgan Hardware` puts Hardware first. Facilities is still selected because the two name terms overlap. |
| `reviewed-name` | With Hardware pinned and Facilities explicitly excluded, only Hardware appears in the preview. |
| `mixed-script` | The Arabic letter forms of a Persian name and `10G` find the Persian statement without rewriting its source text. |
| `linked-name` | Select the confirmed Hardware identity. The Hardware statement appears and Facilities is absent. |
| `linked-topic` | Select the confirmed 10G topic. The linked bilingual statement appears even when the query terms are absent. |

The directory check lists Facilities and Hardware as candidates and zero confirmed links for the ambiguous capture. A direct preview of an identically named activity's pack in another project returns 404. Previewing preserves captured text, reviewed links, knowledge revisions and request history.

## Read the scorecard

- **Expected** is the evidence labeled relevant before the run. **Selected** is the final preview order after budget and review choices.
- **Hits at k** counts expected evidence among the first three results, or the first five for the resume case. **Missing at k** lists expected items outside that window. **First relevant rank** counts from one and is null when no expected evidence appears.
- **Unexpected** lists all selected items outside the known relevant set. **Wrong person** identifies the subset deliberately labeled as a different person. Both are important even when all expected items were found.
- **Trace errors** and **out-of-pack** should be empty. Tests verify source IDs, evidence kinds and exact statement text in the preview, plus the foreign-pack denial and unchanged data.

The same-name extra hit remains visible in ordinary text selection. Selecting a confirmed identity narrows the preview to its linked evidence. Use the same cases to compare future retrieval rules. Add labeled cases before claiming wider coverage.

The [local document benchmark](local-document-retrieval-evaluation.md) extends the same measurements to approved Markdown and Obsidian imports, quote provenance, revocation and frozen statements.

## Repeat the same-name case in the app

Follow the [isolated workspace setup](handoff-delivery.md#set-up-an-isolated-trial). Save “Alex Morgan Facilities review noted the elevator inspection” and “Alex Morgan Hardware review noted the bench calibration” as two separate captures. Add both as observations to the same activity in [Knowledge & context](knowledge-context.md) and approve a pack. Use [AI Request Desk selection](context-selection.md#compare-two-questions-over-one-version) with Minimal coverage and `Alex Morgan` as Search terms. Expect both observations. Try `Alex Morgan Hardware`, then pin Hardware and exclude Facilities. Confirm that the last preview contains just the intended statement. Cancel the review when done.
