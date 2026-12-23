# Phase R1 Verification — Review Fixes

- Track: `20261223-lossless-gdscript-parser`
- Phase: R1
- Branch: `feat/20261223-lossless-gdscript-parser`
- Phase base: `746c9f459728d8670e4e2ea9186e759a6183ad4f`
- Commits:
  - `20ad87e` — `fix(gdscript): resolve parser review findings F1-F5`
  - `4a737c7` — `style(compat): wrap parser comparator long lines`

## Verification commands

Executed synchronously from repository root:

| Command | Exit | Result |
| --- | --- | --- |
| `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `check` ok; `lint` ok (pre-existing advisory warnings only); `blood test` 117 passed / 0 failed; probe built; `compare-native-parser` checked 499 with `mismatches: []`; Python unittest 72 tests OK |

## Findings resolution

| Finding | Resolution | Evidence |
| --- | --- | --- |
| F1 — assignment target accepts top-level call expression | `parse_expr` assignment branch now inspects the left-hand node kind after `parse_postfix` and rejects top-level `.CallExpr` through `p_fail_expected_no_prev` before consuming the assignment operator. `AttrExpr`, `SubscriptExpr`, `NameExpr`, and valid atom forms remain accepted. | `parser.blood` (`p_current_last_child_kind`, assignment branch); tests in `parser_tests.blood` (`review fixes reject invalid assignment targets and annotation casts`) assert exact oracle diagnostics for `g() = 1` (line 2 col 6, offset 15) and `x.y() = 1` (line 2 col 8, offset 17), and acceptance of `g().x = 1`, `g()[0] = 1`, `(g()) = 1`, `[1][0] = 1`, `x = 1`. Recovery regression in `recovery_tests.blood`. |
| F2 — annotation argument accepts bare `as` cast | Added `parse_annotation_arg`; annotation arguments still parse via `parse_type_cast`, but a bare top-level `.TypeCastExpr` now fails at the following token with the exact sorted oracle expected operator set and no previous tokens. Nested/operator/ternary casts remain accepted. | `parser.blood` (`parse_annotation_arg`); tests assert rejection of `@tool(1 as int)` at line 1 col 15 offset 14 with exact 26-name expected set and message, rejection of `@tool(1 as int, 2)` at comma col 15, and acceptance of `@tool(1 as int == 2)`, `@tool((1 as int))`, `@tool(1 as int + 2)`, `@tool(1 as int if true else 2)`. Recovery regression in `recovery_tests.blood`. |
| F3 — keyword-as-name handling is ad hoc | Added `is_keyword_token_kind`, `is_contextual_name_kind`, `is_dict_eq_key_kind`, and `peek_contextual_name_at` helpers; broadened NAME positions (declarations, functions/classes, attributes, node paths, type refs/generic args, annotations, extends, patterns, dict eq keys, lambdas, enum elements) while keeping special control-keyword paths (get/set inline properties, `var` capture/args, `not` patterns, statement keywords). | `parser.blood`; tests cover `var match/static`, `func match`, `class match`, `class_name`, `signal`, `const`, `enum`, `extends`, keyword parameters/type refs/generics, `x.static`, `$match`, `$Root/match`, `for match`, pattern labels, dict eq keys, annotation names, and preserve exact oracle diagnostic for `func f(var u := 9)`. Lossless recovery test added. |
| F4 — `Cst.trailing_trivia` returns trivia in reverse source order | `Cst.trailing_trivia` now collects trailing trivia while walking backward and emits it in forward source order; `leading_trivia` already emitted forward. | `cst.blood`; `parser_tests.blood` (`review fixes preserve leading and trailing trivia source order`) asserts monotonically increasing spans for multiple adjacent leading and trailing trivia leaves. |
| F5 — pattern error expected list uses lowercase rule name | `parse_pattern_atom` fallback now emits the exact sorted oracle terminal-name set (20 names) with previous tokens included. | `parser.blood`; `parser_tests.blood` (`review fixes report exact oracle diagnostics for pattern atoms`) asserts token COLON `:` at line 3 col 3 offset 22, previous `Token('_NL', '\n\t\t')`, exact 20-name expected list, and full oracle message. Recovery test asserts the same diagnostic through the recovery path. Also added a recovery loop guard in `parse_match_stmt` so trailing synthetic newline attachment does not create invalid branch spans. |
| F6 — long Python line in parser comparator | Wrapped the edge-record validation condition across lines with parentheses; behavior unchanged. | `compat/src/gdtools_oracle/parser_compare.py`; `compare-native-parser` 499 checked, zero mismatches; Python comparator tests pass. |
| F7 — long Python line in comparator tests | Wrapped the generated dummy-probe assignment using host string concatenation so the generated script content and behavior are unchanged. | `compat/tests/test_parser_compare.py`; all 72 Python tests pass. |

## Deviations

None. All changed files are within the phase `Touches` paths.

## Notes

- No product Python or `compat` dependency was added to the Blood parser/tests.
- All existing 499 native comparator checks remain parity-clean; all 117 Blood tests (including newly added regression tests) pass.
- `blood lint` reports only pre-existing advisory warnings in unrelated packages (e.g. `needless_clone`, `manual_for_else`, `unmarked_copy`); exit status is 0.
- This evidence file is intentionally left uncommitted for the primary agent's state commit.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Exit code:** `0`
- **Result:** `blood check` ok; lint exit 0; Blood tests 117/117; probe built; parser comparator 499 checked / 0 mismatches; Python harness tests 72/72.
- **Scope audit:** all changed files are within Phase R1 Touches; no state/secret violations; product remains Python/`compat`-free.
- **Checkpoint:** `1c28b72` (task commits squashed from `20ad87e`, `4a737c7`).
