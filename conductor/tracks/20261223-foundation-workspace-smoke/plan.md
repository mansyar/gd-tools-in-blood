# Foundation Workspace, Standalone Build, and Linux CI Smoke — Implementation Plan

> **Branch:** `chore/20261223-foundation-workspace-smoke`
> **Base:** `main` @ `7858a5f15ccc71a51d85032aa9e85c27fcf5dbfc`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Workspace and package skeleton

- **Goal:** `blood/` contains the three workspace members with the intended dependency graph, minimal source, and cross-package tests that pass `blood check` and `blood test`.
- **Depends on:** none
- **Covers:** FR-1, FR-2, FR-3, NFR-1, NFR-3, AC-1
- **Touches:** `blood/workspace.blood`, `blood/packages/gdscript/**`, `blood/packages/gdtoolkit/**`, `blood/packages/gdtools/**`
- **Verification:** `cd blood && blood check && blood test`
- **Status:** verified

- [x] **P1.T1: Declare workspace members and dependency edges** — covers: FR-1
  - Add `gdscript`, `gdtoolkit`, and `gdtools` under `blood/packages/` and list them explicitly in `blood/workspace.blood`.
  - Create minimal `package.blood` manifests: `gdtoolkit` depends on `gdscript`; `gdtools` depends on both; keep capabilities minimal.
- [x] **P1.T2: Add minimal package source and cross-package tests** — covers: FR-2
  - Give each package a minimal public symbol and at least one runnable test so workspace test discovery covers all members.
  - Add tests in `gdtoolkit` that call `gdscript` and in `gdtools` that call both libraries, proving dependency resolution.
- [x] **P1.T3: Verify workspace check and test on Linux** — covers: FR-3, AC-1
  - Run the phase verification command and ensure all three members are checked and tested.

**Result:** verified
**Checkpoint:** a4e5a0f
**Evidence:** conductor/tracks/20261223-foundation-workspace-smoke/verification/phase-1.md

## Phase 2: Development binary and Linux smoke

- **Goal:** `gdtools` builds as a standalone executable and runs its internal development smoke path on Linux.
- **Depends on:** Phase 1
- **Covers:** FR-4, FR-5, FR-8, NFR-1, AC-2, AC-5
- **Touches:** `blood/packages/gdtools/**`
- **Verification:** `cd blood && blood check && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke`
- **Status:** verified

- [x] **P2.T1: Add the `gdtools` entrypoint and internal smoke mode** — covers: FR-4, FR-5
  - Add the package entrypoint and `--smoke` path that exits 0 with a stable internal marker proving startup and workspace linkage.
  - Keep behaviour explicitly temporary and do not expose a gd-tools compatibility command.
- [x] **P2.T2: Add focused tests for the smoke path** — covers: FR-5
  - Test the internal smoke symbol through `blood test` without requiring a built binary.
- [x] **P2.T3: Build and measure the Linux development binary** — covers: FR-8, AC-2, AC-5
  - Build to an ignored path, run `--smoke`, and record cold/warm check/test/build timings and binary size in phase evidence.

**Result:** verified
**Checkpoint:** b0ff8be
**Evidence:** conductor/tracks/20261223-foundation-workspace-smoke/verification/phase-2.md

## Phase 3: Linux CI workflow

- **Goal:** A committed GitHub Actions workflow pins Blood 0.0.19 and defines a Linux check/test/build/smoke job.
- **Depends on:** Phase 2
- **Covers:** FR-6, NFR-1, NFR-5, AC-3
- **Touches:** `.github/workflows/ci.yml`
- **Verification:** `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check`
- **Status:** verified

- [x] **P3.T1: Author the pinned Linux CI workflow** — covers: FR-6
  - Pin Blood 0.0.19 and a compatible Clang/LLD toolchain on `ubuntu-latest`.
  - Run check, test, build, and the development-binary smoke step without invoking Python.
- [x] **P3.T2: Validate workflow structure and document the no-remote limitation** — covers: FR-6, AC-3
  - Validate YAML syntax and confirm the Linux entry and all four command stages are present.
  - Record that live GitHub execution is pending until a remote exists and that Windows validation is deferred until Blood publishes a Windows archive.

**Result:** verified
**Checkpoint:** f6d5906
**Evidence:** conductor/tracks/20261223-foundation-workspace-smoke/verification/phase-3.md

## Phase 4: Workspace documentation

- **Goal:** The workspace is documented for contributors, including layout, commands, toolchain pin, CI status, and the temporary binary.
- **Depends on:** Phase 2
- **Covers:** FR-9, NFR-2, NFR-4, AC-6
- **Touches:** `blood/README.md`
- **Verification:** `cd blood && blood check && blood test && git diff --exit-code main -- gd-tools`
- **Status:** verified

- [x] **P4.T1: Document workspace layout and development workflow** — covers: FR-9
  - Explain package boundaries, dependency direction, minimal capabilities, local commands, build output path, and toolchain version.
  - Document that the development binary is temporary, CI is not live without a remote, and Windows validation is deferred until Blood publishes a Windows archive.
- [x] **P4.T2: Document limitations and repository hygiene** — covers: FR-9, NFR-4
  - Note that parser/linter/formatter/test-runner behaviour are out of scope for this track, and confirm generated artifacts stay ignored and `gd-tools/` is unchanged.

**Result:** verified
**Checkpoint:** d6c0a0c
**Evidence:** conductor/tracks/20261223-foundation-workspace-smoke/verification/phase-4.md

## Phase 5: Lint cleanup and integrated verification

- **Goal:** `blood lint` passes for the workspace without weakening tests, after wiring the cross-package marker helpers into the smoke path.
- **Depends on:** Phase 4
- **Covers:** FR-2, FR-3, NFR-1, AC-1
- **Touches:** `blood/packages/gdtools/**`
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified

- [x] **P5.T1: Wire marker helpers into the smoke path** — covers: FR-2, FR-3
  - Use the `gdtools` cross-package marker functions from production smoke code so they are no longer unwired exports.
  - Keep the existing cross-package tests and smoke marker contract intact.
- [x] **P5.T2: Verify the workspace passes lint** — covers: NFR-1, AC-1
  - Run the phase verification command and record the clean result.

**Result:** verified
**Checkpoint:** 984acf3
**Evidence:** conductor/tracks/20261223-foundation-workspace-smoke/verification/phase-5.md
