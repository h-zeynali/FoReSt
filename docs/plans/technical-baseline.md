# PR-001: Web delivery and durable capture

## CONFIRMED — delivery boundary

Use a browser UI and a server. Core workflows must work without Internet access. The owner's examples are FastAPI and React. No framework or database has been selected. **SUPERSEDED** — the [desktop proposal](https://github.com/h-zeynali/FoReSt/blob/3f884bfc1e5cab6b14d17d5c9422fc424ea1c5f5/docs/plans/technical-baseline.md). **DEFERRED** — native desktop packaging.

## PROPOSED — compare before committing

Assume one local user and one machine for validation. Serve UI assets locally, with no CDN. Keep user-owned data paths and source permissions on the server. A browser request cannot expand a source grant. Evaluate any remote exposure separately.

| Web option | Reason to consider | Cost to evaluate |
| --- | --- | --- |
| FastAPI and React with TypeScript | Explicit boundary for an interactive dashboard, inbox and side-by-side evidence views | Two toolchains, request validation across that boundary and client state reconciliation after errors |
| Python server with rendered HTML and selective browser interaction | Small form and inbox can use one application build | Test keyboard flow, partial updates, bidirectional tables and future comparison screens before relying on page reloads |
| TypeScript server and React | One language for client and server, potential shared contract definitions | Check runtime validation, local file adapters and packaging before treating shared types as sufficient |

OQ-01: evaluate the owner's example first against the simpler rendered alternative. Compare offline setup steps, ease of testing, failed-save recovery and RTL keyboard behavior using the same scenario. Preserve a presentation-independent capture operation.

OQ-02: compare a user-located versioned file store with SQLite. The file option needs explicit replacement, concurrent access and recovery rules. SQLite needs packaging, schema evolution and backup decisions. Test interrupted writes, duplicate submissions, restart and Unicode round trips before adoption. Keep external documents at their sources.

## PROPOSED — PR-002 acceptance boundary

1. Start locally with Internet access disabled. Open an English dashboard with current activity, focused Quick Capture and a recent inbox. No external requests or source reads.
2. Enter a mixed Persian and English request with a joiner, punctuation, file path, URL, digits and an identifier. Save once with no required category. Keep the current activity visible. Announce success only after durable storage.
3. Restart server and browser. Reopen the item from the inbox. Compare exact original code points, capture time and origin. Display it in LTR and RTL layouts. Verify keyboard focus and copy/paste. Changing date locale must preserve the stored instant.
4. Force a failed write. Keep the draft available, show a localized error and offer manual retry. Check that a repeated submission after an ambiguous response does not duplicate the capture.
5. Check that there are zero tasks created, priority changes, model calls, index jobs or external writes. Use synthetic data. Automate server round trips and failure paths. Inspect visual ordering and keyboard flow in a browser.

**OPEN** — Decide tooling and durable storage for this slice before scaffolding. These are planned tests, not runtime results.

## DEFERRED — source recovery exercise

Use a temporary folder with a bilingual Markdown decision, open question and excluded sibling. Compare file bytes before and after. Register without scanning, reject one scan, then approve only the selected evidence. Verify zero access to excluded content. Review knowledge changes separately. Search both languages. Approve two builds with identical evidence and compare ordered references independently of timestamps. After restart, inspect both versions offline with no AI calls.
