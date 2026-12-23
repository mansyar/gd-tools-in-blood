# Phase 3 Verification — Oracle Diagnostic Parity and Native Parser Comparator

- **Track:** 20261223-lossless-gdscript-parser
- **Phase:** 3 — Oracle Diagnostic Parity and Native Parser Comparator
- **Date:** 2026-12-23
- **Branch:** feat/20261223-lossless-gdscript-parser
- **Base commit:** 56dfe5cf4048692e809d067b9c0d911be567d723 (`56dfe5c`)
- **Head commit:** ec8d3e7 (`style(gdscript): remove needless clone in parser diagnostics`)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (exact) | `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `blood check` ok; `blood lint` exit 0 with pre-existing advice only in `gdtools`/`runtimeprobes` (no `gdscript`/`gdscriptprobe` findings); `blood test` passed 102/102 (`failed=0 skipped=0 refused=0`); probe built; comparator checked 499 with zero mismatches (`status: "ok"`); compat tests passed 72/72. |
| Static check | `blood check` (in `blood/`) | 0 | `ok: check` |
| Lint | `blood lint` (in `blood/`) | 0 | Exit 0; only pre-existing advice outside `packages/gdscript` and `packages/gdscriptprobe`. |
| Unit tests | `blood test` (in `blood/`) | 0 | `ok listed=0 picked=102 executed=50 passed=102 failed=0 skipped=0 refused=0 cached=52` |
| Probe build | `blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` | 0 | `ok: built gdscriptprobe.main -> .blood/bin/gdscriptprobe` |
| Native parser comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499`, `mismatches: []`, `status: "ok"` (487 corpus entries + 12 edge inputs). |
| Compat test suite | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 72 tests in 58.765s`, `OK`. |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| P3.T1 / FR-8 | Dev-only `gdscriptprobe` workspace member emits deterministic observation JSON for parse status, strict diagnostic records, and lossless round-trip output. | `blood/workspace.blood`, `blood/packages/gdscriptprobe/package.blood`, `blood/packages/gdscriptprobe/main.blood`; single `--batch` invocation over all comparator inputs; probe build succeeds and comparator consumes its observations. | verified |
| P3.T2 / FR-8, AC-6 | `compare-native-parser --binary PATH` compares all 487 corpus entries and 12 edge inputs against `compat/goldens/parser/baseline.json`; fails with nonzero exit for mismatches, missing binary, non-executable binary, or invalid probe output; unit tests cover these paths. | `compat/src/gdtools_oracle/parser_compare.py`, `compat/src/gdtools_oracle/cli.py`, `compat/tests/test_parser_compare.py`; CLI output `checked: 499`, `mismatches: []`, `status: "ok"`; compat suite passed 72/72 including parser comparator tests. Goldens/corpus unchanged. | verified |
| P3.T3 / FR-5, AC-2 | Native parser acceptance matches oracle over all 487 corpus entries (461 ok / 26 error) and 12 edge inputs (5 ok / 7 error). | Comparator checked all 499 observations against expected status/error records with zero mismatches; parser acceptance fixes and targeted tests in `blood/packages/gdscript/parser.blood`, `blood/packages/gdscript/parser_tests.blood`. | verified |
| P3.T3 / FR-5, AC-3 | Strict diagnostic records match the committed parser baseline exactly for all 26 corpus errors and 7 edge errors: kind, message, line/column/offset, token/expected/allowed/char/previous_tokens presence and values. | `blood/packages/gdscript/diagnostic.blood`, `blood/packages/gdscript/parser.blood`; comparator exact error-record comparison reports zero mismatches; exact diagnostic parity tests added to `parser_tests.blood`. | verified |
| P3.T3 / AC-1, NFR-2 | Accepted-input round-trip parity and deterministic observations across accepted corpus and edge inputs. | Probe computes reconstruction byte equality and losslessness for every input; comparator requires `roundtrip_ok`/`lossless_ok` for accepted inputs and reports zero mismatches; `blood test` passed 102/102 (`cached=52` determinism). | verified |

## Evidence Paths

- `blood/packages/gdscript/parser.blood`
- `blood/packages/gdscript/diagnostic.blood`
- `blood/packages/gdscript/parser_tests.blood`
- `blood/packages/gdscriptprobe/package.blood`
- `blood/packages/gdscriptprobe/main.blood`
- `blood/workspace.blood`
- `compat/src/gdtools_oracle/cli.py`
- `compat/src/gdtools_oracle/parser_compare.py`
- `compat/tests/test_parser_compare.py`
- `conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-3.md`

## Deviations

- None outside the phase `Touches` paths.

## Notes

- Commits: `1f6330c` (dev-only probe and workspace member), `755ae26` (comparator, CLI, tests), `bc51f8d` (strict parser/diagnostic oracle parity and tests), `ec8d3e7` (remove remaining parser lint advice in `gdscript`). The evidence file is left uncommitted for the primary state commit.
- Native parity covers oracle token repr semantics, contextual `TYPE_HINT`/`NAME` token types, Lark anonymous terminal names, expected/allowed sets, token-history presence/omission and value reconstruction, synthetic dedent locations, NUL/invalid-character diagnostics, and accepted edge/corpus corner cases.
- Probe is dev-only and depends only on the `gdscript` package; it does not import `compat` or invoke Python. No committed goldens or corpus files were changed.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Exit code:** `0`
- **Result:** `blood check` ok; `blood lint` exit 0; `blood test` passed 102/102; probe built; comparator checked 499 with `mismatches: []`; compat tests 72/72 passed.
- **Scope audit:** all changed files are within Phase 3 Touches; no state/secret violations; goldens/corpus unchanged.
- **Checkpoint:** `35ebeb6` (task commits squashed from `1f6330c`, `755ae26`, `bc51f8d`, `ec8d3e7`).
