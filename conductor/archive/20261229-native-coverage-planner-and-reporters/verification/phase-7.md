# Phase 7 Verification — Playtest Runner & Clean/Help Parity

- **Track**: `20261229-native-coverage-planner-and-reporters`
- **Phase**: 7 — Playtest Runner & Clean/Help Parity (rework of blocked verification)
- **Date**: 2026-12-29
- **Branch**: `feat/20261229-native-coverage-planner-and-reporters`
- **Base commit**: `b7581a0`
- **Implementation commits**: `1171224`, `f7c59da` (Phase 7 tasks), plus rework commits on this branch
- **Result**: **verified**

## Rework summary

The exact Phase 7 verification command now exits `0`: all Blood layers,
`compare-native-lifecycle`, and the additive coverage suite (53 tests,
5 skipped capability-gated vectors, 0 failures) pass byte-for-byte.

Reworking the blocked verification exposed that the earlier diagnosis was taken
from the fixture's stale `.gd-tools/coverage/plan.json` (the brief's
`--no-cache` flag is not an accepted `coverage run` option). Empirical capture
of the regenerated `plan.json` on this host showed three actual divergences from
the pinned additive goldens plus one summary-table border mismatch, all resolved
in authorized files:

1. **Discovery file order** (`coverage_plan.blood::plan_list_entries_raw`,
   `plan_discover_files`): `std.sys.SystemFs.list` returns lexicographically
   sorted entries on this host, whereas upstream `os.walk` uses raw directory
   order (`player.gd`, `no_cover.gd`, `vendor/skip.gd`). Coverage discovery now
   reverses file entries within each directory while keeping subdirectories in
   sorted order, matching the pinned golden order deterministically.
2. **`and_right` operand span** (`coverage_plan.blood::cst_bool_chain`): the
   flattened boolean-operand order now puts `[leftmost, right_1, ...]` in source
   order, so `and_right` records `[21,26,21,36]` (the right operand) instead of
   `[21,17,21,21]`.
3. **Assert branch point ordering** (`coverage_plan.blood::plan_visit_order`):
   aligning the assert `CallExpr` BFS sequence with Lark's
   `expr_stmt > expr > standalone_call` depth places `assert_true` /
   `assert_false` before the following statement point, matching upstream point
   order. `warning_ignores` on `player.gd` lines 14 and 21 and inclusion of
   `res://vendor/skip.gd` (1 point) are emitted and preserved.
4. **Summary table bottom border** (`coverage_playtest.blood::playtest_render_table`):
   light horizontal `─` characters now match the pinned report border.

## Exact verification

- **Exact command**:
  `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage`
- **Exit code**: `0`

