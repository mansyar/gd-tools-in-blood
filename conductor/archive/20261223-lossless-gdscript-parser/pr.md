## Summary

Implements a pure-Blood lossless GDScript parser in `blood/packages/gdscript`
covering the full pinned gdtoolkit 4.8.0 grammar: full trivia/token stream,
typed lossless CST, byte spans and oracle-compatible locations, strict
diagnostics with exact baseline parity, recovering parse mode with error nodes
and configurable limits, plus a dev-only `gdscriptprobe` and
`compare-native-parser` oracle comparator wired into CI.

## Track

- **ID:** `20261223-lossless-gdscript-parser`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261223-lossless-gdscript-parser/spec.md`](conductor/archive/20261223-lossless-gdscript-parser/spec.md)
- **Plan:** [`conductor/archive/20261223-lossless-gdscript-parser/plan.md`](conductor/archive/20261223-lossless-gdscript-parser/plan.md)
- **Review:** [`conductor/archive/20261223-lossless-gdscript-parser/review.md`](conductor/archive/20261223-lossless-gdscript-parser/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Lossless Lexer, Trivia, and Source Spans | Lossless GDScript lexical layer with full trivia, byte spans, locations | verified | `e3a460d` | 87 tests |
| 2: Typed Lossless CST and Full GDScript Grammar Parser | Full pinned grammar strict parser, typed CST, diagnostics, public API | verified | `a417c3a` | Minimal lexer multiline-string/lint deviation accepted |
| 3: Oracle Diagnostic Parity and Native Parser Comparator | Exact acceptance/diagnostic/round-trip parity over 487 corpus + 12 edges | verified | `35ebeb6` | `gdscriptprobe` + `compare-native-parser`; 499 checks, 0 mismatches |
| 4: Error Recovery, Error Nodes, and Configurable Safety Limits | `parse_recover` error nodes, multi-diagnostics, depth/diagnostic limits | verified | `24a99f1` | Added `CstNodeKind.Error` minimal CST deviation |
| 5: Parser Contract Docs, CI Parity, and Scope Audit | Parser contract docs, CI parity, full audit | verified | `3b0c7ad` | `docs/parser-contract.md`; contract CI builds/runs probe |
| R1: Review Fixes | Resolve F1–F7 | verified | `1c28b72` | Assignment/annotation/keyword-name/trivia/pattern fixes + style |
| R2: Review Fixes | Resolve F8–F11 | verified | `37adced` | Return-keyword, get/set type hints, context-aware expected sets |

## Requirements

- [x] `FR-1` — Lossless pure-Blood lexer with tokens/trivia and exact reconstruction (`blood/packages/gdscript/lexer.blood`, `lexer_tests.blood`)
- [x] `FR-2` — Full pinned grammar into lossless typed CST (`parser.blood`, `cst.blood`, comparator)
- [x] `FR-3` — Half-open byte spans and oracle-compatible line/column/offset (`span.blood`, parser/lexer tests)
- [x] `FR-4` — Public `lex`/`parse_strict`/`parse_recover` API, CST accessors, reconstruction, options
- [x] `FR-5` — Exact strict diagnostic parity over 461/26 corpus and 5/7 edges (`compare-native-parser`)
- [x] `FR-6` — Recovering parse with error nodes, ordered multi-diagnostics, boundary sync, progress, lossless tree
- [x] `FR-7` — Configurable `max_nesting_depth`/`max_diagnostics` with `LimitExceeded` truncation and reconstructible tree
- [x] `FR-8` — Dev-only `gdscriptprobe` and `compare-native-parser` comparator with failure tests
- [x] `FR-9` — Comprehensive Blood tests and parser contract docs
- [x] `FR-10` — Pure-Blood product boundaries, unchanged `gd-tools/`, CI parser parity with pinned tooling
- [x] `NFR-1` — Product parser/probe pure Blood, no Python/`compat` dependency (`package.blood`, scope audit)
- [x] `NFR-2` — Deterministic parsing/diagnostics (repeated-run tests)
- [x] `NFR-3` — Linear lexing, compact CST/trivia storage
- [x] `NFR-4` — No traps/hangs on NUL, CRLF, malformed, deep nesting, floods (recovery tests)
- [x] `NFR-5` — Linux authoritative, portable primitives, Windows RM-18
- [x] `NFR-6` — Documented public API/CST/diagnostic contract (`docs/parser-contract.md`)
- [x] `AC-1` — Byte round-trip and span coverage on accepted corpus and edges
- [x] `AC-2` — Acceptance parity 461/26 corpus and 5/7 edges
- [x] `AC-3` — Exact strict diagnostic record parity for all 26+7 errors
- [x] `AC-4` — Recovery reconstructible trees/error nodes/multi-diagnostics/strict first-diagnostic parity
- [x] `AC-5` — Depth/diagnostic limits emit limit diagnostics, truncate, preserve reconstruction
- [x] `AC-6` — Comparator 499 checks zero mismatches and failure-path tests
- [x] `AC-7` — API/token/span/traversal/strict/recover/limit tests and docs
- [x] `AC-8` — Blood check/lint/test, probe/gdtools build, comparator, existing contract comparator, CI YAML
- [x] `AC-9` — No product `compat`/Python dependency, `gd-tools/` and goldens unchanged

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check && blood lint` | pass | `conductor/archive/20261223-lossless-gdscript-parser/verification/integrated.md` |
| unit | `cd blood && blood test` | pass (122/122) | `conductor/archive/20261223-lossless-gdscript-parser/verification/integrated.md` |
| build/smoke | `blood build gdscriptprobe.main`, `blood build gdtools.main`, `.blood/bin/gdtools --smoke` | pass | `conductor/archive/20261223-lossless-gdscript-parser/verification/integrated.md` |
| contract (parser) | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | pass (499 checked, 0 mismatches) | `conductor/archive/20261223-lossless-gdscript-parser/verification/integrated.md` |
| contract (corpus/CLI) | `verify` (478), `compare-native` (98), `unittest discover -s compat/tests` (72) | pass | `conductor/archive/20261223-lossless-gdscript-parser/verification/integrated.md` |
| workflow/scope | CI YAML parse, `git diff --check`, `git diff --exit-code main -- gd-tools` | pass | `conductor/archive/20261223-lossless-gdscript-parser/verification/integrated.md` |

