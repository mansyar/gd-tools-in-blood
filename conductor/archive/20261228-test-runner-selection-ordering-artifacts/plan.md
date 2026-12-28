# Complete native test-runner selection, ordering, snapshot, and artifact parity (RM-9b) — Implementation Plan

> **Branch:** `feat/20261228-test-runner-selection-ordering-artifacts`
> **Base:** `main` @ `e632654`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Regenerated Baselines & Additive RM-9b Oracle Vectors

- **Goal:** Regenerate the 20 pinned test-runner baseline vectors to exact upstream parity (retiring the artifact-index divergence on 7 vectors) and add opt-in `cli_rm9b_*` additive vectors with a recorded red comparator proof.
- **Depends on:** none
- **Covers:** FR-11, NFR-2, AC-10
- **Touches:** `compat/goldens/test_runner/`, `compat/fixtures/test_runner/`, `compat/tests/`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** ba0f720
- **Evidence:** conductor/tracks/20261228-test-runner-selection-ordering-artifacts/verification/phase-1.md
- **Accepted deviation (user-approved 2026-12-28):** the 12-line retirement of the 7 artifact-index `divergence` annotations in `compat/src/gdtools_oracle/test_runner_baselines.py` (precedent `c207587`); NFR-2/NFR-4/AC-11 relaxed to allow this specific oracle-source edit.

- [x] **P1.T1: Regenerate pinned test-runner baseline to exact upstream parity** — covers: FR-11, AC-10
  - [x] **P1.T1.1: Clear the artifact-index divergence annotation from the 7 affected vectors and regenerate `compat/goldens/test_runner/baseline.json`**
  - [x] **P1.T1.2: Verify unchanged 20 vector inputs and exact upstream stdout/stderr/expected-files/JUnit expectations**
- [x] **P1.T2: Add opt-in `cli_rm9b_*` additive vectors and fixtures** — covers: FR-11, AC-10
  - [x] **P1.T2.1: Cover `--shard` valid/invalid forms, `--random-order`/`--no-random-order`, `--seed` (including 0), and snapshot flags**
  - [x] **P1.T2.2: Cover artifact index publication, JUnit `artifact_index`, flaky detection, and config fallback cases**
- [x] **P1.T3: Record red `compare-native-test-runner` proof and comparator tests** — covers: FR-11, NFR-2, AC-10

## Phase 2: RM-9b CLI Flags, Validation & Config Resolution

- **Goal:** Native `test` accepts and validates every RM-9b flag with exact oracle help/errors and resolves effective execution values from `[test]` config, CI env, and CLI with correct precedence.
- **Depends on:** Phase 1
- **Covers:** FR-1, FR-2, FR-3, FR-10, NFR-6, AC-1, AC-2, AC-3
- **Touches:** `blood/packages/gdtools/test_options.blood`, `blood/packages/gdtools/test_validation.blood`, `blood/packages/gdtools/test_command.blood`, `blood/packages/gdtools/test_options_tests.blood`, `blood/packages/gdtools/test_validation_tests.blood`, `blood/packages/gdtools/test_command_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify`
- **Primary note:** full `compare-native-test-runner` is deferred to Phase 4/5 because the 7 regenerated baseline vectors require Phase 4 artifact-index publication before they can pass; Phase 1 records the red comparator proof.
- **Status:** verified
- **Result:** verified
- **Checkpoint:** be2a853
- **Evidence:** conductor/tracks/20261228-test-runner-selection-ordering-artifacts/verification/phase-2.md

- [x] **P2.T1: Parse RM-9b options, `--seed` range, and `--shard` form with exact upstream help and errors** — covers: FR-1, AC-1
  - [x] **P2.T1.1: Add `--shard`, `--random-order/--no-random-order`, `--seed`, `--snapshot-check`, `--snapshot-update` and exact help strings**
  - [x] **P2.T1.2: Mirror `_validate_shard` messages and `--test` single-value last-wins help wording; keep RM-10/RM-11 flags unknown-option**
