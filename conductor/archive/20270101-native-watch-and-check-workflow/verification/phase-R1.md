# Phase R1 Verification — Review Fixes (F1–F6)

- Track: `20270101-native-watch-and-check-workflow`
- Phase: R1
- Date: 2027-01-01
- Branch: `feat/20270101-native-watch-and-check-workflow`
- Base commit: `98e0f10`
- Head commit: `4159e56` (task commits `717e264`, `10c569e`, `4159e56`; evidence commit follows)
- Result: **verified**

## Findings Resolved

| Finding | Severity | Root cause and fix | Targeted test | Commit |
| --- | --- | --- | --- | --- |
| F1 | High | `watch_run_result_from_outcome` copied `NativeResultDetail.suite` (class name) into `WatchTestResult.suite`, while `watch_failed_suites` compared it only against `res://` suite paths; `RerunFailed` also reused `last_selection` instead of narrowing to `failed_suites`. Introduced `WatchSuite { name, path }`, carried both name and path through watch selections, matched failing suite names against either `suite.name` or `suite.path` (upstream `_failed_suites`), and added `WatchLoopAction.RunFailed` + `watch_run_failed` to narrow the `f` rerun selection. | `gdtools.watch_failed_suites matches native class names against res:// suite selections` (Blood unit test) and `test_native_watch_f_hotkey_reruns_only_failing_suite` (native watch with two suites, exactly one failing: `Run 1: failed (2 tests)`, `f` → `Run 2: failed (1 tests)`) | `717e264`, `4159e56` |
| F2 | High | `run_check_command` overwrote the aggregate `code` with `1` on a later failed test stage after an earlier error stage (2). Added `check_max_stage_code` implementing upstream `apply_outcome`'s `max` monotone rule for all three stages. | Additive `watch_check_contract` vector `check_lint_config_error_then_test_failed` with invalid `.gdlintrc` + failing test (no `--fail-fast`), pinned Python golden and native assertion of exit `2`, aggregate JSON `exit_code` `2`, `"lint" in error_stages` | `10c569e`, `4159e56` |
| F3 | Medium | `run_watch_mode` consumed only `events[0]` from each snapshot, discarding all other changes in the same tick. Now feeds every event in the batch into `watch_loop_step` as `Option.Some(event.clone())` before the single `Option.None` debounce step, updating `snapshot` once per tick. | `test_native_watch_multi_file_change_in_one_tick_reruns_both_suites` (two unrelated helper `.gd` files preloaded by separate suites modified back-to-back on `Run 1`; `Run 2: passed (2 tests)` with no full-suite fallback notice) | `717e264`, `4159e56` |
| F4 | Medium | `test_error_line` always wrote to stderr, including mid-run watch infrastructure errors. Added `test_error_line_to(message, error_to_stdout)` threaded through `test_infrastructure_failure`, `test_execute_core`, and `test_execute_with_paths`; `watch_execute_run` passes `true`, one-shot `test` and `check_test_stage_run` pass `false`. | `test_native_watch_infrastructure_error_goes_to_stdout` (wrapper Godot fails on rerun: `Run 2: error (2 tests)`, `Error: ... simulated Godot launch failure` on stdout, stderr empty); one-shot stderr behavior preserved by existing contract vectors | `717e264`, `4159e56` |
| F5 | Low | Unreachable `discovery_error` branches in `run_check_command` (Blood's shared `discover_gd_files_many` is infallible). Removed branches with an explanatory comment. `WatchEventSource` is test-only (exercised by `watch_loop_tests.blood`); live `run_watch_mode` uses snapshot polling. | Code audit + Blood unit suite | `10c569e` |
| F6 | Low | `parse_check_leaf_args` excluded `-j=` from the attached `-jN` branch while the `split_long_option` `-j` + explicit branch accepted `-j=2` as jobs=2; Click rejects it as BadParameter. Removed the dead `-j` explicit branch and added an early `-j=` rejection producing upstream `Invalid value for '--jobs' / '-j': '=2' is not a valid integer range.` | Additive `watch_check_contract` vector `check_jobs_attached_equals` (`check -j=2`) with pinned Python golden; native parity checked | `10c569e`, `4159e56` |

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Full integrated matrix (exact brief command) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | All 16 checks passed |
| Blood toolchain | `blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: check`; lint advice-only; `picked=500 executed=225 passed=500 failed=0 skipped=0 refused=0 cached=275`; built `gdtools.main` |
| Oracle comparators (7 + verify + manifest + addon assets) | `compat/.venv/bin/python -m gdtools_oracle ...` | 0 | manifest total=487; verify 482; parser 499; linter 994; formatter 490; contract 98; test-runner 19; lifecycle 37; addon-assets 11 files; all `mismatches: []` |
| Targeted review-fix regressions | `GDTOOLS_NATIVE_COMPARE=1 GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest compat.tests.test_watch_session_additive compat.tests.test_watch_check_contract` | 0 | 39 tests OK in 40.275s (7 native watch tests + 32 contract vectors) |
| Compat unittest discovery | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 336 tests in 527.922s — OK (skipped=26)` |
| Live Godot 4.8 discovery | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 336 tests in 659.449s — OK (skipped=10)` |
| Upstream/baseline immutability | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | Clean |
| Touch boundary audit | `git status --short && git diff --stat` | 0 | All paths inside NFR-4 / R1 `Touches` boundary |

Full combined verification log:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2cf7a2cc4001gyZmbFprsvf324.out`

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| F1 / FR-9 / AC-7 / FR-8 | `f` reruns only the failing suite when native test details report class names while watch selections are `res://` paths | Blood unit test `watch_failed_suites matches native class names against res:// suite selections`; `test_native_watch_f_hotkey_reruns_only_failing_suite` (`Run 1: failed (2 tests)` → `Run 2: failed (1 tests)`); commit `717e264` | Pass |
| F2 / FR-1 / AC-1 / FR-3 | `check` exit code and aggregate JSON `exit_code` stay `2` when lint config error precedes failing test stage | `check_max_stage_code`; vector `check_lint_config_error_then_test_failed` with pinned Python golden and native exit-2 assertions; commit `10c569e`, `4159e56` | Pass |
| F3 / FR-6 / AC-5 / FR-8 / AC-6 | Every change event in a snapshot tick is processed; two helper files modified in one tick rerun both dependent suites | `run_watch_mode` event batch loop; `test_native_watch_multi_file_change_in_one_tick_reruns_both_suites` (`Run 2: passed (2 tests)`); commit `717e264`, `4159e56` | Pass |
| F4 / FR-10 / AC-8 / NFR-6 | Watch-session infrastructure errors print `Error: ...` to stdout with `error` status; one-shot `test` stderr unchanged | `test_error_line_to` threaded with `error_to_stdout`; `test_native_watch_infrastructure_error_goes_to_stdout` (`Run 2: error (2 tests)`, stdout `Error: ...`, stderr empty); commit `717e264`, `4159e56` | Pass |
| F5 | No unreachable `discovery_error` branches; `WatchEventSource` marked test-only | Comment in `run_check_command` documenting Blood shared discovery infallibility; test-only status of `WatchEventSource` documented in Deviations | Pass |
| F6 / NFR-1 / FR-2 / AC-1 | `check -j=2` rejected with upstream BadParameter message | Early `-j=` rejection in `parse_check_leaf_args`; vector `check_jobs_attached_equals` + pinned golden; commit `10c569e`, `4159e56` | Pass |
| NFR-4 | No edits to `gd-tools/`, `compat/src/gdtools_oracle/`, pinned addon `.gd`, or pinned baseline goldens | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` exit `0`; `git status --short` clean of outside paths | Pass |

## Evidence Paths

- `conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-R1.md`
- `blood/packages/gdtools/watch_loop.blood`, `watch_loop_tests.blood`, `watch_session.blood`, `test_command.blood`, `check_command.blood`
- `compat/fixtures/watch_check_contract/vectors.json`
- `compat/goldens/watch_check_additive/check_jobs_attached_equals.json`
- `compat/goldens/watch_check_additive/check_lint_config_error_then_test_failed.json`
- `compat/tests/test_watch_check_contract.py`, `compat/tests/test_watch_session_additive.py`
- `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2cf7a2cc4001gyZmbFprsvf324.out`

## Deviations

- F2's `check_lint_config_error_then_test_failed` vector uses the real pinned `check` CLI with only `gd_tools.commands.check.run_native_test_command` mocked to return a deterministic failing `TestResult` (1 failed test, suite `test_fail`) so the pinned Python golden is reproducible. Native replay for this single vector asserts exit code `2`, aggregate JSON `exit_code` `2`, and `"lint" in error_stages` rather than byte-for-byte parity: live Godot artifact paths embed a timestamp-derived hash, and native has a separate pre-existing check test-stage status divergence (`no_exit_code = true`). All other 29 vectors (and the new `check_jobs_attached_equals` vector) compare byte-for-byte.
- `blood/packages/gdtools/watch_events.blood` is outside the R1 `Touches` list, so `WatchEventSource` was not annotated in code; it is recorded here as test-only (exercised only by `watch_loop_tests.blood`; live `run_watch_mode` uses snapshot polling due to a Blood use-after-move limitation).
- `blood lint` emits pre-existing advice-only diagnostics (`needless_clone`, `unmarked_copy`, `unused_needs`, etc.) and exits `0`; no advice cleanup was attempted as part of these targeted review fixes.
- The exact combined verification command exceeded the 600 s foreground cap and moved to the background (shell ID `sh_2cf7a2cc4001gyZmbFprsvf324`); its completion was awaited before recording results.

## Notes

- F1 required two coordinated fixes: translating `NativeResultDetail.suite` (class name) against `WatchSuite { name, path }`, and narrowing `f` reruns to `state.failed_suites` via `WatchLoopAction.RunFailed`, matching upstream `loop.py` `RERUN_FAILED`.
- F6 required removing the dead `name == "-j" && explicit is .Some(_)` branch in addition to the `!arg.starts_with("-j=")` exclusion, because `split_long_option` strips `=` for short options before attached-`-jN` parsing; `-j=2`, `-j=xyz`, and `-j=0` now match Click's `'=...' is not a valid integer range.` message.
- Task-level commits: `717e264` (F1/F3/F4 Blood fixes), `10c569e` (F2/F5/F6 Blood fixes), `4159e56` (compat vectors, goldens, and native watch regression tests).

## Primary verification

Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
Exit code: 0
Result: `blood check` ok; `blood lint` advice-only; `blood test` `picked=500 executed=225 passed=500 failed=0 cached=275`; `blood build` ok; `manifest --check` total=487; `verify` 482; `compare-native-parser` 499; `compare-native-linter` 994; `compare-native-formatter` 490; `compare-native` 98; `compare-native-test-runner` 19; `compare-native-lifecycle` 37; `addon-assets --check` 11 files; unittest `Ran 336 tests ... OK (skipped=26)`; Godot unittest `Ran 336 tests ... OK (skipped=10)`; upstream/baseline diff clean. Checkpoint: `4159e56`.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- Exit: 0
- Result: `blood check` ok; `blood lint` advice-only; `blood test` 500 passed / 0 failed / 275 cached; build ok; `manifest --check` total=487; `verify` 482 mismatches=[]; `compare-native-parser` 499 mismatches=[]; `compare-native-linter` 994 mismatches=[]; `compare-native-formatter` 490 mismatches=[]; `compare-native` 98 mismatches=[]; `compare-native-test-runner` 19 mismatches=[]; `compare-native-lifecycle` 37 mismatches=[]; `addon-assets --check` ok (11 files); compat `unittest discover` 336 OK (skipped=26) and 336 OK with Godot 4.8 (skipped=10); upstream and pinned baseline diff clean.
- Checkpoint: 2b6541e
