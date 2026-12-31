# Phase 1 Verification — Native Watch and Check Workflow

- **Track:** `20270101-native-watch-and-check-workflow`
- **Phase:** 1 — Options, staged validation, and change collection
- **Date:** 2027-01-01
- **Branch:** `feat/20270101-native-watch-and-check-workflow`
- **Base commit:** `2f677e3`
- **Head commit:** `90e3103`
- **Result:** PASS

## Commands

| Command | Exit code | Result |
| --- | --- | --- |
| `cd blood && blood check` | 0 | `ok: check` |
| `cd blood && blood lint` | 0 | advice-only lint output (no errors) |
| `cd blood && blood test` | 0 | `ok listed=0 picked=466 executed=214 passed=466 failed=0 skipped=0 refused=0 cached=252` |
| `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked=19, mismatches=[], status=ok` |
| `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 241 tests ... OK (skipped=21)` |

Exact verification command executed synchronously in the foreground:

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests
```

## Acceptance criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-4 / AC-3 — watch/change staged validation rules fire in upstream stage with exact message and exit 2; `--watch` rejected with `CI=true` or path arguments | PASS | `blood/packages/gdtools/test_validation.blood` (`test_flag_rules`, `validate_test_flags`), `blood/packages/gdtools/test_validation_tests.blood`, `compat/fixtures/changed/vectors.json` (10 validation vectors) + `compat/goldens/changed_additive/validation_*.json` |
| FR-5 / AC-4 — `--changed` and `--changed --base <ref>` collect exact upstream path sets, exit-2 errors outside git / unknown refs, exact no-change notices | PASS | `blood/packages/gdtools/changes.blood` (`collect_changed_files`, `changes_parse_porcelain`, `changes_parse_name_only`, `changes_git_checked`, `changed_no_changes_notice`, `changed_no_affected_suites_notice`), `blood/packages/gdtools/changes_tests.blood`, `compat/fixtures/changed/vectors.json` (13 change vectors) + `compat/goldens/changed_additive/changed_*.json` |
| FR-1 / FR-2 / FR-3 (Phase 1 scope) — `--watch`, `--changed`, `--base TEXT` options, help text, and parsing | PASS | `blood/packages/gdtools/test_options.blood`, `blood/packages/gdtools/test_options_tests.blood` (already present at base; verified by `blood check`/`blood test`) |
| FR-11 / AC-9 — additive vectors deterministic and pinned baselines byte-stable | PASS | 23 additive vectors and goldens in `compat/fixtures/changed/vectors.json` and `compat/goldens/changed_additive/`; `compare-native-test-runner` `checked=19, mismatches=[]`; no edits to `gd-tools/`, `compat/src/gdtools_oracle/`, or pinned `baseline.json` |
| NFR-5 / AC-10 — existing Blood tests, pinned oracle vectors, and compat unittest suite pass unchanged | PASS | 466/466 Blood tests, 19/19 pinned test-runner vectors, 241 compat unittest tests (`OK (skipped=21)`) |

## Evidence paths

- `blood/packages/gdtools/changes.blood`
- `blood/packages/gdtools/changes_tests.blood`
- `blood/packages/gdtools/test_options.blood` (verified, unchanged)
- `blood/packages/gdtools/test_options_tests.blood` (verified, unchanged)
- `blood/packages/gdtools/test_validation.blood` (verified, unchanged)
- `blood/packages/gdtools/test_validation_tests.blood` (verified, unchanged)
- `compat/fixtures/changed/vectors.json`
- `compat/goldens/changed_additive/*.json` (23 pinned goldens)
- `compat/tests/test_changed_additive.py`
- `blood/.blood/bin/gdtools` (build artifact, ignored)

## Commits

- `16517e2` — `feat(gdtools): collect upstream --changed git paths`
- `90e3103` — `test(compat): pin additive --changed and staged validation vectors`

## Deviations

None. All changes are inside the brief's `Touches` paths.

## Notes

- P1.T1 (options/help/parsing) and P1.T2 (staged validation rules) were already implemented by prior coverage work at base `2f677e3`; Phase 1 verified their exact upstream parity via unit tests and 10 new additive validation vectors rather than duplicating code.
- `blood/packages/gdtools/test_command.blood` retains its deferred `NoSuchOption` rejection for `--watch` and `--base` so the protected pinned test-runner baseline vectors stay byte-stable. Full CLI acceptance and wiring of `--watch`, `--changed`, `--base`, and no-change notices is deferred to later phases.
- `compat/.venv` was bootstrapped with `bash compat/bootstrap.sh` from cached wheels (pinned Python 3.11.18 / gdtoolkit 4.8.0); the script's file mode is 0644, so it was invoked via `bash` rather than directly.
- `GDTOOLS_NATIVE_COMPARE=1` additive comparison is gated on the `changed_cli` capability probe; it becomes active once later phases wire the native CLI.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests`
- Exit code: `0`
- Result: pass — `blood check` ok; `blood lint` advice-only; `blood test` `passed=466 failed=0`; `blood build gdtools.main` ok; `compare-native-test-runner` `checked=19, mismatches=[]`; `unittest discover -s compat/tests` `Ran 241 tests ... OK (skipped=21)`.
- Checkpoint: `5d33aaf`
