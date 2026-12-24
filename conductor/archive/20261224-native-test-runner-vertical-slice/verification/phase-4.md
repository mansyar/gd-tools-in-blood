# Phase 4 Verification — Process Orchestration, Preflight, Suite Execution, and Interrupts

- **Track:** `20261224-native-test-runner-vertical-slice`
- **Phase:** 4 — `Process Orchestration, Preflight, Suite Execution, and Interrupts`
- **Date:** 2026-12-24
- **Branch:** `feat/20261224-native-test-runner-vertical-slice`
- **Base commit:** `1e8916c` (Phase 3 checkpoint)
- **Head commit:** `fb619ba`
- **Status:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Compile | `cd blood && blood check` | 0 | `ok: check` |
| Lint | `cd blood && blood lint` | 0 | advice-only output; zero `warning lint[...]` diagnostics (scanned the full log) |
| Tests | `cd blood && blood test` | 0 | `ok listed=0 picked=218 executed=86 passed=218 failed=0 skipped=0 refused=0 cached=132` |
| Phase gate (exact brief command) | `cd blood && blood check && blood lint && blood test` | 0 | all three layers pass in one foreground run — see Saved outputs below |
| Package tests | `cd blood && blood test gdtools` | 0 | `ok picked=151 passed=151 failed=0` (35 of them added by Phase 4) |
| Gated real-engine run | `cd blood && BLOOD_NO_VERDICT_CACHE=1 GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 blood test gdtools` | 0 | `executed=151 passed=151` — the import smoke really ran against Godot 4.8 |
| Negative gate | `cd blood && BLOOD_NO_VERDICT_CACHE=1 GODOT_BIN=/nonexistent/godot blood test "native import smoke against a real Godot"` | 1 | the smoke fails when the pinned engine is missing, proving it exercises spawn + import instead of silently skipping |

Saved outputs (harness-managed, outside the repository):