- [x] **P2.T2: Align stage-aligned declarative validation rules** — covers: FR-2, AC-2
- [x] **P2.T3: Resolve effective options from `[test]` config, CI env, and CLI precedence** — covers: FR-3, FR-10, AC-3
  - [x] **P2.T3.1: Wire `parallel`, `durations`, `strict_orphans`, `random_order`, `seed`, `snapshot_check` (`is not None` for seed; `--no-random-order` overrides)**
  - [x] **P2.T3.2: Implement `CI=true` snapshot auto-check and `--snapshot-update` override**
- [x] **P2.T4: Add Blood unit tests for every parse, validation, and config-resolution path** — covers: FR-1, FR-2, FR-3, FR-10, NFR-6

## Phase 3: Shard Selection, Random Ordering & Snapshot Env

- **Goal:** Sharded suite selection, deterministic post-preflight seeded ordering with replay line, and snapshot check/update env propagation across isolated and batched workers.
- **Depends on:** Phase 2
- **Covers:** FR-4, FR-5, FR-6, NFR-1, AC-4, AC-5, AC-6
- **Touches:** `blood/packages/gdtools/test_discovery.blood`, `blood/packages/gdtools/test_orchestrator.blood`, `blood/packages/gdtools/test_command.blood`, `blood/packages/gdtools/test_process.blood`, `blood/packages/gdtools/*_tests.blood`, `compat/goldens/test_runner/`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 17a9d7e
- **Evidence:** conductor/tracks/20261228-test-runner-selection-ordering-artifacts/verification/phase-3.md
- **Primary note:** full `compare-native-test-runner` (normal and `GDTOOLS_NATIVE_COMPARE=1`) and live Godot 4.8 `unittest discover -s compat/tests` are deferred to Phase 4/5, where artifact-index publication makes the regenerated baseline and additive vectors pass.

- [x] **P3.T1: Implement plan-order shard selection before ordering and batching** — covers: FR-4, AC-4
  - [x] **P3.T1.1: Assign suite `i` to shard `(i % N) + 1`; print exact empty-shard message and return zeroed passed result**
- [x] **P3.T2: Implement seeded ordering with 31-bit seed generation and single-stream shuffle** — covers: FR-5, NFR-1, AC-5
  - [x] **P3.T2.1: Apply `random.Random(seed)` to suites then methods after preflight; emit exact replay line (stderr under `--json`)**
  - [x] **P3.T2.2: Record effective seed for artifact publication and verify deterministic replay**
- [x] **P3.T3: Propagate snapshot env to isolated and batched worker processes** — covers: FR-6, AC-6
  - [x] **P3.T3.1: Set `GD_TOOLS_SNAPSHOT_UPDATE=1` / `GD_TOOLS_SNAPSHOT_CHECK=1` or pop check from inherited env**
  - [x] **P3.T3.2: Add Blood unit tests and live Godot 4.8 shard/seed/snapshot tests**

## Phase 4: Run Identity, Artifact Index & Output Publication

- **Goal:** Publish the full upstream artifact layout and index with realized paths, seed, flaky/fail-fast/omitted metadata, incomplete-on-interrupt handling, retention pruning, and JSON/JUnit/human output parity.
- **Depends on:** Phase 3
- **Covers:** FR-7, FR-8, FR-9, NFR-1, NFR-2, AC-7, AC-8, AC-9
- **Touches:** `blood/packages/gdtools/test_results.blood`, `blood/packages/gdtools/test_orchestrator.blood`, `blood/packages/gdtools/test_io.blood`, `blood/packages/gdtools/test_command.blood`, `blood/packages/gdtools/*_tests.blood`, `compat/goldens/test_runner/`, `compat/fixtures/test_runner/`, `compat/tests/`, `compat/src/gdtools_oracle/test_runner_baselines.py`
- **Primary note:** `compat/fixtures/test_runner/` and `compat/tests/` added so the phase can retire the 4 `cli_rm9a_deferred_*` specs that still assert `NoSuchOption` for now-supported RM-9b flags and regenerate opt-in additive vectors. User-approved second minimal oracle edit: add `compat/src/gdtools_oracle/test_runner_baselines.py` to retire the stale `cli_test_flag_shard_unknown` vector and regenerate `compat/goldens/test_runner/baseline.json`; all other `compat/src/gdtools_oracle/*` files and `gd-tools/` remain untouched.
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** db15b26
- **Evidence:** conductor/tracks/20261228-test-runner-selection-ordering-artifacts/verification/phase-4.md

