# Phase 5 Verification — Combined `check` staged pipeline and aggregate reporting

- Track: `20270101-native-watch-and-check-workflow` (RM-11)
- Phase: 5
- Date: 2027-01-01
- Branch: `feat/20270101-native-watch-and-check-workflow`
- Base commit: `c497d9f`
- Head commit: `d9523c1` (phase implementation and additive vectors; evidence recorded in the following commit)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | `ok: check` |
| Static | `cd blood && blood lint` | 0 | `advice lint` only; no `warning lint` |
| Unit | `cd blood && blood test` | 0 | `ok listed=0 picked=499 executed=225 passed=499 failed=0 skipped=0 refused=0 cached=274` |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Contract (pinned) | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked=98, mismatches=[], status=ok`; pinned `compat/goldens/contract/` baselines byte-stable |
| Contract + additive | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 301 tests in 482.537s — OK (skipped=23)` (includes 27 additive check vectors plus catalog checks, with native parity assertions enabled by default) |

Combined verification command (run exactly as specified in the phase brief):

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests
```

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-1 | Exit 0 when every executed stage passes, 1 on any stage failure, 2 on config/environment errors including all-skipped; exact skip reasons (`--skip-<name>`, `fail-fast`) | `check_command.blood::run_check_command`, `check_skipped_stage`, `check_error_stage`, `check_mark_fail_fast`, `check_finish`; `check_command_tests.blood`; additive goldens `all_skipped_text`, `config_error_no_project`, `fail_fast_format`, `format_and_lint_failure_text`, `all_pass_skip_test` | done |
| FR-2 | Exact option forwarding (`--jobs`/`--no-cache` to format and lint; `--coverage`/`--changed`/`--no-cache` to test), shared discovery, sequential failure handling | `parse_check_leaf_args`, `check_run_format_stage`, `check_run_lint_stage`, `check_run_test_stage`, `check_test_stage_run` in `test_command.blood`; `check_command_tests.blood::check leaf option parsing forwards every flag`; additive goldens `all_pass_no_cache_jobs`, `fail_fast_format_all_stages` | done |
| FR-3 | Envelope data keys, text summary/status lines, JSON, SARIF, GitHub Actions reports, pure stdout in machine-readable modes | `check_report.blood::{check_data_json, check_text_lines, check_warning_lines, check_sarif_report, check_github_actions_lines}` and `check_command.blood::{check_finish, check_emit}`; 4 report formats verified against pinned Python goldens (`format_failure_json`, `format_failure_sarif`, `format_failure_gh`, `format_and_lint_failure_text`, `all_pass_root_json_text`) | done |
| AC-1 | All four report formats match pinned upstream expectations with zero `compare-native` mismatches | `compat/fixtures/check/vectors.json` (27 vectors), `compat/goldens/check_additive/` (27 pinned Python goldens), `compat/tests/test_check_additive.py`, `compare-native` 98/98 | done |
| AC-2 | Blood unit tests and compat suite pass without regressions | `blood test` 499/499; `unittest discover` 301 tests OK (23 skipped); `phase-4` checkpoint `171dbb4` preserved | done |
| NFR-1 | Pure deterministic logic with injectable clock/key/event/output | `check_report.blood` pure report/data helpers unit-tested in `check_command_tests.blood`; fixed discovery order and deterministic stage ordering | done |
| NFR-6 | Output discipline: single JSON envelope on stdout in root `--json` mode, stage chatter to stderr | `check_emit` routes aggregate reports to stderr under root `--json`; `test_write_lines(..., to_stderr)` and `check_test_stage_run` suppress nested `"test"` envelope; goldens `format_failure_root_json`, `config_error_root_json`, `all_pass_root_json_text` | done |

## Evidence paths

- `blood/packages/gdtools/check_command.blood` — new staged `check` command: Click-compatible option parser, all-skipped/config errors, sequential format → lint → test execution, fail-fast and option forwarding, root `--json` envelope.
- `blood/packages/gdtools/check_report.blood` — new pure aggregate reporting helpers: envelope data JSON, text summary lines, warning capture, SARIF 2.1.0 report, GitHub Actions annotations, compact failure location parsing.
- `blood/packages/gdtools/check_command_tests.blood` — 9 Blood unit tests covering aggregate data keys/summary/text prefixes, all-skipped usage error, fail-fast, SARIF rules, GitHub Actions annotations, leaf option forwarding, Click validation wording, and compact failure locations.
- `blood/packages/gdtools/cli.blood` — added `check` line to `root_help_text()`.
- `blood/packages/gdtools/test_command.blood` — removed coverage-only check stub; added `CheckTestStageOutcome`/`check_test_stage_run`, `TestSetupOutcome.Failed.message`, and `to_stderr` routing on `test_write_lines`/`test_execute_core`.
- `compat/fixtures/check/vectors.json` — declarative fixtures and 27 additive check vectors.
- `compat/goldens/check_additive/` — 27 pinned-Python goldens covering all four report formats and all error/skip/failure paths.
- `compat/tests/test_check_additive.py` — catalog/golden validation and native parity harness (enabled by default; `GDTOOLS_UPDATE_CHECK_GOLDENS=1` regenerates goldens).

## Deviations

- `blood/packages/gdtools/cli.blood` and `blood/packages/gdtools/test_command.blood` are in `Touches`. `test_command.blood` changes were restricted to removing the prior coverage-only `check` stub and adding the check-oriented test-stage capture/output routing.
- `check_report.py` does not exist upstream; the aggregate report contract was derived from `gd-tools/src/gd_tools/commands/check.py` together with `output.py`, `sarif.py`, and `gh_annotations.py`.
- Additive vectors avoid requiring a live Godot binary (using `--skip-test`, fail-fast before test, or format/lint failures); pinned `compat/goldens/contract/` baselines were not modified.

## Notes

- Full `blood lint` output was saved to `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2cee6a6240010zwm84bPVzr08H.out` (4161 lines, `advice lint` only; exit 0).
- Task-level commits: `b439656` (implementation), `d9523c1` (unit tests and additive vectors), plus this evidence commit.

## Primary verification

Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests`
Exit code: 0
Result: `blood check` ok; `blood lint` advice-only; `blood test` `ok listed=0 picked=499 executed=225 passed=499 failed=0 skipped=0 refused=0 cached=274`; `blood build` ok; `compare-native` `checked=98, mismatches=[], status=ok`; compat unittest `Ran 301 tests in 605.655s — OK (skipped=7)` with `GODOT_BIN` set. Checkpoint: `4903fa4`.
