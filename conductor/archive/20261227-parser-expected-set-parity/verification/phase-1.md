# Phase 1 — Additive oracle diagnostic vectors

- **Track:** `20261227-parser-expected-set-parity`
- **Phase:** 1 (Additive oracle diagnostic vectors)
- **Date:** 2026-12-27
- **Branch:** `fix/20261227-parser-expected-set-parity`
- **Base commit:** `00d2354`
- **Head commit:** `c46824d`
- **Phase commits:**
  - `4204b48` — `test(parser): add exact oracle diagnostic vectors for issues #1-#4` (P1.T1)
  - `c46824d` — `test(parser): record red-proof comparator mismatch baseline` (P1.T2)
- **Result:** verified

## Primary verification

`compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests -k parser` — exit 0 (481 golden checks, 0 mismatches; 10 parser tests pass).

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | 487 corpus files (107 `gd-tools`, 380 vendored `gdtoolkit 4.8.0`), status `ok` |
| Golden verification | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | 481 golden files checked, 0 mismatches; 499-check parser baseline byte-stable (`sha256=fe979170f4f332a7b8a2afcb9b94fdecbb9e54818d4dff335c9ec5e4138b3815`) |
| Contract tests | `compat/.venv/bin/python -m unittest discover -s compat/tests -k parser` | 0 | 10 parser tests pass, including 8 new exact-vector tests |
| Native probe build | `cd blood && blood build gdscriptprobe.main -o ../.conductor/evidence/gdscriptprobe` | 0 | Built current parser probe to scratch path (not committed) |
| Baseline comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary .conductor/evidence/gdscriptprobe --json` | 0 | `checked=499`, `mismatches=0` (baseline parity preserved) |
| Red-proof comparator | `compat/.venv/bin/python .conductor/evidence/phase1_red_proof.py` | 0 | `checked=7`, `mismatches=7` — every new exact vector fails against the current native parser |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-5 | Additive exact oracle diagnostic vectors cover all four issue reproductions; 499-check baseline unchanged | `compat/fixtures/parser/diagnostic_vectors.json`, `compat/fixtures/parser/vectors/*.gd`, `compat/tests/test_parser_diagnostic_vectors.py`; `verify` 0 mismatches and baseline digest unchanged | pass |
| AC-5 | Exact golden vectors exist and fail against the current parser (red proof) | `.conductor/evidence/phase-1-red-proof.json`; `compare-native-parser` 499/0, `compare-diagnostic-vectors` 7/7 mismatches | pass |

## Red-proof mismatch baseline

All expected records were generated from the pinned `gdtoolkit 4.8.0` oracle
through `gdtools_oracle.diagnostics.describe_error`. Exact expected/actual
records are in `.conductor/evidence/phase-1-red-proof.json`.

| Vector (issue / finding) | Input | Expected (oracle) | Actual (current native probe) |
| --- | --- | --- | --- |
| `issue1_semicolon_expr` (#1 / F12) | `func f():\n\tpass; g() = 1` | `EQUAL` L2:C12, `_DEDENT, _NL` | `EQUAL` L2:C12, `_NL` |
| `issue1_semicolon_return_expr` (#1 / F12) | `func f():\n\tpass; return g() = 1` | `EQUAL` L2:C19, `_DEDENT, _NL` | `EQUAL` L2:C19, `_NL` |
| `issue2_semicolon_return_and` (#2 / F13) | `func f():\n\tpass; return and` | `AND` L2:C15, `_DEDENT, _NL` | `AND` L2:C15, `_NL` |
| `issue3_inline_lambda_return_if` (#3 / F14) | `var f = func(): return if` | `_NL` L1:C26, 24-name expression-start set | `IF` L1:C24, `_NL` |
| `issue3_inline_lambda_return_if_assign` (#3 / F14) | `var f = func(): return if = 1` | `EQUAL` L1:C27, 20-name set incl. `_NL`, previous `IF` | `IF` L1:C24, `_NL` |
| `issue4_pattern_compare` (#4 / F15) | `func f():\n\tmatch x:\n\t\t1 < :` | `COLON` L3:C7, 20 names incl. `PLUS, MINUS`, no `BANG` | `COLON` L3:C7, 19 names without `PLUS` |
| `issue4_pattern_dot` (#4 / F15) | `func f():\n\tmatch x:\n\t\ta. :` | `COLON` L3:C6, 17 names without `TILDE` | `COLON` L3:C6, 18 names incl. `TILDE` |

## Evidence paths

- `compat/fixtures/parser/diagnostic_vectors.json` — exact additive oracle vector document (schema version 1, baseline digest, 7 vectors).
- `compat/fixtures/parser/red_proof_baseline.json` — committed red-proof comparator output (499/0 baseline checks, 7/7 vector mismatches).
- `compat/fixtures/parser/vectors/*.gd` — exact-byte reproduction inputs.
- `compat/tests/test_parser_diagnostic_vectors.py` — oracle exactness, fixture integrity, baseline stability, AC-specific assertions, and reusable `compare_vector_observations` comparator.
- `.conductor/evidence/phase-1-red-proof.json` — deterministic red-proof output (`compare-native-parser` plus `compare-diagnostic-vectors`).
- `.conductor/evidence/phase1_generate_vectors.py`, `.conductor/evidence/phase1_red_proof.py` — reproducibility scripts.
- `.conductor/evidence/gdscriptprobe` — scratch native probe binary (untracked, not committed).

## Deviations

None. No files outside `Touches` were edited; `compat/src/gdtools_oracle/*`,
`gd-tools/`, `blood/`, and Conductor state files were untouched.

## Notes

- `compat/.venv/bin/python -m gdtools_oracle verify` compares all files under
  `compat/goldens/` against the generated set and rejects unexpected files,
  while `compat/goldens/parser/baseline.json` is generated from the fixed
  12-entry `PARSER_EDGE_INPUTS` in read-only oracle source. Keeping the 499-check
  baseline byte-stable therefore requires additive golden vectors to live in
  `compat/fixtures/parser/` and `compat/tests/test_parser_diagnostic_vectors.py`,
  with `compare_vector_observations` as the comparator for phases 2–4.
- The spec/brief description of `var f = func(): return if = 1` says the oracle
  rejects at `_NL` (line 1, col 26) with a 24-name set. The pinned authoritative
  `gdtoolkit 4.8.0` oracle actually rejects at `EQUAL` (line 1, col 27) with a
  20-name set and `Previous tokens: Token('IF', 'if')`; the exact oracle record
  is captured verbatim in the vector document.
- `match` statements are rejected at module top level by `gdtoolkit 4.8.0`, so
  the #4 pattern vectors are embedded in the minimal valid match context
  `func f():\n\tmatch x:\n\t\t...` to exercise `PatternAtomContext`.
- `compare_vector_observations` is an additive test helper; its own drift test
  uses a dummy probe so the committed test suite stays green during the red
  phase and can be reused to prove green after phases 2–4.
