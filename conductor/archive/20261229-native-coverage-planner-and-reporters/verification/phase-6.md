# Phase 6 Verification — `gdtools coverage` Command Group & Diff/Patch

- Track: `20261229-native-coverage-planner-and-reporters`
- Phase: 6
- Date: 2026-12-29
- Branch: `feat/20261229-native-coverage-planner-and-reporters`
- Phase base: `abcdf70`
- Head commit: `9ca7ce6`
- Result: verified

## Summary

Delivered the native `gdtools coverage` CLI group with report, merge, show, save-baseline, diff, and `diff --patch` flows matching the upstream Python oracle byte-for-byte (stdout, stderr, exit codes, and written file bytes).

- **P6.T1**: Registered `coverage` in root CLI help and dispatch (`cli.blood`); implemented `coverage_command.blood` with Click-compatible option parsing, usage errors, `--help` for all five Phase 6 subcommands, and exact stdout/stderr/exit codes for `report` (repeatable `--report-format`, deprecated `--format` alias, `--html-open`, `--output-dir`), `merge` (`--output`), `show` (`--min`, `--min-branch`, `--compact`, Rich table/footer/panels), and `save-baseline`. Added `coverage_command_tests.blood` unit tests for parser, help, and usage formatting.
- **P6.T2**: Implemented `coverage_diff.blood` and `coverage_diff_tests.blood`: 2-space pretty baseline serialization, baseline load/validation, `res://` path-aligned diff computation with `_RATE_EPSILON = 1e-9`, Rich diff table and `--show-lines` detail, diff JSON, `--fail-on-regression`, git `merge-base`/`diff -U0` changed-line collection, patch coverage computation, patch Rich table/JSON/annotations/GitHub step summary, `--patch-fail-under`, `--patch-annotations`, and exact upstream incompatibility errors before config load. `coverage_command.blood` wires `diff` and `diff --patch`.

All Blood static, lint, unit, build, baseline comparator, and additive coverage comparator layers pass; the exact primary verification command exits 0. All 22 Phase 6 pinned additive coverage vectors pass byte-for-byte against the Python oracle; 11 skipped vectors belong to Phase 1 planner (`capability: none`, 5) and Phase 7 `coverage run` (`capability: coverage_run`, 6).

Task commits:
- `9994195` `feat(coverage): implement baseline diff and git patch coverage engine (P6.T2)`
- `9ca7ce6` `feat(coverage): register coverage command group and CLI flows (P6.T1)`

## Primary verification

