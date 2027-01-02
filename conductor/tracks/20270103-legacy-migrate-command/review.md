# Review: Implement legacy `migrate` command (RM-14)

- **Track:** `20270103-legacy-migrate-command`
- **Type:** `feature`
- **Branch:** `feat/20270103-legacy-migrate-command`
- **Range:** `4ccd721718615eca32b7d10b604d487c69139d0e..f7cb08a`
- **Date:** `2027-01-02T20:15:00Z`
- **Verdict:** `PASS WITH FINDINGS`

## Summary

The track delivers a pure-Blood `migrate` command with broad behavioral parity: 547/547 Blood tests, 31 additive oracle vectors (31 goldens) byte-exact against both binaries, all six comparators at 0 mismatches, both 473-test unittest suites green, and frozen baselines unchanged. Three Medium edge-case divergences in option/error parsing and diff rendering, plus one Low Conductor state-sync gap, remain; none are Critical or High. All four findings are objective and local, so they are scheduled for a Review Fixes phase (R1) rather than deferred.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `cd blood && blood test` | pass | 547 passed, 0 failed |
| lint | `cd blood && blood lint` | pass | advice-only, 0 warning lines |
| typecheck | `cd blood && blood check` | pass | `ok: check` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | `ok: built gdtools.main` |
| contract | all six comparators, `manifest --check`, `verify`, `addon-assets --check` | pass | 0 mismatches across 499/994/490/98/19/37 + 482/487 + 11 pinned assets |
| integration | `unittest discover -s compat/tests` (offline and `GODOT_BIN=.../Godot_v4.8-stable_linux.x86_64`) | pass | 473 tests OK each (26 / 10 skipped) |
| frozen | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | pass | exit 0 |

Full chained command exit 0 on final track tree; see `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d6c0e92c001JbMtxKbOXg3DmT.out` and `verification/integrated.md`.

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P3.T2, P3.T3 | `migrate_command_tests.blood`, `cli_tests.blood`, `compat/tests/test_migrate_additive.py`, `compat/goldens/migrate_additive/migrate_help.json`, `unknown_option.json` | partial (F1, F2) |
| FR-2 | P1.T2, P3.T2 | `migrate_scan_tests.blood`, `migrate_command_tests.blood`, `explicit_path.json`, `root_discovery.json` | covered |
| FR-3 | P1.T1, P1.T1.1, P1.T1.2, P1.T4 | `migrate_scan_tests.blood`, `aliases_report.json`, `dirty_catalog.json` | covered |
| FR-4 | P1.T3, P1.T4 | `migrate_scan_tests.blood`, `clean_report.json`, `apply_clean.json` | partial (F3) |
| FR-5 | P2.T1, P2.T4 | `migrate_config_tests.blood`, `gutconfig_full_report.json` | covered |
| FR-6 | P2.T2, P2.T4 | `migrate_config_tests.blood`, `migrate_command_tests.blood`, `config_only_full.json` | covered |
| FR-7 | P2.T3, P2.T4 | `migrate_config_tests.blood`, `gutconfig_full_report_json.json` | partial (F3) |
| FR-8 | P3.T2, P3.T4 | `migrate_command_tests.blood`, `compat/tests/test_migrate_additive.py` | covered |
| FR-9 | P3.T2, P3.T4 | `migrate_command_tests.blood`, `no_findings_json.json`, `apply_full_json.json` | covered |
| FR-10 | P4.T1–P4.T3 | `compat/fixtures/migrate/vectors.json`, `compat/tests/test_migrate_additive.py`, `compat/goldens/migrate_additive/` | covered |
| FR-11 | P5.T1–P5.T3 | `docs/native-migrate.md`, `docs/cli-contract.md`, `docs/native-coverage.md`, `docs/native-lifecycle.md`, `conductor/roadmap.md`, `verification/integrated.md` | covered |
| NFR-1 | P5.T3 | `verification/integrated.md`, `verification/phase-5.md` | covered |
| NFR-2 | P5.T3 | `git diff --name-only 4ccd7217..HEAD` | covered |
| NFR-3 | P4.T3, P5.T3 | `manifest --check`, `verify`, six comparators, `addon-assets --check` | covered |
| NFR-4 | P1.T4, P2.T3, P2.T4, P5.T3 | Blood unit tests, `compat/tests/test_migrate_additive.py`, repeat comparator runs | covered |
| NFR-5 | P3.T1, P3.T4 | `migrate_command_tests.blood`, `apply_no_partial_write.json` | covered |
| NFR-6 | P5.T3 | 547/547 Blood tests, 473 offline + 473 live unittests, all comparators 0 mismatches | covered |
| AC-1 | P3.T2, P3.T3 | `migrate_command_tests.blood`, `migrate_help.json`, `unknown_option.json`, `missing_path_dir.json` | partial (F1, F2) |
| AC-2 | P1.T1, P1.T2, P1.T4 | `migrate_scan_tests.blood`, `dirty_catalog.json`, `aliases_report.json` | covered |
| AC-3 | P1.T3, P1.T4 | `migrate_scan_tests.blood`, `clean_report.json`, `apply_dirty_preservation.json` | partial (F3) |
| AC-4 | P2.T1, P2.T3, P2.T4 | `migrate_config_tests.blood`, `gutconfig_full_report.json` | covered |
| AC-5 | P2.T2, P3.T2, P3.T4 | `migrate_command_tests.blood`, `config_only_*` | covered |
| AC-6 | P3.T1–P3.T4 | `apply_full.json`, `apply_no_partial_write.json`, `apply_dirty_preservation.json` | covered |
| AC-7 | P3.T2, P3.T4 | `migrate_command_tests.blood`, `*_json.json` | partial (F1, F2 on error messages) |
| AC-8 | P4.T1–P4.T3 | `compat/tests/test_migrate_additive.py`, frozen baseline diff | covered |
| AC-9 | P5.T1, P5.T2 | `docs/cli-contract.md`, `docs/native-migrate.md`, `docs/native-coverage.md`, `docs/native-lifecycle.md`, `conductor/roadmap.md` | covered |
| AC-10 | P5.T3 | Phase 5 chained verification, `verification/integrated.md` | covered |
| AC-11 | P5.T3 | `git diff --name-only 4ccd7217..HEAD`, frozen baseline invariance | covered |
| AC-12 | P1.T4, P2.T4, P4.T3, P5.T3 | Blood unit tests, addon-assets, all comparators 0 mismatches | covered |