- `blood check && blood lint && blood test`: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2a51a08430010o457xs18cnV6m.out`
  (grep of that file for `: warning ` → no matches; only `advice lint[...]` lines remain)
- Earlier full-lint run that still carried warnings: `.../sh_2a51999b7001qi7Zim5jmwsOiK.out`

## Acceptance

| Requirement | Evidence |
| --- | --- |
| **FR-7** import/preflight spawn with capture, UTF-8 replacement, effective timeout | `native_import_project`, `native_run_preflight`, `process_run_captured` (`test_process.blood`). Tests: `native import runs headless with the project path and tolerates a nonzero exit`, `native import timeout reports an actionable message` (`"Godot import timed out after 1s; re-run with a larger --timeout (a first import may take longer)"`, zero exit status is *not* fatal), `native preflight timeout bounds the engine output`, `native process decodes invalid UTF-8 with replacement characters`. Import argv is pinned as `--path <root> --headless --import`; the preflight argv as `--headless --path <root> --script res://addons/gd-tools-test/gd_tools_test_preflight.gd --log-file <run_dir>/preflight.log` |
| **FR-8** preflight manifest, result keys, strict parse, status/exit consistency, suite merge | `native_manifest_json`, `native_run_preflight`, `native_decode_preflight_result`, `native_preflight_expected_exit_code`, `native_merge_preflight_suites`. Tests: `native preflight writes the manifest and validates an ok result` (writes `preflight.manifest.json` and sets `GD_TOOLS_NATIVE_PREFLIGHT_MANIFEST`/`_RESULT`), `native preflight argument vector and environment follow the protocol` (the five runner keys are removed), `native preflight rejects a missing result`, `native preflight rejects a result that is not JSON`, `native preflight rejects a document the protocol cannot read` (unsupported `protocol_version`), `native preflight rejects a status that disagrees with the exit code` (`"Native integration preflight status 'ok' disagrees with process exit code 2"`), `native preflight reports the engine's own error text` (`status: error` → exit 2), `native manifest serialisation round-trips through the protocol parser`, `native discovery metadata merges onto resolved suites` |
| **FR-9** per-suite manifest/env/argv, headless vs windowed, discovery order | `native_suite_env`, `native_suite_argv`, `native_suite_manifest`, `native_run_suites`, `native_suite_headless`. Tests: `native suite runs one process per suite in discovery order`, `native suite environment and argument vector follow the protocol` (`GD_TOOLS_NATIVE_MANIFEST/_RESULT/_EVENTS/_LOG/_SCREENSHOT/_RUN_ID`, `GD_TOOLS_SUITE_NAME`, `GD_TOOLS_WORKER_SLOT`; snapshot/strict keys cleared), `native suite runs windowed only when it asks for a window`, `native suite artifacts are named by index` (`suite-0000`…`suite-1234`) |
| **FR-10** process safety, synthetic errors with bounded diagnostics, infrastructure → exit 2 | `native_process_error`, `native_process_diagnostics`, `native_protocol_diagnostics`, `native_engine_diagnostics`, `native_timeout_text`/`native_preflight_timeout_text`, `native_bounded_output` (keeps the last 5000 characters, `[truncated N characters]` prefix). Tests: `native suite timeout reports a synthetic process error` (`<process>` result, `kind: process`), `native suite without a result reports an engine failure`, `native suite with an unreadable result reports a protocol failure`, `native suite status that disagrees with the exit code is a protocol failure`, `native bounded output keeps the tail of a stream`, plus the nine process-safety tests in `test_process_tests.blood` |
| **FR-16** exit codes `0/1/2/130` | `native_run_status_exit_code` (`passed` 0, `failed` 1, `error` 2, `cancelled` 1), `native_interrupt_exit_code` (130), `native_run_aggregate_status`. Tests: `native run status contract maps statuses to exit codes`, `native suite failure status is reported as a failing run` (exit 1 and forwarded message/attempts), `native run aggregates an error over a test failure` (exit 2), `native run stops dispatching suites when interrupted` (130) |
| **FR-17** SIGINT/SIGTERM kill the trees, stop dispatch, exit 130, no truncated artifacts | `process_run_captured` opens a `[Int, Term]` `std.sys.Signals` watcher, drains and closes it before stopping the child, then SIGTERMs the leader, waits a 200 ms grace and `IoChild.abort`s the group; `native_run_suites` raises `NativeInterruptError` (`"Test run interrupted. In-flight Godot processes were killed."`) and stops dispatching. Tests: `native run stops dispatching suites when interrupted` (only the first suite starts; no artifacts for the undispatched suite), `native process interrupt kills the child process tree`, `native process timeout kills the child process tree`, `native process escalates to SIGKILL when the child ignores SIGTERM` |
| **NFR-4** own group, group kill, reap, pipes closed, bounded output | `std.sys.SpawnOptions.piped()` sets `own_group`; `std.sys.IoChild.abort` SIGKILLs the group and reaps; the normal path closes pipes through `IoChild.close`; on the stop path each pipe gets one bounded 200 ms drain read so captured bytes are not lost. Tests: the four process-safety tests above (each asserts the recorded child pid is gone via `process_pid_alive`/`process_wait_pid_gone`), `native process drains large streams from both pipes` (200 KB per pipe), `native process captures streams separately and reports the exit code` |
| **NFR-5** robust failure handling, no panics/backtraces, correct exits, no partial files | Every failure path returns a shaped outcome instead of unwinding; manifests/results are written with `atomic_write_text`/`atomic_write_bytes` (parent directories created, neighbour temp file + replace), and per-suite files are unlinked before each run. Tests: the synthetic-error tests above, `native suite artifacts are named by index`, and the full workspace suite finishing `failed=0 skipped=0 refused=0` |

Phase 4 tests added (35): `test_process_tests.blood` (9), `test_preflight_tests.blood` (14), `test_orchestrator_tests.blood` (12).

## Evidence paths

- `blood/packages/gdtools/test_process.blood` — process runner (own group, pipes, UTF-8 replacement, timeout, group kill + reap, interrupt propagation, environment filtering, outcome helpers)
- `blood/packages/gdtools/test_process_tests.blood` — 9 process-safety tests driven by `#!/bin/sh` fixtures in a temp dir
- `blood/packages/gdtools/test_preflight.blood` — import + preflight orchestration, manifest/result serialisation, bounded diagnostics, suite-flag merge
- `blood/packages/gdtools/test_preflight_tests.blood` — 14 import/preflight tests plus the `GODOT_BIN`-gated real-engine smoke
- `blood/packages/gdtools/test_orchestrator.blood` — sequential one-process-per-suite execution, status/exit contract, synthetic process errors, aggregation, interrupt
- `blood/packages/gdtools/test_orchestrator_tests.blood` — 12 suite-execution tests
- Commits: `ddee36d` (P4.T1), `44b6637` (partial-output capture on stop), `f4a82b4` (P4.T2.1), `cb46c92` (P4.T2.2), `fb619ba` (lint warnings)
- Diff since the phase base: 6 files, +2701 lines, all inside the brief's `Touches` paths

## Deviations

