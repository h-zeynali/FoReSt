# Context refresh and controlled operations

## CONFIRMED — requirements

Apply this workflow to [OPS-01](../requirements/requirements.md) operations. A user request or known checkpoint may suggest a need. If detection requires a scan, propose that scan first.

Directly opening a permitted note or explicitly saving a new capture authorizes only that action. A refresh proposal must distinguish checked sources from unchecked scope. After approved detection show new and changed records, possible moves or deletions, affected knowledge and proposed follow-up work. Do not equate loss of access with deletion.

1. Show an **Operation Proposal** with operation type, reason, benefit, affected sources, scope, expected changes and applicable cost, privacy exposure or destructive impact. Identify unknown estimates.
2. Ask the user to choose one outcome.

| Choice | Effect |
| --- | --- |
| Approve | Execute only the described work within the approved scope. |
| Reject | Stop without executing. |
| Postpone | Keep pending until the user returns. No timed execution. |
| Perform manually | Explain the steps and let the user act. Review the reported outcome before proposing follow-up work. |

3. Show results, failures and remaining work. Approval for a source refresh does not imply permission to index, call AI, change knowledge, rebuild a pack or write a note. Apply the [AI workflow](ai-request-workflow.md) to every model request.

[Project reviews](project-handoff.md) read available evidence only. Checking a remote head, reconciling legacy project labels, importing a return report or applying its suggested changes requires a separate scoped decision for each operation. Missing evidence stays visible when a review is postponed.

## PROPOSED — design

Compare approved readings with the scoped checkpoint. Present added, changed, removed and inaccessible items separately. Advance only the successfully processed scope and retain failures for review. Stop and re-propose if the scope changes.

For an approved rebuild, run the [deterministic builder](../data-model/context-model.md) and publish a new immutable version with its delta only after success. Keep the prior version usable on failure. Never auto-retry.

## OPEN — questions

[OQ-04 and OQ-08](../../project-state/decisions-log.md) cover captured evidence and grouping of explicitly listed steps.

## Proposed request preview

[Selecting from a saved pack](../plans/context-selection-assembly.md#review-journey) is a read-only preview. When missing evidence requires a scan, import or rebuild, return to step 1 for that operation. Preserve the current selection until the user chooses the new version. Approving a request cannot authorize any of those operations.
