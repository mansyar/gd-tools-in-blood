# Phase 1 Verification — Workspace and package skeleton

- **Track:** 20261223-foundation-workspace-smoke
- **Phase:** 1 — Workspace and package skeleton
- **Date:** 2026-12-23
- **Branch:** chore/20261223-foundation-workspace-smoke
- **Base commit:** f31eaf82e730f27355e9df1bcec87be89b4c739b
- **Head commit:** 980918f (phase code/test commits: 255faab, 980918f)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static + unit | `cd blood && blood check && blood test` | 0 | `ok: check`; `ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0` (cold run after P1.T2) |
| static + unit | `cd blood && blood check && blood test` | 0 | `ok: check`; `ok listed=0 picked=3 executed=0 passed=3 failed=0 skipped=0 refused=0 cached=3` (final P1.T3 verification run) |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | `blood check` and `blood test` pass on Linux and exercise all three workspace members, including cross-package dependency tests. | `blood check` succeeded; `blood test` picked 3 tests and reported 3 passed. Tests live in `gdscript` (`reports marker`), `gdtoolkit` (`reports marker`, calls `gdscript.marker()`), and `gdtools` (`reports both library markers`, calls `gdscript.marker()` and `gdtoolkit.marker()`). | pass |

## Requirement Coverage

- **FR-1:** `blood/workspace.blood` lists `packages/gdscript`, `packages/gdtoolkit`, and `packages/gdtools`; `gdtoolkit` depends on `gdscript`, and `gdtools` depends on `gdscript` and `gdtoolkit`.
- **FR-2:** Each package has a public `marker` symbol and at least one runnable test; `gdtoolkit` and `gdtools` include cross-package tests.
- **FR-3:** Workspace check and test pass from `blood/` on Linux.
- **NFR-1:** All source and tests are pure Blood; no Python invoked.
- **NFR-3:** No capabilities were declared because the current source needs none.

## Evidence

- `blood/workspace.blood`
- `blood/packages/gdscript/package.blood`
- `blood/packages/gdscript/gdscript.blood`
- `blood/packages/gdtoolkit/package.blood`
- `blood/packages/gdtoolkit/gdtoolkit.blood`
- `blood/packages/gdtools/package.blood`
- `blood/packages/gdtools/gdtools.blood`
- `blood/` verification output recorded in the commands table above.

## Deviations

- None.

## Notes

- The cold verification run reported `executed=3`; the final rerun reported `cached=3` with `passed=3`, confirming all three workspace members were picked and passed.
- Contract-layer verification is not yet applicable in this phase (no `compat/` harness exists); static and unit layers passed.

## Primary verification

- **Command:** `cd blood && blood check && blood test`
- **Exit:** 0
- **Result:** `ok: check`; `ok listed=0 picked=3 executed=0 passed=3 failed=0 skipped=0 refused=0 cached=3`
- **Reviewed:** workspace membership and dependency manifests; all three package tests exercise cross-package linkage. No deviations, no files outside Touches.