- [x] **P4.T1: Implement SAFE_RUN_ID run identity, `.gdtools-run` marker, and realized artifact layout** — covers: FR-7, AC-7
- [x] **P4.T2: Publish `artifacts.json` with statuses, seed, flaky/fail-fast/omitted metadata, interrupt handling, and retention pruning** — covers: FR-8, NFR-1, AC-7, AC-8
  - [x] **P4.T2.1: Include realized `preflight/*` and `native/suite-%04d.*` paths (including `.events.ndjson`)**
  - [x] **P4.T2.2: Publish `status="incomplete"` with exact interrupt line; prune only marked direct child dirs**
- [x] **P4.T3: Wire JSON `artifact_index_path`, `Run artifacts:` line, and JUnit `artifact_index` property with unit/live tests** — covers: FR-9, NFR-2, AC-9

## Phase 5: Integrated Verification & Doc Sync

- **Goal:** All verification layers and live Godot integration pass; divergences 7, 9, 13 and the RM-9b part of 8 are retired in docs while coverage and RM-10/RM-11 divergences stay explicit.
- **Depends on:** Phase 4
- **Covers:** FR-11, NFR-2, NFR-3, NFR-4, NFR-5, AC-10, AC-11, AC-12
- **Touches:** `docs/native-test-runner.md`, `docs/cli-contract.md`, `conductor/tracks/20261228-test-runner-selection-ordering-artifacts/verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle ':!compat/src/gdtools_oracle/test_runner_baselines.py'`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `f4f4bc9`
- **Evidence:** conductor/tracks/20261228-test-runner-selection-ordering-artifacts/verification/integrated.md

- [x] **P5.T1: Run full static, unit, build, contract, additive, and live Godot verification** — covers: NFR-3, NFR-5, AC-10, AC-11
- [x] **P5.T2: Sync `docs/native-test-runner.md` and `docs/cli-contract.md` divergences** — covers: FR-11, AC-12
- [x] **P5.T3: Commit integrated verification evidence and touch-boundary check** — covers: NFR-2, NFR-4

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1–F7: config-only execution settings, usage-error JSON envelope, `--shard` + `--watch` PRE_CONFIG rule, snapshot summary/obsolete output, truthful integrated verification including the opt-in additive comparator, and stale comments/docs.
- **Depends on:** Phase 5
- **Covers:** F1, F2, F3, F4, F5, F6, F7
- **Touches:** `blood/packages/gdtools/test_command.blood`, `blood/packages/gdtools/test_options.blood`, `blood/packages/gdtools/test_validation.blood`, `blood/packages/gdtools/test_results.blood`, `blood/packages/gdtools/test_orchestrator.blood`, `blood/packages/gdtools/test_command_tests.blood`, `blood/packages/gdtools/test_options_tests.blood`, `blood/packages/gdtools/test_validation_tests.blood`, `blood/packages/gdtools/test_results_tests.blood`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `conductor/tracks/20261228-test-runner-selection-ordering-artifacts/verification/integrated.md`, `conductor/tracks/20261228-test-runner-selection-ordering-artifacts/verification/phase-R1.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_test_runner_additive_vectors.py' -k test_compare_native_runner_all_vectors && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle ':!compat/src/gdtools_oracle/test_runner_baselines.py'`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `40268d9`
- **Evidence:** conductor/tracks/20261228-test-runner-selection-ordering-artifacts/verification/phase-R1.md

- [x] **R1.T1: Resolve F1–F4 (four High additive-parity defects)** — covers: F1, F2, F3, F4
- [x] **R1.T2: Resolve F5–F7 (evidence claim, comments, docs)** — covers: F5, F6, F7
