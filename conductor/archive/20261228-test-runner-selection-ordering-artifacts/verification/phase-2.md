# Phase 2 Verification: RM-9b CLI Flags, Validation & Config Resolution

- Track: `20261228-test-runner-selection-ordering-artifacts`
- Phase: 2
- Date: 2026-12-28
- Branch: `feat/20261228-test-runner-selection-ordering-artifacts`
- Base commit: `76b7302`
- Head commit: `54a7bb3` (P2.T1 `174a2e8`, P2.T2/P2.T3 `303825c`, P2.T4 `54a7bb3`; evidence recorded in a separate documentation commit)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `ok: check`; advice-only lint (no warnings); `passed=364 failed=0 skipped=0 refused=0`; `ok: built gdtools.main -> .blood/bin/gdtools`; `manifest --check` `status: ok` (487 files, 107 gd-tools); `verify` `checked: 482, mismatches: [], status: ok` |
| Lint log capture | `cd blood && blood check && blood lint > /tmp/opencode/gdtools-rm9b/.conductor/evidence/phase-2-lint.log 2>&1` | 0 | `ok: check`, `lint_exit=0`; full advice-only lint output saved for inspection |

## Primary verification

- Independently re-run by the primary on `9571bfb`:
  - `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` → exit `0`; `ok: check`; advice-only lint (no warnings); `ok listed=0 picked=364 executed=151 passed=364 failed=0 skipped=0 refused=0 cached=213`; `ok: built gdtools.main -> .blood/bin/gdtools`; `manifest --check` ok (487 files); `verify` ok (482 checked, 0 mismatches).
- Deterministic phase guard: clean tree, zero state/secret violations, zero outside-`Touches` files, `can_squash: true`, reported commits `174a2e8,303825c,54a7bb3,9571bfb`.

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-1 | RM-9b CLI surface `--shard K/N`, `--random-order/--no-random-order`, `--seed` non-negative int, `--snapshot-check`, `--snapshot-update` with exact upstream help; `--suite`/`--test` single-value last wins, `--tag` repeatable; RM-10/RM-11 still unknown options | `test_options.blood` `TestCommandOptions`, `test_help_text()`, `flag_options`/`value_options`, `parse_shard_value`, `set_value_option`; `test_options_tests.blood` help assertions, RM-9b parse/error tests, RM-10/RM-11 unknown-option test | done |
| FR-2 | Exact upstream `_validate_shard` errors and PRE_CONFIG `--shard`+`--watch` / `--snapshot-check`+`--snapshot-update` rules; first violation wins with `Error: `; PRE_DISPATCH intact | `test_options.blood` `parse_shard_value`; `test_validation.blood` `test_flag_state_from_options`, `test_flag_rules`, `validate_test_flags`; `test_validation_tests.blood` declarative table and option-wiring tests | done |
| FR-3 | Effective CLI > `[test]` config > default for `parallel`, `durations`, `strict_orphans`, `random_order`, `seed`, `snapshot_check`; `seed` uses `is not None` (`--seed 0`); `--no-random-order` overrides configured seed; `CI=true` implies snapshot check unless `--snapshot-update` | `test_validation.blood` `EffectiveTestSettings`, `resolve_effective_settings(config, options, ci_value)`; `test_command.blood` `test_setup` reads `CI`; `test_validation_tests.blood` config/CLI/CI precedence tests; `test_command_tests.blood` command-level resolution test | done |
| FR-10 | `[test]` config schema accepts all six RM-9b fields (`extra="forbid"`) | `config_schema.blood` / `config.blood` unchanged (already accepted); `test_validation_tests.blood` config acceptance tests | done |
| NFR-6 | Exact upstream error strings, no ANSI in `--json`, errors on stderr, single JSON envelope stdout | `test_options.blood` `bad_parameter_entry`, `no_such_option_entry`, `parse_shard_value`; `test_options_tests.blood` exact failure messages and `root_json` envelope assertions | done |
| AC-1 | All RM-9b flags parse with exact help and exact parse errors; RM-10/RM-11 remain unknown | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) ...` → `passed=364 failed=0`; `test_options_tests.blood` | done |
| AC-2 | Stage-aligned declarative validation rules fire in upstream order with exact messages | `test_validation_tests.blood` PRE_CONFIG / POST_CONFIG / PRE_DISPATCH declarative table and option-wiring tests | done |
| AC-3 | Effective execution options reflect config, CI env, and CLI precedence | `test_validation_tests.blood` and `test_command_tests.blood` effective-settings tests | done |

## Evidence Paths

- `.conductor/evidence/phase-2-lint.log` — full advice-only `blood lint` output (gitignored evidence artifact).
- `blood/.blood/bin/gdtools` — built native binary (gitignored).
- `blood/packages/gdtools/test_options.blood`, `test_validation.blood`, `test_command.blood` — RM-9b implementation.
- `blood/packages/gdtools/test_options_tests.blood`, `test_validation_tests.blood`, `test_command_tests.blood` — 364 passing Blood unit tests including RM-9b coverage.

## Deviations

- None. All edits stayed within the six Phase 2 `Touches` files plus this evidence file.

## Notes

- Phase 2 resolves effective settings in `EffectiveTestSettings`; consuming them for shard selection, seeded ordering, snapshot environment propagation, run identity, artifact index, and output reporting is deferred to Phases 3 and 4 per `plan.md`.
- Full `compare-native-test-runner` verification and the 4 frozen `cli_rm9a_deferred_*` additive specs (`--shard`, `--random-order`, `--seed`, `--snapshot-check`, which still assert `NoSuchOption`) are deferred to the primary / later phases.
- Phase 1's user-approved divergence retirement in `compat/src/gdtools_oracle/test_runner_baselines.py` was left untouched.
