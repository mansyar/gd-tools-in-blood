# Phase 5 Verification — Lint cleanup and integrated verification

- **Track:** 20261223-foundation-workspace-smoke
- **Phase:** 5 — Lint cleanup and integrated verification
- **Date:** 2026-12-23
- **Branch:** chore/20261223-foundation-workspace-smoke
- **Base commit:** 7afe38bc53983ecb5da7ad82a4b631c0241d5b5a
- **Head commit:** 9a49cac (phase code commit: 9a49cac; evidence commit: be5ca46)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static + unit | `cd blood && blood check && blood lint && blood test` | 0 | `ok: check`; `ok: 0 lint findings`; `ok listed=0 picked=4 executed=1 passed=4 failed=0 skipped=0 refused=0 cached=3` |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | `blood check` and `blood test` pass on Linux and exercise all three workspace members, including cross-package dependency tests. | `cd blood && blood check && blood lint && blood test` exited 0; check passed, 4 tests passed across the three members, lint reported 0 findings. | pass |

## Requirement Coverage

- **FR-2:** `blood/packages/gdtools/main.blood` `smoke_message()` now calls the
  public `gdscript_marker()` and `gdtoolkit_marker()` helpers, which in turn
  call `gdscript.marker()` and `gdtoolkit.marker()`. Cross-package tests in
  `gdtools.blood` and `main.blood` remain intact and pass.
- **FR-3:** Workspace check and test succeed from `blood/` on Linux.
- **NFR-1:** Pure Blood code; no Python invoked by build, tests, or smoke path.
- **AC-1:** Check and tests pass across all three workspace members with
  cross-package dependency tests; lint clean with 0 findings.

## Evidence

- `blood/packages/gdtools/main.blood` — smoke path wired to marker helpers
  (commit `9a49cac`).
- Verification command output recorded in the commands table above.

## Deviations

- None.

## Notes

- The lint `unwired_export` warnings for `gdtools.gdscript_marker` and
  `gdtools.gdtoolkit_marker` are resolved by calling them from `smoke_message()`
  production code; smoke marker behaviour (`gdtools-dev-smoke-ok\n` /
  `gdtools-dev-smoke-mismatch\n`) is unchanged and no tests were weakened.
- Contract-layer verification is not yet applicable (no `compat/` harness
  exists); static and unit layers passed.

## Primary verification

- **Verified by:** primary agent on 2026-12-23.
- `cd blood && blood check && blood lint && blood test` — exit 0; `ok: check`, `ok: 0 lint findings`, 4 cached/passed tests.
- Diff against phase base `7afe38bc53983ecb5da7ad82a4b631c0241d5b5a` only changes `smoke_message()` to call the marker helpers; tests and smoke output contract unchanged.
