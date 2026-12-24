# Phase 5 verification — Integrate `gdtools test` CLI, Reporting, and End-to-End Verification

- Track: `20261224-native-test-runner-vertical-slice`
- Phase: 5 (`Integrate gdtools test CLI, Reporting, and End-to-End Verification`)
- Date: 2026-12-24
- Branch: `feat/20261224-native-test-runner-vertical-slice`
- Base: `046d862` (phase 4 completion commit)
- Head: `b1c00ae`
- Commits: `589eced`, `7f1e503`, `651bd21`, `50890bd`, `8a83f3c`, `601fe6e`, `017eb1c`, `b1c00ae`

Tasks covered: P5.T1.1, P5.T1.2 (product wiring), P5.T2.1 (fake-Godot vectors + oracle
comparison), P5.T2.2 (`GODOT_BIN`-gated real-engine integration tests), P5.T2.3 (this
evidence).

## Commands

The phase verification command was run synchronously in the foreground twice: once for the
original phase work (head `601fe6e`) and once after the Phase 5 rework. The results below are
the rework run on head `b1c00ae` — exactly as written in the brief (the eleven layers in one
shell invocation, overall exit code 0):

| # | Command | Exit | Result |
|---|---------|------|--------|
| 1 | `cd blood && blood check` | 0 | `ok: check` |
| 2 | `cd blood && blood lint` | 0 | advice-only output; `grep "warning lint"` over the full log: 0 matches |
| 3 | `cd blood && blood test` | 0 | `ok listed=0 picked=224 executed=87 passed=224 failed=0 skipped=0 refused=0 cached=137` |
| 4 | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| 5 | `cd blood && .blood/bin/gdtools --smoke` | 0 | `gdtools-dev-smoke-ok` |
| 6 | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `status ok`, `total 481`, `written 0` (regenerated goldens identical to the committed ones) |
| 7 | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked 481`, `mismatches []` |
| 8 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 108 tests in 373.477s — OK` (includes the 13 real-engine tests) |
| 9 | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked 98`, `mismatches []` |
| 10 | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked 20`, `mismatches []` |
| 11 | `git diff --exit-code -- compat/goldens` | 0 | no output (regenerated test-runner golden is committed and stable) |

Supporting focused runs during the phase (same revision as the final layer set, before the
harness fix commit `601fe6e`/after it as noted):

| Command | Exit | Result |
|---------|------|--------|
| `... test_native_test_runner_integration.py -v` (before the harness fix) | 1 | `Ran 13 tests in 109.985s` — 11 failures, all "engine process tree outlived the run" false positives plus the temporary debug probe |
| `... -p test_native_test_runner_integration.py -k per_test_timeout -v` (after `601fe6e`) | 0 | `Ran 1 test in 8.653s — OK` |
| `... -p test_native_test_runner_integration.py -k interrupt -v` (after `b1c00ae`) | 0 | `Ran 1 test in 12.562s — OK` — the new real-engine interrupt test, run standalone before the chain |
| `... -p test_native_test_runner_integration.py -v` (after `b1c00ae`) | 0 | `Ran 13 tests in 101.511s — OK` (interrupt test repeated) |

