# PR-001: Technical baseline for project recovery

## Confirmed constraints

The [first scenario](sprint-001.md) must work offline with no AI. Preserve evidence and originals, enforce approval boundaries and test the [multilingual lifecycle](../requirements/requirements.md#internationalization-across-the-data-lifecycle). This memo authorizes no dependencies.

## Proposed design

Assume Windows is the initial validation environment because the current workflow uses Windows authentication. This is a test target, not a permanent product restriction. Use a single synthetic folder to bound the experiment.

| Candidate | Why consider it | Cost or question to test |
| --- | --- | --- |
| Windows desktop, C#/.NET and WPF | A single local application can host the folder picker and approval views. No local HTTP listener is needed. | Windows-specific UI. Verify resource lookup, keyboard navigation and mixed-direction grid cells on a clean Windows profile. |
| Browser UI with a local ASP.NET Core process | Retain a C# core and explore portable HTML views with per-value direction. | Adds process startup, browser access boundaries and a local file selection bridge. Validate offline launch and shutdown. |
| Desktop webview with TypeScript and a native host | Reuse web presentation while mediating local access through the host. | Adds a second toolchain and a host boundary. Test runtime availability offline and narrowly scoped file access. |

**Recommendation for OQ-01:** try the Windows desktop option first if Windows-first delivery is acceptable. Keep labels in resources, domain values independent of locale and UI dependencies out of selection rules. If another OS is required at launch, reconsider the browser option before creating a shell.

**OQ-02:** keep the shell demonstration in memory. For restart recovery compare a user-located versioned JSON file (simple inspection, explicit replacement and recovery rules) with SQLite (transactional updates across related records, schema migration and backup work). Evaluate both against interrupted writes and recovery of approval history before adopting either. Never store an entire source folder as operational data.

## Proposed first implementation boundary: PR-002

Build only an offline launchable shell with an English default, a language resource lookup, independent layout direction and a synthetic project preview. Use an editable Unicode field and a table with an identifier, date and description. No folder reads, persistence, connectors, model calls or background processing. Keep the fixture in memory. No real user data.

Acceptance checks for the shell:

1. Launch with network access disabled. Open the preview and verify no source access or service request.
2. With English UI, enter Persian text including a joiner alongside an English file path, URL, digits and an identifier. Change focus and copy the value back. Compare Unicode code points.
3. Switch layout between LTR and RTL independently of the text. Verify column order, focus order, punctuation and intact technical tokens. Change formatting locale and verify the displayed date changes while its underlying value stays constant.
4. Test resource fallback and presentation-independent value preservation automatically. Record visual and keyboard checks separately. A failure in either direction blocks acceptance.

## Later end-to-end acceptance scenario

These are planned checks across PR-003 through PR-008. None has run against an application.

| Step | Observable result |
| --- | --- |
| Prepare a temporary folder with a bilingual Markdown decision, an open question and an excluded sibling file. Record original bytes in the test harness. | The fixture contains no private data. |
| Register the folder path, then reject a read. | The source adapter reports zero enumeration and content reads. |
| Approve only the decision and question files. | Only authorized files are read. Show original excerpts, source locations and revision evidence. The excluded file remains unread. |
| Inspect candidates, approve the intended knowledge changes separately and search in both languages. | Results retain original text and distinguish the decision from the unresolved question. |
| Approve a pack build, then repeat with identical inputs and rules under a new approval. | Ordered evidence and references match independently of generated timestamps. Both versions remain inspectable. |
| Restart offline and reopen the saved activity after persistence is introduced. | The last approved pack is available, source bytes match the originals and there were no AI calls. |

## Owner decision

Approve or revise the Windows-first C#/.NET and WPF target for the bounded PR-002 shell. Persistence, synchronization and semantic retrieval can remain open. Record the platform decision before scaffolding.
