# Quick Capture and confirmation

## CONFIRMED — UC-08

While working on Project A the user receives this message:

> Project B's signal classification display is incorrect. Please inspect both backend and frontend and fix it soon.

1. **Save the original.** A single explicit Quick Capture submission authorizes immediate local storage of the raw request, origin and time. No category, long form or model is required. Keep Project A active. Later annotations never rewrite the input.
2. **Interpret separately.** A possible bug or work request for Project B concerns both backend and frontend. Suggested action: investigate and fix. The manager is the reported source. Existing task match and due date are unknown. “Soon” is not a date. Keep the item unclassified until reviewed. Any AI classification must follow the [AI workflow](ai-request-workflow.md).
3. **Choose the outcome.** Confirm, edit or reject the interpretation, leave the original in the inbox, convert to a note, link to existing work or explicitly create one or several tasks. Confirming a classification alone creates zero tasks. Several captures may support the same task. Retain all links to sources, people and projects.
4. **Decide on interruption.** Accepting work does not change priority or switch activity. Show the [trade-offs](activity-resume-workflow.md) and let the user continue A, postpone B or choose to switch.
5. **Leave a return path.** On an approved switch, preserve A's session and Resume Packet before starting B. Return to A with the same objective, stopping point and next action.

## Implemented classification boundary

See the [inbox walkthrough](../quick-capture.md#interpret-a-capture) for AC-02 and AC-03. Browser rules only inspect the chosen original. They do not infer a manager from the scenario alone. The user can enter the reported source. Defer stores editable fields, reject keeps history and confirm records a classification. A confirmed entry can be revised by another confirmation. [Task creation and linking](../tasks.md) require a separate review and explicit approval (AC-04). Classification is optional. Only the confirmed project label can prefill a task draft. Switching remains an independent decision.

GET /api/interpretations returns saved decisions newest first. POST /api/interpretations/{capture_id} requires a decision UUID, previous decision UUID (null initially), outcome and fields. The server checks the latest decision for this capture and appends within one transaction. Retry with the identical ID and payload to read current history. A changed retry or stale predecessor returns 409. No original capture is updated.

**Planned project selection** — Keep UC-08 frictionless. At review, resolve a suggestion through the [shared project list](../product/project-knowledge.md) or explicitly create a project inline. Cancel leaves the draft intact. Selecting a project grants no permission to assign, share, accept or switch work.

[Person and topic review](../entity-matching.md) is available on an original capture independently of classification. Confirm a link only after identifying the intended local record. Ambiguous names can stay unresolved.

## PROPOSED — delivery and failure handling

Start with dashboard entry. Later expose approved Obsidian note and daily journal imports and Azure DevOps synchronization as [source channels](../architecture/source-integration.md). Do not duplicate external records on repeat sync. Creating an external note needs its own permission. No automatic work-item writes.

Show pending, saved or failed status. Preserve unsaved input on write failure and let the user retry explicitly. Distinguish a repeated submission after a lost response from an intentionally repeated request.

**OPEN** — Duplicate detection across channels and the recovery policy for unsaved drafts.
