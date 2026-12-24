# Implement Native Test-Runner Vertical Slice — Implementation Plan

> **Branch:** `feat/20261224-native-test-runner-vertical-slice`
> **Base:** `main` @ `33909c9`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Test-Runner Oracle Baseline, Fixture Project, and Real Godot 4.8 Setup

- **Goal:** Extend the dev-only `compat/` oracle with deterministic native test-runner baselines, a real-Godot fixture project, and a pinned official Godot 4.8 Linux binary locally available for verification, without changing product code.
- **Depends on:** none
- **Covers:** FR-19, NFR-6, NFR-8
- **Touches:** `compat/src/gdtools_oracle/**`, `compat/tests/**`, `compat/goldens/test_runner/**`, `compat/fixtures/native_test_project/**`, `compat/README.md`, `compat/corpus/manifest.json`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle env --check && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens && test -x /tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 && /tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 --version`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 345a3e4
- **Evidence:** conductor/tracks/20261224-native-test-runner-vertical-slice/verification/phase-1.md

- [x] **P1.T1: Add test-runner oracle vectors, generation, comparison, and tests** — covers: FR-19
  - [x] **P1.T1.1: Extend pinned oracle generation/verification** with test-runner baselines derived from the read-only `gd-tools` snapshot: discovery/filter cases, GUT migration/config errors, Godot version parsing/resolution rules, result/error JSON payload and compact-failure shaping, JUnit XML bytes, addon file byte hashes, and flag/config validation behavior. Keep generation deterministic/offline and never edit `gd-tools/`.
  - [x] **P1.T1.2: Add a dev-only `compare-native-test-runner --binary PATH` comparator** that runs deterministic contract vectors against the native binary using fake-Godot fixtures where needed (version/import/preflight/runner/error cases) and compares strict JSON/envelopes/JUnit/addon files/exit codes; add comparator/error/determinism unit tests.
- [x] **P1.T2: Add real-Godot fixture project and obtain Godot 4.8** — covers: FR-19, NFR-6
  - [x] **P1.T2.1: Create a small deterministic Godot project fixture** under `compat/fixtures/native_test_project/` with `project.godot` and `GdToolsTest` suites covering pass/fail/skip, tags, parameterized selector, retry/flaky, per-test timeout, lifecycle hooks, and suite ordering. Integration tests copy it to temp dirs before invoking the native binary so generated addon/artifacts never dirty the repo.
  - [x] **P1.T2.2: Download the official Godot 4.8 stable Linux x86_64 build** into `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` from `https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip`; record asset/binary SHA-256 and `--version` output in `.conductor/evidence/` and ensure it is executable. Do not commit the binary.
  - [x] **P1.T2.3: Document oracle test-runner fixtures, comparator strictness, fixture layout, and real-Godot test environment** in `compat/README.md`; update manifest/provenance if any new corpus files are tracked.

## Phase 2: Test Command Parsing, Discovery/Filtering, and Godot Resolution

- **Goal:** Implement and unit-test the pure-Blood front half of `gdtools test`: option/config validation, test path resolution and suite discovery/filtering, runtime rejection, and Godot binary resolution/version gating, without executing Godot yet.
- **Depends on:** Phase 1
- **Covers:** FR-1, FR-2, FR-3, FR-4, FR-5, FR-6, FR-18, NFR-1, NFR-2, NFR-3
- **Touches:** `blood/packages/gdtools/test*.blood`, `blood/packages/gdtools/godot*.blood`, `blood/packages/gdtools/package.blood`
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** b812e13
- **Evidence:** conductor/tracks/20261224-native-test-runner-vertical-slice/verification/phase-2.md

- [x] **P2.T1: Implement test command parsing and validation** — covers: FR-1, FR-2, FR-18
  - [x] **P2.T1.1: Add test command option parser/model** for `PATHS`, `--runtime`, `--suite`, repeatable `--test`/`--tag`, `--test-timeout`, `--timeout`, `--junit-xml`, `--no-exit-code`, root `-p/--project`, `-v/-q`, `--json`, `--`, attached/`=` values, missing values, unknown options, and unexpected extra arguments.
  - [x] **P2.T1.2: Implement config/flag validation** including `--runtime gut` and config `test.runtime="gut"` migration errors, unknown runtime rejection, numeric bounds/defaults (`timeout` default 300, per-test timeout from CLI/config, retries from config), CLI-vs-config tag selection, deferred config fields accepted without changing execution, and deferred RM-9/10/11 flags rejected as unknown unless later explicitly declared.
- [x] **P2.T2: Implement path selection, discovery, and filtering** — covers: FR-3, FR-4, FR-5
  - [x] **P2.T2.1: Implement test path resolution** (`PATHS` override config, project-root-relative resolution, exact `.gd` vs recursive `*.gd`, ignore missing, dedup/sort by POSIX path) and pinned regex/semantic discovery for suite class/path-stem names, static/normal `test_*` methods, TAGS, isolated/integration declarations, helper ignoring, GutTest migration, missing-base and unreadable/invalid-UTF-8 errors.
  - [x] **P2.T2.2: Implement suite/test/tag filtering and no-suite error** preserving `name[case]` selectors for preflight and adding exhaustive pure-Blood unit tests plus oracle-vector alignment for discovery/filter behavior.
- [x] **P2.T3: Implement Godot resolution and version gate** — covers: FR-6
  - [x] **P2.T3.1: Implement binary resolution priority** (config binary, `GODOT_BIN`/`GODOT4_BIN`/`GODOT_PATH`, PATH `godot`/`godot4`, pinned common locations), version parsing, 4.5.0 minimum, actionable errors/envelopes, and unit tests using executable fake binaries/path fixtures for missing/non-executable/timeout/nonzero/garbage/old/valid versions.

## Phase 3: Bundled Addon Assets, Protocol Models, and Result/JUnit Shaping

- **Goal:** Ship the managed addon as deterministic generated Blood constants with tested auto-sync/deployment, and implement strict protocol v4 models plus deterministic result/JSON/JUnit shaping with atomic writes.
- **Depends on:** Phase 2
- **Covers:** FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, NFR-1, NFR-2, NFR-3, NFR-5, NFR-7
- **Touches:** `blood/packages/gdtools/test_addon*.blood`, `blood/packages/gdtools/test_protocol*.blood`, `blood/packages/gdtools/test_results*.blood`, `blood/packages/gdtools/test_io*.blood`, `compat/src/gdtools_oracle/**`, `compat/tests/**`
- **Verification:** `cd blood && blood check && blood lint && blood test && cd .. && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 460812b
- **Evidence:** conductor/tracks/20261224-native-test-runner-vertical-slice/verification/phase-3.md

- [x] **P3.T1: Generate and verify bundled test addon assets** — covers: FR-12, NFR-1, NFR-7
  - [x] **P3.T1.1: Add deterministic dev-only generator/check for the 9 addon files** from `gd-tools/src/gd_tools/addons/gd-tools-test/` into a committed generated Blood module with exact byte contents and stable ordering; add compat tests proving regenerated bytes/hashes equal the upstream snapshot and committed module.
  - [x] **P3.T1.2: Implement addon auto-sync/deployment** into `<project>/addons/gd-tools-test/`: create missing files, preserve identical files/mtime, back up differing files to `.backups/<name>.bak` with warning, overwrite, write idempotent `_version.txt` (`0.1.0\n`), preserve stale files, and map I/O errors cleanly; add pure/runtime unit tests with temp directories.
- [x] **P3.T2: Implement strict protocol v4 models and atomic serialization** — covers: FR-11, FR-14, NFR-2, NFR-5
  - [x] **P3.T2.1: Implement native test protocol structs/JSON codecs** for `NativeSuite`/`NativeTest`/`NativeTestIntegration`/`NativeTestParameters`/`NativeManifest`/`NativePreflightResult`/`NativeTestResult`/`NativeRunResult`, enum/constraint validation (`extra=forbid`, timeouts > 0, retries >= 0, protocol version 4, path/resource constraints), and atomic JSON/text/bytes write with parent creation and temp-file cleanup.
- [x] **P3.T3: Implement result aggregation, compact failure shaping, and JUnit XML** — covers: FR-11, FR-14, FR-15, FR-16
  - [x] **P3.T3.1: Implement status mapping/aggregation** (native test statuses to pass/fail/skip, totals/counts/duration/ordering, attempts/flaky, overall precedence error>failed>passed), JUnit XML serializer matching pinned bytes (declaration/testsuite/testcase/properties/failure/skipped/flaky/atomic output), and JSON result/error payload + compact failures shaping (collapse/truncation/location/snippet/key order) with oracle/golden unit tests.
  - [x] **P3.T3.2: Implement human result formatter** preserving upstream meaning for summaries, failure details, bounded diagnostics/stdout/stderr, and compact/deferred-option behavior, with `--json` stderr-routing hooks ready for CLI wiring.

## Phase 4: Process Orchestration, Preflight, Suite Execution, and Interrupts

- **Goal:** Implement the process layer that imports the project, runs protocol v4 preflight, executes suites sequentially with per-suite manifests/environments/timeouts, validates results/exit consistency, kills process trees on timeout/interrupt, and produces truthful aggregated outcomes.
- **Depends on:** Phase 3
- **Covers:** FR-7, FR-8, FR-9, FR-10, FR-16, FR-17, NFR-4, NFR-5
- **Touches:** `blood/packages/gdtools/test_process*.blood`, `blood/packages/gdtools/test_preflight*.blood`, `blood/packages/gdtools/test_orchestrator*.blood`, `blood/packages/gdtools/main.blood` (capability declarations only if needed)
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 8c9d9f6
- **Evidence:** conductor/tracks/20261224-native-test-runner-vertical-slice/verification/phase-4.md

- [x] **P4.T1: Implement process runner and process-tree lifecycle** — covers: FR-7, FR-10, FR-17, NFR-4
  - [x] **P4.T1.1: Implement piped Godot child execution** using proven runtime capabilities: own process group, capture/UTF-8 replacement decoding, timeout handling, kill group/SIGKILL + reap/close pipes, SIGINT/SIGTERM interrupt propagation, stale `GD_TOOLS_*` environment clearing/stdout+stderr capture, and sandbox-temp fake-process tests proving no surviving child after timeout/interrupt.
- [x] **P4.T2: Implement import, preflight, and sequential suite execution** — covers: FR-7, FR-8, FR-9, FR-10, FR-16
  - [x] **P4.T2.1: Implement import and preflight orchestration** in temp/fixture projects: run `--headless --import`, write preflight manifest, set/clear env, invoke preflight script, strictly parse/validate result, verify exit/status consistency, merge preflight suites preserving discovered metadata, and surface bounded diagnostics/errors.
  - [x] **P4.T2.2: Implement per-suite sequential execution** in discovery order with manifest/env/argv construction, headless vs windowed integration mode, strict result parsing, status/exit validation, synthetic `<process>` errors for timeout/crash/protocol failures, retry/timeout/flaky forwarding, interruption stop-dispatch behavior, and tests covering every failure mode with fake Godot executables plus real-Godot smoke hooks where possible.

## Phase 5: Integrate `gdtools test` CLI, Reporting, and End-to-End Verification

- **Goal:** Wire all components into the native `gdtools test` command and prove the full pipeline against oracle/fake-Godot vectors and the real Godot 4.8 fixture project, including JSON envelopes, JUnit files, addon sync, and exit codes.
- **Depends on:** Phase 4
- **Covers:** FR-1, FR-2, FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, NFR-1, NFR-2, NFR-3, NFR-4, NFR-5, NFR-8
- **Touches:** `blood/packages/gdtools/cli*.blood`, `blood/packages/gdtools/main.blood`, `blood/packages/gdtools/test_command*.blood`, `blood/packages/gdtools/test_*.blood`, `compat/goldens/contract/**`, `compat/tests/**`, `compat/src/gdtools_oracle/**`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && git diff --exit-code -- compat/goldens`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 8cdccc5
- **Evidence:** conductor/tracks/20261224-native-test-runner-vertical-slice/verification/phase-5.md

- [x] **P5.T1: Wire test command into the root CLI and output/exit framing** — covers: FR-1, FR-2, FR-15, FR-16, FR-18
  - [x] **P5.T1.1: Register `test` in root help/dispatch and implement root `--json` envelope/human stderr routing**, option/config/root error behavior, `--no-exit-code`, and exit mapping 0/1/2/130, preserving existing config commands and updating committed contract goldens for the new root command line intentionally.
  - [x] **P5.T1.2: Wire the complete command pipeline** (addon sync → Godot resolution → import → discovery/filter → preflight → sequential execution → aggregation → JUnit write → human/JSON report) and confirm deferred config fields/flags remain inert or rejected per spec.
- [x] **P5.T2: Add end-to-end contract and real-Godot integration verification** — covers: FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-16, FR-17, NFR-1, NFR-2, NFR-3, NFR-4, NFR-5, NFR-8
  - [x] **P5.T2.1: Add/extend fake-Godot contract vectors and oracle comparison** for every CLI/JSON/JUnit/addon-sync/exit/code path, including interrupted/timeout cases and root envelope byte equality; eliminate mismatches.
  - [x] **P5.T2.2: Add real Godot 4.8 integration tests using `GODOT_BIN`** over temp copies of `compat/fixtures/native_test_project/`: pass/fail/skip, filters/tags/parameterized selector, retry/flaky, timeout, lifecycle/order, addon deployment bytes, JUnit/JSON outputs, no surviving child processes; gate tests to skip clearly only when `GODOT_BIN` is absent, and run them in verification with the pinned 4.8 binary.
  - [x] **P5.T2.3: Verify build/smoke and full oracle/unit/integration suite**, fix failures within the configured retry policy, and record evidence.

## Phase 6: Documentation, Divergence Notes, and Final Scope Audit

- **Goal:** Document the delivered `gdtools test` contract and intentional divergences, audit asset provenance/native-only boundaries, and run the final scope/quality verification.
- **Depends on:** Phase 5
- **Covers:** FR-18, FR-19, NFR-1, NFR-6, NFR-7, NFR-8
- **Touches:** `docs/cli-contract.md`, `docs/native-test-runner.md` (new if helpful), `blood/README.md`, `compat/README.md`, `compat/NOTICE` or attribution docs as needed
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && git diff --check && git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 3a0b1e3
- **Evidence:** conductor/tracks/20261224-native-test-runner-vertical-slice/verification/phase-6.md

- [x] **P6.T1: Document test-runner contract, addon sync divergence, and deferred surface** — covers: FR-18, FR-19
  - [x] **P6.T1.1: Update `docs/cli-contract.md` and add/publish `docs/native-test-runner.md` content** for command options, config/root/runtime errors, discovery/filter rules, Godot resolution/import/preflight/execution flow, addon auto-sync semantics/backups/version file, JSON payload/envelope and JUnit output, exit codes, process/interrupt behavior, real-Godot test setup, and deferred RM-9/10/11/12/18 features.
  - [x] **P6.T1.2: Update `blood/README.md`, `compat/README.md`, and attribution/notice docs** for the new oracle comparator/fixtures/real-Godot verification and bundled addon provenance/MIT audit.
- [x] **P6.T2: Perform final native-only, scope, and quality audit** — covers: NFR-1, NFR-6, NFR-7, NFR-8
  - [x] **P6.T2.1: Verify no product code imports/invokes Python or `compat/`; generated addon bytes equal upstream; `gd-tools/`, `gdscript`, `gdtoolkit`, and CI workflow remain untouched; run full static/unit/contract/integration commands and final oracle checks; record phase evidence and prepare for review.**

## Phase R1: Review Fixes

- **Goal:** Resolve the review findings recorded in `conductor/tracks/20261224-native-test-runner-vertical-slice/review.md`: propagate interrupts raised during import/preflight to the shared exit-130 path (F1), truncate failure text and captured streams by characters on a valid UTF-8 boundary (F2), and align the synthetic `<process>` result with the protocol's `attempts >= 1` bound (F3).
- **Depends on:** Phase 6
- **Covers:** F1 (FR-17, AC-8), F2 (NFR-3, NFR-5, FR-19), F3 (protocol parity)
- **Touches:** `blood/packages/gdtools/test_preflight.blood`, `blood/packages/gdtools/test_command.blood`, `blood/packages/gdtools/test_orchestrator.blood`, `blood/packages/gdtools/test_results.blood`, `blood/packages/gdtools/test_preflight_tests.blood`, `blood/packages/gdtools/test_command_tests.blood`, `blood/packages/gdtools/test_orchestrator_tests.blood`, `blood/packages/gdtools/test_results_tests.blood`, `compat/tests/test_native_test_runner_integration.py`, `docs/native-test-runner.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && git diff --exit-code -- compat/goldens`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 4b2d89e
- **Evidence:** conductor/tracks/20261224-native-test-runner-vertical-slice/verification/phase-r1.md

- [x] **R1.T1: Propagate interrupts during import and preflight (F1)** — covers: F1, FR-17, AC-8
  - [x] **R1.T1.1: Surface an interrupted `ProcessOutcome` from `native_import_project` and `native_run_preflight`** (check `interrupted` before the timeout/result paths), and route it in `test_command.blood` to the interrupt failure path (exit 130, pinned interrupt message, no JUnit written) before any further Godot process is dispatched.
  - [x] **R1.T1.2: Add coverage for the interrupted import/preflight paths**: Blood unit tests that the interrupted outcome is surfaced rather than swallowed, plus compat integration scenarios that SIGINT a fake Godot during `--import` and during preflight, asserting exit 130, an `interrupted` envelope, no `results.xml`, and no surviving engine process.
- [x] **R1.T2: Truncate by characters on a UTF-8 boundary (F2)** — covers: F2, NFR-3, NFR-5, FR-19
  - [x] **R1.T2.1: Implement a shared character-based truncation helper** used by the 120/200 compact limits and the 5000-character stream limit, cutting only at a character boundary and never trapping on non-ASCII input.
  - [x] **R1.T2.2: Add non-ASCII regression tests** for compact message/snippet truncation and the bounded captured stream, asserting no trap and oracle-equal character limits; document the behaviour in `docs/native-test-runner.md` if the divergence list needs the clarification.
- [x] **R1.T3: Align the synthetic `<process>` result with the protocol bound (F3)** — covers: F3
  - [x] **R1.T3.1: Set `attempts: 1` on the synthetic `<process>` result** and extend the orchestrator engine-failure test to assert it.
- [x] **R1.T4: Re-run the full verification chain and record evidence** — covers: F1, F2, F3, NFR-8
  - [x] **R1.T4.1: Run the Phase R1 verification command end to end** (static/unit/contract/integration incl. real Godot 4.8), confirm no golden drift, and record evidence in `conductor/tracks/20261224-native-test-runner-vertical-slice/verification/phase-r1.md`.
