# Record decisions on individual return proposals

Use [Worker returns](handoff-return-review.md) in Dashboard. Expand a recorded report and choose **Review proposal** beside a proposed next step or blocker. Select **Approve**, **Reject** or **Postpone**, enter a reason and select **Record decision**. The receipt belongs to the report and field. Other proposals in the same report keep their own review state.

Approval records an intent for [separate application](#apply-an-approved-proposal). Reject and Approve are final for that proposal. A postponed proposal can be reviewed again. The decision history keeps each earlier postponement, reason, timestamp and reviewed revision.

## Manual check

Start with the isolated [manual delivery workspace](handoff-delivery.md#set-up-an-isolated-trial). Use the [return example](handoff-return-review.md#manual-check) to create the Home assignment, approve a package and record a return with one included citation. Use "Book electrician" for Proposed next step and "Await wiring quote" for Proposed blocker.

1. In **Dashboard → View project**, expand Inspect roof, choose **Worker returns** and open the saved report. On the next-step proposal choose **Review proposal**, select Approve, enter "Inspector confirmed the need" and record it. Expect **Approved · awaiting application**. The displayed Current value remains "Call inspector". The blocker still has an available review button.
2. On the blocker choose Postpone with reason "Waiting for a quote". Verify **Postponed**. Open the same review again and choose Reject with reason "Quote received separately". Verify **Rejected** and **Decision history (2)**. Open the history to see both receipts. Reopen or restart the isolated server with the same data directory and check both fields. Execution state must still show the original next step and blocker.
3. For competing suggestions in a separate Lab task, approve a package with a test reference. Record two cited returns against that package with different next steps, such as "Repeat CRC check" and "Swap test cable". Try Approve on the first. It is unavailable while the competitor is open or postponed. Reject the second, then approve the first. Neither proposal edits the Lab task.
4. For a stale proposal, record a cited return against a fresh package, open its review, then change the P4 next step in another tab. Submit the old decision to see a review conflict. **Refresh comparison** shows the new current value and disables Approve for the older base. Reject or postpone is still available after refreshing. Removing or revising the sole evidence reference also blocks approval after refresh.

## Decision contract

POST `/api/dashboard/{project}/tasks/{task}/handoff/returns/{submission}/decisions` records a single confirmed choice. Send a client UUID in id, field, decision, reason, confirmed=true and the latest proposal stamp from the comparison. The transaction verifies scope, current state, evidence and competing decisions before appending. Duplicate submissions with the same UUID and payload return the original receipt. Changed UUID reuse, a stale comparison or a finalized proposal returns 409. Unknown report or field combinations return 404.

Each comparison returns a stamp and chronological decision history for each proposal. An open competitor, stale base, intervening edit, already-current value or missing evidence blocks approval. Only one proposal can be approved for a field at the same task and execution revision, including identical proposals. Rejection or postponement still requires the current comparison. Recording a decision writes only the decision log.

## Apply an approved proposal

1. Follow the [isolated setup](handoff-delivery.md#set-up-an-isolated-trial) and the Home example in [Manual check](#manual-check). Approve "Book electrician". Verify that **Current** still reads "Call inspector".
2. Select **Apply approved change**, then **Cancel application**. Verify that **Current** stays "Call inspector". Reopen the confirmation and select **Confirm application**. Expect **Applied**, the new execution revision and **Current** set to "Book electrician". Dashboard refreshes the task direction. The blocker, assignment, criteria and outcome review retain their values.
3. Restart the trial server with the same data directory. Reopen the return and check the same applied revision and the original approval history. The apply button is gone. Check **Execution state** for the new direction.
4. For a blocker trial, prepare a fresh package using the [Lab example](handoff-delivery.md#software-team-and-a-second-version). Record and approve "Waiting for a spare cable" under Proposed blocker with a current test citation. Apply it. Check that the dashboard lists this task as **Blocked** and the next step is preserved.
5. To exercise a stale confirmation, approve a cited proposal on a fresh package and open its apply confirmation. In another tab revise the cited evidence or update the execution direction. Confirm in the first tab. Expect an application conflict and no new application revision. **Refresh comparison** shows why application is blocked. A newly filed, differently worded proposal for the same field also blocks application until reviewed.

### Application contract

POST `/api/dashboard/{project}/tasks/{task}/handoff/returns/{submission}/application` takes the approval receipt UUID in `decision`, the current comparison `stamp` and `confirmed: true`. The current task, assignment, cited revisions, reviewed value and competing proposals are checked in one SQLite write transaction. The new execution event stores the receipt ID, report ID, field, application time and resulting revision. The same receipt replays the original result without another write, including after an ordinary execution update. Comparison exposes the applied event and blocking reasons.

Each confirmation changes one execution field. Applying it advances the execution revision, so any other approvals for the older revision require a fresh handoff and review. For verified or accepted tasks, use the execution workflow to reopen the outcome before preparing a new handoff. The application preserves the current reporting stage and checks on eligible tasks. Acceptance, knowledge edits and external delivery retain their existing workflows.