Raw command output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2a53b32f7001rsJyYGQe0l2ULg.out`
(full chain, 2188 lines) and `.../sh_2a53367ea001AiPzMHmi3yFZWy.out` (lint flood). Godot
prints `libfontconfig.so.1: cannot open shared object file` and the root/superuser warning
on stderr in headless mode while exiting 0; this is host noise, not a test failure.

## Acceptance coverage

| Requirement | Where it is verified in Phase 5 |
|-------------|--------------------------------|
| FR-1/FR-2 — shared CLI contract (registration, root flags, option rules, `--runtime gut`, config `test.runtime = "gut"`) | `blood/packages/gdtools/cli.blood` root help lists `test` and dispatches it; `test_options_tests.blood`, `test_validation_tests.blood`, `test_command_tests.blood`; oracle vectors `cli_test_error_gut_runtime_flag`, `cli_test_error_gut_runtime_config`, plus every `cli_test_*` vector running through the root `--json` envelope |
| FR-3/FR-4/FR-5 — test inputs, discovery, selectors/tags, no-suite error | Phase 2 `test_discovery_tests.blood` + oracle vectors `cli_test_suite_filter`, `cli_test_tag_filter_no_match`, `cli_test_error_no_suites`; real-engine `test_tag_filter_runs_only_matching_suites_in_engine_order`, `test_suite_and_parameterized_test_selectors_narrow_the_run`, `test_skip_status_is_reported_as_skipped_not_failed` |
| FR-6 — Godot resolution and version gate | Phase 2 `godot_tests.blood`; oracle vectors `cli_test_error_unsupported_godot` (4.4.9 rejected), `cli_test_error_godot_exit` (probe failure → `Godot unknown`); every real-engine test resolves and gates the pinned 4.8 binary |
| FR-7 — project import | `test_command.blood` import step; oracle vector `cli_test_error_import_failure` (`Godot import timed out after 1s; …`); real-engine tests import the copied fixture project |
| FR-8/FR-9/FR-10 — protocol v4 manifest, preflight, per-suite execution, status/exit consistency | Phase 4 `test_preflight_tests.blood`/`test_orchestrator_tests.blood`; oracle vectors `cli_test_error_preflight`, `cli_test_error_suite_status`; real-engine `test_default_run_reports_failures_and_writes_the_default_junit`, `test_per_test_timeout_fails_the_run_and_leaves_no_engine_processes` |
| FR-11 — timeouts/retries/flaky and status mapping | `test_results_tests.blood` (flaky panel), oracle vector `cli_test_json_skip_flaky_junit`; real-engine `test_retry_flaky_test_passes_and_is_reported_as_flaky`, `test_skip_status_is_reported_as_skipped_not_failed`, `test_lifecycle_hooks_run_in_order_around_the_test` |
| FR-12/FR-13 — generated addon constants and `test`-time auto-sync | Phase 3 `test_addon_tests.blood`; oracle vector `cli_test_deploys_native_addon` (`verify_addon`, byte-compared `.gd` assets); real-engine `test_addon_sync_deploys_byte_identical_assets` |
| FR-14/FR-15/NFR-2/NFR-3 — JUnit + envelope/payload contract | Phase 3 JUnit goldens `compat/goldens/test_runner/junit/{pass_fail_skip_flaky,with_artifact_index}.xml`; every vector's `expected_files` byte comparison; real-engine JUnit assertions in the default/explicit-path tests |
| FR-16/FR-17/NFR-5 — exit map, `--no-exit-code`, interrupts | `test_command_tests.blood` exit-code map incl. 130; oracle vectors `cli_test_no_exit_code_failure`, `cli_test_error_*` (all exit 2); real-engine `test_no_exit_code_reports_a_failure_without_failing_the_process`, `test_missing_engine_binary_is_an_infrastructure_error`, and `test_interrupt_during_execution_exits_130_and_kills_the_engine` (real SIGINT → exit 130, `interrupted` status, no truncated JSON/JUnit) |
| FR-18 — deferred flags/fields | `test_options_tests.blood` (undeclared RM-9/10/11 options rejected) and the five authored oracle vectors `cli_test_flag_{base,watch,shard,parallel,compact}_unknown`, each asserting exit 2, `data == {}`, `errors[0]["code"] == "NoSuchOption"`; deferred config fields remain accepted-and-inert (phase 2 `config_tests.blood`) |
| FR-19/NFR-1/NFR-6/NFR-8 — docs surface, no Python in product code, recorded gates | `compat/src/gdtools_oracle/test_runner_baselines.py` vectors + committed goldens; `compat/tests/test_native_test_runner_integration.py` runs only against a temp copy of `compat/fixtures/native_test_project/` with a locally supplied Godot 4.8; this table |
| AC-5 — real Godot 4.8 end-to-end fixture | `compat/tests/test_native_test_runner_integration.py` (13 tests) covers addon sync, import, preflight and sequential execution with passing/failing/skipped, retry/flaky, parameterized selector, tag and suite filters, per-test timeout, lifecycle order, JUnit/JSON outputs, missing-engine exit 2, and the real-signal interrupt test `test_interrupt_during_execution_exits_130_and_kills_the_engine` (SIGINT during suite execution → exit 130, `interrupted` envelope, no JUnit report, no surviving engine process) |
| AC-1/AC-2/AC-3/AC-4/AC-6/AC-7/AC-8/AC-9 | mapped row by row above; AC-9 is the deferred-flag/docs/no-Python row |
| NFR-4 — process safety | `test_per_test_timeout_fails_the_run_and_leaves_no_engine_processes` (per-test timeout kills the whole tree) and `test_interrupt_during_execution_exits_130_and_kills_the_engine` (SIGINT kills the in-flight suite); both assert no surviving engine process, matched by resolved `/proc/<pid>/exe` |

## Intentional divergences recorded in the oracle

All are encoded as data in `compat/goldens/test_runner/baseline.json` (`divergence` /
authored `native_expected`) and asserted by `compat/tests/test_test_runner_baseline.py`:

1. **Artifact index (RM-9).** Upstream publishes an artifact index; the vertical slice never
   does. Native output keeps `artifact_index_path: null`, prints no `Run artifacts:` line,
   and the JUnit report omits the `artifact_index` `<properties>` element.
2. **Deferred flags (RM-9/RM-10/RM-11).** `--compact`, `--base`, `--watch`, `--changed`,
   `--shard`, `--parallel` are undeclared options rejected with `No such option '--x'.` /
   `NoSuchOption` / exit 2, instead of upstream's dedicated validators.
3. **Human presentation.** The formatter reproduces upstream wording byte-for-byte in the
   compared vectors, but the table is suppressed under `--json` and the `[OK] ` prefix is
   produced by the formatter rather than a Rich `print_success` helper.
4. **`init`.** The port has no `init` command, so the upstream addon-deployment vector became
   `cli_test_deploys_native_addon` (`gdtools --json test` with `verify_addon`).

## Deviations

| File | Reason |
|------|--------|
| `blood/packages/gdtools/test_protocol.blood` | Integer protocol fields now accept integral floats (`4.0`, `1.0`): the real addon echoes our manifest through Godot's JSON parser, which represents every number as a float. Non-integral numbers are still rejected. Matches the oracle's lax pydantic integer coercion. |
| `blood/packages/gdtools/test_preflight.blood` | `native_preflight_error_code()` is now `NativePreflightError` (was `GdToolsError`) so the envelope reports the oracle's concrete exception class name; import failures keep `GdToolsError` via `test_infrastructure_code()`. |
| `blood/packages/gdtools/test_results.blood`, `test_results_tests.blood` | Human report aligned with the oracle: flaky panel, table suppressed in JSON mode, `[OK] ` prefix, empty message/stream sections omitted, optional `json_mode` parameter. |
| `blood/packages/gdtools/main.blood`, `cli.blood` | Needs/capability clauses extended (`Clock`, `Env`, `Fs`, `Process`, `Signals`, `Stdio`) and `test` registered in help/dispatch — both files are inside `Touches`. |
| `compat/tests/test_native_test_runner_integration.py` | The harness stages the upstream coverage addon (`addons/gd-tools-coverage/{coverage.gd,coverage_core.gd}`) from the pinned snapshot into the temp copy, because the pinned `gd_tools_test_runner.gd` chain `preload`s `res://addons/gd-tools-coverage/coverage_core.gd` and upstream only deploys it through `gdtools init`. The port's `test` syncs the native test addon only (FR-13). Flagged for the primary: without the coverage addon the pinned runner cannot compile, so a real user project that never ran `init` would see a suite-level engine error. |
| `compat/tests/test_native_test_runner_integration.py` | Engine-process check now compares resolved `/proc/<pid>/exe` instead of substring-matching the command line, which also matched the verification shell itself (it carries `GODOT_BIN=<binary>` as text). |
| `compat/src/gdtools_oracle/test_runner_baselines.py`, `compat/tests/test_test_runner_baseline.py`, `compat/goldens/test_runner/baseline.json` | Vector set reconciled with the delivered surface: `cli_test_json_fail_compact` → `cli_test_json_fail` (no `--compact`), `cli_init_deploys_native_addon` → `cli_test_deploys_native_addon`, added `cli_test_error_suite_status` and five deferred-flag vectors, added the divergence projection and the authored native expectations; golden regenerated by the oracle. No `compat/goldens/contract/**` change was needed (its root-help vectors are `human`-strictness). |
| `conductor/tracks/…/verification/phase-5.md` | This evidence file, left uncommitted per the brief. |

