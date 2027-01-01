# Preview a handoff from Dashboard

This P6 slice previews the ten handoff sections for one assigned task. It covers the preview portion of AC-32. You can inspect the complete local text before developing a delivery workflow. Saving an approved snapshot, sharing it, receiving a durable return and applying changes are separate slices.

## Manual check

Follow [local setup](quick-capture.md). Build the branch with `pnpm build` and start the application. Use a fresh `FOREST_DATA_DIR` with synthetic fixtures.

1. Create a Home project. Use [Tasks](tasks.md) to create and explicitly link "Inspect roof" to Home. Open the Home scope and [Execution state](execution-state.md). Assign the task to Lin with owner Sam, scope "Inspect roof", exclusion "No purchase", deliverable "Inspection report", criterion "No water damage" and next step "Call inspector". Approve the assignment.
2. In [Linked knowledge](linked-knowledge.md), create evidence "Roof inspected" with reference "Visit 7". Add a Supports link between the evidence and the task. In another project, create analogous evidence "CRC failed" with reference "Run 7".
3. Open **Dashboard**, **View project** for Home, expand **Inspect roof · Pending** and open **Handoff preview**. Verify the project, task, worker and revision. Select **Generate preview** with the checkboxes clear. All ten sections appear. The task scope, exclusion and deliverable appear. The Visit 7 evidence is omitted and CRC evidence is absent.
4. Check the Roof inspected reference and generate again. Verify the selected statement, locator, revision and date. Changing the selection clears the generated text. Close the preview and verify the task state and active session are unchanged.
5. In a second tab, revise or unlink the evidence, or disable its configured source if it was imported. Return to the first tab and generate using the previous selection. Expect a conflict and clear preview. **Reload scope** shows removed references as absent and earlier or inaccessible references as unavailable. Generate with the current choices and confirm the earlier statement is absent.

## Read-only contract

GET and POST `/api/dashboard/{project}/tasks/{task}/handoff` resolve that project independently of the current UI scope. A current, accessible P4 assignment for the exact task is required. GET returns the assignment summary, a review stamp and local choices. Choices come from active direct P3 links to the task and P4 criterion check references. References are pinned. Superseded, archived and inaccessible evidence cannot enter the text. An unavailable row has a generic label and no citation or text.

POST accepts the GET stamp and up to 50 explicit evidence choice IDs. Both routes use a single read transaction with SQLite writes disabled after connection setup. POST rechecks scoped records and source availability. A stale stamp or ineligible selection returns 409. It returns the generated text and omission counts. Project task and assignment details are included by default. Empty protocol sections show gaps. The browser clears its preview when selections change or the panel closes. Treat displayed text as a point-in-time preview. Refresh before relying on it after changes. No app transmission, clipboard action, durable snapshot, assignment mutation or acceptance change.
