# Phase 3 Verification: Native probe and strict linter parity comparator

- Track: `20261224-native-linter`
- Phase: 3
- Date: 2026-12-26
- Branch: `feat/20261224-native-linter`
- Base commit: `5b2c6b0248aec2496e3de0aeadfccb84aeeaa425`
- Head commit: `66b48c420ffd10e0b1123e349016667e61204bfa`

## Result

Passed.

## Commands

| Layer | Command | Exit code | Result |
| --- | --- | --- | --- |
| Static | `cd blood && blood check && blood lint` | 0 | `ok: check`; `blood lint` emitted only non-failing advice diagnostics (no warnings/errors) |
| Unit | `cd blood && blood test` | 0 | `ok listed=0 picked=271 executed=122 passed=271 failed=0 skipped=0 refused=0 cached=149` |
| Build | `cd blood && blood build lintprobe.main -o .blood/bin/lintprobe && blood build gdtools.main -o .blood/bin/gdtools` | 0 | Built `.blood/bin/lintprobe` and `.blood/bin/gdtools` |
| Compat unit | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | 121 tests passed, 16 skipped (including all 8 new linter comparator tests) |
| Contract verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 481`, `status: ok`, `mismatches: []` |
| Manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `counts.total: 487`, `status: ok` |
| Native linter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 994`, `status: ok`, `mismatches: []` |

The complete chained verification command from the phase brief ran synchronously and exited 0.

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-10 | Dev-only pure-Blood `lintprobe` registered in the workspace emits direct linter observations for provided configs/inputs, including structured syntax errors, through existing native `gdtoolkit` APIs; `compare-native-linter` materializes configs/edge inputs, compares all committed direct observations and runner fixtures/formats/exit codes/envelopes against the pinned baseline with normalization and structured failures | `blood/packages/lintprobe/package.blood`, `blood/packages/lintprobe/main.blood`, `blood/workspace.blood`, `compat/src/gdtools_oracle/linter_compare.py`, `compat/src/gdtools_oracle/cli.py`; chain above | Passed |
| NFR-2 | Strict compatibility for issue order/messages/locations/severity/config/directives, syntax-error structure, runner report bytes, path normalization, exit codes, and root JSON envelopes; pinned `compat/goldens/` and `gd-tools/` remain untouched | `compare-native-linter` reported `checked: 994`, `status: ok`, `mismatches: []`; `verify` status ok; `manifest --check` total 487; no changes under `compat/goldens/` or `gd-tools/` | Passed |
| NFR-5 | Scope and resource discipline: no new runtime dependency or Python fallback in the product; changes stay in `blood/packages/lintprobe/**`, `blood/workspace.blood`, `compat/src/gdtools_oracle/**`, `compat/tests/**`, plus minimal justified native `gdtoolkit` parity fixes; builds and tests remain scoped to `blood/` and `compat/` | Toolchain build/test commands above; diff limited to touched areas and recorded `gdtoolkit` parity fixes | Passed |
| NFR-6 | Verification evidence recorded; goldens and `gd-tools/` unchanged | This evidence file; `compare-native-linter` and `verify` pass | Passed |
| AC-1 | Direct-API comparison over 487 corpus files × 2 configs plus 6 edge inputs × 2 configs matches every status/issue record/message/line/column/order and structured syntax error | `compare-native-linter` checked all 986 direct observations plus 8 runner comparisons (`checked: 994`, `mismatches: []`) | Passed |
| AC-5 | Runner fixture comparison matches exact text, JSON, SARIF 2.1.0, and GitHub Actions bytes and normalized temp paths for all 3 fixtures, with JSON key order, issue ordering, escaping, clean/empty outputs, root envelope routing, and exit 0/1 behavior | `compat/src/gdtools_oracle/linter_compare.py` runner comparison; `blood/packages/gdtools/lint_report.blood`; comparator `checked: 994`, `mismatches: []` | Passed |
| AC-6 | Compat tests prove comparator/probe handle full baseline parity, fixture execution, missing/non-executable binaries, malformed probe/CLI output, mismatches, deterministic reports, and normalization | `compat/tests/test_linter_compare.py` (8 tests: passing dummies, status/issues/error/missing direct mismatches, stdout/stderr/exit/envelope/key-order fixture mismatches, structured child failures, missing/non-executable binaries, missing baseline, help, canonical error/normalization) | Passed |

