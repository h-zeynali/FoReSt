# PR-006 review

Codex owns feat/activity-sessions from ad9858d. Review AC-06 with the [restart walkthrough](../docs/activity-sessions.md) and check stale writes, missing evidence and mixed directions. No merge authorization.

Parallel work: PR-006 owns forest.py, web/main.tsx, sessions.py, web/sessions.*, tests/test_sessions.py, CI, README, guides and shared state. A separate manual AI desk is a proposed PR-007 scope only. It can consume the existing context API independently. Keep any overlapping wiring in a separate commit and reconcile it with the latest main before integration. No parallel feature branch observed at prepublication fetch.
