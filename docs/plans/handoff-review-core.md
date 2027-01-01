# Offline handoff and review core

Agent 2 owns [#23](https://github.com/h-zeynali/FoReSt/issues/23) on `feat/handoff-review-core`. The branch advanced from 5b88d63 to 25d146f after [P1](https://github.com/h-zeynali/FoReSt/pull/22) merged. P1 retains the shared records. This document and the PR carry the handoff.

## Design and boundaries

Build three provisional Python functions against the [handoff protocol](../workflows/project-handoff.md). Use immutable local records, explicit ordering, exact opaque IDs and supplied synthetic inputs. Nothing reads files, Git, the clock, a database or a service. Nothing saves, sends, accepts, grants access or applies a change.

1. `prepare_handoff` pins one project, task and revision. It takes already authorized records and a narrower explicit list of permitted evidence IDs. Resolve only exact matches. Reject ambiguous identities. Emit all ten protocol sections in order, preserving evidence IDs and locators, with explicit gaps where information is unavailable.
2. `render_health_prompt` produces editable text separate from the draft. Include goals, revision, date, work, next step, criteria and evidence limits. Keep fixed review instructions separate from quoted untrusted data. Ask for the full read-only report, severity, references, unknowns and corrective actions.
3. `reconcile_findings` checks each criterion against explicitly linked, revision-specific evidence. Distinguish verified, unmet, conflicting, unknown and justified inapplicable. Show missing evidence, next checks and responsibility. A report or a merge cannot establish acceptance.

The caller supplies scoped criteria and explicit evidence relationships. Inferring scope from display names, interpreting arbitrary prose as a test outcome or retrieving the latest record would make the result depend on unreviewed assumptions. A future adapter must validate access and provenance again before disclosure. These local interfaces do not define a storage or interchange schema.

## Verification plan

Exercise a software release and a home inspection without Git. Check exact Unicode including Persian, repeatability, ambiguous identifiers, excluded records, instruction-like evidence, missing information, stale reports, disagreement and unsupported completion claims. Run focused pytest and explicit Ruff checks on the package and test file.

Only partial [AC-32 through AC-35](../requirements/acceptance-criteria.md) coverage is intended. Durable reports, approval and replay, real permissions, concurrent updates, project mappings, application integration and UI remain separate work.
