# Link a capture to a person or topic

Open **Review entity links** on an original Quick Capture in the Inbox. The panel suggests existing local records whose names appear in that capture. Each result shows its kind, name and optional distinguishing detail. **Find matches** searches by name or detail. Clear the search and run it again to return to name matches in the capture.

Use **Confirm link** for an existing record. Use **Create and link** to add a person or topic and confirm its first link in one step. Add a distinguishing detail such as “Hardware team” if two people share a name. The same person or topic can be linked to many captures. **Remove link** reverses the association for the current capture. **Entity link history** retains each decision.

## Manual check

1. Start the server using the [isolated trial setup](handoff-delivery.md#set-up-an-isolated-trial). Save a capture such as “Alex Morgan from Hardware checked the 10G link.” Open **Review entity links**. The empty directory has no matches or links. Create and link Person **Alex Morgan** with detail **Hardware**, then Person **Alex Morgan** with detail **Facilities**. Switch **Entity kind** to Topic and create and link **10G**.
2. Save another capture, “Alex Morgan confirmed the 10G result.” Open its entity review. Expect two separate people and one topic under **Name matches in this capture**. **Confirmed links** starts empty. Link Hardware and **10G** only. **Facilities** remains a suggestion. The capture text, classification and current activity retain their previous values.
3. Use **Remove link** on Hardware. Check **Entity link history** for both the link and its removal. Restart the trial server with the same data directory. Reopen this capture. Expect only **10G** under confirmed links and both people still available as suggestions.
4. Try to create another Person **alex morgan** with detail **hardware**. Expect a conflict. Search for **Hardware** to reuse the existing record. Open the same capture in two tabs and find matches in both. Confirm a link in one tab. A different change from the earlier review in the second tab requires a refreshed review.
5. To check mixed text, create Person **کریمی** with a team detail. Save a separate capture containing **كريمي** and **10G**. The original form of each name remains visible and the person appears as a suggestion. Toggle layout direction and check both the confirmation and the history.

## Local contract

GET `/api/captures/{capture}/entities` compares the original capture text with the local directory. Optional `q` searches names and details. Results are ordered by normalized name, type, detail and ID. The first 40 matches are shown with a refinement prompt when more are available.

Matching folds case, normalizes Unicode to NFC, maps Arabic yeh and kaf to their Persian counterparts and treats whitespace and Persian zero-width non-joiners as separators. It compares a name at word boundaries and distinguishes technical names such as C and C++. Record text and source text retain their original code points. A name match expresses relevance for review. It does not establish identity or a role.

POST at the same endpoint requires a unique command ID, `approved: true`, the last reviewed capture revision and a create, link or unlink action. Each event points to an original capture and a stable entity ID. Create and link commit together. The same kind, normalized name and normalized detail identify a potential duplicate and block a second creation. An identical retry returns the saved receipt. A stale revision or conflicting reuse returns 409. This first slice covers the shared Quick Capture Inbox. Person and topic records grant no project access. Entity aliases, merging, imported-source matching and entity-aware Context Pack retrieval remain open.
