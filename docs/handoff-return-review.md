# Record and compare a worker return

Use **Worker returns** from an assigned task in Dashboard. Select the approved base package by version and verify its Package ID. Enter the reported author and paste the original report. Enter a proposed next step, a proposed blocker or both when the report suggests a change. Leave proposal fields empty when there is no corresponding change. Select any cited references already included in that package. **Record return** saves this report and compares it with the current task. Author names are attributed as supplied. Reports and report claims have no verification or acceptance effect.

## Manual check

Set up the isolated workspace and save a package using the [Home inspection exercise](handoff-delivery.md#home-inspection). Start with next step "Call inspector" and one selected reference.

1. Open **Dashboard**, **View project** for Home and expand **Inspect roof · Pending**. Click **Worker returns**. Select Version 1 and verify the Package ID. Enter Lin as Reported author. Paste "Roof inspected. No visible leak. Recommend booking an electrician for the next visit." Enter "Book electrician" as Proposed next step and tick the included reference. Click **Record return**.
2. Expand the saved return under **Recorded returns**. Expect the original text, author, receipt time and Package ID. The difference shows **At handoff** and **Current** as "Call inspector" and **Proposed** as "Book electrician". Compare **Execution state** before and after to verify that the assignment, next step and acceptance did not change.
3. Record another supported return against Version 1 from Sam with proposed next step "Request a second inspection". The two differences identify one another as competing. Record a report with no proposals to verify that a status-only return is preserved.
4. In a second tab record a P4 report with next step "Await contractor quote". Return to Dashboard and choose **Refresh comparison**. Expect **Earlier base revision** on both reports. The base value and proposals stay fixed. Current changes to "Await contractor quote". No proposal is applied.
5. Revise the linked evidence without pinning a new link, or disable its configured source if imported. Refresh the comparison. The citation shows a gap with no restricted source locator. The original pasted report remains readable as user-entered text. Record a delayed return against Version 1 to verify that old reports can still be attributed.
6. Restart using the same trial directory. Reopen Worker returns and verify the original reports and current comparison. In a separate Lab project use a software package and a report such as "CRC still fails, retry with cable B". Add "Waiting for a spare cable" under Proposed blocker. The Home report history cannot be selected in Lab.

## Contract and limits

GET and POST `/api/dashboard/{project}/tasks/{task}/handoff/returns` use the exact currently accessible project and task. POST requires a client UUID in id, confirmed=true, an approved package UUID, author, original text and optional typed proposals and package citation IDs. The server resolves the package and obtains the two base values from its recorded P4 revision. It stores the original return and base metadata in a transaction. An identical retry returns the prior receipt. Changed reuse returns 409. A package for a different task or project returns 404.

GET recomputes comparison against live P4 and P3 within a read transaction. It keeps past proposals and original text intact. Citations are eligible only if explicitly in the package and still match the active record and approved scope. Missing or absent citations block a proposal in the comparison. Competing and matching indicators refer to current, evidenced proposals. Each return remains attributed independently even when the base is earlier or the citation becomes unavailable.

This slice accepts prose and optional nonempty proposals for Next step and Blocker. Empty fields express no proposal. Source access checks cover references resolved by FoReSt. Pasted prose remains private local data and is never automatically redacted. There are no outcome decisions, durable review receipts, task writes, knowledge writes or external calls in this slice. Review beyond these two execution fields and applying individual changes are separate work.
