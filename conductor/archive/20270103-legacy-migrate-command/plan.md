# Implement legacy `migrate` command (RM-14) — Implementation Plan

> **Branch:** `feat/20270103-legacy-migrate-command`
> **Base:** `main` @ `4ccd721718615eca32b7d10b604d487c69139d0e`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Static scan and conservative suite rewrite

- **Goal:** Pure-Blood GUT suite scanner (unsupported constructs + legacy
  aliases with line numbers) and `extends GutTest` → `extends GdToolsTest`
  rewrite with upstream unified diffs, covered by Blood unit tests.
- **Depends on:** none
- **Covers:** FR-2, FR-3, FR-4, NFR-4, AC-2, AC-3, AC-12
- **Touches:** `blood/packages/gdtools/migrate_scan.blood`, `blood/packages/gdtools/migrate_rewrite.blood`, `blood/packages/gdtools/migrate_scan_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)`
- **Status:** verified

- [x] **P1.T1: Implement `find_unsupported_constructs` catalog and alias scan** — covers: FR-3, AC-2
  - [x] **P1.T1.1: Port longest-first unsupported construct names and line numbering**
  - [x] **P1.T1.2: Port `assert_in`/`pending_test` alias regex and source-order hits**
- [x] **P1.T2: Implement `MigrationReport` assembly from legacy GUT suites** — covers: FR-2, AC-2
- [x] **P1.T3: Implement conservative `rewrite_suite` and `generate_diff`** — covers: FR-4, AC-3
- [x] **P1.T4: Add Blood unit tests for scanner and rewrite edge cases** — covers: FR-3, FR-4, NFR-4, AC-2, AC-3, AC-12

## Phase 2: `.gutconfig.json` inventory, translation, and ANSI report

- **Goal:** Pure-Blood config classification, merge-never-clobber translation,
  and byte-exact ANSI migration report rendering with Blood unit tests.
- **Depends on:** Phase 1
- **Covers:** FR-5, FR-6, FR-7, NFR-4, NFR-5, AC-4, AC-5, AC-12
- **Touches:** `blood/packages/gdtools/migrate_gutconfig.blood`, `blood/packages/gdtools/migrate_translate.blood`, `blood/packages/gdtools/migrate_report.blood`, `blood/packages/gdtools/migrate_config_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)`
- **Status:** verified

- [x] **P2.T1: Port `GUTCONFIG_OPTIONS` inventory and `translate_gutconfig`** — covers: FR-5, AC-4
- [x] **P2.T2: Port `build_config_update` with merge-never-clobber semantics** — covers: FR-6, NFR-5, AC-5
- [x] **P2.T3: Port `render_migration_report` with exact ANSI bytes** — covers: FR-7, NFR-4, AC-4
- [x] **P2.T4: Add Blood unit tests for inventory, translation, and report bytes** — covers: FR-5, FR-6, FR-7, AC-4, AC-5, AC-12

## Phase 3: `migrate` CLI, atomic apply, and root wiring

- **Goal:** `gdtools migrate` dispatch with exact option grammar, JSON envelopes,
  exit codes, and atomic two-phase apply, verified by Blood tests and
  `compare-native`.
- **Depends on:** Phase 2
- **Covers:** FR-1, FR-8, FR-9, NFR-5, NFR-6, AC-1, AC-5, AC-6, AC-7
- **Touches:** `blood/packages/gdtools/migrate_apply.blood`, `blood/packages/gdtools/migrate_command.blood`, `blood/packages/gdtools/migrate_command_tests.blood`, `blood/packages/gdtools/cli.blood`, `blood/packages/gdtools/cli_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools`
- **Status:** verified

- [x] **P3.T1: Implement two-phase atomic `apply_migration` and `plan_rewrites`** — covers: FR-8, NFR-5, AC-6
- [x] **P3.T2: Implement `run_migrate_command` (report, `--apply`, `--config-only`, JSON, errors)** — covers: FR-1, FR-8, FR-9, AC-1, AC-6, AC-7
- [x] **P3.T3: Wire `migrate` into root dispatch (human + `--json`)** — covers: FR-1, AC-1
- [x] **P3.T4: Add Blood unit tests for dispatch, envelopes, and apply atomicity** — covers: FR-1, FR-8, FR-9, NFR-5, NFR-6, AC-1, AC-5, AC-6, AC-7

