# Native lifecycle commands, version, and doctor contract — Implementation Plan

> **Branch:** `feat/20261227-native-lifecycle-version-doctor`
> **Base:** `main` @ `d614932c11645e116d15dc80d2678878b67e4d07`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Lifecycle oracle goldens and comparator

- **Goal:** deterministic lifecycle golden vectors, fixtures, normalization, and
  a `compare-native-lifecycle --binary --suite` command self-verified against
  the Python oracle.
- **Depends on:** none
- **Covers:** FR-9, NFR-2, AC-10
- **Touches:** `compat/src/gdtools_oracle/*`, `compat/goldens/lifecycle/*`,
  `compat/fixtures/lifecycle/*`, `compat/tests/test_lifecycle_*.py`,
  `compat/README.md`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests -k lifecycle`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** c00ce89
- **Evidence:** conductor/tracks/20261227-native-lifecycle-version-doctor/verification/phase-1.md

- [x] **P1.T1: Define lifecycle vector manifest and fixtures** — covers: FR-9
  - [x] **P1.T1.1:** Cover `version`, `doctor`, `init`, `addons`, `clean`, `install-hooks`, `completion` success and error vectors
  - [x] **P1.T1.2:** Add deterministic temp-project fixtures with no network or Godot requirement
- [x] **P1.T2: Generate lifecycle baseline and normalization rules** — covers: FR-9, NFR-2
- [x] **P1.T3: Implement `compare-native-lifecycle` with suite filtering and tests** — covers: FR-9, AC-10

## Phase 2: Version and native doctor

- **Goal:** `version`, root `--version`, native-only `doctor`, idempotent
  `doctor --fix`, and `_GDTCoverage` autoload registration helpers implemented
  and passing their oracle vectors.
- **Depends on:** Phase 1
- **Covers:** FR-1, FR-2, FR-8, NFR-1, NFR-2, NFR-3, NFR-4, NFR-5, AC-1, AC-2, AC-3, AC-9, AC-11
- **Touches:** `blood/packages/gdtools/*`, `blood/packages/gdtools/version.blood`,
  `blood/packages/gdtools/doctor.blood`, `docs/native-lifecycle.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite version,doctor`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 182fe8f
- **Evidence:** conductor/tracks/20261227-native-lifecycle-version-doctor/verification/phase-2.md

- [x] **P2.T1: Implement release identity and `version`** — covers: FR-1, AC-1
  - [x] **P2.T1.1:** Wire root `--version` and `version` dispatch with embedded `0.1.0`
  - [x] **P2.T1.2:** Emit native-only `data.versions` JSON envelope and human table
- [x] **P2.T2: Implement native-only `doctor` checks and reporting** — covers: FR-2, AC-2
- [x] **P2.T3: Implement `doctor --fix`, autoload registration, and docs** — covers: FR-2, FR-8, AC-3, AC-9, NFR-5

## Phase 3: Init and addons

- **Goal:** deterministic `init --non-interactive` and `addons` family matching
  oracle goldens with backup-safe managed addon updates.
- **Depends on:** Phase 2
- **Covers:** FR-3, FR-4, FR-8, NFR-1, NFR-2, NFR-3, NFR-4, AC-4, AC-5, AC-9
- **Touches:** `blood/packages/gdtools/*`,
  `blood/packages/gdtools/init.blood`,
  `blood/packages/gdtools/addons.blood`,
  `blood/packages/gdtools/addons_manager.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite init,addons`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** e0c3df7..26a422f (no-squash fallback: primary state commit 1e87230 in range)
- **Evidence:** conductor/tracks/20261227-native-lifecycle-version-doctor/verification/phase-3.md

- [x] **P3.T1: Implement `init --non-interactive` scaffolding** — covers: FR-3, AC-4
- [x] **P3.T2: Implement `addons`, `status`, and `update` with backups** — covers: FR-4, AC-5
- [x] **P3.T3: Wire `_GDTCoverage` autoload registration into init** — covers: FR-8, AC-9

## Phase 4: Clean, install-hooks, and completion

- **Goal:** `clean` inventory/targeted removal, idempotent `install-hooks`, and
  `completion` scripts matching oracle goldens.
- **Depends on:** Phase 3
- **Covers:** FR-5, FR-6, FR-7, FR-8, NFR-1, NFR-3, NFR-4, AC-6, AC-7, AC-8, AC-9
- **Touches:** `blood/packages/gdtools/*`,
  `blood/packages/gdtools/clean.blood`,
  `blood/packages/gdtools/install_hooks.blood`,
  `blood/packages/gdtools/pre_commit.blood`,
  `blood/packages/gdtools/completion.blood`, `docs/cli-contract.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite clean,install-hooks,completion`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** ca73cd8
- **Evidence:** conductor/tracks/20261227-native-lifecycle-version-doctor/verification/phase-4.md

- [x] **P4.T1: Implement `clean` inventory, target flags, and `REMOVED_COVERAGE_FILES` cleanup** — covers: FR-5, FR-8, AC-6, AC-9
- [x] **P4.T2: Implement idempotent `install-hooks`** — covers: FR-6, AC-7
- [x] **P4.T3: Implement `completion` for four shells** — covers: FR-7, AC-8

## Phase 5: CI enforcement, integration, and documentation reconciliation

- **Goal:** all six native parity comparators and `addon-assets --check` enforced
  in CI, Godot integration verified, stale documentation reconciled, and RM-27
  closed.
- **Depends on:** Phase 4
- **Covers:** FR-9, FR-10, NFR-5, AC-10, AC-11
- **Touches:** `.github/workflows/ci.yml`, `conductor/tech-stack.md`,
  `README.md`, `blood/README.md`, `compat/README.md`,
  `docs/runtime-capabilities.md`, `docs/cli-contract.md`,
  `docs/native-lifecycle.md`,
  `conductor/tracks/20261227-native-lifecycle-version-doctor/verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 4c9ebc8
- **Evidence:** conductor/tracks/20261227-native-lifecycle-version-doctor/verification/phase-5.md

- [x] **P5.T1: Wire all native comparators and `addon-assets --check` into CI** — covers: FR-10, AC-10
- [x] **P5.T2: Run integrated verification and record evidence** — covers: AC-11
- [x] **P5.T3: Reconcile stale docs, tech-stack, and RM-27 status** — covers: FR-10, NFR-5, AC-10

## Phase R1: Review Fixes

- **Goal:** resolve all round-1 review findings F1–F10 (High F1–F3, Medium
  F4–F7, Low F8–F10) and re-run the complete configured verification chain.
- **Depends on:** Phase 5
- **Covers:** FR-2, FR-6, FR-8, FR-9, NFR-2, NFR-3, NFR-4, NFR-5, AC-2, AC-3, AC-7, AC-9, AC-11
- **Touches:** `blood/packages/gdtools/*`, `compat/src/gdtools_oracle/*`,
  `compat/fixtures/lifecycle/*`, `compat/goldens/lifecycle/*`, `compat/tests/*`,
  `docs/native-lifecycle.md`, `docs/cli-contract.md`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 65d77c9
- **Evidence:** conductor/tracks/20261227-native-lifecycle-version-doctor/verification/phase-R1.md

- [x] **R1.T1: Remove fake `GD Toolkit` doctor check (F1) and set `doctor_missing_project` expectation**
- [x] **R1.T2: Port full `_GDTCoverage` autoload registration and Blood unit tests (F2)**
- [x] **R1.T3: Add outside-git structured exit-2 guard and native-only expectation (F3)**
- [x] **R1.T4: Fix `doctor --fix` fixed-action accounting (F4)**
- [x] **R1.T5: Protect malformed `.pre-commit-config.yaml` from overwrite (F5)**
- [x] **R1.T6: Detect unexpected extra files in lifecycle comparator (F6)**
- [x] **R1.T7: Make legacy GUT diagnostics deterministic and oracle-aligned (F7)**
- [x] **R1.T8: Resolve documentation findings F8–F10**
