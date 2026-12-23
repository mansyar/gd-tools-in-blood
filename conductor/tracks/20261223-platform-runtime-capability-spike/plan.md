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
- **Status:** pending

- [ ] **P1.T1: Add runtimeprobes workspace member and dispatcher** — covers: FR-1
  - [ ] **P1.T1.1:** Create `packages/runtimeprobes/package.blood` and `main.blood` with a dispatcher for probe suites and helper modes; add the member to `workspace.blood`.
  - [ ] **P1.T1.2:** Add package tests that exercise the dispatcher and ensure no product package depends on `runtimeprobes`.
- [ ] **P1.T2: Implement deterministic self-child fixture modes** — covers: FR-1
  - [ ] **P1.T2.1:** Implement helper modes for stdout/stderr emission, sleep, exit code, and grandchild spawning in the same binary.
  - [ ] **P1.T2.2:** Add tests for deterministic fixture dispatch and verify the probe binary builds.

<!--
The primary appends after acceptance:
**Result:** verified
**Checkpoint:** <short-sha>
**Evidence:** conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-1.md
-->

## Phase 2: Process and filesystem probes

- **Goal:** Exercise process control and filesystem/path behavior with reproducible probe suites and recorded observations.
- **Depends on:** Phase 1
- **Covers:** FR-2, FR-3, NFR-3, NFR-4, AC-2, AC-3
- **Touches:** `blood/packages/runtimeprobes/**`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs`
- **Status:** pending

- [ ] **P2.T1: Implement process runtime probes** — covers: FR-2
  - [ ] **P2.T1.1:** Probe spawn argv/env/cwd, separate stdout/stderr capture/streaming, and exit codes using the self-child fixture.
  - [ ] **P2.T1.2:** Probe timeout, terminate/kill escalation, and process-tree cleanup; assert no fixture descendants survive.
- [ ] **P2.T2: Implement filesystem and path probes** — covers: FR-3
  - [ ] **P2.T2.1:** Probe recursive walk, hidden/excluded paths, symlinks, and path normalization/errors in a temporary directory.
  - [ ] **P2.T2.2:** Probe atomic file replacement, temp-file lifecycle, permissions, and cleanup.

<!--
**Result:** verified
**Checkpoint:** <short-sha>
**Evidence:** conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-2.md
-->

## Phase 3: Data, CLI, assets, and diagnostics probes

- **Goal:** Exercise config/data formats, CLI/stdio behavior, embedded-asset availability, and explicit error/exit mapping.
- **Depends on:** Phase 2
- **Covers:** FR-4, FR-6, FR-7, NFR-1, NFR-4, AC-4, AC-6, AC-7
- **Touches:** `blood/packages/runtimeprobes/**`, `blood/package.lock`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets`
- **Status:** pending

- [ ] **P3.T1: Implement JSON/TOML/YAML data probes** — covers: FR-4
  - [ ] **P3.T1.1:** Probe JSON parse/serialize and invalid-input behavior.
  - [ ] **P3.T1.2:** Probe TOML (`gd-tools.toml` table/array/comment shapes) and YAML availability/round-trip/invalid-input behavior, adding any required Blood package dependency and lock entry.
- [ ] **P3.T2: Implement CLI/stdio, asset, and diagnostics probes** — covers: FR-6, FR-7
  - [ ] **P3.T2.1:** Probe argument/subcommand/option parsing, help/error exit behavior, and UTF-8 stdout/stderr.
  - [ ] **P3.T2.2:** Probe standalone-binary asset embedding availability and explicit error/exit mapping.

<!--
**Result:** verified
**Checkpoint:** <short-sha>
**Evidence:** conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-3.md
-->

## Phase 4: Capability report, metrics, and workspace docs

- **Goal:** Publish the watch probe result, per-capability ratings, measurements, Windows deferral, go/no-go gate, and workspace documentation.
- **Depends on:** Phase 3
- **Covers:** FR-5, FR-7, FR-8, FR-9, NFR-2, NFR-4, NFR-5, AC-5, AC-7, AC-8, AC-9
- **Touches:** `docs/runtime-capabilities.md`, `blood/README.md`, `blood/packages/runtimeprobes/**`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml`
- **Status:** pending

- [ ] **P4.T1: Run watch probe and record full capability matrix** — covers: FR-5, FR-8
  - [ ] **P4.T1.1:** Implement/run the watch probe covering recursive create/modify/delete/rename, debounce/coalescing observations, ignored paths, and clean shutdown.
  - [ ] **P4.T1.2:** Write `docs/runtime-capabilities.md` with per-capability ratings, exact evidence commands, workarounds/design implications, Windows unverified/RM-18 note, and overall go/no-go gate.
- [ ] **P4.T2: Record measurements and update workspace docs** — covers: FR-7, FR-9, AC-7, AC-9
  - [ ] **P4.T2.1:** Measure cold/warm check/test/build timings and binary sizes for `runtimeprobes` and `gdtools`, recording them in the report and phase evidence.
  - [ ] **P4.T2.2:** Document the dev-only `runtimeprobes` usage in `blood/README.md` and verify `gdtools --smoke`, `gd-tools/`, and CI workflow remain unchanged.

<!--
**Result:** verified
**Checkpoint:** <short-sha>
**Evidence:** conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-4.md
-->
