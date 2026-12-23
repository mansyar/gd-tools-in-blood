# Foundation Workspace, Standalone Build, and Linux CI Smoke — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

Establish the Blood workspace and Linux build foundation for the native `gd-tools` replacement. This track creates three package members with explicit dependency boundaries, proves they compile and test together, builds a runnable standalone development binary, and establishes Linux validation through a pinned CI workflow. Windows validation is deferred until Blood publishes a Windows archive.

## Problem / Motivation

The repository currently has an empty Blood workspace (`members: []`) and no build, package, or cross-platform verification path. Every later track depends on knowing that the workspace layout works, that package dependencies resolve, that a standalone binary can be produced, and that Blood 0.0.19 behaves on both target operating systems. Without this foundation, parser or runtime work would be built on unverified assumptions.

## Goals & Success Metrics

- **Goal:** A clean checkout builds, checks, tests, and runs a development binary from the Blood workspace on Linux.
- **Metric:** `blood check`, `blood test`, build, and smoke execution pass on Linux, with commands and results recorded.
- **Goal:** The package boundaries are established before feature implementation.
- **Metric:** `gdscript`, `gdtoolkit`, and `gdtools` exist as workspace members with the intended dependency graph.
- **Goal:** Linux validation is repeatable.
- **Metric:** A CI workflow pins Blood 0.0.19 and defines a Linux job; local Linux evidence is recorded. Windows validation is deferred.

## Scope

### In Scope

- Blood workspace with three members: `gdscript`, `gdtoolkit`, and `gdtools`.
- Dependency edges: `gdtoolkit` depends on `gdscript`; `gdtools` depends on `gdscript` and `gdtoolkit`.
- Minimal source and tests in each package to prove compilation, test discovery, and cross-package linkage.
- A temporary internal development binary built from `gdtools` that runs a startup/linkage smoke path.
- Linux CI workflow definition pinned to Blood 0.0.19, using the configured check/test/build/smoke steps.
- Build-time and binary-size measurements on Linux.
- Documentation of workspace layout, commands, toolchain pin, and current limitations, including the Windows deferral.
- Repository hygiene so generated artifacts stay ignored and `gd-tools/` remains untouched.

### Out of Scope

- Runtime capability implementation and decisions (RM-2).
- Compatibility oracle harness and fixtures (RM-3).
- Shared CLI compatibility layer, config/discovery, JSON envelopes, or exit-code contract (RM-4).
- Parser, linter, formatter, test runner, coverage, watch, or any gd-tools command behaviour.
- `version --json`/`doctor` contract and all lifecycle commands (RM-12).
- Release packaging, signing, notices audit, and distribution (RM-13/RM-17).
- Windows CI validation and MSI Windows smoke validation until Blood publishes a Windows archive.
- macOS support.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | The Blood workspace declares exactly the three members `gdscript`, `gdtoolkit`, and `gdtools`, with dependency edges matching the intended package boundaries. | must |
| FR-2 | Each package contains minimal source and at least one test; cross-package tests prove `gdtoolkit` can use `gdscript` and `gdtools` can use both libraries. | must |
| FR-3 | `blood check` and `blood test` succeed for the whole workspace from `blood/` on Linux. | must |
| FR-4 | `gdtools` builds as a standalone executable using the documented Blood build command. | must |
| FR-5 | Running the built development binary executes an internal smoke path, exits 0, and proves workspace linkage. It makes no compatibility claim and exposes no gd-tools command contract. | must |
| FR-6 | The Linux CI workflow pins Blood 0.0.19 and runs check, test, build, and binary smoke steps without invoking Python. | must |
| FR-7 | **Withdrawn** — Windows CI validation and MSI Windows smoke validation are deferred until Blood publishes a Windows archive. | withdrawn |
| FR-8 | Cold/warm check/test/build timings and Linux binary size are measured and recorded. | must |
| FR-9 | Workspace documentation explains package layout, dependency rules, local commands, toolchain pinning, CI workflow, and the temporary nature of the development binary. | should |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | The shipped/buildable code remains pure Blood; Python is not invoked by the Blood build, tests, CI smoke steps, or development binary. |
| NFR-2 | Builds stay scoped to this workspace; no full Blood compiler checkout or heavy build is required on the constrained development machine. |
| NFR-3 | Capabilities declared by packages are minimal and explicit for the code currently present. |
| NFR-4 | Generated build/test artifacts remain out of Git; the read-only `gd-tools/` snapshot is not modified. |
| NFR-5 | The Linux workflow and commands avoid unnecessary complexity; Windows portability will be revisited when a Blood Windows archive exists. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | `blood check` and `blood test` pass on Linux and exercise all three workspace members, including cross-package dependency tests. | FR-1, FR-2, FR-3 |
| AC-2 | The documented build command produces a runnable `gdtools` development binary on Linux, and the smoke run exits 0 with its expected internal marker. | FR-4, FR-5 |
| AC-3 | The CI workflow file defines a pinned Blood 0.0.19 Linux job with check, test, build, and smoke steps. | FR-6 |
| AC-4 | **Withdrawn** — Windows validation is deferred until Blood publishes a Windows archive. | FR-7 (withdrawn) |
| AC-5 | Linux binary size and cold/warm timings are recorded in verification evidence. | FR-8 |
| AC-6 | Documentation covers layout, commands, toolchain pin, CI status, and limitations, and `git diff` confirms no `gd-tools/` changes. | FR-9, NFR-4 |

## Edge Cases

- Blood has no published Windows archive: Windows CI and MSI validation are deferred until an archive exists; this track records the deferral and does not weaken the Linux gate.
- No Git remote exists, so the GitHub Actions workflow cannot be run live: local Linux evidence satisfies this track; record the live-CI limitation.
- A package with no discovered tests can cause `blood test` to exit 2; every package must include runnable tests so workspace test discovery is exercised.
- Workspace member paths must resolve correctly on Linux.
- Build artifacts or Blood store files must not dirty the working tree.

## Dependencies

- **Tracks:** none.
- **External:** Blood 0.0.19 and Clang/LLD 18 on the Linux development machine; GitHub Actions workflow will be authored but not executed until a remote exists. Windows validation is deferred until Blood publishes a Windows archive.

## Open Questions & Assumptions

- **Decision (2026-12-23):** Windows CI and MSI validation are deferred until Blood publishes a Windows archive; tracked as a roadmap follow-up.
- **Assumption:** Exact member directories are `blood/packages/<name>` unless Blood workspace conventions require a different path; the required membership and dependency edges are fixed.
- **Assumption:** The temporary development binary's marker/flag is an internal implementation detail and will be replaced by the real CLI in later tracks.
- **Resolved:** The pinned Blood 0.0.19 Linux installation method uses the official release archive and checksum; it must not silently use a newer version.

## References

- `README.md`
- `conductor/product.md`
- `conductor/tech-stack.md`
- `conductor/roadmap.md` — RM-1
