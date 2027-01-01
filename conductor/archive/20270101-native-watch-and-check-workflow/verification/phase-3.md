# Phase 3 Verification — Watch event source, coalescer, loop, and TTY hotkeys

- Track: `20270101-native-watch-and-check-workflow` (RM-11 — Implement native watch mode and combined check workflow)
- Phase: 3 — Watch event source, coalescer, loop, and TTY hotkeys
- Date: 2027-01-01
- Branch: `feat/20270101-native-watch-and-check-workflow`
- Base commit: `c45fe63`
- Head commit: `4492ef5`
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static check | `cd blood && blood check` | 0 | `ok: check` |
| Lint | `cd blood && blood lint` | 0 | Advice-only findings (baseline + `needless_clone`/`unused_needs`); no `warning` or `error` findings |
| Blood unit tests | `cd blood && blood test` | 0 | `ok listed=0 picked=488 executed=223 passed=488 failed=0 skipped=0 refused=0 cached=265` (9 new watch-loop tests) |
| Native build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Compat unittest suite | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 268 tests ... OK (skipped=21)`, including 10 new additive watch-loop tests |
| Additive watch-loop file | `compat/.venv/bin/python -m unittest compat.tests.test_watch_loop_additive -v` | 0 | `Ran 10 tests ... OK` |
| Exact verification command | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | All layers passed synchronously (foreground, exit 0) |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-7 | Watch `.gd`, `.tscn`, `.tres`, root `project.godot` with `WATCH_EXCLUDES`; 0.1s poll ticks; atomic-save `moved` destination triggers a run; `deleted` ignored; callbacks never raise | `watch_events.blood` (`WATCH_POLL_TICK_MS = 100u64`, `watch_event_source_open`, `watch_infer_moves`, `watch_enqueue`, `watch_relative_posix`, `watch_source_next`, `watch_source_stop`), `watch_scope.blood` (`watch_excludes`, `is_watched_path`, `classify_event`); Blood test `"gdtools.watch event source infers atomic-save moves at destination and keeps deletes ignored"`; `test_blood_event_source_contract` | pass |
| FR-8 | `RunCoalescer` 0.5s debounce with pending/running/dirty-during-run/due-immediately; watch loop emits upstream notices and exits 0 | `watch_coalescer.blood` (`DEFAULT_DEBOUNCE_SECONDS = 0.5`, `run_coalescer_new/notify_change/should_run/start_run/finish_run`), `watch_loop.blood` (`watch_loop_begin/step/record_run/finish_change/end`, `watch_failed_suites`, `watch_run_line`); Blood tests `"gdtools.watch loop coalesces in-scope events and debounces until 0.5s"`, `"gdtools.watch loop emits upstream notices for global config, unmapped, and ignored changes"`, `"gdtools.watch_failed_suites prefers failing suites and falls back on overall failure"`; `test_coalescer_injectable_clock_semantics`, `test_events_coalesce_and_emit_upstream_notices` | pass |
| FR-9 | Keys hint, `a`/`f`/`r`/Enter/`q`, TTY-only activation, `CI=true` bypass, safe cbreak/raw-mode restore | `watch_keys.blood` (`WATCH_KEYS_HINT`, `WATCH_QUIT_MESSAGE`, `WATCH_NO_FAILED_MESSAGE`, `WatchCommand`, `dispatch_watch_key`, `watch_ci_bypass`, `watch_is_interactive`, `watch_terminal_setup`, `watch_terminal_restore`, `watch_read_key`); `watch_loop.blood` (`WATCH_TICK_SLEEP_MS = 50u64`); Blood tests `"gdtools.watch loop emits keys hint and initial run only in interactive mode"`, `"gdtools.watch loop hotkeys dispatch run all, failed, rerun, and clean quit"`; `test_deterministic_key_dispatch`, `test_ci_true_bypasses_interactive_detection`, `test_banner_hint_and_clean_q_exit`, `test_non_interactive_bypass_emits_no_hint`, `test_hotkey_f_reruns_failed_suites_then_reports_none` | pass |
| AC-6 | Scope honors suffixes/excludes; atomic-save `moved` triggers run; `deleted` ignored; bursts coalesce via 0.5s debounce; changes during a run produce one immediate follow-up run | Blood unit tests for event-source filtering, move inference, and coalescer debounce/mid-run dirty; upstream `watch_loop` oracle tests with scripted clock/events in `test_coalescer_injectable_clock_semantics` and `test_events_coalesce_and_emit_upstream_notices` | pass |
| AC-7 | Interactive hotkeys (`a`/`f`/`r`/Enter/`q`), keys hint, clean `Ctrl+C`/`q` exit 0; banner string is Phase 4 integration | Blood hotkey/hint/quit tests and `test_banner_hint_and_clean_q_exit`; `WATCH_QUIT_MESSAGE` and byte `0x03` → `"q"` in `watch_keys.blood`; `watch_loop_end` always returns `0u64`. Watch banner line is wired in Phase 4 (`watch_session.blood`) | pass for Phase 3 scope (banner wiring in Phase 4) |
| NFR-1 | Pure logic deterministic and injectable (clock, key source, event source, output sink) | `WatchLoopState` explicit state machine (`watch_loop_new/step/record_run/begin/finish_change/end/flush_output`) with injected `now`, `key`, `event`, `result`, and `output` lines; `ScriptedClock`, `ScriptedEventSource`, `ScriptedClock` in `test_watch_loop_additive.py` driving upstream oracle without a real terminal or watcher | pass |
| NFR-2 | Event-source callbacks never raise; terminal setup/restore and event-source failures degrade safely | `watch_enqueue` catches callback failures and returns `bool`, `watch_source_next` returns `Option.None` on batch errors, `watch_terminal_setup`/`restore`/`read_key` catch all terminal failures, `watch_loop_flush_output` ignores sink failures; CI/non-TTY bypass verified in `test_ci_true_bypasses_interactive_detection` and `test_non_interactive_bypass_emits_no_hint` | pass |

## Evidence paths

- `blood/packages/gdtools/watch_events.blood` — `WATCH_POLL_TICK_MS`, `FileEvent`, `watch_relative_posix`, `watch_kind_event_type`, `watch_enqueue`, `watch_infer_moves`, `WatchEventSource`, `watch_event_source_open`, `watch_source_next`, `watch_source_stop`
- `blood/packages/gdtools/watch_coalescer.blood` — `DEFAULT_DEBOUNCE_SECONDS`, `RunCoalescer`, `run_coalescer_new`, `run_coalescer_notify_change`, `run_coalescer_should_run`, `run_coalescer_start_run`, `run_coalescer_finish_run`
- `blood/packages/gdtools/watch_keys.blood` — `WATCH_KEYS_HINT`, `WATCH_QUIT_MESSAGE`, `WATCH_NO_FAILED_MESSAGE`, `WatchCommand`, `dispatch_watch_key`, `watch_ci_bypass`, `watch_stdin_is_tty`, `watch_is_interactive`, `watch_terminal_setup`, `watch_terminal_restore`, `watch_read_key`
- `blood/packages/gdtools/watch_loop.blood` — `WATCH_TICK_SLEEP_MS`, `WatchRunResult`, `WatchTestResult`, `WatchLoopAction`, `WatchLoopState`, `watch_loop_new`, `watch_loop_begin`, `watch_loop_record_run`, `watch_loop_step`, `watch_loop_finish_change`, `watch_loop_end`, `watch_loop_flush_output`, `watch_failed_suites`, `watch_run_line`
- `blood/packages/gdtools/watch_loop_tests.blood` — 9 Blood unit tests (event source/move inference, coalescer, failed suites, notices, interactive hint, hotkeys and clean quit)
- `compat/tests/test_watch_loop_additive.py` — 10 additive deterministic unittest cases against the pinned Python oracle and Blood source contracts

## Deviations

- `blood/packages/gdtools/package.blood` (outside Phase 3 `Touches`): added `Dep { name: "watch", source: .Blood, caps: [.Clock, .Env, .Fs], allow_ffi: true }` and `ffi: Ffi {}` so the native event source uses Blood's `pkg/watch` (spec A-1 capability) and `std.os.Libc` for TTY/poll operations. Minimal necessary change; no product or selection semantics were weakened.

## Notes

- Blood closures are second-class (inline only at call sites), so deterministic injectability uses an explicit `WatchLoopState` state machine with injected clock/key/event/result values and string output lines rather than stored callback fields. Phase 4 will drive live discovery/runner/stdio through the same state machine.
- `std.sys.Tty.raw_mode` disables ISIG on Linux, so byte `0x03` (Ctrl+C) is mapped to `"q"` in `watch_read_key`; all terminal setup/restore/read paths degrade to `None`/`false` on failure (NFR-2).
- All new functions are declared `priv fn` within `namespace gdtools` so Phase 4 can wire them into production without triggering `unwired_export` lint warnings; tests in the same package reach them directly.
- `blood lint` emits only `advice` findings (including `needless_clone` and `unused_needs` in new files) and exits 0. Native CLI watch comparison remains opt-in via `GDTOOLS_NATIVE_COMPARE=1` until the watch CLI is wired in Phase 4.

## Primary verification

Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m unittest discover -s compat/tests`
Exit code: 0
Result: `blood check` ok; `blood lint` advice-only (no errors); `blood test` `ok listed=0 picked=488 executed=223 passed=488 failed=0 skipped=0 refused=0 cached=265`; `blood build` ok; compat unittest `Ran 268 tests ... OK (skipped=21)`. Task commits: `bc96740` (P3.T1), `32c8ff0` (P3.T2), `ced7c27` (P3.T3), `4492ef5` (P3.T4). Squashed checkpoint: `6634787`.
