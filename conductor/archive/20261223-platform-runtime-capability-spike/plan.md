# Spike platform runtime capabilities and record go/no-go findings — Implementation Plan

> **Branch:** `chore/20261223-platform-runtime-capability-spike`
> **Base:** `main` @ `c77fd48d226dc14bc081b8cec1fb448e8315bc7d`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Dev-only runtime probes member

- **Goal:** Add `packages/runtimeprobes` to `workspace.blood` with a dispatcher binary and deterministic self-child fixture modes covered by workspace tests.
- **Depends on:** none
- **Covers:** FR-1, NFR-1, NFR-6, AC-1
- **Touches:** `blood/workspace.blood`, `blood/packages/runtimeprobes/**`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes`
- **Status:** verified

- [x] **P1.T1: Add runtimeprobes workspace member and dispatcher** — covers: FR-1
  - [x] **P1.T1.1:** Create `packages/runtimeprobes/package.blood` and `main.blood` with a dispatcher for probe suites and helper modes; add the member to `workspace.blood`.
  - [x] **P1.T1.2:** Add package tests that exercise the dispatcher and ensure no product package depends on `runtimeprobes`.
- [x] **P1.T2: Implement deterministic self-child fixture modes** — covers: FR-1
  - [x] **P1.T2.1:** Implement helper modes for stdout/stderr emission, sleep, exit code, and grandchild spawning in the same binary.
  - [x] **P1.T2.2:** Add tests for deterministic fixture dispatch and verify the probe binary builds.

**Result:** verified
**Checkpoint:** 2950d18
**Evidence:** conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-1.md

## Phase 2: Process and filesystem probes

- **Goal:** Exercise process control and filesystem/path behavior with reproducible probe suites and recorded observations.
- **Depends on:** Phase 1
- **Covers:** FR-2, FR-3, NFR-3, NFR-4, AC-2, AC-3
- **Touches:** `blood/packages/runtimeprobes/**`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs`
- **Status:** verified

- [x] **P2.T1: Implement process runtime probes** — covers: FR-2
  - [x] **P2.T1.1:** Probe spawn argv/env/cwd, separate stdout/stderr capture/streaming, and exit codes using the self-child fixture.
  - [x] **P2.T1.2:** Probe timeout, terminate/kill escalation, and process-tree cleanup; assert no fixture descendants survive.
- [x] **P2.T2: Implement filesystem and path probes** — covers: FR-3
  - [x] **P2.T2.1:** Probe recursive walk, hidden/excluded paths, symlinks, and path normalization/errors in a temporary directory.
  - [x] **P2.T2.2:** Probe atomic file replacement, temp-file lifecycle, permissions, and cleanup.

**Result:** verified
**Checkpoint:** 26c9689
**Evidence:** conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-2.md

## Phase 3: Data, CLI, assets, and diagnostics probes

- **Goal:** Exercise config/data formats, CLI/stdio behavior, embedded-asset availability, and explicit error/exit mapping.
- **Depends on:** Phase 2
- **Covers:** FR-4, FR-6, FR-7, NFR-1, NFR-4, AC-4, AC-6, AC-7
- **Touches:** `blood/packages/runtimeprobes/**`, `blood/package.lock`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets`
- **Status:** verified

- [x] **P3.T1: Implement JSON/TOML/YAML data probes** — covers: FR-4
  - [x] **P3.T1.1:** Probe JSON parse/serialize and invalid-input behavior.
  - [x] **P3.T1.2:** Probe TOML (`gd-tools.toml` table/array/comment shapes) and YAML availability/round-trip/invalid-input behavior, adding any required Blood package dependency and lock entry.
- [x] **P3.T2: Implement CLI/stdio, asset, and diagnostics probes** — covers: FR-6, FR-7
  - [x] **P3.T2.1:** Probe argument/subcommand/option parsing, help/error exit behavior, and UTF-8 stdout/stderr.
  - [x] **P3.T2.2:** Probe standalone-binary asset embedding availability and explicit error/exit mapping.

**Result:** verified
**Checkpoint:** 2b59f75
**Evidence:** conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-3.md

## Phase 4: Capability report, metrics, and workspace docs

- **Goal:** Publish the watch probe result, per-capability ratings, measurements, Windows deferral, go/no-go gate, and workspace documentation.
- **Depends on:** Phase 3
- **Covers:** FR-5, FR-7, FR-8, FR-9, NFR-2, NFR-4, NFR-5, AC-5, AC-7, AC-8, AC-9
- **Touches:** `docs/runtime-capabilities.md`, `blood/README.md`, `blood/packages/runtimeprobes/**`, `blood/package.lock`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml`
- **Status:** verified

- [x] **P4.T1: Run watch probe and record full capability matrix** — covers: FR-5, FR-8
  - [x] **P4.T1.1:** Implement/run the watch probe covering recursive create/modify/delete/rename, debounce/coalescing observations, ignored paths, and clean shutdown.
  - [x] **P4.T1.2:** Write `docs/runtime-capabilities.md` with per-capability ratings, exact evidence commands, workarounds/design implications, Windows unverified/RM-18 note, and overall go/no-go gate.
- [x] **P4.T2: Record measurements and update workspace docs** — covers: FR-7, FR-9, AC-7, AC-9
  - [x] **P4.T2.1:** Measure cold/warm check/test/build timings and binary sizes for `runtimeprobes` and `gdtools`, recording them in the report and phase evidence.
  - [x] **P4.T2.2:** Document the dev-only `runtimeprobes` usage in `blood/README.md` and verify `gdtools --smoke`, `gd-tools/`, and CI workflow remain unchanged.

**Result:** verified
**Checkpoint:** fc6aa8d
**Evidence:** conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-4.md

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1-F6 by adding real YAML and watch probes, separating assertion failures from expected capability gaps, and correcting report/evidence details.
- **Depends on:** Phase 4
- **Covers:** F1, F2, F3, F4, F5, F6, FR-3, FR-4, FR-5, FR-8, NFR-4, AC-3, AC-4, AC-5
- **Touches:** `blood/workspace.blood`, `blood/packages/runtimeprobes/**`, `blood/package.lock`, `docs/runtime-capabilities.md`, `blood/README.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml`
- **Status:** verified

- [x] **R1.T1: Enable and probe YAML behavior** — covers: F2, FR-4, AC-4
  - [x] **R1.T1.1:** Add `pkg/yaml` dependency and lock entry, then replace YAML GAP stubs with parse/emit round-trip, Unicode, empty/partial, and invalid-input observations matching JSON/TOML probes.
  - [x] **R1.T1.2:** Add focused tests/assertions for YAML behavior and ensure data suite exits nonzero on failed assertions.
- [x] **R1.T2: Enable and implement watch probe** — covers: F1, FR-5, AC-5
  - [x] **R1.T2.1:** Add `pkg/watch` dependency, required workspace grant, and lock entries; implement bounded TempDir probe covering recursive create/modify/delete/rename events.
  - [x] **R1.T2.2:** Probe coalescing/debounce, ignored paths, and clean shutdown; verify cleanup leaves no fixture processes or temporary directory artifacts.
- [x] **R1.T3: Harden harness and correct report/evidence** — covers: F3, F4, F5, F6, FR-3, FR-8, NFR-4, AC-3
  - [x] **R1.T3.1:** Separate expected GAP emission from assertion failure, track failures per suite and return nonzero on failure, add harness failure test, and require both dotfile fixtures before hidden-flag PASS.
  - [x] **R1.T3.2:** Correct Blood version wording, replace ellipsized watch evidence commands and abbreviated paths, update capability matrix/README/evidence with observed YAML/watch results and measurements, and rerun full verification.

**Result:** verified
**Checkpoint:** 3e5494c
**Evidence:** conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R1.md

## Phase R2: Review Fixes

- **Goal:** Resolve round 2 Low findings L1-L3: replace the unmeasured child-process count with an accurate invariant, align the report test summary with captured evidence, and test the failure-to-exit mapping through a shared helper.
- **Depends on:** Phase R1
- **Covers:** L1, L2, L3, FR-5, FR-8, NFR-3, NFR-4
- **Touches:** `blood/packages/runtimeprobes/**`, `docs/runtime-capabilities.md`, `blood/README.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml`
- **Status:** verified

- [x] **R2.T1: Replace unmeasured child-process claim** — covers: L1, FR-5, NFR-3
  - [x] **R2.T1.1:** Replace `child_processes=0` with an accurate observed invariant (or implement a real check) in the watch probe and update `docs/runtime-capabilities.md`; keep historical phase-R1 evidence correction for the primary agent.
- [x] **R2.T2: Align report test summary** — covers: L2, FR-8, NFR-4
  - [x] **R2.T2.1:** Align report Phase R1 `blood test` summary with the captured evidence run (`executed=3 ... cached=17`) or record a separately labelled fresh run with command/output.
- [x] **R2.T3: Test failure-to-exit mapping** — covers: L3, NFR-4
  - [x] **R2.T3.1:** Extract a shared `probe_exit_code(h) -> u8` helper used by all suites and add a test asserting 1 with failures and 0 with gap-only observations.

**Result:** verified
**Checkpoint:** 569ecf4
**Evidence:** conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R2.md
