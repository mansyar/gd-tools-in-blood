# Parser expected-set parity (issues #1–#4) — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

Fix the four residual Medium strict-diagnostic divergences in the native
lossless GDScript parser (review findings F12–F15, GitHub issues #1–#4) by
replacing previous-token heuristics with explicit suite-kind context and adding
the missing comparison/dot dimensions to pattern-atom expected sets. Every fix
is proved by exact oracle diagnostic vectors added additively to the 499-check
parser golden corpus.

## Problem / Motivation

The parser track reached its two-round review-fix cap with four residual Medium
oracle-diagnostic gaps, now the only open GitHub issues in the repository. All
four affect strict diagnostics for valid or near-valid GDScript constructs
(semicolon-separated statements in indented suites, inline lambdas, match
patterns) and therefore propagate into `format`, `lint`, and `test` consumers
of the shared parser engine. Each gap is localized and has exact oracle
expectations recorded in issues #1–#4.

## Bug Details

Reproduction, expected vs. actual, root-cause hypothesis, and regression test
for each issue:

| Issue / Finding | Reproduction | Expected (oracle) vs. actual (Blood) | Root cause (`blood/packages/gdscript/parser.blood`) |
| --- | --- | --- | --- |
| **#1 / F12** | `func f():\n\tpass; g() = 1` and `func f():\n\tpass; return g() = 1` | expected `_DEDENT, _NL`; actual `["_NL"]` | `expected_expr_tail_after_stmt` (387–396) infers suite from the previous token; after `;` it emits `_NL` only |
| **#2 / F13** | `func f():\n\tpass; return and` | expected `_DEDENT, _NL`, token `AND`; actual `_NL` | `expected_return_keyword_error` (2124–2133) uses the same previous-token heuristic |
| **#3 / F14** | `var f = func(): return if` and `var f = func(): return if = 1` | oracle rejects at the following `_NL` (line 1, col 26) with a 24-name expression-start expected set; actual rejects early at `IF` with `_NL` | inline lambda suite not distinguished from indented suite (2142–2144) |
| **#4 / F15** | `match x:\n\t1 < :` and `match x:\n\ta. :` | `1 < :` expects 20 names incl. `PLUS, MINUS`, no `BANG` (actual 19, no `PLUS`); `a. :` expects 17 names without `TILDE` (actual includes `TILDE`) | `PatternAtomContext`/`expected_pattern_atom` (2791–2821) lacks comparison-operator and attribute-dot dimensions |

**Regression tests that must fail before the fix and pass after:** exact
oracle-diagnostic golden vectors for all six reproduction inputs above, plus
Blood unit tests asserting token, location, and full expected name set in the
same order as the oracle.

## Goals & Success Metrics

- **Goal:** exact strict-diagnostic parity for issues #1–#4 with zero regressions
  on existing parser behavior.
- **Metric:** `compare-native-parser` reports 0 mismatches across all existing
  499 checks plus the new diagnostic vectors; 122 Blood parser tests and the
  full `blood check/lint/test/build` pipeline pass; issues #1–#4 closed.

## Scope

### In Scope

- Explicit suite-kind context shared by expression-statement and return-keyword
  diagnostic paths.
- Inline lambda return-keyword failure point and expected set.
- `PatternAtomContext` comparison/dot dimensions and propagation.
- Additive parser golden vectors and Blood diagnostic regression tests.
- Verification evidence and closure of GitHub issues #1–#4.

### Out of Scope

- Rewriting the parser grammar or lossless CST/trivia model.
- Changes to shared oracle CLI source (`compat/src/gdtools_oracle/*`), other
  engines (linter, formatter, test runner), or lifecycle commands.
- Regenerating the existing 499-check baseline (must remain byte-stable).
- Upstream `gd-tools/` snapshot edits (read-only).

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Semicolon-separated expression statements in indented non-lambda suites report oracle expected set `_DEDENT, _NL` (e.g. `pass; g() = 1`, `pass; return g() = 1`), while inline-function and lambda `_NL` guards remain exact. Fixes issue #1 / F12. | must |
| FR-2 | Semicolon-separated `return` keyword atoms in indented non-lambda suites report `_DEDENT, _NL` and token `AND` for `pass; return and`, while existing inline/indented return-keyword diagnostics remain exact. Fixes issue #2 / F13. | must |
| FR-3 | Inline lambda `return` keyword failures reproduce the oracle token, location, and 24-name expression-start expected set for `var f = func(): return if` and `var f = func(): return if = 1`, while indented lambda `_NL` behavior remains exact. Fixes issue #3 / F14. | must |
| FR-4 | `PatternAtomContext` gains comparison-operator (`allow_plus`) and attribute-dot (`allow_tilde`) dimensions, propagated through postfix/operator calls, producing oracle expected sets for `match x:\n\t1 < :` (20 names incl. `PLUS, MINUS`, no `BANG`) and `match x:\n\ta. :` (17 names without `TILDE`). Fixes issue #4 / F15. | must |
| FR-5 | Additive exact oracle diagnostic vectors and Blood regression tests cover all six reproduction inputs; `compare-native-parser` passes with all existing 499 checks unchanged; issues #1–#4 are closed with verification evidence on completion. | must |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Replace previous-token suite inference in `expected_expr_tail_after_stmt` and `expected_return_keyword_error` with a shared explicit suite-kind context helper (indented non-lambda vs. inline/lambda). |
| NFR-2 | Strict touch boundary: `blood/packages/gdscript/`, parser golden/fixture/test files under `compat/`, `docs/parser-contract.md`, and Conductor state only. Do not edit `gd-tools/`, `compat/src/gdtools_oracle/*`, or lifecycle track files. |
| NFR-3 | Full verification passes: `blood check`, `blood lint`, `blood test`, `blood build gdtools.main`, `compare-native-parser`, `manifest --check`, `verify`, and the Godot integration suite; no parser corpus regressions. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | Exact oracle diagnostic tests for `func f():\n\tpass; g() = 1` and `func f():\n\tpass; return g() = 1` expect `_DEDENT, _NL`; inline/lambda `_NL` guards remain exact. | FR-1, NFR-1 |
| AC-2 | Exact rejection test for `func f():\n\tpass; return and` asserts expected `_DEDENT, _NL` and token `AND`; existing return-keyword tests remain exact. | FR-2, NFR-1 |
| AC-3 | Exact oracle-diagnostic tests for `var f = func(): return if` and `var f = func(): return if = 1` assert oracle token, location, and expected set. | FR-3 |
| AC-4 | Exact pattern diagnostic tests for `1 < :` (expects `PLUS, MINUS`, no `BANG`) and `a. :` (17 names without `TILDE`); existing pattern context tests remain exact. | FR-4 |
| AC-5 | `compare-native-parser` reports 0 mismatches on all 499 existing checks plus the new vectors; `blood check/lint/test/build`, `manifest --check`, `verify`, and Godot integration pass; issues #1–#4 closed with linked evidence. | FR-5, NFR-2, NFR-3 |

## Edge Cases

- Nested indented suites and multi-statement semicolon chains.
- Inline functions vs. inline lambdas vs. indented lambdas.
- Match patterns with list/dict/unary/ternary/boolean operators, attribute dots,
  and comparison-operator continuations.
- Trailing newline / EOF, CRLF line endings, comments and trivia after `;` and `.`.
- Multi-line match patterns and empty suites.
- Downstream `format`, `lint`, and `test` consumers of parser diagnostics.

## Dependencies

- **Tracks:** `20261223-lossless-gdscript-parser` (RM-5, complete, PR #5),
  `20261223-gdtoolkit-compatibility-oracle-harness` (RM-3, complete).
- **External:** pinned Python oracle in `compat/.venv`, Blood 0.0.19, optional
  pinned Godot 4.8 binary via `GODOT_BIN`. No network services or credentials.

## Open Questions & Assumptions

- **Assumption:** the pinned Python/Lark oracle is authoritative even where its
  expected sets look asymmetric (`PLUS` after `<`, `TILDE` suppression after dot).
- **Assumption:** the existing 499-check parser baseline stays byte-identical;
  only additive vectors are introduced.
- **Assumption:** configured GitHub labels (`tech-debt`, `conductor`,
  `severity:*`) still do not exist, so issues #1–#4 remain unlabeled.

## References

- `conductor/roadmap.md` (RM-22, RM-23, RM-24, RM-25),
  `docs/parser-contract.md`, `conductor/archive/20261223-lossless-gdscript-parser/review.md`.
- GitHub issues [#1](https://github.com/mansyar/gd-tools-in-blood/issues/1),
  [#2](https://github.com/mansyar/gd-tools-in-blood/issues/2),
  [#3](https://github.com/mansyar/gd-tools-in-blood/issues/3),
  [#4](https://github.com/mansyar/gd-tools-in-blood/issues/4).
- `blood/packages/gdscript/parser.blood`, `compat/goldens/parser/baseline.json`,
  `compat/README.md`.
