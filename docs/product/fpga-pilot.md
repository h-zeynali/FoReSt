# Historical pilot: FPGA-to-PC communication

**CONFIRMED** — Use this case to test retrieval with incomplete evidence. The following references point to the owner-provided historical account (product brief, section 37). There is no independent hardware verification, observation date or report of current progress. All necessary evidence for the exercise is reproduced below.

| Reference | Historical evidence | Interpretation |
| --- | --- | --- |
| H1 | Xilinx ZU47DR board. A separate team handled PL development. The owner was responsible for PC-side architecture and requirements. | Recover the division of responsibility. Windows and Linux support applied to the PC application, not to FoReSt's initial client choice. |
| H2 | Testing involved a Xilinx Ethernet IP Core and PC packet capture via pcap. Approximately 1.5 Gbit/s was observed. | An observation under unspecified conditions, neither guaranteed throughput nor a negotiated interface. |
| H3 | 10G Ethernet was discussed. Exact interface, IP configuration, packetizer and communication contract were unresolved. Settings and results involved Span and Fc. | OPEN — request actual interface and field definitions, units and ownership. |
| H4 | A PS-side simulator could accept intended commands and replay stored test results in place of signal processing. | PROPOSED — no evidence of a built simulator. |
| H5 | UDP, headers, sequence numbers, timestamps and chunking were discussion options. | PROPOSED — do not claim a protocol decision. |

## PROPOSED — retrieval test

Ask for a pack to resume the PC receiver design. Expect H1 for scope and responsibilities, H2 for observed behavior, H3 for missing details and H4–H5 for alternatives. Report current implementation status and final decisions as unknown. Do not infer completion from a proposed next action.

Recommend confirming the hardware boundary with the PL team, then agreeing on command, ACK, result and diagnostic messages. Candidate follow-ups are a PS simulator, PC receiver and Windows/Linux tests that isolate PC and PL faults. None is a FoReSt implementation task.

Add a synthetic later decision choosing a transport. Rebuild under explicit approval. The new pack must cite the new decision and show the delta. The old pack must still show H5 as a proposal.

## Proposed question-specific review

Use the [worked comparison](../plans/context-selection-assembly.md#worked-review) to test whether a focused question changes which records appear first. Verify that H2 retains its measurement limits and H4 and H5 retain their proposal status. Run the existing full recovery example separately to check coverage.

The [retrieval evaluation](../retrieval-evaluation.md) runs these evidence labels through the production preview. It checks full recovery and the focused H2, H4 and H5 questions alongside the missing-evidence and same-name cases.
