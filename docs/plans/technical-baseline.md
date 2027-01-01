# PR-001: Web delivery and durable capture

## CONFIRMED — delivery boundary

Use a browser UI and a server. Core workflows must work without Internet access. The owner approved the stack below after the comparison. **SUPERSEDED** — the [desktop proposal](https://github.com/h-zeynali/FoReSt/blob/3f884bfc1e5cab6b14d17d5c9422fc424ea1c5f5/docs/plans/technical-baseline.md). **DEFERRED** — native desktop packaging.

## PROPOSED — compare before committing

Assume one local user and one machine for validation. Serve UI assets locally, with no CDN. Keep user-owned data paths and source permissions on the server. A browser request cannot expand a source grant. Evaluate any remote exposure separately.

| Web option | Reason to consider | Cost to evaluate |
| --- | --- | --- |
| FastAPI and React with TypeScript | Explicit boundary for an interactive dashboard, inbox and side-by-side evidence views | Two toolchains, request validation across that boundary and client state reconciliation after errors |
| Python server with rendered HTML and selective browser interaction | Small form and inbox can use one application build | Test keyboard flow, partial updates, bidirectional tables and future comparison screens before relying on page reloads |
| TypeScript server and React | One language for client and server, potential shared contract definitions | Check runtime validation, local file adapters and packaging before treating shared types as sufficient |

OQ-01: evaluate the owner's example first against the simpler rendered alternative. Compare offline setup steps, ease of testing, failed-save recovery and RTL keyboard behavior using the same scenario. Preserve a presentation-independent capture operation.

OQ-02: compare a user-located versioned file store with SQLite. The file option needs explicit replacement, concurrent access and recovery rules. SQLite needs packaging, schema evolution and backup decisions. Test interrupted writes, duplicate submissions, restart and Unicode round trips before adoption. Keep external documents at their sources.

## Approved stack for PR-002

**CONFIRMED** — A single local application with two build toolchains and one runtime service. Assume one user on one machine.

| Layer | Choice and rationale |
| --- | --- |
| Browser | React, TypeScript and Vite. Server-rendered HTML is simpler for one form. The interactive inbox, concurrent activity view and later evidence comparisons justify a client build. Use English resource keys, independent layout direction, per-value text direction and locale formatting. |
| Server | Python, FastAPI, Pydantic and Uvicorn. Serve the built assets and JSON API from one loopback origin. Keep the capture operation independent of HTTP. Use the OpenAPI contract to check client types and limit drift across languages. |
| Local storage | SQLite through Python's sqlite3 with a small storage adapter and versioned SQL changes. Short transactions and unique submission IDs address restart recovery and ambiguous retries. A flat file would require custom coordination. Revisit the engine if concurrent writers cannot queue. |
| Verification | pytest for service and file-backed persistence tests. Playwright for browser restart, keyboard navigation, mixed-direction rendering and failure recovery. Review staged diffs and commit dependency locks once tooling is approved. |

Use locally bundled assets. No CDN or separate Node service is required at runtime. Restrict the initial listener to loopback and validate request origins and session boundaries before using private content. Remote or multi-user access requires a separate design review.

For each explicit submission, persist the exact original, origin, capture timestamp and unique submission ID in one transaction. A retry with that ID and identical input returns the saved record. A different payload under the same ID must not replace it. A deliberate second capture gets a new ID even when text matches. Report success only after commit. External documents remain at their sources.

**Implementation boundary** — [PR-002](https://github.com/h-zeynali/FoReSt/pull/6) delivered local capture. The [server](../../forest.py) disables public OpenAPI routes. Client types are maintained separately. Automated contract comparison remains pending. Participant records in the [project plan](roadmap.md#project-continuity) do not extend the deployment boundary.

References: [FastAPI and OpenAPI](https://fastapi.tiangolo.com/features/), [React with a build tool](https://react.dev/learn/build-a-react-app-from-scratch), [Vite backend integration](https://vite.dev/guide/backend-integration.html) and [SQLite deployment trade-offs](https://www.sqlite.org/whentouse.html).

## PROPOSED — PR-002 acceptance boundary

1. Start locally with Internet access disabled. Open an English dashboard with current activity, focused Quick Capture and a recent inbox. No external requests or source reads.
2. Enter a mixed Persian and English request with a joiner, punctuation, file path, URL, digits and an identifier. Save once with no required category. Keep the current activity visible. Announce success only after durable storage.
3. Restart server and browser. Reopen the item from the inbox. Compare exact original code points, capture time and origin. Display it in LTR and RTL layouts. Verify keyboard focus and copy/paste. Changing date locale must preserve the stored instant.
4. Force a failed write. Keep the draft available, show a localized error and offer manual retry. Check that a repeated submission after an ambiguous response does not duplicate the capture.
5. Check that there are zero tasks created, priority changes, model calls, index jobs or external writes. Use synthetic data. Automate server round trips and failure paths. Inspect visual ordering and keyboard flow in a browser.

See the [Quick Capture guide](../quick-capture.md) for executable checks. The current activity is an empty state until sessions are implemented.

## DEFERRED — source recovery exercise

Use a temporary folder with a bilingual Markdown decision, open question and excluded sibling. Compare file bytes before and after. Register without scanning, reject one scan, then approve only the selected evidence. Verify zero access to excluded content. Review knowledge changes separately. Search both languages. Approve two builds with identical evidence and compare ordered references independently of timestamps. After restart, inspect both versions offline with no AI calls.
