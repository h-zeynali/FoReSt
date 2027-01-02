# Record decisions on individual return proposals

Use [Worker returns](handoff-return-review.md) in Dashboard. Expand a recorded report and choose **Review proposal** beside a proposed next step or blocker. Select **Approve**, **Reject** or **Postpone**, enter a reason and select **Record decision**. The receipt belongs to the report and field. Other proposals in the same report keep their own review state.

Approval records an intent for later application. The current task and knowledge records remain unchanged. Reject and Approve are final for that proposal. A postponed proposal can be reviewed again. The decision history keeps each earlier postponement, reason, timestamp and reviewed revision.

## Manual check

Start with the isolated [manual delivery workspace](handoff-delivery.md#set-up-an-isolated-trial). Use the [return example](handoff-return-review.md#manual-check) to create the Home assignment, approve a package and record a return with one included citation. Use "Book electrician" for Proposed next step and "Await wiring quote" for Proposed blocker.

1. In **Dashboard → View project**, expand Inspect roof, choose **Worker returns** and open the saved report. On the next-step proposal choose **Review proposal**, select Approve, enter "Inspector confirmed the need" and record it. Expect **Approved · awaiting application**. The displayed Current value remains "Call inspector". The blocker still has an available review button.
2. On the blocker choose Postpone with reason "Waiting for a quote". Verify **Postponed**. Open the same review again and choose Reject with reason "Quote received separately". Verify **Rejected** and **Decision history (2)**. Open the history to see both receipts. Reopen or restart the isolated server with the same data directory and check both fields. Execution state must still show the original next step and blocker.
3. For competing suggestions in a separate Lab task, approve a package with a test reference. Record two cited returns against that package with different next steps, such as "Repeat CRC check" and "Swap test cable". Try Approve on the first. It is unavailable while the competitor is open or postponed. Reject the second, then approve the first. Neither proposal edits the Lab task.
4. For a stale proposal, record a cited return against a fresh package, open its review, then change the P4 next step in another tab. Submit the old decision to see a review conflict. **Refresh comparison** shows the new current value and disables Approve for the older base. Reject or postpone is still available after refreshing. Removing or revising the sole evidence reference also blocks approval after refresh.

## Decision contract

POST `/api/dashboard/{project}/tasks/{task}/handoff/returns/{submission}/decisions` records a single confirmed choice. Send a client UUID in id, field, decision, reason, confirmed=true and the latest proposal stamp from the comparison. The transaction verifies scope, current state, evidence and competing decisions before appending. Duplicate submissions with the same UUID and payload return the original receipt. Changed UUID reuse, a stale comparison or a finalized proposal returns 409. Unknown report or field combinations return 404.

Each comparison returns a stamp and chronological decision history for each proposal. An open competitor, stale base, intervening edit, already-current value or missing evidence blocks approval. Only one proposal can be approved for a field at the same task and execution revision, including identical proposals. Use fresh evidence and a fresh review after a change. Rejection or postponement still requires the current comparison. This stage writes only the decision log. Applying any approved change requires a separate workflow with its own checks.
