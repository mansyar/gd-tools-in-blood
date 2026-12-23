## Summary

Establishes the pure-Blood foundation for replacing `gd-tools`/`gdtoolkit`: a three-package workspace (`gdscript`, `gdtoolkit`, `gdtools`), a minimal standalone development binary with an internal `--smoke` path, a pinned Linux Blood 0.0.19 CI workflow, and contributor documentation. No user-facing gd-tools compatibility commands are exposed yet.

## Track

- **ID:** `20261223-foundation-workspace-smoke`
- **Type:** `chore`
- **Spec:** [`conductor/archive/20261223-foundation-workspace-smoke/spec.md`](conductor/archive/20261223-foundation-workspace-smoke/spec.md)
- **Plan:** [`conductor/archive/20261223-foundation-workspace-smoke/plan.md`](conductor/archive/20261223-foundation-workspace-smoke/plan.md)
- **Review:** [`conductor/archive/20261223-foundation-workspace-smoke/review.md`](conductor/archive/20261223-foundation-workspace-smoke/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Workspace and package skeleton | Create three-member Blood workspace and cross-package tests | verified | `a4e5a0f` | Acyclic `gdscript ← gdtoolkit ← gdtools` boundaries |
| 2: Development binary and Linux smoke | Add standalone `gdtools` dev binary and `--smoke` | verified | `b0ff8be` | Linux cold/warm timings and 121,400-byte binary recorded |
| 3: Linux CI workflow | Add pinned Blood 0.0.19 Linux CI workflow | verified | `f6d5906` | Windows job withdrawn and tracked as RM-18; live CI pending no remote |
| 4: Workspace documentation | Document layout, workflow, constraints, and scope | verified | `d6c0a0c` | `blood/README.md` |
| 5: Lint cleanup and integrated verification | Wire marker helpers into smoke path and pass lint | verified | `984acf3` | Integrated verification uncovered and resolved two `unwired_export` warnings |

## Requirements

- [x] `FR-1` — three-member workspace with dependency edges
- [x] `FR-2` — minimal source and cross-package tests
- [x] `FR-3` — Linux check/test pass
- [x] `FR-4` — standalone build via `gdtools.main`
- [x] `FR-5` — development binary `--smoke` exits 0 with stable marker
- [x] `FR-6` — pinned Linux CI workflow (check/test/build/smoke, no Python; live run pending remote)
- [x] `FR-7` — withdrawn (Windows deferred to RM-18)
- [x] `FR-8` — Linux timings and binary size recorded
- [x] `FR-9` — workspace documentation
- [x] `NFR-1`..`NFR-5` — pure Blood path, scoped builds, minimal capabilities, ignored artifacts/unchanged `gd-tools/`, Linux-first workflow
- [x] `AC-1`, `AC-2`, `AC-3` (static), `AC-5`, `AC-6`; `AC-4` withdrawn with Windows

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static / typecheck / lint | `cd blood && blood check && blood lint` | pass | `conductor/archive/20261223-foundation-workspace-smoke/verification/integrated.md` |
| unit | `cd blood && blood test` | pass (4 tests) | `conductor/archive/20261223-foundation-workspace-smoke/verification/integrated.md` |
| build + smoke | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass | `conductor/archive/20261223-foundation-workspace-smoke/verification/integrated.md` |
| CI YAML + hygiene | YAML parse, `git diff --exit-code main -- gd-tools`, `git diff --check` | pass | `conductor/archive/20261223-foundation-workspace-smoke/verification/integrated.md` |
| contract | — | partial (by design) | No `compat/` oracle harness yet |

## Review

- **Verdict:** `PASS`
- **Rounds:** 1
- **Fixed:** 2 Low findings (F1/F2 README) via fast-path review fix `28c5eda`
- **Accepted/deferred:** 0

## Deviations and risks

- Windows requirements (FR-7/AC-4) were withdrawn by user decision and deferred to RM-18 until Blood publishes a Windows release archive.
- Live GitHub Actions execution is pending because the repository has no git remote; workflow validation is static.
- Contract-layer parity is deferred to the future compatibility oracle harness.

## Follow-ups

- RM-18: Windows CI and MSI validation once a Blood Windows archive is available.
- Future tracks: compatibility oracle harness (`compat/`), runtime capability spikes, parser/linter/formatter/test runner.

## Rollback

```bash
git revert --no-edit bf020dd
```

Completion commit is a conductor-only archive commit; feature commits can be reverted individually if needed.
