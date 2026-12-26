# Review: Implement native linter with pinned gdtoolkit parity

- **Track:** `20261224-native-linter`
- **Type:** `feature`
- **Branch:** `feat/20261224-native-linter`
- **Range:** `372c86840b769e7f007903630fa052091806fa7d..409cd0b`
- **Date:** `2026-12-26`
- **Verdict:** `PASS`

## Summary

Native linter parity is complete and all recorded gates pass, including the
994-case parity comparator and unchanged upstream/goldens. Round 1 found two
compatibility defects (F1, F2) in configurable naming-regex behavior and
skipped-file warning text; both were fixed in Phase R1. Round-2 delta re-review
confirmed F1/F2 resolved and raised two mechanical Low findings (F3, F4), fixed
and verified through the trivial-fix fast path in Phase R2.

## Verification

Freshness check confirmed no non-`conductor/` changes after Phase R1; Phase R1
and R2 primary verification layers are recorded in their phase evidence files.

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check && blood lint` | pass | `verification/phase-R2.md`, `verification/phase-R1.md` |
| test | `cd blood && blood test` | pass (274 passed) | `verification/phase-R2.md`, `verification/phase-R1.md` |
| coverage | disabled (`coverage.gate: 0`) | not run | `conductor/workflow.md` |
| lint | `cd blood && blood lint` | pass (advice only) | `verification/phase-R2.md` |
| typecheck | `cd blood && blood check` | pass | `verification/phase-R2.md` |
| build | `blood build lintprobe.main ... && blood build gdtools.main ...` | pass | `verification/phase-R2.md`, `verification/phase-R1.md` |
| contract | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (121 OK, 16 skipped) | `verification/phase-R2.md`, `verification/phase-R1.md` |
| contract | `compare-native-linter --probe ... --binary ...` | pass (994 checked, 0 mismatches) | `verification/phase-R2.md`, `verification/phase-R1.md` |
| scope | `git diff --exit-code origin/main -- gd-tools compat/goldens` | pass | `verification/phase-R2.md`, `verification/phase-R1.md` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T2, P1.T3 | `blood/packages/gdtoolkit/tests.blood`, comparator direct observations | covered |
| FR-2 | P1.T1, P1.T2, P1.T4, R1.T1, R2 | `tests.blood`, comparator | covered |
| FR-3 | P1.T3, P1.T4 | `tests.blood` | covered |
| FR-4 | P2.T3 | `lint_tests.blood` | covered |
| FR-5 | P2.T1 | `lint_tests.blood` | covered |
| FR-6 | P2.T1, P2.T2 | `lint_tests.blood` | covered |
| FR-7 | P2.T2, R1.T2, R2 | `lint_tests.blood`, comparator runner fixtures | covered |
| FR-8 | P2.T4 | `lint_tests.blood`, comparator runner formats | covered |
| FR-9 | P2.T3 | `lint_tests.blood`, comparator root envelopes | covered |
| FR-10 | P3.T1–T4 | `compat/tests/test_linter_compare.py`, comparator | covered |
| FR-11 | P4.T1 | CI workflow parse + contract job | covered |
| FR-12 | P4.T2 | `docs/native-linter.md`, README/cli-contract/compat docs | covered |
| NFR-1 | all phases | pure-Blood package dependencies/static checks | covered |
| NFR-2 | P1–P4, R1, R2 | comparator, compat tests | covered |
| NFR-3 | P2 | unit tests, comparator deterministic reports | covered |
| NFR-4 | P1, P2 | config/error tests, CLI tests | covered |
| NFR-5 | P3, P4 | scoped builds, probe/CLI build evidence | covered |
| NFR-6 | P3, P4 | integrated verification evidence, scope audit | covered |
| AC-1 | P3.T2 | 994 checks, 0 mismatches | covered |
| AC-2 | P1.T4, R1.T1, R2 | engine tests | covered |
| AC-3 | P2.T5 | `lint_tests.blood` | covered |
| AC-4 | P2.T1, P2.T2, P2.T5, R1.T2, R2 | `lint_tests.blood` | covered |
| AC-5 | P2.T4, P2.T5, P3.T2 | renderer tests + comparator | covered |
| AC-6 | P3.T3, P4.T1 | compat tests + CI config | covered |
| AC-7 | P4.T3 | final audit + unchanged goldens/upstream | covered |

## Findings

### Critical

- <none>

### High

- **F1 — Resolved in Phase R1 (`da50412`)**: Configurable naming regex engine now
  uses Python-compatible Unicode code-point semantics, supports required
  classes/flags/boundaries, rejects unsupported constructs cleanly, and has
  regression tests and documentation.

### Medium

- **F2 — Resolved in Phase R1 (`da50412`)**: Skipped-file warnings now reproduce
  pinned UTF-8 and filesystem error bytes, including root `--json` stderr
  routing, with exact-byte tests and documentation.

### Low

- **F3 — Resolved in Phase R2 (`409cd0b`)**: Inline regex `a`/`u` flags now
  reject incompatible combinations and flag disabling, while preserving repeats
  and scoped restoration. Regression tests added.
- **F4 — Resolved in Phase R2 (`409cd0b`)**: Python repr escaping for skipped-file
  paths now handles non-printable Unicode code points with `\xNN`/`\uNNNN`/
  `\UNNNNNNNN` widths. Regression tests cover U+00A0, U+200B, and U+1D173.

## Overrides

- <none>

## Plan compliance

All phases have Result, Checkpoint, and Evidence entries; all tasks marked `[x]`
correspond to implementation commits (`e2ac825`, `9425a7b`, `5582909`, `26f3ce2`,
`da50412`, `409cd0b`). The only out-of-Touches source changes are the accepted
Phase 3 parity fixes in `blood/packages/gdtoolkit/translate.blood` and
`checks.blood`. `gd-tools/` and `compat/goldens/` are unchanged.

## Out of scope

No out-of-scope source changes found; review-fix work stayed within the linter
regex engine, lint runner warnings, tests, and related docs.

## Debt

- Persistent lint cache/parallel workers (`--jobs`, `--no-cache`, `lint.jobs`,
  `lint.cache` accepted but deterministic serial/no persistent cache) are
  accepted track deferrals documented in `docs/native-linter.md` and
  `conductor/tech-stack.md`; roadmap follow-up capture is pending.
- Interactive ANSI styling is not byte-matched; no standalone `gdlint`
  executable. Both are documented intentional scope limits.

## Doc sync

`none` — behavioral docs (`docs/native-linter.md`) were updated with the review
fixes in `409cd0b`; no additional post-review documentation changes were
required.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 1 | 1 | 0 | 0 |
| 2 | PASS WITH FINDINGS | 0 | 0 | 0 | 2 | 2 |
