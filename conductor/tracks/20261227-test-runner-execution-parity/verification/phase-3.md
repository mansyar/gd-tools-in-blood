# Phase 3 Verification — Parallel Workers, Batching & Output Modes

- Track: `20261227-test-runner-execution-parity` (RM-9a)
- Phase: `3` — Parallel Workers, Batching & Output Modes
- Date: 2026-12-28
- Branch: `feat/20261227-test-runner-execution-parity`
- Base commit: `54e8cf1`
- Head commit: `f1ab970`
- Result: **verified**

## Commands

| Command | Result | Notes |
| --- | --- | --- |
| `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | PASS (exit 0) | `ok: check`; `blood lint` clean of `warning`/`error` (workspace-wide `advice` only); `ok listed=0 picked=341 executed=140 passed=341 failed=0 skipped=0 refused=0 cached=201`; `ok: built gdtools.main -> .blood/bin/gdtools`; comparator `checked: 20`, `mismatches: []`, `status: ok`; `Ran 152 tests`, `OK (skipped=1)` with real Godot 4.8 |
| `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests` | PASS (exit 0) | `Ran 152 tests`, `OK (skipped=16)`; all 20 baseline and all 38 additive vectors match the Python oracle with zero mismatches |
| `cd blood && blood check && blood test` (`verify_phase`) | PASS (exit 0) | Covered by first row |

## Acceptance criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-2 — `max(1, min(cpu_count, ceil(suite_count / 12)))` default, `--parallel` cap, consecutive ≤ 12 batch-eligible chunks, singletons, `--isolate=suite` | PASS | `native_default_worker_count`, `native_plan_batches` in `blood/packages/gdtools/test_orchestrator.blood`; `native_suite_batch_eligible` in `test_protocol.blood`; additive vectors `--parallel`, `--isolate=suite`; AC-2 oracle-sizing unit tests `"native worker count matches oracle sizing for AC-2 suite counts"` and `"native batch planning matches oracle chunks and slots for AC-2 suite counts"` in `blood/packages/gdtools/test_orchestrator_tests.blood:573,588` (added in review-fix phase R1, F3) |
| FR-3 / NFR-2 — bounded concurrent Godot dispatch (pure Blood), worker env, retry, `--exitfirst`, timeouts and process-group cleanup | PASS | `native_dispatch_wave` (`std.tasks.for_n_bounded`), `native_execute_work_item_parallel`, `native_suite_env`, `process_run_captured_parallel`; real-Godot interrupt test exits 130 with no surviving children |
| FR-5 / FR-6 — deterministic merge, `--durations`, `--compact`, fail-fast warning | PASS | `native_merge_outcomes`, `native_render_table`, `native_durations_lines`, `native_human_result_lines`, `test_fail_fast_warning`; 38/38 additive vectors byte-exact |
| FR-7 / FR-9 — fail-fast and additive vectors green with 20 baseline vectors byte-stable | PASS | `GDTOOLS_NATIVE_COMPARE=1` unittest run; `compare-native-test-runner` 20 checked / 0 mismatches |
| NFR-1 — pure Blood implementation | PASS | No Python helpers added; only Blood `needs`/`provide` capabilities used |

## Evidence paths

- `blood/packages/gdtools/test_orchestrator.blood`
- `blood/packages/gdtools/test_process.blood`
- `blood/packages/gdtools/test_command.blood`
- `blood/packages/gdtools/test_results.blood`
- `blood/packages/gdtools/test_results_tests.blood`
- `compat/tests/test_native_test_runner_integration.py`

## Deviations

| File | Reason |
| --- | --- |
| `compat/tests/test_native_test_runner_integration.py` | Two Phase 2-era assertions encoded pre-Phase-3 serial/plain-table behaviour and contradict oracle semantics: (1) `test_human_output_without_json_is_printed_on_stdout` expected plain `Total  Passed ...` header; updated to the oracle's Rich header `┃ Total ┃ Passed ┃ Failed ┃ Skipped ┃ Duration ┃`. (2) `test_interrupt_during_execution_exits_130_and_kills_the_engine` polled `/proc` for `GD_TOOLS_SUITE_NAME=SlowSuite`, which upstream pops for batch processes; added `--isolate=suite` so the interrupt test targets singleton workers while still verifying exit 130 and child cleanup. |

## Notes

- Task-level commits: `dcb1db6` (P3.T1/P3.T2 core — sizing, batching, concurrent capture/dispatch, retry, fail-fast), `7aec1b6` (P3.T2 wiring — execution options and local `std.tasks.Tasks.Deterministic` layer), `f1ab970` (P3.T3 — deterministic merge reporting, oracle-exact Rich tables, `--durations`/`--compact`, compat test alignment).
- `std.sys.Env` and `std.sys.Signals` are not shareable in Blood 0.0.19, so inherited env is read once per wave and threaded into parallel tasks; `process_run_captured_parallel` omits the signal watcher, with interrupt checks at wave boundaries.
- Phase 4 handles caches (`--no-cache`, preflight/import caches); Phase 5 handles docs sync and final full verification.

## Primary verification

`phase_guard.py --track 20261227-test-runner-execution-parity --phase 3
--reported-commits dcb1db6,7aec1b6,f1ab970,ab94e38` returned `ok: true`
(clean tree, no state/secret violations, `can_squash: true`, 4 reported
commits). `outside_touches` listed `blood/packages/gdtools/test_command.blood`
(already part of the Phase 2 contract and required to wire Phase 3 execution
options) and `compat/tests/test_native_test_runner_integration.py` (documented
deviation: minimal alignment of two Phase 2-era assertions with oracle
semantics). Both are accepted as necessary consequences of Phase 3.

Primary agent re-ran the exact compound Verification command synchronously:

| Layer | Command | Exit | Result |
| --- | --- | --- | --- |
| static + unit + build + comparator + live Godot | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `ok: check`; lint advice only; 341 passed, 0 failed; `ok: built gdtools.main`; comparator 20 checked / 0 mismatches; `Ran 152 tests`, `OK (skipped=1)` in 604.5s |
| verify_phase | `cd blood && blood check && blood test` | 0 | covered by first row |

Result: pass. Working tree clean; 4 task commits squashed into one phase commit.
