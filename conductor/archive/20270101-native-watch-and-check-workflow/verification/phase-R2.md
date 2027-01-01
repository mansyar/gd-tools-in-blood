# Phase R2 Verification — Review Fixes (N1)

- Track: `20270101-native-watch-and-check-workflow`
- Phase: R2
- Date: 2027-01-01
- Branch: `feat/20270101-native-watch-and-check-workflow`
- Phase base: `c9ba09e`
- Head commit: `19876e4` (task commit; evidence commit follows)
- Result: **verified**

## Finding Resolved

| Finding | Severity | Fix | Targeted test | Commit |
| --- | --- | --- | --- | --- |
| N1 | Medium | Added direct Blood unit coverage for `gdtools.check_max_stage_code` (the F2 monotone maximum helper in `check_command.blood`), so the High-severity exit-code fix has a regression test that fails if a later `failed` stage (1) is allowed to overwrite an earlier `error` stage (2). No production behavior changed. | `gdtools.check max stage code keeps monotone maximum of stage exit codes` in `blood/packages/gdtools/check_command_tests.blood` — asserts `(2u8, "failed") == 2u8`, `(1u8, "error") == 2u8`, `(0u8, "failed") == 1u8`, `(2u8, "error") == 2u8`, `(0u8, "passed") == 0u8`, `(2u8, "passed") == 2u8` | `19876e4` |

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Full integrated matrix (exact brief command) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | All 16 checks passed |
| Blood toolchain | `blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: check`; lint advice-only; `picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276`; built `gdtools.main` |
| New test discovery | `blood test --list -k monotone` | 0 | `gdtools.check max stage code keeps monotone maximum of stage exit codes (depth 0, Direct) native`, `listed=1 picked=1` |
| Oracle comparators (7 + verify + manifest + addon assets) | `compat/.venv/bin/python -m gdtools_oracle ...` | 0 | manifest total=487; verify 482; parser 499; linter 994; formatter 490; contract 98; test-runner 19; lifecycle 37; addon-assets 11 files; all `mismatches: []` |
| Compat unittest discovery | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 336 tests in 525.629s — OK (skipped=26)` |
| Live Godot 4.8 discovery | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 336 tests in 625.136s — OK (skipped=10)` |
| Upstream/baseline immutability | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | Clean |
| Touch boundary audit | `git status --short && git diff --stat` | 0 | Only `blood/packages/gdtools/check_command_tests.blood` plus this evidence file |

Full combined verification log:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2cfb5521f001XmYusFNiM3yRfC.out`

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| N1 / F2 / FR-1 / AC-1 | Direct Blood unit test pins `check_max_stage_code` monotone max across `error`, `failed`, and `passed` stages including `(2u8, "failed") == 2u8` | `gdtools.check max stage code keeps monotone maximum of stage exit codes` in `blood/packages/gdtools/check_command_tests.blood`; `blood test` 501 passed / 0 failed | Pass |
| NFR-4 | No edits to `gd-tools/`, `compat/src/gdtools_oracle/`, pinned addon `.gd`, or pinned baseline goldens | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` exit `0` | Pass |

## Evidence Paths

- `conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-R2.md`
- `blood/packages/gdtools/check_command_tests.blood`
- `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2cfb5521f001XmYusFNiM3yRfC.out`

## Deviations

- `blood lint` emits pre-existing advice-only diagnostics and exits `0`; no advice cleanup was attempted.
- The exact combined verification command exceeded the 600 s foreground cap and moved to the background (shell ID `sh_2cfb5521f001XmYusFNiM3yRfC`); its completion was awaited before recording results.

## Notes

- `check_max_stage_code` is a `priv fn` in `check_command.blood` called from all three stages of `run_check_command`; the sibling test file in namespace `gdtools` calls it directly following existing `check_test_assert_eq` conventions.
- Task-level commit: `19876e4`.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- Exit: 0
- Result: `blood check` ok; `blood lint` advice-only; `blood test` `picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276`; build ok; `manifest --check` total=487; `verify` 482 mismatches=[]; `compare-native-parser` 499 mismatches=[]; `compare-native-linter` 994 mismatches=[]; `compare-native-formatter` 490 mismatches=[]; `compare-native` 98 mismatches=[]; `compare-native-test-runner` 19 mismatches=[]; `compare-native-lifecycle` 37 mismatches=[]; `addon-assets --check` ok (11 files); compat `unittest discover` 336 OK (skipped=26) and 336 OK with Godot 4.8 (skipped=10); upstream and pinned baseline diff clean.
- Checkpoint: 19876e4

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- Exit: 0
- Result: `blood check` ok; `blood lint` advice-only; `blood test` 501 passed / 0 failed / 276 cached; build ok; `manifest --check` total=487; `verify` 482 mismatches=[]; `compare-native-parser` 499 mismatches=[]; `compare-native-linter` 994 mismatches=[]; `compare-native-formatter` 490 mismatches=[]; `compare-native` 98 mismatches=[]; `compare-native-test-runner` 19 mismatches=[]; `compare-native-lifecycle` 37 mismatches=[]; `addon-assets --check` ok (11 files); compat `unittest discover` 336 OK (skipped=26) and 336 OK with Godot 4.8 (skipped=10); upstream and pinned baseline diff clean.
- Checkpoint: d692e92
