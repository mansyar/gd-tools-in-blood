# Phase 4 Verification — Watch session and test-runner integration

- Track: `20270101-native-watch-and-check-workflow` (RM-11)
- Phase: 4
- Date: 2027-01-01
- Branch: `feat/20270101-native-watch-and-check-workflow`
- Base commit: `6d23132`
- Head commit: `88bc038` (phase implementation; evidence recorded in the following commit)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | `ok: check` |
| Static | `cd blood && blood lint` | 0 | `advice lint` only; no `warning lint` |
| Unit | `cd blood && blood test` | 0 | `ok listed=0 picked=490 executed=223 passed=490 failed=0 skipped=0 refused=0 cached=267` |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Contract (pinned) | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked=19, mismatches=[], status=ok`; frozen `--base`/`--watch` `NoSuchOption` vectors remain byte-stable |
| Contract + live Godot | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 272 tests in 592.535s — OK (skipped=7)` (includes 4 additive watch-session checks with `GDTOOLS_NATIVE_COMPARE=1`) |

Combined verification command (run exactly as specified in the phase brief):

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests
```

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-5 | Exact git change notices and exit-2 errors | `test_command.blood::test_narrow_changed_suites`, `test_empty_changed_notice`, `changes.blood`; unit tests in `test_command_tests.blood::changed notices and verbose details match upstream wording`; pinned `compare-native-test-runner` `cli_test_flag_base_unknown` | done |
| FR-6 | Transitive selection, global-config and unmapped-runtime full-suite fallback | `test_narrow_changed_suites` wiring `collect_changed_files`, `classify_changed_paths`, `build_dependency_graph`, `select_for_changes`, plus `No suite mapped for '...'; running full suite.`; `blood test` and additive `changed` vectors | done |
| FR-10 | `run_watch_mode` dispatching from `test` after config/flag/env validation, Godot startup gate, watched-file re-resolution each snapshot, one session seed, exact `suite_paths` narrowing, clean exit 0 | `watch_session.blood`, `run_test_pipeline`, `test_deferred_option_rejection`, `watch_json_payload`; `compat/tests/test_watch_session_additive.py` goldens (`watch_banner_and_clean_exit`, `session_seed_and_flag_forwarding`, `watch_status_mapping`, `startup_godot_validation`) | done |
| AC-4 | Selection/shard notices and exit codes preserved | `blood test` (490 passed), `compare-native-test-runner` (19 vectors, zero mismatches) | done |
| AC-5 | Changed-file selection notices (no changes, count, ignored, unmapped) | `test_command_tests.blood`, `compat/goldens/changed_additive/`, live Godot compat suite | done |
| AC-8 | Execution flags forwarded, per-run failure tolerance, SIGINT/`q` exit 0 | `watch_options_for_run`, `test_execute_core` capture, persistent `std.sys.SignalWatcher`; live native subprocess test `test_native_watch_banner_run_and_clean_exit` exits 0 on SIGINT after `Run 1: passed (2 tests)` | done |
| NFR-5 | No regressions across Blood tests, pinned oracle vectors, live Godot compat | Full verification command pass: 490/490 Blood tests, 19/19 pinned vectors, 272 Python tests OK (7 skipped) | done |

## Evidence paths

- `blood/packages/gdtools/watch_session.blood` — new `run_watch_mode` session orchestration and pure helpers.
- `blood/packages/gdtools/test_command.blood` — `--changed` narrowing, `suite_paths` intersection, run capture, watch dispatch, pinned `NoSuchOption` preservation.
- `blood/packages/gdtools/test_command_tests.blood` — 2 new unit tests for change notices and watch selection/status/payload contract.
- `compat/fixtures/watch_session/` — additive fixture project and vector catalog.
- `compat/goldens/watch_session_additive/` — 4 goldens derived from pinned upstream `gd_tools.watch.session.run_watch_mode`.
- `compat/tests/test_watch_session_additive.py` — 4 additive checks: catalog/goldens, banner and keys hint, native banner/run/SIGINT clean exit, native JSON payload and validation.

## Deviations

- `blood/packages/gdtools/cli.blood`, `blood/packages/gdtools/main.blood`, `blood/packages/gdtools/format_tests.blood`: `std.os.Libc` is an extern service and cannot be supplied by a nested `provide`; the TTY/poll capabilities required by interactive watch mode had to be propagated through `needs` on `run_cli` and `main` and added to the one in-process `run_cli` test's `provide` list. Minimal two-line changes per file.
- `test_orchestrator.blood` is listed in `Touches` but required no edits: `test_execute_core` reuses its existing native execution helpers unchanged.
- Live watch loop uses `watch_session_snapshot` (watched-file stat signatures via `resolve_watched_files` + `std.sys.Fs.lstat`) instead of the linear `WatchEventSource` during a loop, because holding the linear event source across iterations trips Blood's use-after-move rule. This still re-resolves watched files on every snapshot and feeds `watch_loop` via `watch_snapshot_events`.
- The two frozen `test_runner/baseline.json` vectors (`cli_test_flag_base_unknown`, `cli_test_flag_watch_unknown`) require `NoSuchOption` for `--base` without `--changed` and for `--watch --changed`. `test_deferred_option_rejection` preserves those exact messages for those combinations only; the declarative `test_validation.blood` rules handle all other invalid combinations.

## Notes

- `GDTOOLS_NATIVE_COMPARE=1` is set on the pinned comparator as required by the phase contract; the new additive watch-session native assertions are opt-in via the same env var.
- `blood lint` emits pre-existing `advice lint` lines (no `warning lint`), so exit code is 0.
- The verification command exceeded the 600 s foreground shell timeout by a few seconds and was auto-moved to background; it finished with exit 0 and is reported here in full.

## Primary verification

Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests`
Exit code: 0
Result: `blood check` ok; `blood lint` advice-only (stdout redirected to `/tmp/opencode/phase4-lint.log` in independent run, no errors); `blood test` `ok listed=0 picked=490 executed=223 passed=490 failed=0 skipped=0 refused=0 cached=267`; `blood build` ok; `compare-native-test-runner` `checked=19, mismatches=[]` with `GDTOOLS_NATIVE_COMPARE=1`; compat unittest `Ran 272 tests ... OK (skipped=7)`. Squashed checkpoint: `171dbb4`.
