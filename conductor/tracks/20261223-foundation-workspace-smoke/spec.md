# Foundation Workspace, Standalone Build, and Linux + Windows CI Smoke — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

Establish the Blood workspace and cross-platform build foundation for the native `gd-tools` replacement. This track creates three package members with explicit dependency boundaries, proves they compile and test together, builds a runnable standalone development binary, and establishes Linux/Windows validation through a pinned CI workflow plus a Windows smoke run on the linked MSI machine.

## Problem / Motivation

The repository currently has an empty Blood workspace (`members: []`) and no build, package, or cross-platform verification path. Every later track depends on knowing that the workspace layout works, that package dependencies resolve, that a standalone binary can be produced, and that Blood 0.0.19 behaves on both target operating systems. Without this foundation, parser or runtime work would be built on unverified assumptions.

## Goals & Success Metrics

- **Goal:** A clean checkout builds, checks, tests, and runs a development binary from the Blood workspace on Linux and Windows.
- **Metric:** `blood check`, `blood test`, build, and smoke execution pass on Linux and on the MSI Windows machine, with commands and results recorded.
- **Goal:** The package boundaries are established before feature implementation.
- **Metric:** `gdscript`, `gdtoolkit`, and `gdtools` exist as workspace members with the intended dependency graph.
- **Goal:** Cross-platform validation is repeatable.
- **Metric:** A CI workflow pins Blood 0.0.19 and defines Linux + Windows jobs; local Linux and MSI Windows evidence are recorded.

## Scope

### In Scope

- Blood workspace with three members: `gdscript`, `gdtoolkit`, and `gdtools`.
- Dependency edges: `gdtoolkit` depends on `gdscript`; `gdtools` depends on `gdscript` and `gdtoolkit`.
- Minimal source and tests in each package to prove compilation, test discovery, and cross-package linkage.
- A temporary internal development binary built from `gdtools` that runs a startup/linkage smoke path.
- Linux and Windows CI workflow definition pinned to Blood 0.0.19, using the configured check/test/build/smoke steps.
- Windows smoke validation on the linked MSI machine, with evidence.
- Build-time and binary-size measurements on both platforms.
- Documentation of workspace layout, commands, toolchain pin, and current limitations.
- Repository hygiene so generated artifacts stay ignored and `gd-tools/` remains untouched.

### Out of Scope

- Runtime capability implementation and decisions (RM-2).
- Compatibility oracle harness and fixtures (RM-3).
- Shared CLI compatibility layer, config/discovery, JSON envelopes, or exit-code contract (RM-4).
- Parser, linter, formatter, test runner, coverage, watch, or any gd-tools command behaviour.
- `version --json`/`doctor` contract and all lifecycle commands (RM-12).
- Release packaging, signing, notices audit, and distribution (RM-13/RM-17).
- macOS support.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | The Blood workspace declares exactly the three members `gdscript`, `gdtoolkit`, and `gdtools`, with dependency edges matching the intended package boundaries. | must |
| FR-2 | Each package contains minimal source and at least one test; cross-package tests prove `gdtoolkit` can use `gdscript` and `gdtools` can use both libraries. | must |
| FR-3 | `blood check` and `blood test` succeed for the whole workspace from `blood/` on Linux. | must |
| FR-4 | `gdtools` builds as a standalone executable using the documented Blood build command. | must |
| FR-5 | Running the built development binary executes an internal smoke path, exits 0, and proves workspace linkage. It makes no compatibility claim and exposes no gd-tools command contract. | must |
| FR-6 | The Linux and Windows CI workflow pins Blood 0.0.19 and runs check, test, build, and binary smoke steps for both platforms without invoking Python. | must |
| FR-7 | Equivalent check, test, build, and binary smoke validation is executed on the linked MSI Windows machine, with commands, exit codes, outputs, and toolchain/OS details recorded. | must |
| FR-8 | Cold/warm check/test/build timings and Linux/Windows binary sizes are measured and recorded. | must |
| FR-9 | Workspace documentation explains package layout, dependency rules, local commands, toolchain pinning, CI workflow, and the temporary nature of the development binary. | should |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | The shipped/buildable code remains pure Blood; Python is not invoked by the Blood build, tests, CI smoke steps, or development binary. |
| NFR-2 | Builds stay scoped to this workspace; no full Blood compiler checkout or heavy build is required on the constrained development machine. |
| NFR-3 | Capabilities declared by packages are minimal and explicit for the code currently present. |
| NFR-4 | Generated build/test artifacts remain out of Git; the read-only `gd-tools/` snapshot is not modified. |
| NFR-5 | The workflow and commands are usable on both Linux and Windows without relying on Unix-only shell features for the core steps. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | `blood check` and `blood test` pass on Linux and exercise all three workspace members, including cross-package dependency tests. | FR-1, FR-2, FR-3 |
| AC-2 | The documented build command produces a runnable `gdtools` development binary on Linux, and the smoke run exits 0 with its expected internal marker. | FR-4, FR-5 |
| AC-3 | The CI workflow file defines pinned Blood 0.0.19 Linux and Windows jobs with check, test, build, and smoke steps. | FR-6 |
| AC-4 | MSI Windows validation passes the equivalent commands with evidence recorded in the track verification report; any environment blocker is recorded as `blocked`, not waived. | FR-7 |
| AC-5 | Linux and Windows binary sizes and cold/warm timings are recorded in verification evidence. | FR-8 |
| AC-6 | Documentation covers layout, commands, toolchain pin, CI status, and limitations, and `git diff` confirms no `gd-tools/` changes. | FR-9, NFR-4 |

## Edge Cases

- MSI lacks Blood 0.0.19, Clang/LLD 18, or a usable Windows toolchain: install or report a blocker rather than weakening the Windows gate.
- No Git remote exists, so the GitHub Actions workflow cannot be run live: local Linux and MSI Windows evidence satisfy this track; record the live-CI limitation.
- Build output naming/extension differs between Linux and Windows; documented smoke steps must account for both.
- A package with no discovered tests can cause `blood test` to exit 2; every package must include runnable tests so workspace test discovery is exercised.
- Workspace member globs or paths must resolve identically on both operating systems.
- Build artifacts or Blood store files must not dirty the working tree.

## Dependencies

- **Tracks:** none.
- **External:** Blood 0.0.19 and Clang/LLD 18 on the Linux development machine and the linked MSI Windows machine; GitHub Actions workflow will be authored but not executed until a remote exists.

## Open Questions & Assumptions

- **Assumption:** The linked MSI machine can run Blood 0.0.19 and a suitable Clang/LLD toolchain. If not, RM-1's Windows acceptance is blocked and reported.
- **Assumption:** Exact member directories are `blood/packages/<name>` unless Blood workspace conventions require a different path; the required membership and dependency edges are fixed.
- **Assumption:** The temporary development binary's marker/flag is an internal implementation detail and will be replaced by the real CLI in later tracks.
- **Open:** The pinned Blood 0.0.19 installation method in GitHub Actions will be chosen during implementation; it must not silently use a newer version.

## References

- `README.md`
- `conductor/product.md`
- `conductor/tech-stack.md`
- `conductor/roadmap.md` — RM-1
