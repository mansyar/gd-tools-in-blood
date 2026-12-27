# Phase 2 — Suite-kind context for semicolon statements and returns

- **Track:** `20261227-parser-expected-set-parity`
- **Phase:** 2 (Suite-kind context for semicolon statements and returns)
- **Date:** 2026-12-27
- **Branch:** `fix/20261227-parser-expected-set-parity`
- **Base commit:** `a1ab929`
- **Head commit:** `c1abaab`
- **Phase commits:**
  - `bc203d1` — `refactor(parser): add explicit suite-kind context helper` (P2.T1)
  - `c0aa4cc` — `fix(parser): keep indented suite tail for semicolon statements` (P2.T2)
  - `c1abaab` — `fix(parser): keep indented suite tail for semicolon return keyword errors` (P2.T3)
- **Result:** verified

## Primary verification

Corrected command from plan.md (primary reconciled the original `cd blood` scope leak and `gdtools.main` vs. `--batch` probe path before accepting Phase 2):

`(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe`

- **Exit code:** 0
- **Result:** passed. `blood check`, `blood lint` (advice warnings only), `blood test` (315 passed, 0 failed), `blood build gdscriptprobe.main`, and `compare-native-parser` (`checked=499`, `mismatches=0`) all succeeded.
- The original plan command failed (exit 127) because `cd blood` persisted for the oracle step; with root-relative paths it failed (exit 1) because `gdtools.main` is the CLI and rejects the comparator's `--batch` flag. Both are verification-command defects, not code defects.


## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static check (P2.T1) | `cd blood && blood check && blood lint && blood test` | 0 | `ok: check`; `blood lint` advice warnings only; 313 tests passed |
| Static check (P2.T2) | `cd blood && blood check && blood lint && blood test` | 0 | 314 tests passed, 0 failed |
| Static check (P2.T3) | `cd blood && blood check && blood lint && blood test` | 0 | `ok: check`; `blood lint` advice warnings only; 315 tests passed, 0 failed |
| Primary verification (verbatim) | `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdtools` | 127 | Blood static/unit/build steps pass; compat Python path not found after `cd blood` |
| Oracle with brief binary path | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdtools` | 1 | `gdtools.main` rejects `--batch` (`No such option '--batch'`) |
| Native probe build | `cd blood && blood build gdscriptprobe.main -o ../.conductor/evidence/gdscriptprobe` | 0 | Built current parser probe to scratch path (untracked) |
| Baseline comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary .conductor/evidence/gdscriptprobe --json` | 0 | `checked=499`, `mismatches=0`, `status=ok` |
| Vector drift comparator | `compat/.venv/bin/python .conductor/evidence/phase1_red_proof.py` | 0 | `baseline: checked=499 mismatches=0; vectors: checked=7 mismatches=4` (down from 7/7) |
| Golden / contract suite | `compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests -k parser` | 0 | 481 golden files checked, 0 mismatches; 10 parser tests pass |

## Vector mismatch reduction (issues #1–#2 fixed; #3–#4 deferred)

The Phase 1 reusable comparator (`compare_vector_observations`, invoked by
`.conductor/evidence/phase1_red_proof.py`) reports **4/7 mismatches**, down from
**7/7** in Phase 1. The three now-matching vectors are exactly the #1/#2
reproductions:

| Vector | Oracle diagnostic | Phase 2 native diagnostic | Status |
| --- | --- | --- | --- |
| `issue1_semicolon_expr` | `EQUAL` L2:C12, `_DEDENT, _NL` | `EQUAL` L2:C12, `_DEDENT, _NL` | match |
| `issue1_semicolon_return_expr` | `EQUAL` L2:C19, `_DEDENT, _NL` | `EQUAL` L2:C19, `_DEDENT, _NL` | match |
| `issue2_semicolon_return_and` | `AND` L2:C15, `_DEDENT, _NL` | `AND` L2:C15, `_DEDENT, _NL` | match |