## Review

- **Verdict:** `PASS WITH FINDINGS`
- **Rounds:** 3
- **Fixed:** 11 findings (F1–F11 in R1–R2)
- **Accepted/deferred:** 4 Medium findings (F12–F15, see `review.md` Debt)

## Deviations and risks

- Phase 2 minimal `lexer.blood` change: regular quoted strings span raw newlines per gdtoolkit 4.8.0 `REGULAR_STRING`, plus `@derive(Copy)` on `LexState`; accepted and documented in Phase 2 evidence.
- Phase 4 minimal `cst.blood` change: added `CstNodeKind.Error` for explicit recovered error nodes; accepted and documented in Phase 4 evidence.
- Phase 5 `conductor/tech-stack.md` update was moved from the phase commit to primary doc sync per Conductor state ownership.
- Residual Medium strict-diagnostic context parity gaps (F12–F15) are outside the committed 499-check baseline and tracked as follow-ups below.

## Follow-ups

- #1 / RM-22: Fix semicolon statement expected-set parity in GDScript parser
- #2 / RM-23: Fix semicolon return-keyword expected-set parity in GDScript parser
- #3 / RM-24: Match oracle inline-lambda return-keyword failure diagnostics
- #4 / RM-25: Complete context-sensitive pattern-atom expected sets

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migration or persistent data changes; revert restores the previous parser
marker package state and removes the dev probe/comparator additions.
