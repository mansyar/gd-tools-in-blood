# Phase 1 Verification: Lifecycle oracle goldens and comparator

- Track: `20261227-native-lifecycle-version-doctor`
- Phase: `1` (P1.T1, P1.T2, P1.T3)
- Date: 2026-12-27
- Branch: `feat/20261227-native-lifecycle-version-doctor`
- Base commit: `87bc70a812c3046b2cbd8f59a0b28c653f16ffd4`
- Head commit: `2a7f14d` (code; evidence file committed separately below)
- Result: **verified**

## Commands

| Command | Exit code | Result | Notes |
| --- | --- | --- | --- |
| `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | pass | `total: 487`, `gd-tools: 107`, `upstream-gdtoolkit-4.8.0: 380`, `status: ok` |
| `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | pass | `checked: 482`, `mismatches: []`, `status: ok`, includes `compat/goldens/lifecycle/baseline.json` |
| `compat/.venv/bin/python -m unittest discover -s compat/tests -k lifecycle` | 0 | pass | 12 tests, `OK (skipped=1)`; sole skip is the pre-existing `test_native_test_runner_integration` case requiring `GODOT_BIN`; all 11 lifecycle tests pass including Python oracle self-verification |
| `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | pass | wrote `compat/goldens/lifecycle/baseline.json`; all other goldens unchanged |
| `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary .conductor/evidence/oracle_gdtools_wrapper --profile python` | 0 | pass | `checked: 34`, `mismatches: []` self-verification against pinned Python oracle |

## Acceptance criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-9 deterministic lifecycle golden vectors in `compat/goldens/lifecycle/`, fixtures, normalization, and `compare-native-lifecycle --binary --suite` covering JSON, exit codes, stdout/stderr, generated file bytes with no network or Godot dependency | pass | `compat/goldens/lifecycle/baseline.json`, `compat/fixtures/lifecycle/*.json`, `compat/src/gdtools_oracle/lifecycle_baselines.py`, `compat/src/gdtools_oracle/lifecycle_compare.py`, `compat/tests/test_lifecycle_compare.py`; `compare-native-lifecycle --profile python` 34/34 checked, 0 mismatches |
| NFR-2 deterministic, repeat-clean behavior (no timestamps, random values, absolute temp paths, unsorted traversal; idempotent fixes) | pass | `test_committed_baseline_matches_fresh_generation`, `test_fixtures_and_captures_are_deterministic`, `test_dummy_binary_mismatch_surfaces`, `verify` with 0 mismatches |
| AC-10 `compare-native-lifecycle` 0 mismatches plus all six comparators and `addon-assets --check` in CI and stale docs updated | Phase 1 comparator/baseline verified; CI wiring and tech-stack docs reconciliation belong to Phase 5 | `compat/README.md` updated for lifecycle goldens/comparator/normalization/tests |

## Evidence paths

- `compat/goldens/lifecycle/baseline.json` (34 vectors, 11 declarative fixtures, captures, expectations)
- `compat/fixtures/lifecycle/*.json`
- `compat/src/gdtools_oracle/lifecycle_baselines.py`
- `compat/src/gdtools_oracle/lifecycle_compare.py`
- `compat/src/gdtools_oracle/{cli,goldens,normalization,paths,pipeline}.py`
- `compat/tests/test_lifecycle_baselines.py`, `compat/tests/test_lifecycle_compare.py`
- `compat/README.md`
- `.conductor/evidence/oracle_gdtools_wrapper` (untracked self-verification helper wrapping `compat/.venv/bin/python -m gd_tools`)

## Deviations

- None in scope.

## Notes

- Lifecycle baseline uses an executable `fake_godot` stub printing `4.8.0`
  and `GODOT_BIN=./fake_godot`; no real Godot or network access is needed.
- Task commits: `bb2a940` (P1.T1), `867088d` (P1.T2), `dbc1426` (P1.T3), plus the
  follow-up unit-test fix commit for the normalization placeholder and
  `normalize_lifecycle_output` `temp_base` argument.

## Primary verification

- Command: `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests -k lifecycle`
- Exit code: `0`
- Result: pass — manifest check `487` entries ok; `482` goldens verified with `0` mismatches; `12` lifecycle tests `OK (skipped=1)` (pre-existing `GODOT_BIN`-gated integration skip).
- Working tree clean; no state, secret, or out-of-scope file changes in `87bc70a..HEAD`; all files are within Phase 1 `Touches`.
