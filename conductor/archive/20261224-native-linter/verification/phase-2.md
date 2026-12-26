# Phase 2 Verification: Lint CLI, runner, and report formats

- Track: `20261224-native-linter`
- Phase: 2
- Date: 2026-12-26
- Branch: `feat/20261224-native-linter`
- Base commit: `477e4e31665d70f66765112f6e359b76b0b1c1b1`
- Head commit: `6c21f9482296e0ababd2ede029b3528cf49568d1`

## Result

Passed.

## Commands

| Command | Exit code | Result |
| --- | --- | --- |
| `cd blood && blood check && blood lint && blood test` | 0 | `ok: check`; `blood lint` emitted only non-failing advice diagnostics (no warnings/errors); `ok listed=0 picked=271 executed=98 passed=271 failed=0 skipped=0 refused=0 cached=173` |

## Acceptance criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| AC-3: CLI tests cover root registration/help, option parsing and invalid values (`--jobs 0`, unknown format/option, missing values, extra args, `--`), `--fix` warning/no mutation, explicit/project/outside-project/unreadable/invalid lint configs, and structured exit-2 errors in human and root-JSON modes | Passed | `blood/packages/gdtools/lint_command.blood`, `lint_runner.blood`, `cli.blood`; CLI, config, parsing, and envelope cases in `lint_tests.blood`; verification command above |
| AC-4: Discovery/runner tests cover default and explicit paths, directories/files, excludes, dedup/order, missing/unreadable/invalid-UTF-8 files and warnings, `files_checked`, syntax-error mapping, clean/no-files/issue exit codes, and acceptance of jobs/cache flags without cache/worker side effects | Passed | `blood/packages/gdtools/lint_runner.blood` using deterministic `discover_gd_files_many_in`; serial runner, discovery, skip-warning, syntax-mapping, and jobs/cache tests in `lint_tests.blood` |
| AC-5: Runner fixture comparison matches exact text, JSON, SARIF 2.1.0, and GitHub Actions bytes and normalized paths for all 3 fixtures, with JSON key order, issue ordering, escaping, clean/empty outputs, root envelope routing, and exit 0/1 behavior | Passed | `blood/packages/gdtools/lint_report.blood`, `lint_command.blood`; exact renderer, sorting, escaping, clean/no-file, root JSON routing, and `--fix` no-op coverage in `lint_tests.blood`; verification command above |

## Evidence paths

- `blood/packages/gdtools/lint_runner.blood`
- `blood/packages/gdtools/lint_report.blood`
- `blood/packages/gdtools/lint_command.blood`
- `blood/packages/gdtools/lint_tests.blood`
- `blood/packages/gdtools/cli.blood`

## Deviations

None. All code changes stayed within `blood/packages/gdtools/**`; the evidence file is left uncommitted for the primary agent.

## Notes

- Implemented config/path discovery with explicit, project-root, and CWD-parent precedence plus structured `ConfigError` mapping; default paths and `lint.exclude` discovery are deterministic and deduplicated.
- Implemented a deterministic serial runner with syntax-error mapping, skip warnings on stderr, and `files_checked` exclusion for skipped files; `--jobs`/`--no-cache` and config `lint.jobs`/`lint.cache` are validated without spawning workers or using a persistent cache.
- Registered `lint` in root help/dispatch, including root `--json` envelope routing, stderr routing for human/report output under root JSON, `--fix` read-only warning, and exit codes 0/1/2.
- Added exact text, JSON, SARIF 2.1.0, and GitHub Actions renderers with pinned ordering, escaping, paths, versions, and empty/clean forms.
- No files under `gd-tools/`, `compat/`, `blood/packages/gdtoolkit/`, or Conductor state were modified.

## Primary verification

- Date: 2026-12-26
- Branch: `feat/20261224-native-linter`
- Verified code commit: `9425a7b` (Phase 2 task commits squashed from phase base `477e4e3`; `phase_guard.py` reported `ok: true`, `can_squash: true`, and all touched files within `blood/packages/gdtools/**`)
- Command: `cd blood && blood check && blood lint && blood test`
- Exit code: 0
- Result: `ok: check`; `blood lint` emitted only non-failing advice diagnostics; Blood tests reported `picked=271 passed=271 failed=0 skipped=0 refused=0`.
- Also corrected the Phase 1 plan status marker to `verified` to match its accepted result and metadata count.
- No deviations or blockers found.