The four remaining mismatches are limited strictly to `issue3_inline_lambda_return_if`,
`issue3_inline_lambda_return_if_assign` (issue #3, Phase 3) and
`issue4_pattern_compare`, `issue4_pattern_dot` (issue #4, Phase 4).

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-1 | Expression-statement expected sets in indented suites retain `_DEDENT` across semicolon chains | `expected_expr_tail_after_stmt` uses `expected_stmt_tail(p)`; `semicolon expression statements keep indented suite tail context` test; `issue1_*` vectors 2/2 match | pass |
| FR-2 | Invalid return-keyword atoms in indented suites retain `_DEDENT` across semicolon chains | `expected_return_keyword_error` uses `expected_stmt_tail(p)`; `semicolon return keyword atoms keep indented suite tail context` test with exact message; `issue2_*` vector matches | pass |
| NFR-1 | Replace previous-token suite inference with shared explicit suite-kind context helper | `@derive(Copy, Eq) priv enum StmtSuiteKind`, `Parser.suite_kind`, `in_indented_non_lambda_suite`, `stmt_suite_kind_for`, `expected_stmt_tail`; `parse_func_suite`/`parse_lambda` save/set/restore; `p_in_lambda` and `.Newline`/`.Indent` back-scan removed | pass |
| AC-1 | `func f():\n\tpass; g() = 1` and `func f():\n\tpass; return g() = 1` emit exact oracle diagnostics | Exact Blood assertions (`EQUAL` L2:C12 / L2:C19 with `_DEDENT, _NL`); comparator `3/7` fixed → `4/7` mismatches | pass |
| AC-2 | `func f():\n\tpass; return and` emits exact oracle diagnostic | Exact Blood assertion `"Unexpected token Token('AND', 'and') at line 2, column 15. Expected one of: _DEDENT, _NL."`; comparator `#2` vector matches | pass |
| Baseline | 122 existing Blood parser tests and 499-check golden baseline stay green | 315 Blood tests passed, 0 failed; `compare-native-parser` 499/0; `verify` 481/0; baseline digest unchanged | pass |

## Evidence paths

- `blood/packages/gdscript/parser.blood` — explicit `StmtSuiteKind` context, `expected_stmt_tail`, updated `expected_expr_tail_after_stmt` and `expected_return_keyword_error`.
- `blood/packages/gdscript/parser_tests.blood` — new exact diagnostic tests for AC-1 and AC-2 incl. inline, lambda, nested-suite guards.
- `blood/packages/gdscript/recovery.blood` — one-field `suite_kind` initialization (see Deviations).
- `.conductor/evidence/gdscriptprobe` — scratch parser probe binary used for comparator runs (untracked).
- `.conductor/evidence/phase1_red_proof.py`, `.conductor/evidence/phase-1-red-proof.json` — Phase 1 reusable comparator and Phase 2 output (499/0 baseline, 4/7 vector mismatches).
- `compat/fixtures/parser/diagnostic_vectors.json`, `compat/fixtures/parser/red_proof_baseline.json` — committed Phase 1 exact vector and red-proof baseline.

## Deviations

- `blood/packages/gdscript/recovery.blood`: adding the `suite_kind` field to `Parser` required initializing it in the recovery parser's `Parser` literal (`missing_struct_field: suite_kind`). Smallest possible change (one field) outside `Touches`; initialized to `.InlineOrLambda` to match the default parse context.
- `blood/packages/gdscript/parser_tests.blood`: the plan's `blood/packages/gdscript/tests/*` glob does not match this workspace's actual layout, where parser tests live as `parser_tests.blood` alongside `parser.blood`. Exact Blood diagnostic tests were added there (AC-1, AC-2).
- Plan verification command corrected by primary: parenthesized `cd blood` and targeted `gdscriptprobe.main` (the `--batch` comparator protocol) instead of `gdtools.main`.

## Notes

- Explicit suite-kind context is scoped and restored around `parse_func_suite` and `parse_lambda`. An indented non-lambda suite yields `_DEDENT, _NL`; inline suites and lambda bodies yield `_NL`. Nested `if`/`while`/accessor suites inherit the active suite kind from their enclosing `parse_func_suite`; an indented suite nested inside a lambda correctly overrides back to indented context.
- `p_in_lambda` and the previous-token `.Newline`/`.Indent` back-scans were removed entirely (NFR-1).
- Inline-lambda `return` keyword errors (issue #3) and pattern atom expected sets (issue #4) were deliberately left untouched for Phases 3 and 4.
- The brief's primary verification command appears to be missing parentheses around `cd blood && ...` (compare Phase 5's command in `plan.md`) and targets `gdtools.main`, which does not implement `--batch`. Fixing that command or the CLI protocol is a plan/primary decision, outside this phase's `Touches`.
