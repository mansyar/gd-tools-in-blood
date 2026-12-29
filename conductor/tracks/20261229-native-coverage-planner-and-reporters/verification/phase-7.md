# Phase 7 Verification — Playtest Runner & Clean/Help Parity

- **Track**: `20261229-native-coverage-planner-and-reporters`
- **Phase**: 7 — Playtest Runner & Clean/Help Parity
- **Date**: 2026-12-29
- **Branch**: `feat/20261229-native-coverage-planner-and-reporters`
- **Base commit**: `b7581a0`
- **Head commit**: `f7c59da`
- **Result**: **blocked**

## Primary verification

- **Exact command**:
  `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage`
- **Exit code**: `1`
- **Summary**: Blood `check`, `lint` (0 warnings, 3762 non-fatal advice), `test` (443 passed, 0 failed), `build`, and `compare-native-lifecycle` (37 checked, 0 mismatches) all pass. The final additive coverage suite runs 53 tests with 4 failures and 5 skips. All 4 failures are `coverage run` vectors (`run_no_scene_error`, `run_fake_godot_text`, `run_fake_godot_json_scene`, `run_fake_godot_min_omission_gate`) caused by pre-existing Phase 3 planner divergence plus Blood Host sorted directory listing, not by Phase 7 playtest logic. Two `coverage run` vectors (`run_missing_autoload`, `run_no_godot`) and all 22 Phase 6 additive vectors pass byte-for-byte.

