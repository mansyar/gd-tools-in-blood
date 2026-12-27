# Phase 3 — Inline lambda return-keyword diagnostic parity

- **Track:** `20261227-parser-expected-set-parity`
- **Phase:** 3 (Inline lambda return-keyword diagnostic parity)
- **Date:** 2026-12-27
- **Branch:** `fix/20261227-parser-expected-set-parity`
- **Base commit:** `a108b83`
- **Head commit:** `5fd7567`
- **Phase commits:**
  - `c84e415` — `fix(parser): defer inline lambda empty-return keyword diagnostics to next token` (P3.T1)
  - `5fd7567` — `test(parser): assert exact oracle diagnostics for inline lambda empty returns` (P3.T2)
- **Result:** verified

## Primary verification

Corrected command from plan.md (primary reconciled the `cd blood` scope leak and `gdtools.main` vs. `--batch` probe path before accepting Phase 2; the same corrected command is used here):

`(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe`

- **Exit code:** 0
- **Result:** passed. `blood check` (`ok: check`), `blood lint` (advice warnings only), `blood test` (`picked=317 executed=134 passed=317 failed=0 skipped=0 refused=0 cached=183`), `blood build gdscriptprobe.main`, and `compare-native-parser` (`{"checked": 499, "mismatches": [], "status": "ok"}`) all succeeded.
- `plan.md` already carries the corrected command (reconciled by the primary when accepting Phase 2); the original unparenthesized `cd blood` / `gdtools.main` command was defective.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static check (P3.T1, intermediate) | `cd blood && blood check && blood lint && blood test` | 0 | `ok: check`; `blood lint` advice warnings only; 315 tests passed |
| Vector drift proof (P3.T1) | `(cd blood && blood build gdscriptprobe.main -o ../.conductor/evidence/gdscriptprobe) && compat/.venv/bin/python .conductor/evidence/phase1_red_proof.py` | 0 | `baseline: checked=499 mismatches=0; vectors: checked=7 mismatches=2` — only `issue4_pattern_compare`, `issue4_pattern_dot` remain |
| Static check (P3.T2) | `cd blood && blood check && blood lint && blood test` | 0 | `ok: check`; `blood lint` advice warnings only; 317 tests passed, 0 failed |
| Primary verification (corrected) | `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `ok: check`; 317 tests passed; `checked=499`, `mismatches=0`, `status=ok` |
| Vector drift proof (final) | `(cd blood && blood build gdscriptprobe.main -o ../.conductor/evidence/gdscriptprobe) && compat/.venv/bin/python .conductor/evidence/phase1_red_proof.py` | 0 | `baseline: checked=499 mismatches=0; vectors: checked=7 mismatches=2`, remaining strictly `issue4_pattern_compare` (missing `PLUS`) and `issue4_pattern_dot` (extra `TILDE`) |
| Golden / contract suite | `compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests -k parser` | 0 | 481 golden files checked, 0 mismatches; 10 parser tests pass |

## Oracle parity (issue #3)

Pinned gdtoolkit 4.8.0 oracle diagnostics from `compat/fixtures/parser/diagnostic_vectors.json` (authoritative over the spec's 24-name prose for the assignment case):

| Vector | Oracle diagnostic | Native diagnostic | Status |
| --- | --- | --- | --- |
| `issue3_inline_lambda_return_if` (`var f = func(): return if`) | `_NL` `'\n'` L1:C26, offset 25, 24 names, no previous tokens | `_NL` `'\n'` L1:C26, offset 25, exact 24-name set, no previous tokens | match |
| `issue3_inline_lambda_return_if_assign` (`var f = func(): return if = 1`) | `EQUAL` `'='` L1:C27, offset 26, 20 names incl. `_NL`, previous `[IF]` | `EQUAL` `'='` L1:C27, offset 26, exact 20-name set, previous `[IF]` | match |

Remaining vector mismatches are strictly the two issue #4 vectors (`issue4_pattern_compare`, `issue4_pattern_dot`), deferred to Phase 4.

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-3 | Inline lambda `return` keyword failures reproduce oracle token, location, and expected set; indented lambda `_NL` behavior remains exact | `StmtSuiteKind.InlineLambda` + `in_inline_lambda_suite`, deferred keyword advance in `parse_single_func_stmt`, `expected_inline_lambda_return_expr()` (24 names), `p_fail_inline_lambda_expected_nl` attributing the indenter EOF `_NL` to the source newline; both issue #3 vectors match; 499/0 baseline and 481/0 golden checks unchanged | pass |
| AC-3 | Exact oracle-diagnostic tests for both inline lambda cases assert token, location, and expected set | `inline lambda empty return before newline expects deferred expression start` and `inline lambda empty return before assignment expects expression tail after keyword` in `parser_tests.blood` assert token type/value, location, expected count and names, previous tokens, and full message strings; 317 Blood tests passed | pass |
| Baseline | Existing Blood parser tests and 499-check golden baseline stay green | 317 Blood tests passed, 0 failed; `compare-native-parser` 499/0; `verify` 481/0; vector drift reduced to 2/7 (`issue4_*` only) | pass |

## Evidence paths

- `blood/packages/gdscript/parser.blood` — `StmtSuiteKind.InlineLambda`, `in_inline_lambda_suite`, `expected_inline_lambda_return_expr`, `is_inline_lambda_return_operator`, `p_fail_inline_lambda_expected_nl`, `p_fail_full` span/location overrides, `p_fail_full_default`, inline-lambda suite kind in `parse_lambda`.
- `blood/packages/gdscript/parser_tests.blood` — two exact Blood diagnostic tests for AC-3.
- `.conductor/evidence/gdscriptprobe` — scratch parser probe binary used by `phase1_red_proof.py` (untracked).
- `.conductor/evidence/phase1_red_proof.py`, `.conductor/evidence/phase-1-red-proof.json` — Phase 1 reusable comparator and final Phase 3 output (499/0 baseline, 2/7 vector mismatches).
- `.conductor/evidence/phase3_oracle_probe.py`, `.conductor/evidence/phase3_lark_debug.py`, `.conductor/evidence/phase3_lark_states.py` — scratch oracle/state probes (untracked).
- `compat/fixtures/parser/diagnostic_vectors.json` — pinned exact oracle vectors (baseline sha256 `fe979170f4f332a7b8a2afcb9b94fdecbb9e54818d4dff335c9ec5e4138b3815`).

## Deviations

- `blood/packages/gdscript/parser_tests.blood`: the plan's `blood/packages/gdscript/tests/*` glob does not match this workspace's layout; parser tests live in `parser_tests.blood` alongside `parser.blood` (same deviation recorded in Phase 2).
- Plan verification command corrected as in Phase 2 (parenthesized `cd blood`, `gdscriptprobe.main` instead of `gdtools.main`).

## Notes

- Lark's contextual lexer defers the empty-return keyword failure to the following token: with `_NL` it reports the 24-name deferred expression-start set without previous tokens; with `EQUAL` (and other non-expression-start tokens) it reports the 20-name expression-tail set with `Previous tokens: [Token('IF', 'if')]`. The Blood parser now advances past the `IF`/`AND`/`OR`/`IN` operator keyword in inline-lambda suites before failing, so `p_fail_expected(expected_expr_start())` naturally supplies the previous token for the second case.
- The indenter emits a synthetic EOF `_NL` with empty value and L2:C1 location, while Lark appends `"\n"` to the source and reports `_NL` `'\n'` at L1:C26 (offset 25). `p_fail_inline_lambda_expected_nl` bridges this by overriding the diagnostic span/location/value to the source newline (defaulting to `"\n"` when the source has no trailing newline), without changing `source_len`, `ind_flush_boundary`, or any other diagnostic path.
- `parse_func_suite` and `parse_lambda` save/set/restore `suite_kind`, so indented lambda bodies and nested suites retain their own tail context; indented lambda `_NL` behavior is unchanged.
- Issue #4 pattern atom expected sets remain untouched for Phase 4.