## Phase 4: Additive oracle parity vectors and frozen-baseline protection

- **Goal:** Pin the full migrate surface against the pinned Python oracle via
  opt-in additive fixtures, goldens, and tests while preserving every frozen
  baseline.
- **Depends on:** Phase 3
- **Covers:** FR-10, NFR-3, AC-8, AC-12
- **Touches:** `compat/fixtures/migrate/`, `compat/goldens/migrate_additive/`, `compat/tests/test_migrate_additive.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m unittest compat/tests/test_migrate_additive.py && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && git diff --exit-code main -- compat/goldens/contract/baseline.json`
- **Status:** verified

- [x] **P4.T1: Author additive migrate fixtures and oracle-captured goldens** — covers: FR-10, AC-8
  - [x] **P4.T1.1: Read-only report, help, no-findings, dirty/clean suites, alias and unsupported catalog cases**
  - [x] **P4.T1.2: `.gutconfig.json` inventory, translation, `--config-only`, `--apply`, and error cases in human and `--json` modes**
- [x] **P4.T2: Add opt-in comparator test for additive vectors** — covers: FR-10, NFR-3, AC-8
- [x] **P4.T3: Confirm frozen baseline and oracle invariance** — covers: NFR-3, AC-8, AC-12

## Phase 5: Documentation, roadmap retirement, and integrated verification

- **Goal:** Document `migrate`, retire RM-14 and stale `(debt F8)` prose, and
  prove full parity, touch-boundary compliance, and clean integrated
  verification.
- **Depends on:** Phase 4
- **Covers:** FR-11, NFR-1, NFR-2, NFR-3, NFR-6, AC-9, AC-10, AC-11, AC-12
- **Touches:** `docs/native-migrate.md`, `docs/cli-contract.md`, `docs/native-coverage.md`, `docs/native-lifecycle.md`, `conductor/roadmap.md`, `verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- **Status:** verified

- [x] **P5.T1: Add `docs/native-migrate.md` and sync `docs/cli-contract.md`** — covers: FR-11, AC-9
- [x] **P5.T2: Retire stale `(debt F8)` lines and RM-14 roadmap row** — covers: FR-11, AC-9
- [x] **P5.T3: Record integrated verification evidence** — covers: NFR-1, NFR-2, NFR-3, NFR-6, AC-10, AC-11, AC-12

## Verified phase evidence

- Phase 1: `verification/phase-1.md`
- Phase 2: `verification/phase-2.md`
- Phase 3: `verification/phase-3.md`
- Phase 4: `verification/phase-4.md`
- Phase 5: `verification/phase-5.md` and `verification/integrated.md`
- Phase R1: `verification/phase-R1.md`

## Phase R1: Review Fixes

- **Goal:** Resolve Round 1 review findings F1–F4 (Click close-match option suggestions, plural extra positional arguments, raw diff body rendering, and plan-state sync).
- **Depends on:** Phase 5
- **Covers:** F1, F2, F3, F4
- **Touches:** `blood/packages/gdtools/migrate_command.blood`, `blood/packages/gdtools/migrate_report.blood`, `blood/packages/gdtools/migrate_command_tests.blood`, `blood/packages/gdtools/migrate_config_tests.blood`, `compat/fixtures/migrate/vectors.json`, `compat/goldens/migrate_additive/`, `compat/tests/test_migrate_additive.py`, `conductor/tracks/20270103-legacy-migrate-command/verification/phase-2.md`, `conductor/tracks/20270103-legacy-migrate-command/plan.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m unittest compat/tests/test_migrate_additive.py && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- **Status:** verified

- [x] **R1.T1: Resolve F1 — Click close-match option suggestions + additive vectors** — covers: F1, FR-1, AC-1, AC-7
- [x] **R1.T2: Resolve F2 — plural extra positional argument error + additive vectors** — covers: F2, FR-1, AC-1, AC-7
- [x] **R1.T3: Resolve F3 — raw diff body rendering (`markup=False`) + additive vector** — covers: F3, FR-4, FR-7, AC-3
- [x] **R1.T4: Resolve F4 — plan-state sync and phase-2 evidence AC-12 typo** — covers: F4
- [x] **R1.T5: Write `verification/phase-R1.md` evidence** — covers: F1, F2, F3, F4

Evidence: `verification/phase-R1.md`.
