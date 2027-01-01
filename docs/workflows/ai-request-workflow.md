# AI request workflow

## Confirmed Requirements

1. Identify a possible use for AI without calling a model. Select a pack version or obtain approval for a [new build](context-refresh-workflow.md).
2. Prepare a suggested prompt without AI. Show the complete outgoing context and separate editable prompt. Let the user inspect both and select the mode, provider and model where known.
3. Obtain explicit approval for this request. Canceling leaves it unsent. Never send on a schedule, on opening a session or as an automatic retry.
4. Follow the selected path below. Preserve request and response history, including prompt, pack version and provider/model when available.
5. Present the result for review. Any knowledge change needs its own proposal and explicit approval. Recording a response grants no permission to update knowledge.

| Mode | Execution | Capture |
| --- | --- | --- |
| Integrated | After approval, send the reviewed payload once to the chosen local or cloud model. | Store the response against its request. Surface failure and require new approval to resend. |
| Manual | After review and approval, the user copies the same pack and prompt to an external chat and controls submission there. FoReSt sends nothing. | The user pastes the answer into the corresponding request. Store it separately. Leave unknown model details unspecified. |

## Proposed Design

Bind approval to the reviewed payload, destination and model. Editing after review creates a new revision requiring approval. Preserve sent prompts unchanged. Distinguish a copied request from confirmed external submission. On an uncertain network outcome, show the uncertainty before offering a new attempt.

## Open Questions

[OQ-07 and OQ-08](../../project-state/decisions-log.md) cover retention, external disclosure and approval records.
