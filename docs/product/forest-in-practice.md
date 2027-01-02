# FoReSt in practice

FoReSt is a local workspace for keeping track of several projects at once. Save a request while it is fresh, return to the last useful step, and hand over work with the evidence that explains it. The next person can be a teammate, an AI agent, or you after two weeks away.

> **Copy for a short introduction**
>
> When work moves between projects, people and AI chats, the reasons behind decisions can get lost. FoReSt keeps the original notes, decisions, open questions and next action together. Open a project, pick up where you left off, or give someone a handoff they can continue. The workspace runs locally, and you review what you share.

## What you can show today

| Situation | What to show in FoReSt | Problem it solves |
| --- | --- | --- |
| A manager interrupts a bench test with a request about another project. | Save the message in **Quick Capture**. Review the classification and confirm one or more tasks. Choose whether to keep working, postpone, or switch. When you return to the bench session, open its saved next step and evidence. | The new request survives the interruption, and the original task has a clear place to resume. |
| You return to a receiver design and remember only “1.5 Gbit/s.” | Open the saved **Context Pack** and preview the evidence matching “pcap”. Show the measured value as an observation and the protocol as a proposal. Compare two pack versions if the design changed. | You can find the supporting measurement and see how certain it was before treating it as a decision. |
| You have notes from two people called Alex Morgan, one in Hardware and one in Facilities. | Open **Review entity links** on the note. Show both records, confirm the one in Hardware, and inspect the saved link later. | A familiar name can be linked to the right record while the original message stays available. |
| You want to hand a home inspection or a release check to someone else. | Choose the project and task in **Dashboard**. Preview the scope, acceptance criteria, next action and selected evidence. Save the handoff and copy it manually. Record the return, compare its proposals, and confirm any supported update separately. | The recipient gets the same briefing without needing your chat history. Their report stays distinguishable from the outcome you accepted. |
| You want to ask an AI tool about a decision without pasting the whole project. | Open **AI Request Desk**. Choose a saved pack, review the selected evidence and edit the prompt. Copy the approved material yourself and paste the answer back into the same request. | You control what goes into the external conversation and can later recover the exact context behind its answer. |

For a short demo, start with the interruption, reopen the saved next action, then create the handoff. That sequence shows capture, recovery and delegation in one project. Add the same-name example when the audience works with people or evidence across several projects.

## What is planned and why

These are roadmap items. Current retrieval searches within one chosen Context Pack, including a [confirmed person or topic filter](../context-selection.md#retrieve-by-confirmed-person-or-topic). The examples below describe outcomes to validate before release.

| Planned improvement | Problem it addresses |
| --- | --- |
| Search across multiple activities and packs by linked people, topics and related evidence. | You remember who mentioned a decision or what it concerned, but cannot remember which activity or pack holds it. |
| Broader local document retrieval. Evaluate optional Everything integration, additional formats and local semantic or hybrid search separately. | The useful wording is buried in a local document, or your query uses a different phrase. The evaluation should expose false matches before adding an index. |
| Read-only Azure DevOps Server connection. | Work item status and evidence live in the company tracker and have to be checked or copied by hand. |
| Recovery after time away and a view of what needs attention. | Several projects changed while you were away. You need to see what moved, what is overdue, and why a next action deserves attention. |
| Optional integrated AI sending with per-request approval. | Repeated manual copy and paste takes time when you already know which model and evidence to use. |
| Optional secure device synchronization and broader handoff reconciliation. | Work continues on another device or another person returns a report based on an older task revision. Both cases need a reliable way to see conflicts before accepting a change. |

See the [capability roadmap](../plans/roadmap.md) for staging and open questions.
