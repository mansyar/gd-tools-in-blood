# Phase 2 Verification — `[coverage]` Config, CLI Flag Surface & Validation Rules

- Track: `20261229-native-coverage-planner-and-reporters`
- Phase: 2
- Date: 2026-12-29
- Branch: `feat/20261229-native-coverage-planner-and-reporters`
- Phase base: `ebf216f70590b454ac7bafebf85af0f19fa41d4a`
- Head commit: `ef1796c`
- Result: verified

## Summary

Parsed and validated `[coverage]` with upstream `CoverageConfig` semantics, added the coverage CLI flag surface with config fallbacks, and wired declarative PRE_CONFIG/POST_CONFIG/PRE_DISPATCH validation plus the coverage addon gate without activating coverage execution yet. The upstream `CoverageConfig` schema and parser already existed in `config.blood` and `config_schema.blood` at the phase base; Phase 2 added explicit coverage config unit tests and integrated the remaining option/validation layers.

Task commits:
- `3373ded` `test(gdtools): cover valid and invalid [coverage] config values` (P2.T1)
- `570765a` `feat(gdtools): parse coverage CLI flags with config fallbacks` (P2.T2)
- `ef1796c` `feat(gdtools): wire coverage flag validation and addon gate` (P2.T3)

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | `ok: check` |
| Static | `cd blood && blood lint` | 0 | Non-fatal `advice lint[...]` only; no warnings/errors |
| Unit | `cd blood && blood test` | 0 | `ok listed=0 picked=398 executed=175 passed=398 failed=0 skipped=0 refused=0 cached=223` |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "mismatches": [], "status": "ok"}` |
| Compatibility | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 205 tests in 633.922s — OK (skipped=17)` |
| Full verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | All layers passed synchronously |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-2 | Invalid `[coverage]` config (`extra="forbid"`, bad `format`, bad `min_percent`) emits exact upstream errors and exit codes | `config.blood::parse_coverage` + `config_tests.blood` tests `"coverage config accepts every valid format and min_percent boundary"` and `"coverage config forbids unknown keys and out-of-range values"` (exact `Unknown key 'coverage.bogus'` / `Value error, Invalid coverage format: xml...` / `Value error, min_percent must be 0-100, got -1|101`); `config_validate_coverage_format_root_json` and `config_validate_coverage_min_percent_root_json` pass in `compare-native` (98/98) | pass |
| AC-9 | Coverage flags conflicting with `--watch`/`--changed` and addon-gate failures emit upstream `Error: ` messages with first-violation-wins ordering | `test_validation.blood::test_flag_state_from_options` wires parsed coverage flags into the 8 declarative `TEST_FLAG_RULES` (PRE_CONFIG/POST_CONFIG/PRE_DISPATCH, `Error: ` prefix, first ERROR wins, `--min 0` falsy); `coverage_addon_gate_refusal` emits upstream missing/outdated refusals and `test_command.blood::test_setup` exits 2; verified by `test_validation_tests.blood` tests `"coverage flags wire declarative rules in first-violation-wins order"` and `"coverage addon gate emits upstream refusals in addon order"` | pass |
| FR-1 / NFR-2 | `[coverage]` config + CLI overrides/fallbacks; all configured verification layers pass | `test_options.blood` parses `--coverage`, `--min`, `--min-branch`, `--show-uncovered`, `--no-coverage-cache`, `--changed`, `--base`, `--watch`; `test_validation.blood::resolve_effective_coverage` resolves CLI over config over `CoverageConfig` defaults; full layered verification command exit 0 | pass |

## Evidence Paths

- `blood/packages/gdtools/config_schema.blood` (unchanged: exact upstream `CoverageConfig` JSON schema at base)
- `blood/packages/gdtools/config_tests.blood` (P2.T1 coverage config tests)
- `blood/packages/gdtools/test_options.blood` (P2.T2 coverage CLI option parsing)
- `blood/packages/gdtools/test_options_tests.blood` (P2.T2 option parsing/fallback tests)
- `blood/packages/gdtools/test_validation.blood` (P2.T2 resolution + P2.T3 flag-state wiring and addon gate)
- `blood/packages/gdtools/test_validation_tests.blood` (P2.T3 validation/gate tests)
- `blood/packages/gdtools/test_command.blood` (minimal addon gate wiring in `test_setup`)
- Full verification output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c0e13f9e001FUXmlteCcX4PR8.out`

## Deviations

- `blood/packages/gdtools/test_command.blood` (outside Touches): minimal 11-line wiring in `test_setup` to invoke `coverage_addon_gate_refusal` after PRE_DISPATCH and emit the upstream stderr refusal + JSON error envelope with exit 2 when `--coverage` is set. Required for AC-9's addon-gate coverage; no other files outside Touches were edited.
- `blood/packages/gdtools/test_options.blood`: P2.T2.1 lists `--no-coverage-cache`, which does not exist upstream (upstream exposes `--no-cache`). Implemented as a Blood-plan alias that sets both `no_coverage_cache` and `no_cache`, preserving upstream `--no-cache` behaviour; no upstream oracle vector is affected.
- P2.T2.1 "to `test` and `check` option parsing": the Blood workspace has no `check` command implementation (`cli.blood` advertises `config`, `doctor`, `format`, `lint`, `test`, `version`), and `cli.blood` is outside Touches, so only `test` option parsing was updated; `check` flag parsing remains out of scope until a `check` command exists.
- `blood/packages/gdtools/config_schema.blood` was listed in Touches but required no edit: `CoverageConfig` schema, defaults, and validation with exact upstream error strings were already present in `config.blood` and `config_schema.blood` at base `ebf216f`; Phase 2 adds explicit Blood unit tests for them.

## Notes

- Enabling `--coverage`/`--watch`/`--changed` parsing supersedes the earlier deferred RM-10/RM-11 unknown-option behaviour in Blood. Pinned `compat/tests` deferred-option assertions compare oracle-generated goldens only (native comparison is opt-in via `GDTOOLS_NATIVE_COMPARE`, unset in verification), and the 98 pinned `compare-native` contract vectors contain no coverage flags, so all compatibility layers pass unchanged.
- Coverage execution, planner, and report generation remain disabled in this phase; those are Phase 3+ work.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests`
- Exit: 0 (phase executor full synchronous run; `Ran 205 tests ... OK (skipped=17)`)
- Primary spot-check: repeated `blood check`/`lint`/`test` (398/398 passed), `blood build`, and `compare-native` (98/98, 0 mismatches) all exited 0.
