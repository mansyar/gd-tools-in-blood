# Phase R1 Verification: Review Fixes (F1–F7)

- Track: `20261228-test-runner-selection-ordering-artifacts`
- Phase: `R1`
- Date: 2026-12-28
- Branch: `feat/20261228-test-runner-selection-ordering-artifacts`
- Base commit: `d3ff740` (review round 1 BLOCK)
- Head commit: `67e2cf2` (`b4c8127` R1.T1 F1–F4/F6 code + unit tests; `67e2cf2` R1.T2 F5/F7 docs + integrated evidence)
- Result: **verified**

## Exact verification command

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_test_runner_additive_vectors.py' -k test_compare_native_runner_all_vectors && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle ':!compat/src/gdtools_oracle/test_runner_baselines.py'
```

- Exit code: `0`
- Raw output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2bd1fa1f4001fyGDAAotXzZMK0.out`

### Layer results

| Layer | Result |
| --- | --- |
| `blood check` | `ok: check` |
| `blood lint` | exit 0 (advice-only; zero warnings) |
| `blood test` | `ok listed=0 picked=375 executed=157 passed=375 failed=0 skipped=0 refused=0 cached=218` (4 new unit tests) |
| `blood build gdtools.main -o .blood/bin/gdtools` | `ok: built gdtools.main -> .blood/bin/gdtools` |
| `gdtools_oracle manifest --check` | `status: ok`; 487 files (107 `gd-tools`, 380 `upstream-gdtoolkit-4.8.0`) |
| `gdtools_oracle verify` | `checked: 482`, `mismatches: []`, `status: ok` |
| `gdtools_oracle compare-native --binary ...` | `checked: 98`, `mismatches: []`, `status: ok` |
| `gdtools_oracle compare-native-test-runner --binary ...` | `checked: 19`, `mismatches: []`, `status: ok` |
| `gdtools_oracle compare-native-linter --probe ... --binary ...` | `checked: 994`, `mismatches: []`, `status: ok` |
| `gdtools_oracle compare-native-formatter --probe ... --binary ...` | `checked: 490`, `mismatches: []`, `status: ok` |
| `gdtools_oracle compare-native-lifecycle --binary ...` | `checked: 37`, `mismatches: []`, `status: ok` |
| `gdtools_oracle addon-assets --check` | `status: ok`; 11 pinned `.gd` files byte-exact |
| `GDTOOLS_NATIVE_COMPARE=1 ... test_compare_native_runner_all_vectors` | `Ran 1 test in 15.495s — OK` (19 pinned + 72 additive vectors, 0 mismatches; failed 11/72 on base `d3ff740`) |
| `GODOT_BIN=... unittest discover -s compat/tests` | `Ran 159 tests in 726.813s — OK (skipped=1)` |
| `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle ':!compat/src/gdtools_oracle/test_runner_baselines.py'` | exit 0 (empty diff) |

## F1–F7 resolution summary

