# ADR-005: Browser interface and server

**CONFIRMED** — Owner direction, 2027-01-01. The first client is a web experience backed by a server. The owner wants browser UX before any desktop application. Keep local operation and storage control under LF-01.

**SUPERSEDED** — The [earlier WPF recommendation](https://github.com/h-zeynali/FoReSt/blob/3f884bfc1e5cab6b14d17d5c9422fc424ea1c5f5/docs/plans/technical-baseline.md) was a proposal. Windows authentication for one adapter does not dictate the interface. **DEFERRED** — native desktop packaging.

**PROPOSED** — Start with one local server serving bundled assets and application requests on the same origin. Use a single-user loopback deployment for offline acceptance. Keep the UI independent of file access, credentials and provider calls. Consider a modular monolith before introducing separate services.

**Historical options** — FastAPI and React were examples when this decision was recorded. **CONFIRMED** — The owner subsequently selected the [PR-002 stack](../../plans/technical-baseline.md#approved-stack-for-pr-002) for the initial local application. **OPEN** — authentication, multi-user access and any remote deployment.
