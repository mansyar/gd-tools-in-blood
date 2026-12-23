# Spike platform runtime capabilities and record go/no-go findings — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

Add a Linux-only, dev-only runtime probe workspace member, `runtimeprobes`,
with a deterministic Blood-built child helper fixture. Use it to measure the
Blood 0.0.19 capabilities required by the `gd-tools` CLI and publish a durable
capability matrix and go/no-go decision in `docs/runtime-capabilities.md`. No
product command behaviour or CI workflow changes are delivered by this track.

## Problem / Motivation

The native `gd-tools` replacement depends on Blood process control, filesystem
and path operations, config/data formats, file watching, CLI/stdio behaviour,
asset bundling, and reliable build characteristics. Blood 0.0.19 is pre-alpha
and these APIs are not yet proven for the required workflows. Without an early
capability spike, later tracks could commit to designs that Blood cannot
support, or discover blocking gaps only after parser/formatter/test-runner work
is underway.

## Goals & Success Metrics

- **Goal:** Produce reproducible Linux evidence and a per-capability
  Pass / Pass with workaround / Blocked / Unverified rating for every runtime
  area needed by the CLI.
- **Metric:** `docs/runtime-capabilities.md` contains every capability area,
  its evidence command or probe output, workarounds/design implications, the
  Windows deferral to RM-18, and an overall `GO`, `GO with workarounds`, or
  `NO-GO` gate for downstream tracks.
- **Metric:** All probe code and fixtures run without Python or a sidecar and
  workspace `blood check`, `blood lint`, and `blood test` pass.

## Scope

### In Scope

- A new dev-only workspace member `blood/packages/runtimeprobes` not depended on
  by shipped product packages.
- One probe binary with dispatch modes for probe suites and a deterministic
  self-child fixture used by process probes.
- Bounded probes for process spawning/streaming/timeout/kill/tree cleanup,
  filesystem walking/symlinks/atomic replacement, JSON/TOML/YAML, file watch,
  CLI/stdio, embedded template/addon assets, explicit error/exit behavior, and
  build time/binary size observations.
- `docs/runtime-capabilities.md` and workspace README documentation updates.
- Linux-only evidence now; Windows explicitly marked unverified/deferred to
  RM-18.

### Out of Scope

- Production helpers, CLI commands, parser/linter/formatter/test-runner,
  coverage, or watch product behavior.
- Windows CI, MSI validation, Windows runtime evidence, macOS, or release
  packaging.
- Edits under `gd-tools/`, changes to `.github/workflows/ci.yml`, or changes
  to the existing `gdtools` development smoke contract.
- Exhaustive conformance testing of every package edge case; the spike is a
  bounded proof per capability.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Add dev-only workspace member `runtimeprobes` with probe entry points and a Blood-built child helper; no product package depends on it; workspace check/lint/test cover it. | must |
