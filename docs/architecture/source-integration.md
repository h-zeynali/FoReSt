# Sources, ownership and refresh

## CONFIRMED — permissions and authority

| Source | Allowed use | Limits |
| --- | --- | --- |
| Local files | User-selected locations, source paths, metadata and incremental changes | Keep originals intact. Report missing, moved and inaccessible files separately. No background crawl. |
| Obsidian | User intends a dedicated FoReSt vault and gradual migration of existing notes. Direct reading of configured notes and daily journals is allowed. | No automatic reorganization. Propose migration, scanning, extraction and refresh separately. Require explicit permission before creating or appending notes. Core work remains independent of Obsidian. |
| Search Everything | Optional manual query template for a registered source on Windows | The user runs the template. FoReSt checks the chosen relative path against its own approved source checkpoint. A separate adapter remains a candidate. |
| Azure DevOps Server 2022 | Professional work-item authority. Start with approved read-only incremental sync of work items, projects and team data. Preserve identifiers, links and checkpoints. | Personal context and relationships stay local. Never automatically create, update or close work items. Future writes require explicit review and approval. |
| Git and software reviews | Authority for committed software, versioned decisions and repository state. Use exact commit, path, PR head, target, merge and test evidence when available | Runtime access is planned. No implicit clone, fetch, execution, write, publication or merge. Development checkout access does not transfer to FoReSt. |
| Personal project record | Local authority for accepted goals, assignments and outcomes when no external tracker exists | Retain references to authorized originals. Sharing a task cannot expose unrelated family or work records. |

## PROPOSED — registry and reconciliation

Record stable source identity, type, user-configured location or connection reference, read/write grants, supported operations, status, last successful scan and sync, cursor and provenance. Store secrets separately. No fixed folder tree. Local folders support an explicit format allowlist for Markdown and UTF-8 TXT. Obsidian is a Markdown vault. See [local search](../local-document-search.md) for user approval steps.

Use the [refresh workflow](../workflows/context-refresh-workflow.md) to compare checkpoints. Surface possible moves for confirmation when identity is ambiguous. Re-reading the same revision should not create a second work item. Retain prior references when a source disconnects. Show stale status and offer a scoped retry.

Map external repository, tracker and file identities to the [local project](../data-model/domain-model.md#project-records) explicitly. Record authority per claim, last verified revision and access gaps. Preserve contradictory records side by side. A changed label, common title or newer timestamp alone cannot resolve identity or truth.

## Local document readers

[The format catalog](../../document_formats.py) associates a selectable extension and label with a pure reader of verified bytes. Sources control traversal, approved checkpoints, the raw file size limit and SHA-256 verification. Search, preview and excerpt import share the reader. The catalog also supplies the UI choices. Markdown and TXT return original text lines and use the existing line locators.

PDF and DOCX would each need a separately reviewed local reader and fixtures. Agree on page, paragraph or table locators and their citation and replay semantics before integrating each format. Bound decoded output and extraction work in addition to the raw file limit. Preserve the existing line locator behavior for Markdown and TXT.

## OPEN — integration details

Investigate actual Azure DevOps Server endpoints, Windows / Active Directory identity, permitted fields and cursor semantics before implementation. Define how to handle expired cursors and identity changes. **DEFERRED** — external writes, additional formats and secure device sync.
