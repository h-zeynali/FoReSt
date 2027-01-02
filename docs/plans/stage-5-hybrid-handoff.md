# Stage 5 hybrid retrieval handoff

## Assignment

Agent 1 owns the offline Stage 5 RRF evaluation for both Sources and Context Pack. Start from verified origin/main containing PR #50 (merge 3f9774141ce2aaa6dcb05482059cde0345a57509). This document is a proposed implementation brief. The owner authorized Stage 5 evaluation on an independent branch. Use a separate worktree or checkout and branch such as feat/hybrid-rrf-evaluation. Inspect open PRs, claims and AGENTS.md first. Coordinate shared state with its current writer. Do not merge without explicit owner approval.

Read the [lexical baseline](../lexical-retrieval-baseline.md), [E5 report](../semantic-retrieval-evaluation.md), evaluation/lexical_baseline.py, evaluation/semantic_baseline.py and evaluation/e5_small.py. The model is pinned multilingual E5 Small, with local artifact hash verification. Follow the offline setup in the E5 report. Both paths passed the Stage 5 gate independently, recovering four cases each. Raw semantic retrieval also increased unexpected results from 1 to 24 for Sources and 8 to 25 for Context Pack.

## Proposed experiment

1. Reuse the same 12 bilingual queries, labeled synthetic corpus, authorized source previews and scoped saved pack revisions. Keep Sources and Context Pack separate. The raw-only marker must never enter a pack. Run lexical, semantic and hybrid on identical eligible inputs. Keep the existing baselines unchanged.
2. Implement a pure deterministic reciprocal rank fusion function. Proposed score is the sum of 1 / (k + rank) over the lists containing the evidence, using one-based ranks and k=60. Missing candidates contribute zero. Use stable evidence identities and deterministic tie breaks. Sources need source identity, relative path, digest and line; pack results need pack identity/version and revision. Map the lexical and semantic locators to the same evidence only when they genuinely refer to the same passage. Do not fuse by text or display name alone. Document candidate depth and tie policy. Expose constituent ranks and scores for inspection. Handle duplicate candidates within a list once.
3. Compare top-three labeled coverage, recovered and lost witnesses, unexpected results, same-name wrong-person hits and technical distractors for all three methods per path. Explicitly inspect CRC 10G versus CRC 1G, FPGA-417 versus FPGA-471, same-name Alex Morgan, both Persian/English directions and no-answer queries. Report exact-term rank changes. Do not infer identity or technical equivalence from semantic similarity.
4. Test stable ordering, ties, duplicate identities, missing lists, empty results and cross-path isolation. Check changed/disabled sources, stale scans, foreign packs and raw-only exclusions through the existing guarded fixtures. Preserve originals, saved packs and request history. Run focused pytest and Ruff and relevant existing baseline tests. Record reproducibility, CPU time, memory and cache mode using the existing local runner. Keep model loading optional and offline.
5. Record whether each path passes separately. Proposed decision rule for review is to retain all four recovered cases, preserve exact identifier and technical-term first-rank performance, and report any false-positive regressions. If a method fails, document the result and recommend further evaluation. Do not silently tune on the test cases or claim production readiness.

## Boundaries and delivery

Own new evaluation modules/tests and an English Stage 5 report. Update roadmap, README and shared state under the single-writer rule. No runtime UI, database schema, network calls, source writes, automatic semantic fallback or new production dependencies. PDF remains last. Record assumptions and exact reproduction commands, including synthetic examples and failure checks. Run tests, review the diff, push the feature branch and open a PR targeting main. Include base, commits, checks, measurements and remaining integration work. Request owner review without merging.

## Manual review

From the repository root, run `uv run python -m evaluation.lexical_baseline --json` for the lexical control. Follow the E5 report to prepare the optional isolated model environment. The Stage 5 PR should provide its exact hybrid command and output fields. Compare the CRC 10G and cross-language cases across all three rankings and inspect the foreign-pack and disabled-source checks. Restart the optional runner with the same explicitly selected synthetic cache when testing reuse.
