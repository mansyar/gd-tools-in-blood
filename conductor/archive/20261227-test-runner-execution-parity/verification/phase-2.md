# Phase 2 Verification — CLI Flags & Declarative Validation

- Track: `20261227-test-runner-execution-parity` (RM-9a)
- Phase: `2` — CLI Flags & Declarative Validation
- Date: 2026-12-27
- Branch: `feat/20261227-test-runner-execution-parity`
- Base commit: `cae5ada`
- Head commit: `f96717f`
- Result: **verified**

## Commands

| Command | Result | Notes |
| --- | --- | --- |
| `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | PASS (exit 0) | `ok: check`; `blood lint` clean of warnings (pre-existing `advice` notices only); `ok listed=0 picked=341 executed=140 passed=341 failed=0 skipped=0 refused=0 cached=201`; `ok: built gdtools.main -> .blood/bin/gdtools`; comparator `checked: 20`, `mismatches: []`, `status: ok` |
| `cd blood && blood check` | PASS (exit 0) | `ok: check` |
| `cd blood && blood test` | PASS (exit 0) | 341 passed, 0 failed |
| `compat/.venv/bin/python -m gdtools_oracle generate` / `manifest --check` / `verify` | PASS (exit 0) | Reconciliation regeneration: `written: 1` (`baseline.json`), `total: 487`, `checked: 482`, no mismatches |
| `compat/.venv/bin/python -m unittest discover -s compat/tests` | FAIL (exit 1, out of scope) | Ran 152 tests, skipped 17, 1 failure: `test_deferred_unknown_option_contract` in `compat/tests/test_test_runner_additive_vectors.py:616` asserts `len(baseline_deferred) == 5`, but reconciliation retired 2 legacy overrides leaving 3. This file is outside Phase 2 `Touches` and the 3 authorized reconciliation files; primary agent must update the assertion to 3. |

## Acceptance criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-1 — RM-9a flags present and parsed with pinned semantics (`--parallel` bare 4 / 1–32 / `must be an integer between 1 and 32.`; `--durations` bare 10 / >= 0 / `must be a non-negative integer (0 shows all tests).`; `--no-cache`, `--exitfirst`/`-x`, `--strict-orphans`/`--no-strict-orphans`, `--isolate=suite`, `--compact`) | PASS | `blood/packages/gdtools/test_options.blood`; `test_options_tests.blood`; oracle comparator 20/20 baseline vectors |
| FR-8 — declarative PRE_CONFIG / POST_CONFIG / PRE_DISPATCH flag-validation table with first-error-wins and warning accumulation, wired into `test_command.blood` | PASS | `blood/packages/gdtools/test_validation.blood`; `test_command.blood`; `test_validation_tests.blood` |
| AC-1 — every new flag accepted in bare, value and `=` forms with exact oracle acceptance and exit-2 error messages, including Click `flag_value` quirks (`--durations -1`, `--durations=-1` -> `No such option '-1'.`) | PASS | `test_options_tests.blood` (`test options parse RM-9a flags in bare value and attached forms`, `test options reject RM-9a numeric range and type errors`, `test options reject RM-9a attached values and invalid choices`) |
| AC-9 — deferred RM-10/RM-11 flags rejected as `Error: No such option '<flag>'.` with exit 2; help text lists only accepted RM-9a options | PASS | `test_options_tests.blood` (`test options reject deferred RM-10 RM-11 flags as unknown`, help-text assertions); `compare-native-test-runner` deferred-flag vectors |

## Evidence paths

- `blood/packages/gdtools/test_options.blood`
- `blood/packages/gdtools/test_validation.blood`
- `blood/packages/gdtools/test_command.blood`
- `blood/packages/gdtools/test_options_tests.blood`
- `blood/packages/gdtools/test_validation_tests.blood`
- `compat/src/gdtools_oracle/test_runner_baselines.py`
- `compat/goldens/test_runner/baseline.json`
- `compat/tests/test_test_runner_baseline.py`

## Deviations

| File | Reason |
| --- | --- |
| `compat/src/gdtools_oracle/test_runner_baselines.py` | required reconciliation of contradictory legacy native-divergence vectors with FR-1/AC-1 and the pinned Python oracle; no oracle logic changed |
| `compat/goldens/test_runner/baseline.json` | required reconciliation of contradictory legacy native-divergence vectors with FR-1/AC-1 and the pinned Python oracle; no oracle logic changed |
| `compat/tests/test_test_runner_baseline.py` | required reconciliation of contradictory legacy native-divergence vectors with FR-1/AC-1 and the pinned Python oracle; no oracle logic changed |

## Notes

- Task-level commits: `c207587` (reconciliation), `0b9d78a` (P2.T1), `0b35d72` (P2.T2), `f96717f` (P2.T3).
- `blood lint` reports workspace-wide `advice lint[needless_clone]` notices; no `warning` or `error` lint entries remain in Phase 2 touched files.
- `compare-native-test-runner` checks the 20 baseline vectors; the 34 additive vectors are owned by `compat/tests/test_test_runner_additive_vectors.py`.

## Primary verification

Primary agent fixed the stale `len(baseline_deferred) == 5` assertion in
`compat/tests/test_test_runner_additive_vectors.py` (now 3, matching the
retired divergences; accepted as the smallest necessary consequence of the
reconciliation) and re-ran all checks synchronously:

| Layer | Command | Exit | Result |
| --- | --- | --- | --- |
| static + unit + build + comparator | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `ok: check`; 341 passed, 0 failed; built `gdtools.main`; comparator checked 20 vectors, 0 mismatches |
| oracle manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok` (487 files) |
| goldens | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482`, `mismatches: []` |
| unit/contract | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 152 tests`, `OK (skipped=17)` |
| verify_phase | `cd blood && blood check && blood test` | 0 | covered by first row |

Result: pass. Working tree clean; no state/secret violations; reported
deviations accepted as required divergence retirement.