Exact command:

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage
```

Exit code: `0`

Summary: every chained layer passed — `blood check` (`ok: check`), `blood lint` (non-fatal `advice lint[...]` only, zero warnings/errors in Phase 6 files), `blood test` (`ok listed=0 picked=435 executed=199 passed=435 failed=0 skipped=0 refused=0 cached=236`), build (`ok: built gdtools.main -> .blood/bin/gdtools`), `compare-native` (`{"checked": 98, "mismatches": [], "status": "ok"}`), and `GDTOOLS_NATIVE_COMPARE=1 unittest discover -s compat/tests -k coverage` (`Ran 53 tests ... OK (skipped=11)`; all 22 Phase 6 additive coverage vectors green, 0 mismatches).

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | `ok: check` |
| Static | `cd blood && blood lint` | 0 | Non-fatal `advice lint[...]` only; no warnings/errors |
| Unit | `cd blood && blood test` | 0 | `ok listed=0 picked=435 executed=199 passed=435 failed=0 skipped=0 refused=0 cached=236` |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Contract (baseline) | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "mismatches": [], "status": "ok"}` |
| Contract (additive) | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage` | 0 | `Ran 53 tests in 133.877s — OK (skipped=11)`; 22 Phase 6 additive coverage vectors pass |
| Detailed additive | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage -v` | 0 | Confirmed 11 skips are 5 `none` planner vectors and 6 `coverage_run` vectors (Phase 7) |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-6 / P6.T1.1 | Register `coverage` group in root CLI help and dispatch `report`, `merge`, `show`, `save-baseline` | `cli.blood` (`root_help_text`, `run_cli`), `coverage_command.blood` (`run_coverage_command`, `cov_help_text`); capability probes under `GDTOOLS_NATIVE_COMPARE=1` pass for all five Phase 6 subcommands | pass |
| FR-6 / P6.T1.2 / AC-6 | Match upstream option names, help/usage text, stdout/stderr, and exit codes | Pinned additive goldens `report_*` (11 vectors), `show_default`, `show_compact_thresholds`, `merge_two_files`, `save_baseline` all pass byte-for-byte; `coverage_command_tests.blood` asserts Click usage formatting | pass |
| FR-6 / P6.T1.3 | Blood unit tests for report/merge/show/baseline flows | `coverage_command_tests.blood` (4 tests covering `cov_parse_args`, parser errors, help text, usage errors); `blood test` passes 435/435 | pass |
| FR-7 / P6.T2.1 / AC-7 | Compare current coverage with saved baseline (`--base`, `--show-lines`, `--report-format`, `--fail-on-regression`) | `coverage_diff.blood` (`cov_save_baseline`, `cov_load_baseline`, `cov_compute_diff`, `cov_build_diff_table`, `cov_build_diff_detail`, `cov_build_diff_json`); goldens `diff_text`, `diff_text_show_lines`, `diff_json_fail_on_regression`, `diff_missing_base` pass | pass |
| FR-7 / P6.T2.2 / AC-7 | Compute git merge-base/diff changed lines for `--patch`, enforce `--patch-fail-under` and `--patch-annotations` | `coverage_diff.blood` (`cov_collect_changed_lines`, `cov_compute_patch_coverage`, `cov_patch_verdict`, `cov_patch_caption`, `cov_build_patch_table`, `cov_build_patch_json`, `cov_build_patch_annotations`, `cov_build_patch_summary`), `coverage_command.blood` (`cov_diff_patch`); `coverage_diff_tests.blood` unit tests | pass |
| FR-7 / P6.T2.3 / AC-7 | Emit exact upstream incompatibility errors and handle detached HEAD/merge-base failure | `cov_cmd_diff` pre-config checks (`--patch-fail-under requires --patch.`, `--patch-annotations requires --patch.`, `--show-lines is not compatible with --patch.`); goldens for all three incompatibility vectors pass; `cov_git_metadata`/`cov_collect_changed_lines` handle detached HEAD and merge-base failure | pass |
| NFR-2 / AC-6 / AC-7 | All configured verification layers pass | Exact primary verification command exits 0; 98/98 baseline contract vectors and 22/22 Phase 6 additive coverage vectors green | pass |

## Evidence Paths

- `blood/packages/gdtools/cli.blood` (`coverage` in `root_help_text` and `run_cli` dispatch)
- `blood/packages/gdtools/coverage_command.blood` (`run_coverage_command`, option parsing, usage/help, `report`/`merge`/`show`/`save-baseline`/`diff`/`diff --patch`)
- `blood/packages/gdtools/coverage_command_tests.blood` (parser, help, and Click usage unit tests)
- `blood/packages/gdtools/coverage_diff.blood` (baseline save/load, diff/patch computation and renderers, git helpers)
- `blood/packages/gdtools/coverage_diff_tests.blood` (pretty-JSON, table/panel, diff, patch, and path normalization unit tests)
- `compat/goldens/coverage_additive/*.json` and `compat/fixtures/coverage/vectors.json` (read-only pinned additive oracle vectors)
- Full primary verification output (exit 0): `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c22ff5aa001W3yYIW85GLmSw8.out`
- Detailed additive unittest output (exit 0): `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage -v`

## Deviations

- None. All changes stayed within the Phase 6 `Touches` set (`blood/packages/gdtools/{cli,coverage_command,coverage_command_tests,coverage_diff,coverage_diff_tests}.blood`); no upstream, oracle, pinned golden, or Conductor state files were modified.

## Notes

- Upstream Python reference lives under `gd-tools/src/gd_tools/` rather than the brief's `gd-tools/gdtools/` paths; all ported behaviour was validated against the pinned Python oracle through `compat/`.
- `coverage run` and full root CLI help parity remain scheduled for Phase 7 (P7.T2); the 11 skipped additive vectors are gated on `none` planner and `coverage_run` capability probes.
- `cov_render_table` and `cov_render_panel` reproduce Rich `box.HEAVY_HEAD` tables and `COLUMNS`-wide panels; `str.len()` in Blood returns UTF-8 byte length, so unit tests assert exact Unicode strings rather than visual-width byte counts.
- Task-level changes are committed in `9994195` and `9ca7ce6`; this evidence file is committed separately.