## Findings

### Critical

- <none>

### High

- <none>

### Medium

- **F1 — Unknown long options omit Click close-match suggestions**
  - **File:** `blood/packages/gdtools/migrate_command.blood:149-157`
  - **What:** Unknown long options always emit bare `No such option '$name'.` without Click's difflib close-match suggestion, e.g. `--appl` should emit `No such option '--appl'. Did you mean '--apply'?`.
  - **Why:** Human stderr and `--json` envelope `message` diverge from the Python oracle for close-match typos, violating FR-1/AC-1/AC-7 byte parity.
  - **Fix:** In `migrate_parse_args`, when a `--`-prefixed option name is unknown, compute Click's `difflib.get_close_matches`-equivalent suggestions against `--apply`, `--config-only`, `--help` and append the formatted `Did you mean ...?` suffix.
  - **Requirement:** FR-1 / AC-1 / AC-7
  - **Test gap:** Add additive vectors for `--appl` and `--config-onl` in both human and `--json` modes captured from the Python oracle.

- **F2 — Multiple extra positional arguments use singular error text**
  - **File:** `blood/packages/gdtools/migrate_command.blood:159-164`
  - **What:** Parser stops at the first extra positional argument and emits singular `Got unexpected extra argument ($arg)`; Click uses `ngettext` and joins all leftovers, e.g. `migrate a b c` → `Got unexpected extra arguments (b c)`.
  - **Why:** Usage-error stderr and JSON envelope message diverge for 2+ extra positional args, violating FR-1/AC-1/AC-7.
  - **Fix:** Collect all leftover positional arguments; emit singular for one and plural `Got unexpected extra arguments (...)` for two or more, space-joined in order.
  - **Requirement:** FR-1 / AC-1 / AC-7
  - **Test gap:** Add additive vector with three positional arguments (`migrate a b c`) in human and `--json` modes.

- **F3 — Proposed diff bodies strip Rich-like markup tags**
  - **File:** `blood/packages/gdtools/migrate_report.blood:218-233` and `:394`
  - **What:** `rich_print_plain` unconditionally calls `rich_strip_markup`, while upstream `reporter.py:145` prints diffs with `markup=False`; any diff line containing `[translate]` or `[cyan]` is silently stripped from the proposed unified diff.
  - **Why:** Displayed unified diffs no longer match upstream bytes and can hide source text during read-only review, violating FR-4/FR-7/AC-3.
  - **Fix:** Add a `rich_print_raw` helper that performs width-100 wrapping and trailing newline without `rich_strip_markup`, and use it at `migrate_report.blood:394` for diff bodies.
  - **Requirement:** FR-4 / FR-7 / AC-3
  - **Test gap:** Add additive clean-suite fixture whose rewritten line contains `[translate]` and a long line >100 columns, and pin exact diff bytes.

### Low

- **F4 — `plan.md` phase statuses and task checkboxes not synced**
  - **File:** `conductor/tracks/20270103-legacy-migrate-command/plan.md:19-89`
  - **What:** All five phase statuses remain `pending` and all 22 task boxes remain unchecked, contradicting `metadata.json` (`phases_verified: 5`, `tasks_done: 22`) and `conductor/workflow.md`.
  - **Why:** Status/reporting consumers reading `plan.md` see an unverified plan for a fully verified track.
  - **Fix:** Set each phase Status to `verified`, check all 22 task boxes, and link the corresponding `verification/phase-<n>.md` evidence files.
  - **Requirement:** FR-11 / AC-10
  - **Test gap:** none

Also noted: `verification/phase-2.md` cites non-existent `AC-13`; correct to `AC-12`.

## Overrides

- <none>

## Plan compliance

All five phases have `Result: verified` evidence under `verification/phase-{1..5}.md`, all 22 tasks are implemented within their declared `Touches` (~50 files, +4141/-161 outside `conductor/`), and `verification/integrated.md` records primary replay of the exact Phase 5 chained verification. Gap: `plan.md` statuses/checkboxes are stale (F4).

## Out of scope

- `docs/native-test-runner.md:630` still states "`migrate` (RM-14) is the only deferred CLI command". It is outside the Phase 5 `Touches` boundary and is recorded as debt in `verification/phase-5.md:74` and `verification/integrated.md`; requires a follow-up doc sync.

## Debt

- Out-of-scope stale RM-14 line in `docs/native-test-runner.md:630` (documented, not edited due to strict touch boundary).

## Doc sync

`pending` — documentation updated in Phase 5; no post-review doc changes yet.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 3 | 1 | 0 (R1 scheduled) |
