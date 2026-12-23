# Phase R2 Verification — Review Fixes Round 2

- Track: `20261223-lossless-gdscript-parser`
- Phase: R2
- Branch: `feat/20261223-lossless-gdscript-parser`
- Phase base: `ce279785a19f9575a8c8e9a86e11aed54ca645e4`
- Commits:
  - `d816f12` — `fix(parser): reject keyword atoms in return expressions`
  - `c083354` — `fix(parser): parse generic property type hints`
  - `70b8e83` — `fix(parser): report context-aware assignment target diagnostics`
  - `a955804` — `fix(parser): compute pattern atom diagnostics from context`

## Verification commands

Executed synchronously from repository root:

| Command | Exit | Result |
| --- | --- | --- |
| `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `check` ok; `lint` ok (pre-existing advisory warnings only); `blood test` 122 passed / 0 failed; probe built; `compare-native-parser` checked 499 with `mismatches: []`; Python unittest 72 tests OK |

## Findings resolution

| Finding | Resolution | Evidence |
| --- | --- | --- |
| F8 — return-expression position accepts invalid keyword atoms | Added `is_invalid_return_atom_keyword` and `expected_return_keyword_error`; `parse_single_func_stmt` rejects `and`, `as`, `else`, `if`, `in`, `is`, and `or` at return expression start with no previous tokens, using `_DEDENT, _NL` in indented non-lambda suites and `_NL` in inline/lambda suites. Other contextual keyword atoms remain accepted. | `parser.blood`; `parser_tests.blood` (`review fixes reject keyword atoms in return expressions`) loops all seven keywords and asserts token type/value, location, exact expected set, empty previous tokens, exact messages for `return if` and `return if = 1`, plus acceptance guards `var x = if`, `var y = and`, `if if:`, `return when`, and `return 1 + if`. Recovery regression cases added in `recovery_tests.blood`. |
| F9 — generic property-name type hints misparsed as inline properties | Added `is_property_type_hint` so `get`/`set` followed by `.` or `[` is treated as a type-reference name rather than an inline property start. | `parser.blood` (`parse_var_stmt` guard); `parser_tests.blood` (`review fixes accept generic property-name type hints at class scope`) covers class/top-level `get[match]`, `get.Sub[match]`, and `set[match]`, plus `get = __get` / `set = __set` property delegates. Lossless recovery test added in `recovery_tests.blood`. |
| F10 — assignment target diagnostic ignores caller context | Made `parse_expr` accept an expected-after-expression terminator set and passed context-specific sets from all callers: `COLON` for conditions (`if`/`elif`/`while`/`for`/`match`/`when`), `COMMA, RPAR` for function args, class/function-specific var/const tails, and statement tail helpers (`_NL` inline, `_DEDENT, _NL` indented). The call-target failure path now uses this context instead of hardcoded `_DEDENT, _NL`. | `parser.blood` (`expected_expr_tail_*`, `parse_expr`); `parser_tests.blood` (`review fixes report context-aware assignment target diagnostics`) asserts exact oracle diagnostics for `if g() = 1:` (line 2 col 9 offset 18, expected `COLON`, exact message), parenthesized `var x = (g() = 1)` (line 1 col 14 offset 13, expected `RPAR`, exact message), and `while g() = 1:` expected `COLON`, plus valid `==` guard. Recovery cases added in `recovery_tests.blood`. |
| F11 — pattern-atom fallback expected set is fixed | Added `PatternAtomContext` and `expected_pattern_atom` so fallback expected sets derive from actual context: operator continuation suppresses `BANG` (and unary `~` also suppresses `MINUS`), boolean/unary-not continuations keep `BANG`, and list/dict element-start contexts add `RSQB` / `RBRACE` respectively. Context is propagated through pattern parsing, nested containers, dict keys/values, and call patterns. | `parser.blood` (`PatternAtomContext`, pattern context helpers, updated pattern parse functions); `parser_tests.blood` (`review fixes report pattern atom diagnostics from context`) asserts exact oracle diagnostics for `1 + :` (19 expected, no `BANG`, previous `PLUS`), `[1, :]` (21 expected with `RSQB`, previous `COMMA`), and `{: 1}` (21 expected with `RBRACE`, previous `LBRACE`), including exact messages/locations. Recovery cases and expected sizes/BANG/RSQB/RBRACE assertions added in `recovery_tests.blood`. |

## Deviations

None. All changed files are within the phase `Touches` paths.

## Notes

- No product Python or `compat` dependency was added to the Blood parser/tests.
- All 499 native comparator checks remain parity-clean; all 122 Blood tests (including F8–F11 regression tests) pass; all 72 Python harness tests pass.
- `blood lint` reports only pre-existing advisory warnings in unrelated packages (for example `needless_clone`, `manual_for_else`, `unmarked_copy`); exit status is 0.
- This evidence file is intentionally left uncommitted for the primary agent's state commit.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Exit code:** `0`
- **Result:** `blood check` ok; lint exit 0; Blood tests 122/122; probe built; parser comparator 499 checked / 0 mismatches; Python harness tests 72/72.
- **Scope audit:** all changed files are within Phase R2 Touches; no state/secret violations; product remains Python/`compat`-free.
- **Checkpoint:** `37adced` (task commits squashed from `d816f12`, `c083354`, `70b8e83`, `a955804`).
