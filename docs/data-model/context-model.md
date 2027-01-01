# Context model

## CONFIRMED — requirements

The **Knowledge Base** is the logical body of knowledge, relationships and evidence. A **Context Pack** is one purpose-specific snapshot selected from it. A prompt belongs to a request and remains separate from the pack.

| Concept | Meaning and relationship |
| --- | --- |
| Source Registry / Source | Registry of configured origins. A source may be a file, folder, vault or external system. |
| Source Reference / Provenance | A reference locates evidence within a source. Provenance connects an item to those references, the producing actor or process and relevant history. |
| Source Checkpoint | Last recorded source state for a defined scope. A checkpoint alone cannot reproduce old content. |
| Fact / Event | A confirmed claim and an occurrence in time, respectively. Record how each is supported. |
| Decision / Proposal | An adopted choice with rationale versus a candidate awaiting evaluation. |
| Unresolved Question | An explicit gap linked to relevant evidence or decisions. |
| Operation Proposal | A request for permission to perform scoped work. Its acceptance does not validate any resulting claim. |
| Activity-specific Context Pack | A pack for a task such as preparing a meeting or resuming a project. |
| Version / Delta | A fixed pack revision and the identifiable differences between two revisions. |
| AI Request / AI Response | A request references a pack version and prompt revision. Each received or pasted response links back to its request. |
| Project state | Machine-readable execution revision linked to [durable project records](domain-model.md#project-records), independent of any one session or recipient. |
| Handoff Pack | A purpose-specific Context Pack pinned to a project, task, state revision and authorized recipient scope. A Resume Packet alone cannot establish project status. |
| Handoff Report | Attributed work claims and evidence returned against that base. Preserve each review outcome independently of the report. |

Keep explicit user statements, observations and assumptions distinguishable from confirmed facts. Preserve source references through derivation. AI suggestions remain unconfirmed until explicitly reviewed. Disagreement remains visible.

## PROPOSED — design

Link a [Context Session](../workflows/activity-resume-workflow.md) to selected pack versions and requests. Switching versions keeps earlier requests bound to their original inputs. See [domain relationships](domain-model.md) and the [pack lifecycle](../workflows/context-pack-workflow.md).

A **Canonical Context** could provide a maintained reference view of a subject. Whether to maintain such a view is open. The initial builder can select evidence directly without it.

For reproducible selection, filter by user scope and explicit relationships, apply stable ordering with an identifier tie-breaker, then attach source references. Record rule and input versions. Compare members by identity and revision to show additions, removals and changes.

Example: a meeting pack includes a decision and an unresolved question. After a later approved refresh, the next version links the answer and records the changed question status. The previous pack still shows the question as open. If its evidence becomes unavailable, flag that gap instead of silently substituting today's text.

## OPEN — questions

[OQ-03 and OQ-04](../../project-state/decisions-log.md) cover canonical views and snapshot fidelity. Immutability is required. The amount of evidence retained is undecided.

## Proposed request assembly

A [request assembly](../plans/context-selection-assembly.md#reproducibility-and-failure) records the exact material chosen for one purpose. A pack can support many requests. The base pack stays complete, and a session checkpoint retains its own sequence and optional pinned version.

| Record | What it preserves |
| --- | --- |
| Preview | Transient purpose, terms, version, optional comparison, candidate reasons, omissions, selections and budget |
| Approved manifest | Ordered revision IDs, linked capture ranges, explicit checkpoint sequence and fields, aliases, rule and renderer versions, reviewed choices and size |
| Manual request | Immutable assembly text, separate prompt, exact copy payload, optional provider/model and approval time. Store the payload once with boundaries for its sections |
| Response | Existing request identity, receipt time and original answer. Prior replies need separate selection before reuse |

A manifest is optional for historical whole-pack requests. Reopening one must never add newer evidence. A failed approval cannot leave a partial manifest. Manual selection now persists the reviewed assembly. Evaluate broader project evidence retention under OQ-04 and OQ-07 before extending it.
