## Summary

Implements the pure-Blood `migrate` command (RM-14) with byte-level parity against the pinned Python `gd-tools` oracle: GUT suite scanning, proposed base-class rewrites and unified diffs, `.gutconfig.json` translation, read-only / `--config-only` / `--apply` modes, Click-compatible help and error envelopes, and a 100-column ANSI migration report. Documentation now describes the native migration path and retires the RM-14 deferred-command debt.

## Track

- **ID:** `20270103-legacy-migrate-command`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20270103-legacy-migrate-command/spec.md`](conductor/archive/20270103-legacy-migrate-command/spec.md)
- **Plan:** [`conductor/archive/20270103-legacy-migrate-command/plan.md`](conductor/archive/20270103-legacy-migrate-command/plan.md)
- **Review:** [`conductor/archive/20270103-legacy-migrate-command/review.md`](conductor/archive/20270103-legacy-migrate-command/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Scan and rewrite core | GUT suite scan, unsupported-construct catalog, base-class rewrite and unified diff | verified | `158b0a7` | `migrate_scan.blood`, `migrate_rewrite.blood`, `migrate_scan_tests.blood` |
| 2: Config translation and report | `.gutconfig.json` inventory, config update plan, ANSI migration report | verified | `e348a35` | `migrate_gutconfig.blood`, `migrate_translate.blood`, `migrate_report.blood`, `migrate_config_tests.blood` |
| 3: Apply flow and CLI wiring | `apply_migration`, `run_migrate_command`, root `--json` envelopes, CLI dispatch | verified | `53d2f27` | `migrate_apply.blood`, `migrate_command.blood`, `migrate_command_tests.blood`, `cli.blood`, `cli_tests.blood` |
| 4: Additive parity vectors | Declarative migrate fixtures, pinned oracle goldens, opt-in native comparator | verified | `fb887c6` | 31 vectors/goldens; 3 Blood parity defects fixed in `migrate_command.blood` at `0ceeaa9` |
| 5: Docs and integrated verification | Native migrate doc, contract/coverage/lifecycle doc sync, roadmap retirement, integrated evidence | verified | `171422f` | All six comparators, `addon-assets --check`, both 473-test unittest suites incl. live Godot 4.8 |
| R1: Review fixes | Click close-match suggestions, plural extra-args error, raw diff markup | verified | `5bca8a1` | 12 additive vectors/goldens, 5 Blood unit tests, 2827 close-match probe |
| R2: Review fixes | Preserve bare `NoSuchOption` message in root `--json` mode | verified | `7e4ab66` | `option_suggestion_phrase_json` vector and unit test |

## Requirements

- [x] `FR-1` — exact `migrate [OPTIONS] [PATH]` CLI grammar, help and error envelopes (`migrate_command_tests.blood`, `compat/goldens/migrate_additive/option_suggestion_*.json`)
- [x] `FR-2` — explicit `PATH` and `find_project_root()` discovery (`migrate_scan_tests.blood`, `explicit_path.json`, `root_discovery.json`)
- [x] `FR-3` — unsupported-construct and legacy-alias scanning (`migrate_scan_tests.blood`, `dirty_catalog.json`, `aliases_report.json`)
- [x] `FR-4` — clean-suite base-class rewrite and unified diff (`migrate_scan_tests.blood`, `clean_report.json`, `apply_clean.json`)
- [x] `FR-5` — `.gutconfig.json` migration inventory (`migrate_config_tests.blood`, `gutconfig_full_report.json`)
- [x] `FR-6` — config translation without clobbering existing TOML keys (`migrate_config_tests.blood`, `config_only_full.json`)
- [x] `FR-7` — 100-column ANSI migration report with `markup=False` diffs (`migrate_config_tests.blood`, `markup_diff_report.json`)
- [x] `FR-8` — structured `--json` envelopes and exit codes (`migrate_command_tests.blood`, `cli_tests.blood`, `*_json.json`)
- [x] `FR-9` — `--apply` / `--config-only` semantics and error payloads (`apply_full_json.json`, `config_only_full.json`)
- [x] `FR-10` — additive oracle parity vector harness (`compat/fixtures/migrate/vectors.json`, `compat/tests/test_migrate_additive.py`)
- [x] `FR-11` — documentation and roadmap retirement (`docs/native-migrate.md`, `docs/cli-contract.md`, `docs/native-coverage.md`, `docs/native-lifecycle.md`, `conductor/roadmap.md`)
- [x] `NFR-1`–`NFR-6` — strict touch boundary, frozen baselines, six comparators, deterministic bytes, no partial writes, full test suite (`verification/integrated.md`)
- [x] `AC-1`–`AC-12` — all acceptance criteria verified (`review.md`, `verification/integrated.md`)

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| unit | `cd blood && blood check && blood lint && blood test` | pass | 551/551 Blood tests, 0 failed |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | `ok: built gdtools.main` |
| additive | `compat/.venv/bin/python -m unittest compat/tests/test_migrate_additive.py` | pass | 46 tests OK, 46 oracle goldens |
| contract | six `gdtools_oracle compare-native*` commands + `verify`, `manifest --check`, `addon-assets --check` | pass | 499/994/490/98/19/37 + 482/487 + 11 pinned assets, 0 mismatches |
| integration | `unittest discover -s compat/tests` (offline and live Godot 4.8) | pass | 473 tests OK each |
| frozen | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | pass | exit 0 |

Full exact Phase 5 chained command and primary replay recorded in `conductor/archive/20270103-legacy-migrate-command/verification/integrated.md`.

## Review

- **Verdict:** `PASS`
- **Rounds:** 2
- **Fixed:** 5 findings (F1–F4 in R1, N1 in R2)
- **Accepted/deferred:** 0 (see `review.md`)

## Deviations and risks

- Out-of-scope debt: `docs/native-test-runner.md:630` still calls `migrate` (RM-14) deferred; omitted to respect the strict touch boundary, recorded in `review.md` and `verification/integrated.md`.
- Blood's `toml` parser produces different messages than Python `tomllib` for malformed `gd-tools.toml`; additive vectors pin the native behavior against the oracle-normalized comparator.

## Follow-ups

- none (track-level); out-of-scope doc line noted above.

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migration, feature flag, or data changes; reverting restores the prior `No such command 'migrate'.` CLI behavior.