- **No file outside `Touches` was modified.** `main.blood` needed no capability declaration: the existing workspace grant (`via: ["watch","walk"]`, `caps: [.Env, .Fs]`, `allow_ffi: true`) already satisfies `std.sys.Process`/`Env`/`Fs`/`Signals`.
- **Spawn failure and unwritable run directory are reported, not raised, inside the orchestrator.** `native_execute_suite` turns a spawn `IoError` (and a missing run directory) into a synthetic `<process>` result with `kind: engine`, so one broken suite cannot abort the whole run and the infrastructure status still maps to exit 2. Upstream raises for a missing run directory; the CLI-level decision is left to Phase 5.
- **Timeout and interrupt captures are best effort.** On the stop path each pipe receives a single bounded (200 ms) drain read before the group is SIGKILLed, mirroring upstream's "kill, then `communicate()` again". The guarantee is "no surviving process, no hang, bounded diagnostics" (NFR-4); the last bytes a dying engine writes are not guaranteed to be complete.
- **Programmatic interrupt propagation.** An interactive SIGINT/SIGTERM reaches `process_run_captured` through a `std.sys.Signals` watcher and produces `NativeInterruptError`/exit 130. Tests drive the same race with `kill -INT <parent pid>`; a programmatic interrupt API is not exposed by this phase (Phase 5 owns the CLI-level signal policy).
- **Lint follow-up commit.** `fb619ba` fixes two `warning lint[...]` diagnostics (`needless_clone` on a `str` literal and `conditional_assert` on the gated smoke test) introduced by the Phase 4 tests. No product behaviour changed.

## Notes

- Out of scope and deliberately not implemented (RM-9/10/11): parallel execution/batching, caching, artifact index, coverage, watch, changed, sharding, random order, snapshots, `--isolate`, `--strict-orphans`, `--compact`, `--durations`, `--exitfirst`. The orchestrator keeps the seams (suite env clears `GD_TOOLS_SNAPSHOT_CHECK/UPDATE` and `GD_TOOLS_STRICT_ORPHANS`; coverage flows through the manifest) without implementing the features.
- Faithful to the upstream oracle: preflight argv/env (`--headless --path --script --log-file`, five runner keys removed, two preflight keys set), import argv (`--path --headless --import`, nonzero exit tolerated), runner script `res://addons/gd-tools-test/gd_tools_test_runner.gd`, bipartite manifest (one suite per process), status/exit map `passed:0 failed:1 error:2 cancelled:1`, bounded-diagnostic tail truncation, the exact upstream timeout/missing-result/unparseable-result/status-mismatch messages, and aggregate precedence `error > failed > passed`.
- Lint workspace context: the repository already emits hundreds of `advice lint[needless_clone]`/`advice lint[unmarked_copy]` lines in pre-existing files; `blood lint` exits 0 as long as no `warning lint[...]` is produced, so advice-only output is acceptable (per the brief).
- Tests are hermetic: fake Godot is a `#!/bin/sh` script written into a `std.test.TempDir` (created and removed per test), no network, no Python, no writes into `compat/` or `gd-tools/`, and the only real-engine test is gated on `GODOT_BIN` and inert when it is unset.
- Real Godot used for the smoke check: `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` (`4.8.stable.official.6b1d9928d`, harmless `libfontconfig.so.1` stderr warning). It is not committed and no repository file references it.
- For Phase 5 (CLI wiring): the Phase 4 surface is `native_preflight_script()`, `native_runner_script()`, `PreflightError`/`preflight_error`, `NativePreflightOutcome`, `native_import_project`, `native_run_preflight`, `native_merge_preflight_suites`, `NativeRunContext`/`native_run_context`, `NativeSuiteOutcome`, `native_run_suites`, `native_run_status_exit_code`, `native_run_aggregate_status`, `native_interrupt_error`/`native_interrupt_message`/`native_interrupt_exit_code`, plus `NativeRunResult` for the reporting layer. Timeouts are whole seconds (`i64`); the human renderers, JSON envelope and exit-code policy remain Phase 5 work.

## Primary verification

- Phase guard over reported commits
  `ddee36d,44b6637,f4a82b4,cb46c92,fb619ba`: `ok: true`, clean
  working tree, no state/secret violations, no files outside `Touches`,
  `can_squash: true`, fallback range `ddee36d..fb619ba`.
- Primary reran the exact Phase 4 verification command on the reported head
  `fb619ba`: `cd blood && blood check && blood lint && blood test` — exit `0`;
  `ok: check`; lint advice-only with no `warning lint[...]` line;
  `picked=218 executed=85 passed=218 failed=0 skipped=0 refused=0 cached=133`.
  The executed count is 85 (not 86) because the `GODOT_BIN`-gated real-engine
  smoke skipped in the primary's run (the env var is intentionally unset for
  hermetic verification); the phase evidence records the gated run with
  `GODOT_BIN` set.
- Boundary check: `git diff --exit-code 1e8916c..HEAD -- compat gd-tools
  blood/packages/gdscript blood/packages/gdtoolkit
  blood/packages/runtimeprobes` produced no differences.
