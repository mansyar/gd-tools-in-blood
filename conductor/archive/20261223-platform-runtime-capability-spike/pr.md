## Summary

Adds the dev-only `runtimeprobes` workspace member and records Linux runtime capability findings in `docs/runtime-capabilities.md`. The probes cover process control, filesystem/path behavior, JSON/TOML/YAML, CLI/stdio and diagnostics, asset availability, and recursive watch behavior; the overall gate is `GO with workarounds` with Windows deferred to RM-18.

## Track

- **ID:** `20261223-platform-runtime-capability-spike`
- **Type:** `chore`
- **Spec:** [`conductor/archive/20261223-platform-runtime-capability-spike/spec.md`](conductor/archive/20261223-platform-runtime-capability-spike/spec.md)
- **Plan:** [`conductor/archive/20261223-platform-runtime-capability-spike/plan.md`](conductor/archive/20261223-platform-runtime-capability-spike/plan.md)
- **Review:** [`conductor/archive/20261223-platform-runtime-capability-spike/review.md`](conductor/archive/20261223-platform-runtime-capability-spike/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Dev-only runtime probes member | Add dispatcher and self-child fixture | verified | `2950d18` | No product package depends on `runtimeprobes` |
| 2: Process and filesystem probes | Exercise process control and filesystem behavior | verified | `26c9689` | 20 process PASS; 25 fs PASS + 3 expected GAP |
| 3: Data, CLI, assets, diagnostics | Exercise formats, CLI, assets, errors | verified | `2b59f75` | TOML dependency added; YAML/watch gaps later resolved |
| 4: Capability report and docs | Publish matrix, measurements, gate, README | verified | `fc6aa8d` | Overall gate `GO with workarounds` |
| R1: Review fixes | Resolve round 1 findings F1-F6 | verified | `3e5494c` | Real YAML/watch probes, PASS/GAP/FAIL harness, report corrections |
| R2: Review fixes | Resolve round 2 Low findings L1-L3 | verified | `569ecf4` | Accurate watch invariant, aligned test summary, shared exit helper |

## Requirements

- [x] `FR-1` — dev-only `runtimeprobes` member and Blood child fixture
- [x] `FR-2` — process spawn, streams, exit codes, timeout, kill, tree cleanup
- [x] `FR-3` — filesystem walk, paths, symlinks, atomic writes, errors
- [x] `FR-4` — JSON/TOML/YAML parse, round-trip, invalid input
- [x] `FR-5` — recursive watch create/modify/delete/rename, coalescing, ignores, shutdown
- [x] `FR-6` — CLI/stdio behavior and embedded asset availability
- [x] `FR-7` — error/exit mapping, timings, binary sizes
- [x] `FR-8` — capability matrix, workarounds, Windows deferral, go/no-go gate
- [x] `FR-9` — product behavior and CI/workflow unchanged
- [x] `NFR-1` through `NFR-6`
- [x] `AC-1` through `AC-9`

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| typecheck | `cd blood && blood check` | pass | `conductor/archive/20261223-platform-runtime-capability-spike/verification/integrated.md` |
| lint | `cd blood && blood lint` | pass (advice only) | `conductor/archive/20261223-platform-runtime-capability-spike/verification/integrated.md` |
| unit | `cd blood && blood test` | pass (20 tests) | `conductor/archive/20261223-platform-runtime-capability-spike/verification/phase-R2.md` |
| probes/build | runtimeprobes suites + gdtools build + `--smoke` | pass (92 PASS / 4 expected GAP / 0 FAIL) | `conductor/archive/20261223-platform-runtime-capability-spike/verification/phase-R2.md` |
| contract | oracle harness | partial (future `compat/` work) | `conductor/archive/20261223-platform-runtime-capability-spike/verification/integrated.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 3
- **Fixed:** 9 findings
- **Accepted/deferred:** 0

## Deviations and risks

- Windows capabilities remain `Unverified` and are deferred to RM-18 until Blood publishes a Windows archive.
- Four expected platform/library GAPs remain documented: POSIX dotfile hidden flag, caller-side hidden/exclusion filtering, root-unobservable EACCES, and no first-class compile-time asset embedding API.
- Live GitHub Actions CI remains pending because no git remote is configured; contract-layer verification remains partial until a future `compat/` harness exists.

## Follow-ups

- RM-18: Windows CI and MSI validation once a Blood Windows archive is available.
- Future tracks: adopt generated Blood constants or executable-relative sidecars for addon/template assets; use locked `pkg/yaml` and `pkg/watch` dependencies with the required workspace grant.

## Rollback

```bash
git revert --no-edit <completion-commit>
```

The track adds only dev-only probe code, docs, and lock/workspace entries; no product package or runtime behavior depends on `runtimeprobes`.
