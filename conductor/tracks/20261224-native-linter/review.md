# Review: Implement native linter with pinned gdtoolkit parity

- **Track:** `20261224-native-linter`
- **Type:** `feature`
- **Branch:** `feat/20261224-native-linter`
- **Range:** `372c86840b769e7f007903630fa052091806fa7d..cd67f92`
- **Date:** `2026-12-26`
- **Verdict:** `BLOCK`

## Summary

Native linter parity is broadly complete and all recorded gates pass, including the 994-case parity comparator and unchanged upstream/goldens. Review found two compatibility defects in configurable naming-regex behavior and skipped-file warning text that must be fixed before completion.

## Verification

Freshness check confirmed no non-`conductor/` changes since final phase checkpoint `26f3ce2`; the Phase 4 primary verification layers were reused from `verification/integrated.md`.

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check && blood lint` | pass | `verification/integrated.md`, `verification/phase-4.md` |
| test | `cd blood && blood test` | pass (271 passed) | `verification/integrated.md`, `verification/phase-4.md` |
| coverage | disabled (`coverage.gate: 0`) | not run | `conductor/workflow.md` |
| lint | `cd blood && blood lint` | pass (advice only) | `verification/integrated.md` |
| typecheck | `cd blood && blood check` | pass | `verification/integrated.md` |
| build | `blood build lintprobe.main ... && blood build gdtools.main ...` | pass | `verification/phase-4.md` |
| contract | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (121 OK, 16 skipped) | `verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify` and `manifest --check` | pass (481 verified; 487 manifest) | `verification/integrated.md` |
| contract | `compare-native-linter --probe ... --binary ...` | pass (994 checked, 0 mismatches) | `verification/integrated.md` |
| CI/scope | CI YAML parse; `git diff --exit-code origin/main -- gd-tools compat/goldens` | pass | `verification/phase-4.md` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T2, P1.T3 | `blood/packages/gdtoolkit/tests.blood`, comparator direct observations | covered |
| FR-2 | P1.T1, P1.T2, P1.T4 | `tests.blood`, comparator | partial — F1 |
| FR-3 | P1.T3, P1.T4 | `tests.blood` | covered |
| FR-4 | P2.T3 | `lint_tests.blood` | covered |
| FR-5 | P2.T1 | `lint_tests.blood` | covered |
| FR-6 | P2.T1, P2.T2 | `lint_tests.blood` | covered |
| FR-7 | P2.T2 | `lint_tests.blood`, comparator runner fixtures | partial — F2 |
| FR-8 | P2.T4 | `lint_tests.blood`, comparator runner formats | covered |
| FR-9 | P2.T3 | `lint_tests.blood`, comparator root envelopes | covered |
| FR-10 | P3.T1–T4 | `compat/tests/test_linter_compare.py`, comparator | covered |
| FR-11 | P4.T1 | CI workflow parse + contract job | covered |
| FR-12 | P4.T2 | `docs/native-linter.md`, README/cli-contract/compat docs | covered |
| NFR-1 | all phases | pure-Blood package dependencies/static checks | covered |
| NFR-2 | P1–P4 | comparator, compat tests | partial — F1, F2 |
| NFR-3 | P2 | unit tests, comparator deterministic reports | covered |
| NFR-4 | P1, P2 | config/error tests, CLI tests | covered |
| NFR-5 | P3, P4 | scoped builds, probe/CLI build evidence | covered |
| NFR-6 | P3, P4 | integrated verification evidence, scope audit | covered |
| AC-1 | P3.T2 | 994 checks, 0 mismatches | covered |
| AC-2 | P1.T4 | engine tests | partial — missing user-regex semantic parity tests |
| AC-3 | P2.T5 | `lint_tests.blood` | covered |
| AC-4 | P2.T1, P2.T2, P2.T5 | `lint_tests.blood` | partial — F2 warning bytes |
| AC-5 | P2.T4, P2.T5, P3.T2 | renderer tests + comparator | covered |
| AC-6 | P3.T3, P4.T1 | compat tests + CI config | covered |
| AC-7 | P4.T3 | final audit + unchanged goldens/upstream | covered |

## Findings

### Critical

- <none>

### High

- **F1 — Configurable naming regex engine does not match Python `re` semantics**
  - **File:** `blood/packages/gdtoolkit/regex.blood:106-123, 216-228, 394-403, 451-480`
  - **What:** The naming-rule regex engine is byte-based and ASCII-only, treats unsupported escapes (`\b`, `\A`, `\Z`, etc.) as literals, and rejects valid Python constructs such as negated class escapes, inline flags, and lookarounds. `.` and repetition count UTF-8 bytes instead of code points.
  - **Why:** Valid gdtoolkit naming regexes can produce different lint results or an exit-2 config rejection, violating FR-2/NFR-2 beyond documented divergences.
  - **Fix:** Make matching code-point-aware with Python-compatible Unicode classes/whitespace, boundaries, anchors, escapes, flags/groups/classes, and stop mis-parsing unsupported constructs as literals. Update tests and document any remaining true limit.
  - **Requirement:** FR-2, NFR-2, AC-2
  - **Test gap:** Add engine/comparator tests for non-ASCII identifiers and user patterns using `\w`, `\b`, negated classes, inline flags, multi-byte ranges, and unsupported-construct rejection.

### Medium

- **F2 — Skipped-file warnings are not byte-compatible with pinned gd-tools**
  - **File:** `blood/packages/gdtools/lint_runner.blood:45-55`
  - **What:** Invalid-UTF-8 warnings emit only a fixed prefix without Python's byte value, position, and reason; IO errors use `IoKind.message` instead of the pinned error detail containing errno/strerror/path.
  - **Why:** Skipped-file diagnostics on stderr differ from upstream `Warning: Skipping {file_path}: {e}` required by FR-7/NFR-2.
  - **Fix:** Reproduce pinned warning text for invalid UTF-8 and filesystem read errors, or explicitly document and pin any true platform limit; add exact-byte CLI tests.
  - **Requirement:** FR-7, NFR-2, AC-4
  - **Test gap:** Exact-byte tests for invalid UTF-8 and unreadable/missing files including root `--json` stderr routing.

### Low

- <none>

## Overrides

- <none>

## Plan compliance

All four phases have Result, Checkpoint, and Evidence entries; all tasks marked `[x]` correspond to implementation commits (`e2ac825`, `9425a7b`, `5582909`, `26f3ce2`). The only out-of-Touches source changes are the accepted Phase 3 parity fixes in `blood/packages/gdtoolkit/translate.blood` and `checks.blood`. `gd-tools/` and `compat/goldens/` are unchanged.

## Out of scope

No out-of-scope source changes found; review-fix work stays within the linter regex engine, lint runner warnings, tests, and related docs.

## Debt

- Persistent lint cache/parallel workers (`--jobs`, `--no-cache`, `lint.jobs`, `lint.cache` accepted but deterministic serial/no persistent cache) are accepted track deferrals documented in `docs/native-linter.md` and `conductor/tech-stack.md`; roadmap follow-up capture is pending.
- Interactive ANSI styling is not byte-matched; no standalone `gdlint` executable. Both are documented intentional scope limits.

## Doc sync

`pending` — post-review documentation sync occurs after findings are resolved.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 1 | 1 | 0 | 0 |
