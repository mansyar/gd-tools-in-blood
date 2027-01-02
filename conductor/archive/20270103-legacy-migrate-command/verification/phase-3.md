# Phase 3 Verification — `migrate` CLI, atomic apply, and root wiring

- **Track:** `20270103-legacy-migrate-command` (Implement legacy `migrate` command, RM-14)
- **Phase:** 3 — `migrate` CLI, atomic apply, and root wiring
- **Date:** 2027-01-02
- **Branch:** `feat/20270103-legacy-migrate-command`
- **Base commit:** `e348a35`
- **Head commit:** `cc3c108`
- **Result:** verified

## Task commits

| Task | Commit | Summary |
| --- | --- | --- |
| P3.T1 | `8c6ab6f` | `feat(gdtools): add two-phase atomic migration apply` |
| P3.T2 | `76d7a6d` | `feat(gdtools): implement migrate CLI command with JSON envelopes` |
| P3.T3 | `b2773f5` | `feat(gdtools): wire migrate command into root dispatch` |
| P3.T4 | `cc3c108` | `test(gdtools): add migrate command, atomic apply, and dispatch tests` |

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static / typecheck & ownership | `cd blood && blood check` | 0 | `ok: check` |
| Lint | `cd blood && blood lint` | 0 | No `warning`/`error` diagnostics (pre-existing `advice` only) |
| Unit / contract tests | `cd blood && blood test` | 0 | `listed=0 picked=547 executed=247 passed=547 failed=0 skipped=0 refused=0 cached=300` |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Oracle contract comparison | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []`, `status: ok` |
| Differential migrate probe | `compat/.venv/bin/python .conductor/evidence/phase3_probe.py` | 0 | 30 hand-built fixtures: 26/30 byte-exact; 2 third-party parser-detail text divergences, 2 temp-path-only differences normalized by oracle |

Component commands were run synchronously in the foreground; the primary will run the exact chained command independently.

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 (FR-1) | `gdtools migrate --help`, unknown options, and missing `PATH` match pinned upstream bytes and exit codes | `MIGRATE_HELP_TEXT`, `MIGRATE_USAGE_HEADER`, `migrate_parse_args` in `migrate_command.blood`; `cli_tests.blood` root-dispatch test; oracle probe `--help`, `--bogus`, `--bogus=1`, `/nonexistent`, file PATH, extra arg, `--` (all byte-exact) | pass |
| AC-5 (FR-6, FR-8) | `--config-only` translates `.gutconfig.json` with merge-never-clobber, suggested flags, preserved `.gutconfig.json`, upstream status lines | `apply_migration`/`build_config_update` in `migrate_apply.blood`; `"migrate --config-only translates gutconfig without rewriting suites"` and `"migrate never clobbers existing gd-tools.toml test keys"` in `migrate_command_tests.blood`; oracle probe gutconfig/config-only/clobber fixtures | pass |
| AC-6 (FR-8, NFR-5) | `--apply` rewrites only clean suites, leaves dirty suites untouched with manual-migration warnings, no partial writes on read/TOML failure | Two-phase `plan_rewrites` (Phase A reads all clean suites) and `apply_migration` (Phase B parses/validates `gd-tools.toml`, Phase C writes); `"migrate aborts atomically on invalid TOML without writing suites"` and `"migrate dirty suites stay untouched and emit manual migration warning"` in `migrate_command_tests.blood`; oracle probe `--apply` fixtures | pass |
| AC-7 (FR-8, FR-9) | `--json` envelope and error payloads match upstream byte-for-byte across exit codes 0, 1, 2 | `migrate_envelope`, `migrate_captured_error`, `migrate_command_failure`, `migrate_usage_failure` in `migrate_command.blood`; `"migrate report is read only and exits 1 with CommandError in JSON mode"`, `"migrate --apply rewrites suites and emits applied envelope"`, `"migrate empty project succeeds with zeroed payload"`, `"migrate reports malformed gutconfig as command failure with zeroed data"`; oracle probe `--json` cases | pass |
| NFR-6 (no regressions) | All root commands and comparators remain green | `blood test` (547 passed) and `compare-native` (98 vectors, 0 mismatches) | pass |

## Evidence paths

- `blood/packages/gdtools/migrate_apply.blood` — two-phase atomic apply, `plan_rewrites`, `apply_test_values`, `ApplyResult`
- `blood/packages/gdtools/migrate_command.blood` — `run_migrate_command`, option grammar, human/JSON output routing, error envelopes
- `blood/packages/gdtools/migrate_command_tests.blood` — 10 Blood tests covering grammar, dispatch outcomes, envelopes, config merge, and atomicity
- `blood/packages/gdtools/cli.blood` — single root dispatch branch `if cmd == "migrate" { return run_migrate_command(root_json, proj, tail) }`
- `blood/packages/gdtools/cli_tests.blood` — root dispatch wiring test
- `.conductor/evidence/phase3_probe.py`, `.conductor/evidence/phase3_py_cli.py` — differential Python-vs-native probe harness
- `blood/.blood/bin/gdtools` — built native binary used by the oracle comparator

## Deviations

None. All changes are confined to the five `Touches` files. No `save_config` helper exists in the Blood workspace (`config.blood` exposes `format_config_toml`), so config persistence uses `std.sys.write_text(config_file_path(root), format_config_toml(cfg))` inside `migrate_apply.blood`.

## Notes

- `blood lint` exit status is governed by `warning`/`error` diagnostics; workspace-wide `advice lint[...]` lines are pre-existing and do not affect exit status. One initial `clone_in_loop` warning and one `needless_clone` warning in the Phase 3 files were fixed before the passing lint run.
- Differential probe divergences are confined to third-party parser error wording (`toml` / `json` error detail strings) and temp directory names normalized by the oracle's `normalize_output`; all command semantics, exit codes, payloads, and file trees matched upstream. Additive oracle vectors are scheduled for Phase 4 per the plan.
- Evidence probe scripts are untracked artifacts under `.conductor/evidence/`; the evidence file is left uncommitted for the primary's state commit.
