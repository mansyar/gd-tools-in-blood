# Test-Runner Execution & Flag Parity (RM-9a) — Implementation Plan

> **Branch:** `feat/20261227-test-runner-execution-parity`
> **Base:** `main` @ `897afd1e91892fea4fccac2ce6c3e40d5147a309`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Additive CLI Oracle Vectors

- **Goal:** Extend `compat/goldens/test_runner/` with CLI flag/validation vectors
  derived from the pinned Python oracle and record the red comparator proof; all
  existing 20 vectors stay byte-stable.
- **Depends on:** none
- **Covers:** FR-1, FR-8, FR-9, AC-1, AC-7
- **Touches:** `compat/goldens/test_runner/`, `compat/fixtures/test_runner/`, `compat/tests/`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** b3d333a
- **Evidence:** conductor/tracks/20261227-test-runner-execution-parity/verification/phase-1.md

- [x] **P1.T1: Add CLI flag and validation vector fixtures** — covers: FR-1, FR-8, FR-9
  - [x] **P1.T1.1: Cover accepted flag forms (bare, `=`, value, short `-x`) and defaults**
  - [x] **P1.T1.2: Cover range/type/choice errors and deferred unknown-option rejections**
- [x] **P1.T2: Regenerate and verify additive test_runner goldens** — covers: FR-9, AC-7
- [x] **P1.T3: Record red `compare-native-test-runner` proof and comparator tests** — covers: FR-9, AC-1

## Phase 2: CLI Flags & Declarative Validation

- **Goal:** Native `test` command accepts and validates every RM-9a flag with
  exact oracle exit codes, help text, and error messages, while deferred flags
  remain rejected as unknown options.
