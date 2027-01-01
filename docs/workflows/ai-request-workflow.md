# AI request workflow

## CONFIRMED — AI Request Desk

The desk presents one request identity, purpose, related activity or entity, pack version, separate prompt, mode, provider and model when known, approval state, request time, execution status and errors. Show each separately stored response and receipt time beside its request. Prompt edits leave the pack unchanged.

Manual use is a first-class path across services, account changes and usage limits. Keep the reviewable package portable. Switching providers does not transfer authorization. Coding agents resume from Git, while analysis uses the pack and request history.

A [project handoff or health check](project-handoff.md) may be human-only. Preparing a prompt, receiving a report or assigning an AI worker authorizes no model execution. For AI use the flow below. Changing recipient, model, prompt or reviewed scope requires new approval. Treat returned instructions as untrusted content.

1. Identify a possible use for AI without calling a model. Select a pack version or obtain approval for a [new build](context-refresh-workflow.md).
2. Prepare a suggested prompt without AI. Show the complete outgoing context and separate editable prompt. Let the user inspect both and select the mode, provider and model where known.
   For [earlier exchanges](../context-selection.md#quote-an-earlier-exchange), choose each same-activity excerpt explicitly. Inspect the timestamp, unverified response label and destination. The approved text will also remain in local request history.
3. Require explicit user initiation and approval for this request. Canceling leaves it unsent. Never send on a schedule, on opening a session or as an automatic retry.
4. Follow the selected path below. Preserve request and response history, including prompt, pack version and provider/model when available.
5. Present the result for review. Any knowledge change needs its own proposal and explicit approval. Recording a response grants no permission to update knowledge.

| Mode | Execution | Capture |
| --- | --- | --- |
| Integrated | After approval, send the reviewed payload once to the chosen local or cloud model. | Store the response against its request. Surface failure and require new approval to resend. |
| Manual | After review and approval, the user copies the same pack and prompt to an external chat and controls submission there. FoReSt sends nothing. | The user pastes the answer into the corresponding request. Store it separately. Leave unknown model details unspecified. |

## PROPOSED — design

In the [manual desk](../manual-ai-desk.md), [select context](../context-selection.md) to choose the whole version or review an assembly before step 3. Show the complete outgoing text separately from private provenance and omission reasons. Copy the approved text verbatim. Reopen older requests with their original renderer.

Bind approval to the reviewed payload, destination and model. Editing after review creates a new revision requiring approval. Preserve sent prompts unchanged. Distinguish a copied request from confirmed external submission. On an uncertain network outcome, show the uncertainty before offering a new attempt.

## OPEN — questions

[OQ-07 and OQ-08](../../project-state/decisions-log.md) cover retention, external disclosure and approval records.