| FR-2 | Probe process runtime: spawn argv/env/cwd, capture stdout/stderr and streaming, exit codes, timeout, terminate/kill escalation, and grandchild/process-tree cleanup. | must |
| FR-3 | Probe filesystem/path runtime: recursive walking, hidden/excluded files, symlinks, relative/absolute normalization, atomic replace, temp files, permissions and errors. | must |
| FR-4 | Probe data formats: JSON parse/serialize, TOML parse for `gd-tools.toml` shapes, YAML availability/parse, round-trip and invalid-input behaviour. | must |
| FR-5 | Probe watching: recursive create/modify/delete/rename events, debounce/coalescing behavior, ignored-path handling, and clean shutdown. | must |
| FR-6 | Probe CLI/stdio and assets: argument/subcommand/option parsing, help/error exits, UTF-8 stdout/stderr, and whether template/addon assets can be embedded in a standalone binary. | must |
| FR-7 | Probe diagnostics/build characteristics: explicit error handling/exit mapping, cold/warm check/test/build timing, and binary sizes. | must |
| FR-8 | Record per-capability ratings (`Pass`, `Pass with workaround`, `Blocked`, `Unverified`) with exact evidence commands in `docs/runtime-capabilities.md`, include Windows as unverified/deferred to RM-18, and state the overall gate (`GO`, `GO with workarounds`, or `NO-GO`/design change) for downstream tracks. | must |
| FR-9 | Keep product CLI/binary behaviour unchanged; the existing `gdtools` smoke binary and tests continue to pass. | must |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Pure Blood probe code and helper fixture; no Python or sidecar dependency in build, tests, or runtime probes. |
| NFR-2 | Linux-only evidence now; explicitly mark Windows unverified until RM-18 and make no unsupported Windows claims. |
| NFR-3 | Bounded probes with timeouts and cleanup; no orphan processes or temp files; builds stay scoped under constrained memory. |
| NFR-4 | Reproducible commands and deterministic assertions for pass/fail; timing and size numbers are recorded observations, not brittle thresholds. |
| NFR-5 | No production helpers, CLI contract changes, CI changes, or edits under `gd-tools/`; `runtimeprobes` is dev-only. |
| NFR-6 | Minimal explicit capabilities and clean repository hygiene; generated artifacts remain ignored. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | `runtimeprobes` is in `workspace.blood`, has no shipped reverse dependencies, and workspace check/lint/test pass. | FR-1 |
| AC-2 | Process probe exercises all FR-2 scenarios using the Blood-built helper and records observations, including timeout/kill behavior and any surviving-child cleanup result. | FR-2 |
| AC-3 | Filesystem probe evidence covers walk/exclusions/symlinks/atomic replace/temp/error behavior. | FR-3 |
| AC-4 | Data probe evidence covers JSON/TOML/YAML round-trip and invalid-input behavior. | FR-4 |
| AC-5 | Watch probe evidence covers recursive events, coalescing/debounce observations, and clean shutdown. | FR-5 |
| AC-6 | CLI/stdio and asset-embedding findings are recorded with evidence. | FR-6 |
| AC-7 | Diagnostics and cold/warm build timing/size measurements are recorded. | FR-7 |
| AC-8 | `docs/runtime-capabilities.md` contains the full matrix, evidence, workarounds/design implications, Windows unverified note, and overall go/no-go gate. | FR-8 |
| AC-9 | `gdtools` smoke still prints `gdtools-dev-smoke-ok`; `.github/workflows/ci.yml` and `gd-tools/` are unchanged. | FR-9 |

## Edge Cases

- Child process ignores or delays termination; escalation to force kill; a
  grandchild must not survive cleanup.
- Streaming output with both stdout and stderr; non-zero exit codes; invalid
  argv/env/cwd; process spawn failure.
- Directory walk with hidden files, excluded paths, broken symlinks, symlink
  loops, paths with spaces/Unicode, missing permissions, and atomic replace
  over an existing file.
- Invalid or duplicate JSON/TOML/YAML keys, Unicode/escape handling, and empty
  or partial config files.
- Watch event storms, create/delete/rename within the debounce window, and
  shutdown while events are pending.
- No Blood Windows archive available; Windows remains unverified until RM-18.
- Probe run under the constrained development machine without excessive
  memory, long hangs, or orphaned files/processes.

## Dependencies

- **Tracks:** `20261223-foundation-workspace-smoke` (completed and merged into
  `main` at `c77fd48`); Windows revalidation depends on RM-18.
- **External:** Blood 0.0.19, Clang/LLD 18 on Linux; no Godot executable or
  network service is required for the probes.

## Open Questions & Assumptions

- **Assumption:** `docs/runtime-capabilities.md` is the durable report location;
  archived track verification links to it.
- **Assumption:** `runtimeprobes` is retained as a dev-only revalidation asset,
  especially for RM-18's future Windows validation.
- **Assumption:** A single Blood binary can dispatch child-fixture modes as well
  as probe suites; if self-spawn requires an executable path, the probe command
  supplies it via argv/env with a documented fallback.
- **Open:** YAML may be non-critical if product config only requires TOML/JSON;
  the spike still records availability and behavior.
- **Open:** Whether any Blood package dependency (for `toml`/`yaml`) requires a
  new lock entry is resolved during implementation and recorded in evidence.

## References

- [Project brief](../../../README.md)
- [Product definition](../../product.md)
- [Tech stack](../../tech-stack.md)
- [Roadmap](../../roadmap.md) — RM-2
- [Foundation track archive](../../archive/20261223-foundation-workspace-smoke/index.md)
- Prior design discussion in the project thread on Blood 0.0.19 runtime gaps.