## Evidence paths

- `blood/packages/lintprobe/package.blood`
- `blood/packages/lintprobe/main.blood`
- `blood/workspace.blood`
- `compat/src/gdtools_oracle/linter_compare.py`
- `compat/src/gdtools_oracle/cli.py`
- `compat/tests/test_linter_compare.py`
- `blood/packages/gdtoolkit/translate.blood`
- `blood/packages/gdtoolkit/checks.blood`

## Deviations

- `blood/packages/gdtoolkit/translate.blood` and `blood/packages/gdtoolkit/checks.blood` are outside the phase's declared `Touches` list. Minimal parity fixes were required because the first comparator run exposed 20 mismatches in direct observations:
  - Match pinned Lark grammar naming for comparisons under type-cast operands (`asless_comparison`) and pattern comparisons (`comp_pattern`) so `comparison-with-itself` observes the same nodes as the Python oracle.
  - Translate bodyless non-static functions as `abstract_func_def`, matching the pinned grammar and keeping `unused-argument` scoped to concrete functions.
  - Fix `collect_return_in_node` body offsets for `for_stmt` and `for_stmt_typed` so `max-returns` counts the same returns as the oracle.
- The evidence file is left uncommitted for the primary agent, following Phase 2 convention.

## Notes

- `lintprobe` uses `--batch <config.yaml> <paths...>` and reports `{schema_version:1, inputs:[{path,status,issues[,error]}]}` using a manual JSON writer and `gdtoolkit.load_config_text` / `gdtoolkit.lint_code`; syntax-error fields use baseline omission rules and canonical sorted `expected`/`allowed` sets.
- `compare-native-linter` validates baseline and binaries, sanitizes child environment, runs one probe batch per config over materialized corpus and edge inputs, normalizes paths/errors, and runs `gdtools lint` against materialized runner fixtures for all four report formats plus root `--json` variants, comparing result counts/issues, stderr/stdout bytes, exit codes, envelope contents, and key order.
- Comparator and CLI helper failures surface as structured `OracleError` codes (`native_binary_missing`, `native_binary_not_executable`, `native_linter_probe_failed`, `native_linter_probe_invalid`, `native_linter_cli_failed`, `native_linter_cli_invalid`, `linter_baseline_missing`).
- Phase 3 task commits: `3cc6cc3` (probe), `bd76cf4` (gdtoolkit parity fixes), `66b48c4` (comparator and tests).

## Primary verification

- Date: 2026-12-26
- Branch: `feat/20261224-native-linter`
- Verified code commit: `5582909` (Phase 3 task commits squashed from phase base `5b2c6b0`; pre-accept `phase_guard.py` reported `ok: true`, `can_squash: true`, and recorded the two `gdtoolkit` parity fixes as minimal out-of-Touches deviations)
- Command: `cd blood && blood check && blood lint && blood test && blood build lintprobe.main -o .blood/bin/lintprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools`
- Exit code: 0
- Result: `ok: check`; `blood lint` emitted only non-failing advice diagnostics; Blood tests `picked=271 passed=271 failed=0`; both binaries built; compat tests `Ran 121 tests ... OK (skipped=16)`; oracle `verify` and `manifest --check` passed; `compare-native-linter` reported `status: "ok"` with `mismatches: []`.
- Accepted deviations: minimal parity fixes in `blood/packages/gdtoolkit/translate.blood` and `blood/packages/gdtoolkit/checks.blood`; pinned `compat/goldens/` and `gd-tools/` untouched.
