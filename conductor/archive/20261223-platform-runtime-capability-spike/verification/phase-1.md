# Phase 1 Verification — Runtime Probes Scaffold and Self-Child Fixtures

- **Track:** `20261223-platform-runtime-capability-spike`
- **Phase:** 1 — Scaffold dev-only `runtimeprobes` member and deterministic self-child fixtures
- **Date:** 2026-12-23
- **Branch:** `chore/20261223-platform-runtime-capability-spike`
- **Base commit:** `41429af`
- **Head commit:** `1778a03` (`c446b4b` for P1.T1, `1778a03` for P1.T2)
- **Result:** PASS

## Commands

| Command | Result | Exit code |
| --- | --- | --- |
| `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes` | `ok: check`; `ok: 0 lint findings`; `ok listed=0 picked=9 executed=3 passed=9 failed=0 skipped=0 refused=0 cached=6`; `ok: built runtimeprobes.main -> .blood/bin/runtimeprobes` | 0 |

## Acceptance Criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| **FR-1** — dev-only workspace member with probe entry points and a Blood-built child helper; no product package depends on it; workspace check/lint/test cover it. | Pass | `blood/workspace.blood` includes `packages/runtimeprobes`; `blood/packages/runtimeprobes/package.blood`; `blood/packages/runtimeprobes/main.blood` dispatches probe suites `process`, `fs`, `data`, `cli`, `assets`, `watch` and fixture modes `--helper-stdout`, `--helper-stderr`, `--helper-sleep`, `--helper-exit`, `--helper-grandchild`; test `product packages do not depend on runtimeprobes` passes. |
| **NFR-1** — pure Blood implementation; no Python or shell-dependent fixtures. | Pass | All code and tests are in Blood; helper modes run in the same compiled binary; no Python/shell fixture code added. |
| **NFR-6** — minimal explicit capabilities, clean repo hygiene, generated artifacts ignored. | Pass | `main` declares only `std.sys.Env`, `std.sys.Stdio`, `std.sys.Clock`, `std.sys.Process`; test-only filesystem access uses explicit `std.sys.SystemFs`; built binary lands under ignored `blood/.blood/bin/runtimeprobes`. |
| **AC-1** — `runtimeprobes` is registered in `workspace.blood`, has no shipped reverse dependencies, and workspace check/lint/test pass. | Pass | `blood check`, `blood lint`, and `blood test` all pass; no-dep test passes; `runtimeprobes.main` builds. |

## Evidence Paths

- Workspace membership: `blood/workspace.blood`
- Package manifest: `blood/packages/runtimeprobes/package.blood`
- Dispatcher and fixtures: `blood/packages/runtimeprobes/main.blood`
- Built probe binary: `blood/.blood/bin/runtimeprobes` (ignored)
- Verification run output: recorded in this file from the exact command above

## Deviations

None. All product changes stayed within `blood/workspace.blood` and `blood/packages/runtimeprobes/**`; this evidence file is under the track verification directory.

## Notes

- P1.T1 (`c446b4b`) added the member manifest, workspace registration, dispatcher parsing for the six future probe suites and helper modes, placeholder probe-suite execution, and tests for probe dispatch, usage/invalid modes, and product-package independence.
- P1.T2 (`1778a03`) implemented the helper executions: stdout/stderr line emission, bounded millisecond sleep, explicit exit status, and self-child grandchild spawning using `std.sys.Process.self_path`, `std.sys.command`, `std.sys.arg`, and `std.sys.run_status`.
- Helper ranges are `0..3600000` ms for sleep/grandchild and `0..255` for exit codes; malformed or unknown invocations exit `2`, and unimplemented probe suites exit `1` until later phases.
- Helper failures to write output or spawn/wait return status `1`; grandchild status is propagated from `.Code(code)`, with `.Signal`/`.Unknown` mapped to `1`.
- Phase 1 deliberately leaves full `process`/`fs`/`data`/`cli`/`assets`/`watch` probes to later phases; termination-handle/ignore helpers were not required for this fixture scaffold.
- The verification file was left uncommitted so the implementation head remains `1778a03`.

## Primary verification

- **Command:** `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes`
- **Exit code:** 0
- **Result:** `ok: check`; `ok: 0 lint findings`; `ok listed=0 picked=9 executed=1 passed=9 failed=0 skipped=0 refused=0 cached=8`; `ok: built runtimeprobes.main -> .blood/bin/runtimeprobes`
- **Scope check:** `git diff --name-only 41429af..HEAD` showed only `blood/workspace.blood` and `blood/packages/runtimeprobes/**`; no state or secret violations.
- **Acceptance:** AC-1 satisfied; workspace check/lint/test and probe build pass.
