# Activity, priority and recovery

## CONFIRMED — the dashboard loop

Keep the active activity, current task and next action visible while the user works. Show urgent and overdue deadlines, blockers, pending decisions, important changes, inbox items awaiting classification, resume opportunities and relevant evidence. Completing a task returns the user to the activity review. The user picks the next meaningful action, starts it and preserves progress.

Recommendations explain their reasons. Consider goals, commitments, importance, urgency, dependencies, deadlines, time available, current progress, switching cost and preferences. Start with transparent configurable rules. Keep suggested and confirmed priorities distinct. Explicit priorities prevail. Preserve who changed a priority, when, why and its previous value. No universal scoring formula is assumed.

## CONFIRMED — switch and return

A Context Session is a period of work on an activity. On a pause or deliberate switch, preserve the current objective and context, completed work, decisions, problems, pending items, stopping point and next action. A concise Resume Packet answers what the user was doing, why, where to resume and which references or pack version to reopen.

On return, show the stored stopping point first. Present subsequent evidence separately so it cannot change the remembered session. For travel or a long absence, compare the last active state with new captures, changed decisions, deadlines, risks, unresolved questions and remaining commitments. Explain a suggested re-entry action. Mark stale sources and offer a [controlled refresh](context-refresh-workflow.md).

A [project handoff](project-handoff.md) transfers scoped work to another participant. An activity pause preserves the current user's stopping point. Planned project assignments and portfolio navigation must leave this session and its priority unchanged.

## Interruption review

Implemented for [AC-05](../activity-sessions.md#review-an-interruption). Project text prefills an editable destination. Activities use exact names. Only a separate confirmation with a reason changes the active activity's priority. The history records the local user, time and previous and new levels.

- POST /api/interruptions/preview reads the active session sequence, last event sequence (previous), unfinished task ID, revision and target. Blocked work suggests continuing. Otherwise the higher activity priority wins. Unset ranks alongside Normal. On a tie, a task or commitment due by the server's local day suggests switching. Otherwise keep focus. The user can override this initial rule. Wider planning factors remain open.
- POST /api/interruptions requires approved=true and a UUID in id. Priority uses session, previous, level and reason. Other choices carry the reviewed inputs and day. Continue and later record only the choice and its basis. Later adds a future revisit date. A new task decision supersedes that review. Completed tasks are hidden.
- Switch and resume also require A's complete pause packet. One transaction rechecks the review, saves A, starts B from the task title or restores B's latest pause, and records the decision. A failure rolls back every step. Retry a lost response with the identical ID and payload. Changed reuse or stale state returns 409. GET /api/interruptions reads newest first. The local plain-text log includes task details and submitted packets.

## PROPOSED — failure and recovery

A [proposed manual request](../plans/context-selection-assembly.md#evidence-contract) may quote specific fields of a saved checkpoint. Show the checkpoint time, activity and pinned version before inclusion. Switching the active session cannot change an approved request or grant permission to copy a packet.

Record session start and end times. If preservation fails during a switch, keep the current activity available, show the failure and offer a retry. If evidence is unavailable, restore the saved packet with explicit gaps. Do not imply that missing updates mean nothing changed.

**OPEN** — Session boundaries after an unexpected shutdown and user-configurable absence thresholds.