## Notes for the primary

- **Commits.** `589eced` (protocol tolerance + report alignment), `7f1e503` (root CLI
  registration + `test_command.blood` pipeline + unit tests), `651bd21` (oracle vectors +
  goldens), `50890bd` (real-engine integration tests), `8a83f3c` (last-use clone lint fix),
  `601fe6e` (engine-process harness fix), `017eb1c` (last `--test` wins), `b1c00ae`
  (real-engine interrupt test). No amend, no push.
- **`--test` repeatability.** The pinned oracle declares `--test` as a single, non-multiple
  option, so repeating it keeps the **last** value. The port now matches that (it previously
  applied the first) and `test_command_tests.blood` pins repeated `--test` = last wins.
- **Interrupts.** `test_interrupt_during_execution_exits_130_and_kills_the_engine` covers the
  real-signal path end to end: it writes a temporary slow suite (`test_slow` sleeping 15 s)
  into the temp copy, runs `gdtools --json test --test-timeout 60` so the interrupt and not the
  timeout ends the run, waits deterministically for the engine child carrying
  `GD_TOOLS_SUITE_NAME=SlowSuite` in `/proc/<pid>/environ`, sends SIGINT to the CLI, and
  asserts exit 130, an `interrupted` envelope, no JUnit report and no surviving engine process.
  `test_command_tests.blood` still pins the exit-130 mapping and interrupt message at unit
  level.