## Commands table

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood check | `cd blood && blood check` | 0 | `ok: check` |
| Blood lint | `cd blood && blood lint` | 0 | 0 warnings, 3762 advice-tier findings (baseline level) |
| Blood test | `cd blood && blood test` | 0 | `executed=205 passed=443 failed=0 skipped=0 refused=0 cached=238` (includes 6 new playtest unit tests and root help/clean assertions) |
| Blood build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Native lifecycle comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked: 37, mismatches: [], status: "ok"` |
| Additive coverage comparator | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage` | 1 | `Ran 53 tests ... FAILED (failures=4, skipped=5)` — 4 `run_*` plan.json / summary parity failures |
| Primary verification (exact) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage` | 1 | All Blood and lifecycle layers pass; additive `coverage run` byte parity blocked by Phase 3 planner divergence |

## Acceptance-criteria table

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-8 / AC-8 / P7.T1.1 | `coverage run` resolves `--scene` or `run/main_scene` from `project.godot` and emits `[Error] No scene to playtest.` when absent | `blood/packages/gdtools/coverage_playtest.blood` (`playtest_read_main_scene`, `cov_cmd_run`, `playtest_collect_and_report`); `coverage_playtest_tests.blood` scene resolution test; additive `run_no_scene_error` stderr matches golden exactly (only regenerated `plan.json` differs) | pass (behaviour), blocked (golden byte parity) |
| FR-8 / AC-8 / P7.T1.2 | Propagate `GD_TOOLS_COVERAGE_PLAYTEST`, `GD_TOOLS_COVERAGE_PLAYTEST_INTERVAL`, `GD_TOOLS_COVERAGE_OUTPUT`; launch windowed Godot with `--timeout` auto-close | `playtest_child_env`, `playtest_interval_text` (`min(5.0, timeout/2)`), `cov_cmd_run` (`--path <root> <scene>`, `std.sys.timeout`, `cmd.env`, timeout warning); `coverage_playtest_tests.blood` env/interval tests; `run_fake_godot_text`, `run_fake_godot_json_scene` launch fake Godot successfully | pass |
| FR-8 / AC-8 / P7.T1.3 | Generate reports and apply `--min`/`--min-branch` gating after playtest exit | `playtest_collect_and_report`, `playtest_build_report`, `playtest_reconcile_omissions`, `playtest_omission_warning`, `playtest_omission_gate_message`, `playtest_gate_failed`, `generate_report`; `coverage_playtest_tests.blood` table and gating tests; `run_fake_godot_min_omission_gate` stderr matches golden exactly | pass (behaviour), blocked (golden byte parity) |
| FR-10 / AC-10 / P7.T2.1 | `clean --cache`/`--all` inventory `.gd-tools/coverage` consistently with upstream targets | `blood/packages/gdtools/clean.blood` already matches upstream `_target_paths` canonical order (`coverage` `.gd-tools/coverage`, `artifacts`, `baselines`, `cache` `.gd-tools/native`, `tool_cache` `.gd-tools/cache`, `snapshots`); `blood/packages/gdtools/cli_tests.blood` asserts coverage path/label and `compare-native-lifecycle` clean suite (37 checked) | pass |
| FR-10 / AC-10 / P7.T2.2 | Root `--help` advertises `coverage` and CLI help tests updated | `blood/packages/gdtools/cli.blood` root help lists `coverage`; `blood/packages/gdtools/coverage_command.blood` help lists `run` with `--scene`, `--timeout`, `--min`, `--min-branch`, `--report-format`; `cli_tests.blood` `"root help advertises coverage command and run subcommand"` and `coverage_command_tests.blood` run help assertions | pass |

## Evidence paths

- `blood/packages/gdtools/coverage_playtest.blood` (new — playtest runner, diagnostics, omission reconciliation, table, gating, report generation)
- `blood/packages/gdtools/coverage_playtest_tests.blood` (new — 6 Blood unit tests for scene/autoload/interval/env/table/omissions/gating)
- `blood/packages/gdtools/coverage_command.blood` (`run` dispatch and group/subcommand help)
- `blood/packages/gdtools/cli_tests.blood` (root help and clean coverage inventory assertions)
- `blood/packages/gdtools/coverage_command_tests.blood` (coverage group `run` help assertion)
- `compat/goldens/coverage_additive/run_*.json`, `compat/fixtures/coverage/vectors.json` (read-only pinned oracle vectors)
- `conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-3.md` (documents the earlier planner/discovery design decision)

## Deviations

- `blood/packages/gdtools/coverage_command_tests.blood` (outside Phase 7 Touches): 3-line update replacing the assertion that coverage group help excludes `run` with assertions that `run` and its `--scene`/`--timeout` options are advertised. Required by P7.T2.2 / AC-10.

## Blockers

- **Pre-existing Phase 3 planner parity + Host Fs ordering (design decision required).** Enabling `coverage run --help` turns on the additive harness `coverage_run` capability probe, which exposes `plan.json` regeneration divergence from the pinned upstream goldens (`40bb9842...`):
  1. Blood `std.sys.Fs.list` returns name-sorted entries (`no_cover.gd`, `player.gd`, `vendor/skip.gd`) whereas upstream `os.walk` uses raw directory creation order (`player.gd`, `no_cover.gd`, `vendor/skip.gd`); raw readdir requires `std.os.Libc`/`.Ffi`, unavailable in Host builds. `discovery_tests.blood` explicitly pins name-sorted production listing, so changing discovery would break Phase 3 contracts.
  2. `coverage_plan.blood::cst_bool_chain` assigns the left operand span to `and_right` (`[21,17,21,21]` vs upstream `[21,26,21,36]`), emits point ids 7/8/9 in a different order than upstream's CST traversal, and does not detect `inference_on_variant` `warning_ignores` on lines 14 and 21 of `player.gd`.
  Resolving this requires a Conductor decision (separate Phase 3 planner parity track / toolchain capability or golden normalization policy), not a Phase 7 playtest change.

## Notes

- All Phase 7 tasks are implemented and unit-verified: `blood check`, `blood lint`, `blood test`, `blood build`, and `compare-native-lifecycle` exit 0. `clean.blood` and `cli.blood` already matched upstream, so no production edits were needed there.
- `run_missing_autoload`, `run_no_godot`, and all non-run coverage additive vectors pass byte-for-byte; the 3 failing `run_fake_godot_*` vectors match golden stderr and exit codes and differ only in summary percentages/omitted-file names derived from the diverging regenerated `plan.json`; `run_no_scene_error` differs only in regenerated `plan.json`.
- Task commits: `1171224` (P7.T1), `f7c59da` (P7.T2).