- **F1 (High)** — `test_execute` in `test_command.blood` now passes `settings.clone().parallel`, `settings.clone().strict_orphans`, and `settings.clone().durations` from `resolve_effective_settings` into `native_execution_options` / `test_human_lines`. Added `"RM-9b config-only effective settings feed execution defaults"` in `test_command_tests.blood` (config-only `parallel`, `strict_orphans`, `durations` plus CLI override precedence); all config/additive oracle vectors pass.
- **F2 (High)** — `test_validation_failure` now routes `CommandError` through `test_usage_failure(root_json, command_error_entry("test", 2), 2, message.clone())`, preserving the upstream stderr message while emitting `data: {}` in root `--json` mode. `test_usage_failure` takes an explicit `stderr_message` so parse-time Click messages remain exact; `test_gut_runtime_failure` is used only for `--runtime gut` migration errors (`test_cli_runtime_failure`). Declarative flag-validation errors in `test_flag_stage_failure` emit the generic `CommandError` envelope with `data: {}` (matching upstream `ctx.exit(2)`).
- **F3 (High)** — `TestCommandOptions` gained `watch: bool`; `parse_test_leaf_args` recognizes `--watch` for PRE_CONFIG evaluation (rejecting `--watch=...` with `BadOptionUsage`), and `test_unknown_option_outcome` emits exact `No such option '--watch'.` when `--watch` appears without `--shard`. `test_flag_state_from_options` wires `watch: options.watch`. Baseline `--watch --changed` still reports `--watch` first. Added parser and PRE_CONFIG unit tests in `test_options_tests.blood` and `test_validation_tests.blood`; other deferred RM-10/RM-11 flags are unchanged.
- **F4 (High)** — `test_results.blood` adds `native_snapshot_detail_counts`, `native_snapshot_entry_names`, and `native_snapshot_summary_lines`; `native_human_result_lines` takes `project_root` and `filtered`, aggregates written/updated/matched/failed counters from executed details, scans `<project_root>/.gd-tools/snapshots` for obsolete `.snap` paths (suppressed when `filtered`), and emits `Snapshots: ...` and `Obsolete snapshots (not touched by this run):` after `Run artifacts:`. Added `"human output renders snapshot counters and obsolete snapshots after artifacts"` in `test_results_tests.blood`; updated all 6 existing call sites.
- **F5 (Medium)** — `verification/integrated.md` now truthfully records that the Phase 5 `GDTOOLS_NATIVE_COMPARE=1 ... compare-native-test-runner` command ran only 19 pinned vectors (the comparator ignores the env var), adds the actual opt-in additive unittest command to the R1 verification chain, and corrects all acceptance-criteria and note claims; the R1 chain executes all 72 additive vectors with 0 mismatches.
- **F6 (Low)** — Updated stale header comments in `test_command.blood` (CLI > `[test]` config > default effective settings; published artifact index at `<project_root>/.gd-tools/artifacts/<run_id>`) and `test_orchestrator.blood` (`GD_TOOLS_STRICT_ORPHANS` set by `--strict-orphans` or `[test]` config).
- **F7 (Low)** — `docs/cli-contract.md` and `docs/native-test-runner.md` now document the actual opt-in additive unittest invocation instead of claiming `GDTOOLS_NATIVE_COMPARE=1 ... compare-native-test-runner` runs additive vectors.

## Deviations

- None outside `Touches`. F5 required editing `verification/integrated.md` (explicitly listed in `Touches`).

## Blockers

- None; the exact verification chain ran verbatim without permission denial.

## Notes

- Evidence file left uncommitted for the primary's Conductor state commit; task-level changes committed in `b4c8127` and `67e2cf2`.
- Red proof on base `d3ff740`: `.conductor/evidence/phase-1-rm9b-red-comparator.json` (`11 additive mismatches`), cleared by R1 fixes.

## Primary verification

- Independently re-ran the exact Phase R1 verification chain verbatim on head `67e2cf2`: **exit 0**.
- `blood check`: `ok: check`; `blood lint`: advice-only (exit 0); `blood test`: `ok listed=0 picked=375 executed=157 passed=375 failed=0 skipped=0 refused=0 cached=218`; `blood build gdtools.main -o .blood/bin/gdtools`: ok.
- `gdtools_oracle manifest --check`: 487 files ok; `verify`: 482 checked / 0 mismatches; `compare-native`: 98 / 0; `compare-native-test-runner`: 19 / 0; `compare-native-linter --probe blood/.blood/bin/lintprobe`: 994 / 0; `compare-native-formatter --probe blood/.blood/bin/formatprobe`: 490 / 0; `compare-native-lifecycle`: 37 / 0; `addon-assets --check`: 11 pinned `.gd` files ok.
- `GDTOOLS_NATIVE_COMPARE=1 ... test_compare_native_runner_all_vectors`: `Ran 1 test in 17.628s — OK` (19 pinned + 72 additive vectors, 0 mismatches).
- `GODOT_BIN=... unittest discover -s compat/tests`: `Ran 159 tests in 722.348s — OK (skipped=1)`.
- `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle ':!compat/src/gdtools_oracle/test_runner_baselines.py'`: empty (exit 0).
- Deterministic guard reported `outside_touches: []`, `squash_guard.can_squash: true`, and one expected `state_violations` entry for `verification/integrated.md` (explicitly included in Phase R1 Touches for F5).
- Raw output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2bd2e37d60016znUOhTI9ENseo.out`.