- **Timeouts.** `--timeout` (process) and `--test-timeout` (per test) are covered by the
  import-timeout vector, `test_validation_tests.blood`, and the real-engine
  per-test-timeout test.
- **Coverage addon.** See the deviation above — the pinned runner preloads the coverage
  addon, which no command in the port deploys. This is a product-scope question (out of
  Phase 5's Touches) rather than a phase-5 defect.

## Primary verification

- Phase guard over reported commits
  `589eced,7f1e503,651bd21,50890bd,8a83f3c,601fe6e,017eb1c,b1c00ae`:
  `ok: true`, clean working tree, no state/secret violations,
  `can_squash: true`, fallback range `589eced..b1c00ae`.
- Boundary: the only `outside_touches` entry is
  `compat/goldens/test_runner/baseline.json`, which the phase brief explicitly
  allowed to be regenerated through the oracle after vector reconciliation; it
  is an accepted boundary exception, recorded here rather than widening the
  plan `Touches`.
- Primary reran the full Phase 5 verification chain on the reported head
  `b1c00ae`, exit `0`:
  - `cd blood && blood check && blood lint && blood test` → `ok: check`;
    lint advice-only with zero `warning lint[...]`;
    `picked=224 executed=87 passed=224 failed=0 skipped=0 refused=0`.
  - `blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` → ok.
  - `gdtools_oracle generate` → `{"status": "ok", "total": 481, "written": 0}`.
  - `gdtools_oracle verify` → `{"checked": 481, "mismatches": [], "status": "ok"}`.
  - `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 python -m
    unittest discover -s compat/tests` → `Ran 108 tests in 384.110s — OK`.
  - `gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` →
    `checked: 98, mismatches: [], status: ok`.
  - `gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` →
    `checked: 20, mismatches: [], status: ok`.
  - `git diff --exit-code -- compat/goldens` → clean.
- The rework items were confirmed: real-signal interrupt E2E
  (`test_interrupt_during_execution_exits_130_and_kills_the_engine`) exists and
  passes, and `--test` is last-wins with a unit test.
- Follow-up recorded separately: the pinned runner's coverage-addon `preload`
  is a product-scope gap for a later roadmap item (out of this track's scope).
