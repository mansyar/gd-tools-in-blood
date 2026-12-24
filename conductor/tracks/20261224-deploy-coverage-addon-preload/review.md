# Review: Deploy coverage addon dependency for the native test runner engine preload

- **Track:** `20261224-deploy-coverage-addon-preload`
- **Type:** `bug`
- **Branch:** `fix/20261224-deploy-coverage-addon-preload`
- **Range:** `604e80651e8930e7525e732daab62ea79f8c249e..6ce378f`
- **Date:** `2026-12-24`
- **Verdict:** `PASS`

## Summary

The track bundles the two `gd-tools-coverage` files as generated Blood assets,
deploys both managed addons from `gdtools test` with the established sync
semantics, removes compat pre-staging, extends the oracle/comparator surface,
and documents provenance and deferred scope. All product changes stay within
the planned files; `gd-tools/` and `compat/goldens` are untouched. The one
Medium test-adequacy finding (coverage write-failure `AddonError` mapping) was
resolved through the review-fix fast path; no findings remain.

## Verification

Primary verification was reused from product tree `8e27196`; product code is
unchanged at review head `6ce378f` (only `conductor/` files changed after it).

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check && blood lint` | pass | Phase 2 primary verification; zero lint warnings |
| unit | `cd blood && blood test` | pass | picked=234 passed=234 failed=0 skipped=0 |
| build/smoke | `blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass | Built native binary, smoke ok |
| contract | `gdtools_oracle manifest --check`, `generate`, `verify` | pass | total 487 / written 0 / checked 481 mismatches `[]` |
| integration | `GODOT_BIN=... unittest discover -s compat/tests` | pass | Ran 113 tests, OK |
| contract | `compare-native` / `compare-native-test-runner` | pass | checked 98 / 20, mismatches `[]` |
| goldens | `git diff --exit-code -- compat/goldens` | pass | clean |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1, P1.T2 | `blood/packages/gdtools/test_addon_tests.blood`; fresh-project integration | covered |
| FR-2 | P1.T1 | `compat/tests/test_addon_assets.py`; `addon-assets --check` | covered |
| FR-3 | P1.T2 | Sync unit matrix; real-Godot deployment assertions | covered |
| FR-4 | P1.T2 | Version-marker idempotence test; comparator marker pins | covered |
| FR-5 | P1.T2, R1 | Read- and write-failure mapping tests (phase-R1.md) | covered |
| FR-6 | P2.T1.1 | `test_fresh_project_without_addons_runs_suites_and_deploys_both_addons` | covered |
| FR-7 | P2.T1.1 | Harness pre-staging removed; integration diff | covered |
| FR-8 | P2.T2.1 | `docs/native-test-runner.md`, `compat/README.md`, `compat/NOTICE`, `blood/README.md` | covered |
| NFR-1 | P1.T1, P1.T2 | Native-only audit; code inspection | covered |
| NFR-2 | P1.T2 | Unit matrix (mtime/inode stability, deterministic order) | covered |
| NFR-3 | P1.T1, P2.T1.2 | `addon-assets --check`, `generate` written=0, goldens clean | covered |
| NFR-4 | P2.T1.1 | Temp fixture copies; no committed binaries | covered |
| NFR-5 | P1, P2 | Phase and integrated verification evidence | covered |
| AC-1 | P2.T1.1 | Fresh-project regression and full-fixture totals | covered |
| AC-2 | P1.T1, P2.T1.1 | Pinned snapshot hash/size assertions and oracle checks | covered |
| AC-3 | P1.T2.2, R1 | Sync matrix; write-failure mapping test (phase-R1.md) | covered |
| AC-4 | P2.T1.1 | Pre-fix compile error/exit 2 evidence; post-fix test passes | covered |
| AC-5 | P2.T2 | Docs/provenance updates and full verification chain | covered |

## Findings

### Critical

- None.

### High

- None.

### Medium

- **F1 — Coverage failure test does not exercise a failing write mapping**
  - **File:** `blood/packages/gdtools/test_addon_tests.blood:354-378`
  - **What:** `"coverage deployment maps filesystem failures onto the pinned error"` creates a directory at the last asset target, so `addon_read_bytes` fails first with `"unable to read …"`; the `addon_write_bytes` catch branch in `blood/packages/gdtools/test_addon.blood:142-148` is never triggered.
  - **Why:** AC-3 and P1.T2.2 require the sync matrix to prove the `AddonError` mapping for a failing write (`GdToolsError`, exit 2). The code is correct by inspection, but a regression in write-failure mapping would not be caught.
  - **Fix:** Add a test that makes `addon_write_bytes` fail for a missing asset while `addon_read_bytes` returns `None`, assert the `"unable to write <path>: "` message, `GdToolsError`, exit 2, and no partial target/version marker.
  - **Requirement:** FR-5, AC-3
  - **Test gap:** Coverage addon write-failure path (`addon_write_bytes` / `atomic_write_bytes` → `AddonError`).
  - **Resolution:** Resolved in Phase R1 by new test `"coverage deployment maps write failures onto the pinned error"` (`blood/packages/gdtools/test_addon_tests.blood:354`); focused and configured checks pass.

### Low

- None.

## Overrides

- None.

## Plan compliance

All 12 tasks and both phases are marked `[x]`/verified; metadata agrees
(`tasks_done: 12`, `phases_verified: 2`), with checkpoints `ec4216e` and
`8e27196`. Product edits stay within the plan's `Touches`; `gd-tools/` and
`compat/goldens` are untouched. Pre-squash SHAs in phase evidence are expected
Conductor state; final product checkpoints are recorded in `plan.md` and
`integrated.md`.

## Out of scope

Deferred and consistently documented: `_GDTCoverage` autoload registration and
lifecycle commands (RM-12), real coverage planning/execution with `--coverage`
and related flags still rejected (RM-10), Windows validation (RM-18), CI
comparator wiring (RM-27), and stale `REMOVED_COVERAGE_FILES` cleanup.

## Debt

- None. F1 was resolved through the review-fix fast path (new behavior test only).

## Doc sync

`none` — the tech-stack status note was already updated before review
(`6ce378f`); the review fix added only a unit test and required no further
documentation changes.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 1 | 0 | 1 |

Phase R1 resolved F1; final verdict is `PASS` and no findings remain.