- **Depends on:** Phase 1
- **Covers:** FR-1, FR-8, AC-1, AC-9
- **Touches:** `blood/packages/gdtools/test_options.blood`, `blood/packages/gdtools/test_validation.blood`, `blood/packages/gdtools/test_command.blood`, `blood/packages/gdtools/test_options_tests.blood`, `blood/packages/gdtools/test_validation_tests.blood`, `blood/packages/gdtools/test_command_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 2f76088
- **Evidence:** conductor/tracks/20261227-test-runner-execution-parity/verification/phase-2.md

- [x] **P2.T1: Parse new options and update `test` help text** — covers: FR-1
  - [x] **P2.T1.1: Implement bare/value/`=` forms, `--strict-orphans`/`--no-strict-orphans`, `-x`**
  - [x] **P2.T1.2: Implement `--parallel` (1–32) and `--durations` (≥ 0) range validation**
- [x] **P2.T2: Implement stage-aligned declarative flag validation table** — covers: FR-8, AC-9
- [x] **P2.T3: Add Blood unit tests for every new parse/validation path** — covers: FR-1, FR-8, AC-1

## Phase 3: Parallel Workers, Batching & Output Modes

- **Goal:** Concurrent Godot worker dispatch with oracle-equivalent batch planning,
  worker env propagation, retries, fail-fast, slowest-test reporting, compact
  output, and deterministic result merging; additive vectors green.
- **Depends on:** Phase 2
- **Covers:** FR-2, FR-3, FR-5, FR-6, FR-7, FR-9, NFR-1, NFR-2, AC-2, AC-3, AC-5, AC-6, AC-8
- **Touches:** `blood/packages/gdtools/test_orchestrator.blood`, `blood/packages/gdtools/test_process.blood`, `blood/packages/gdtools/test_results.blood`, `blood/packages/gdtools/test_preflight.blood`, `blood/packages/gdtools/*_tests.blood`, `compat/goldens/test_runner/`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** aa1db6c
- **Evidence:** conductor/tracks/20261227-test-runner-execution-parity/verification/phase-3.md

- [x] **P3.T1: Implement worker sizing, batch planning and isolation** — covers: FR-2, AC-2
  - [x] **P3.T1.1: Default `min(cpu_count, ceil(suites / 12))` and explicit `--parallel` cap**
  - [x] **P3.T1.2: Consecutive ≤ 12 batch-eligible chunks, singletons, `--isolate=suite`**
- [x] **P3.T2: Implement concurrent dispatch, env vars, retry, exitfirst and timeouts** — covers: FR-3, NFR-2, AC-3
- [x] **P3.T3: Implement deterministic merge, `--durations` and `--compact` + additive vectors** — covers: FR-5, FR-6, FR-7, FR-9, AC-5, AC-6

## Phase 4: Preflight/Import Caches & `--no-cache`

- **Goal:** Upstream-compatible file caches with content-keyed invalidation,
  fail-open behavior, no cache update on failed import, and complete
  `--no-cache` bypass; cache vectors green.
- **Depends on:** Phase 3
- **Covers:** FR-4, FR-9, NFR-3, AC-4, AC-8
- **Touches:** `blood/packages/gdtools/test_preflight.blood`, `blood/packages/gdtools/test_orchestrator.blood`, `blood/packages/gdtools/test_addon.blood`, `blood/packages/gdtools/*_tests.blood`, `compat/goldens/test_runner/`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 15b77c4
- **Evidence:** conductor/tracks/20261227-test-runner-execution-parity/verification/phase-4.md

- [x] **P4.T1: Implement preflight and import cache stores under `.gd-tools/native/`** — covers: FR-4
- [x] **P4.T2: Implement fail-open invalidation and `--no-cache` bypass** — covers: FR-4, NFR-3, AC-4
- [x] **P4.T3: Add cache unit/live-Godot tests and additive oracle vectors** — covers: FR-4, FR-9, AC-4, AC-8

## Phase 5: Integrated Verification & Doc Sync

- **Goal:** All verification layers and live Godot integration pass; RM-9a
  divergences retired in docs while RM-9b/RM-10/RM-11 divergences remain explicit.
- **Depends on:** Phase 4
- **Covers:** FR-10, NFR-4, NFR-5, AC-7, AC-9
- **Touches:** `docs/native-test-runner.md`, `docs/cli-contract.md`, `conductor/tracks/20261227-test-runner-execution-parity/verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools`
- **Status:** verified

- [x] **P5.T1: Run full static, unit, contract, and live Godot integration verification** — covers: NFR-5, AC-7, AC-8
- [x] **P5.T2: Sync `docs/native-test-runner.md` and `docs/cli-contract.md` divergences** — covers: FR-10, AC-9
- [x] **P5.T3: Commit integrated verification evidence and touch-boundary check** — covers: NFR-4, NFR-5

- **Result:** verified
- **Checkpoint:** 845404f
- **Evidence:** conductor/tracks/20261227-test-runner-execution-parity/verification/integrated.md

<!--
Review fixes are appended by `conductor-review` as:

## Phase R1: Review Fixes

- **Goal:** Resolve review findings ...
- **Depends on:** Phase 5
- **Covers:** review findings
- **Touches:** ...
- **Verification:** ...
- **Status:** pending

- [ ] **R1.T1: Resolve `finding ID`** — covers: `finding ID`
-->

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1–F7 from round 1 (no Critical/High; 4 Medium, 3 Low).
- **Depends on:** Phase 5
- **Covers:** F1, F2, F3, F4, F5, F6, F7
- **Touches:** `blood/packages/gdtools/test_orchestrator.blood`, `blood/packages/gdtools/test_orchestrator_tests.blood`, `blood/packages/gdtools/test_command.blood`, `blood/packages/gdtools/test_preflight.blood`, `blood/packages/gdtools/test_preflight_tests.blood`, `compat/tests/test_test_runner_additive_vectors.py`, `conductor/tracks/20261227-test-runner-execution-parity/verification/integrated.md`, `conductor/tracks/20261227-test-runner-execution-parity/verification/phase-3.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `f620bc6`
- **Evidence:** `conductor/tracks/20261227-test-runner-execution-parity/verification/phase-R1.md`

- [x] **R1.T1: Resolve F1 (unattributed worker entries)** — covers: F1, FR-3, FR-7
- [x] **R1.T2: Resolve F2 (worker slot from effective workers) and F6 (dead context field)** — covers: F2, F6, FR-3, AC-3
- [x] **R1.T3: Resolve F3 (AC-2 worker/batch sizing unit tests and evidence)** — covers: F3, FR-2, AC-2
- [x] **R1.T4: Resolve F4 (non-UTF-8 `.gd` import-cache digest)** — covers: F4, FR-4, NFR-3, AC-4
- [x] **R1.T5: Resolve F5 and F7 (stale comments/docstring)** — covers: F5, F7, FR-9, FR-10
