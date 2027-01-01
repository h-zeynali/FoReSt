# Context retrieval and pack lifecycle

## CONFIRMED

1. Ask for a purpose and subject: project, person, organization, topic, activity, task, goal, time period or natural-language question. Allow explicit scope and time filters.
2. Retrieve known information using metadata, exact terms, relationships, source references and permitted text search. Show ambiguous matches and missing information. No LLM or semantic index is necessary. A new source scan requires a [proposal](context-refresh-workflow.md).
3. Inspect existing packs freely. For a build or rebuild, present scope and expected impact for approval. Select concise evidence deterministically. Group applicable status, entities, facts, events, decisions and rationale, supporting documents, conversations, past sessions, changes, problems, gaps, questions and next actions.
4. Preserve pack identity, version, creation time, purpose, included content record and source references. Show provenance and uncertainty for each meaningful claim. Keep the prompt separate.
5. Compare two versions for additions, changes and removals. Show conflicts, inaccessible evidence and unresolved issues. Preserve earlier versions even after newer evidence arrives. Use a specific version in a session or AI request.

## PROPOSED

For a [project handoff](project-handoff.md), bind scope to project ID, task, state revision and recipient. Disclose only authorized evidence. Preserve exclusions, unavailable sources and the verification time. A new task, recipient or base requires a new review. Prior activity packs remain immutable.

[Selection for a request](../plans/context-selection-assembly.md#selection-rules) starts from a saved version. Filter and rank its members for the question, inspect optional saved evidence and explain omissions. Selecting a subset preserves version membership. To incorporate a newer knowledge revision, review a separate build under step 3 and select its resulting version.

Resolve ordinary question text against known names and terms. Ask the user to disambiguate rather than guessing an identity. Order by explicit relevance rules with stable tie-breaking as in the [context model](../data-model/context-model.md). If there are no matches, show the applied filters, gaps and possible refinements. Do not manufacture evidence.

**OPEN** — Exact snapshot storage, canonical views and ranking. **DEFERRED** — optional local embeddings, hybrid search and provider-specific ranking after evaluation against the deterministic baseline.