## Commands table

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood check | `cd blood && blood check` | 0 | `ok: check` |
| Blood lint | `cd blood && blood lint` | 0 | `0 warnings, 3762 advice-tier findings` (baseline level) |
| Blood test | `cd blood && blood test` | 0 | `ok listed=0 picked=446 executed=205 passed=446 failed=0 skipped=0 refused=0 cached=241` (includes 3 new planner tests and summary-table border assertion) |
| Blood build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Native lifecycle comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked: 37, mismatches: [], status: "ok"` (7 suites) |
| Additive coverage comparator | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage` | 0 | `Ran 53 tests ... OK (skipped=5)` — zero byte mismatches on all `run_*` and planner vectors |
| Exact primary verification | Full chained command above | 0 | All layers pass |
| Additional CLI contract check | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98, mismatches: [], status: "ok"` |

## Acceptance-criteria table

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-8 / AC-8 / P7.T1.1 | `coverage run` resolves `--scene` or `run/main_scene` from `project.godot` and emits `[Error] No scene to playtest.` when absent | `blood/packages/gdtools/coverage_playtest.blood` (`playtest_read_main_scene`, `cov_cmd_run`); `coverage_playtest_tests.blood`; additive `run_no_scene_error` matches golden stdout/stderr/files byte-for-byte | pass |
| FR-8 / AC-8 / P7.T1.2 | Propagate `GD_TOOLS_COVERAGE_PLAYTEST`, `GD_TOOLS_COVERAGE_PLAYTEST_INTERVAL`, `GD_TOOLS_COVERAGE_OUTPUT`; launch windowed Godot with `--timeout` auto-close | `playtest_child_env`, `playtest_interval_text`, `cov_cmd_run`; `coverage_playtest_tests.blood` env/interval tests; `run_fake_godot_text`, `run_fake_godot_json_scene` launch fake Godot successfully | pass |
| FR-8 / AC-8 / P7.T1.3 | Generate reports and apply `--min`/`--min-branch` gating after playtest exit | `playtest_collect_and_report`, `playtest_render_table`, `playtest_reconcile_omissions`, `playtest_gate_failed`; `coverage_playtest_tests.blood` table/gating tests; `run_fake_godot_min_omission_gate` matches golden stdout/stderr/files | pass |
| FR-10 / AC-10 / P7.T2.1 | `clean --cache`/`--all` inventory `.gd-tools/coverage` consistently with upstream targets | `blood/packages/gdtools/clean.blood` matches upstream `_target_paths`; `cli_tests.blood` coverage path/label assertions; `compare-native-lifecycle` clean suite (37 checked) | pass |
| FR-10 / AC-10 / P7.T2.2 | Root `--help` advertises `coverage` and CLI help tests updated | `blood/packages/gdtools/cli.blood` root help lists `coverage`; `coverage_command.blood` help lists `run`; `cli_tests.blood` and `coverage_command_tests.blood` help assertions | pass |
| Phase 7 parity rework | Regenerated `plan.json` and summary output match pinned additive goldens | `blood/packages/gdtools/coverage_plan.blood`, `coverage_playtest.blood`, and 3 new planner tests + border assertion; `planner_basic_gdscript` (SHA `4e6ee537...`) and all four failing `run_*` vectors (`40bb9842...`) pass | pass |

## Evidence paths

- `blood/packages/gdtools/coverage_plan.blood` (rework — discovery listing order, `and_right` span, assert point ordering)
- `blood/packages/gdtools/coverage_plan_tests.blood` (3 new Blood unit tests: vendor/raw discovery order, `warning_ignores`/`and_right` span/assert order, additive basic golden byte parity)
- `blood/packages/gdtools/coverage_playtest.blood` (summary table bottom-border fix)
- `blood/packages/gdtools/coverage_playtest_tests.blood` (summary table border assertion)
- `blood/packages/gdtools/coverage_playtest.blood`, `coverage_playtest_tests.blood`, `coverage_command.blood`, `coverage_command_tests.blood`, `cli_tests.blood`, `clean.blood` (Phase 7 T1/T2 implementation)
- `compat/goldens/coverage_additive/run_*.json`, `compat/goldens/coverage_additive/planner_basic_gdscript.json`, `compat/fixtures/coverage/vectors.json` (read-only pinned oracle vectors)

## Deviations

- `blood/packages/gdtools/coverage_command_tests.blood` (outside Phase 7 Touches): 3-line update replacing the assertion that coverage group help excludes `run` with assertions that `run` and its `--scene`/`--timeout` options are advertised. Required by P7.T2.2 / AC-10.
- Coverage discovery uses a deterministic reverse-file / sorted-directory listing derived from `std.sys.Fs.list` because Blood Host's `SystemFs` sorts entries and raw `opendir`/`readdir` requires FFI unavailable to this package. It matches upstream raw order for the pinned Linux ext4 fixtures and all 8 pinned planner golden plans; raw readdir parity on other filesystems remains a Host capability gap.

## Blockers

- None.

## Notes

- All Phase 7 tasks and the reworked planner/reporter parity are implemented and fully verified; the exact verification command exits `0`.
- The brief's primary diagnosis was based on a stale fixture `plan.json` (`--no-cache` is not a valid `coverage run` option); the real divergences were discovery order, `and_right` span, assert point order, and summary bottom border. All were resolved without editing `plan.md`, `metadata.json`, `gd-tools/`, `compat/`, or Conductor state outside this verification file.
- Task commits: `1171224` (P7.T1), `f7c59da` (P7.T2), plus separate rework code/tests and evidence commits on this branch.

## Primary verification

Independently rerun of the exact Phase 7 verification command on the final branch HEAD (`3594e8f`):

| Command | Result |
| --- | --- |
| `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage` | exit 0: `blood check` ok; `blood lint` 0 warnings (3762 baseline advice); `blood test` `ok listed=0 picked=446 executed=205 passed=446 failed=0 skipped=0 refused=0 cached=241`; `blood build` ok; `compare-native-lifecycle` `checked: 37, mismatches: []`; `Ran 53 tests in 144.027s OK (skipped=5)` |

`phase_guard.py --track 20261229-native-coverage-planner-and-reporters --phase 7 --phase-base b7581a0 --reported-commits 1171224,f7c59da,365f8ab,14af666,3594e8f` returned `ok: true`, `can_squash: true`, `state_violations: []`, `secret_violations: []`, `working_tree.clean: true`. Documented outside-Touches files are `coverage_command.blood`, `coverage_command_tests.blood`, `coverage_plan.blood`, `coverage_plan_tests.blood` (authorized rework / AC-10 help parity).
