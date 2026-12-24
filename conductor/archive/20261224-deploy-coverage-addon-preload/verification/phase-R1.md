# Phase R1: Review Fixes — Deploy coverage addon dependency for the native test runner engine preload

- **Track:** `20261224-deploy-coverage-addon-preload`
- **Date:** 2026-12-24
- **Branch:** `fix/20261224-deploy-coverage-addon-preload`
- **Status:** verified

## Findings addressed

- **F1 (Medium):** The coverage failure test only exercised a failing read,
  leaving the `addon_write_bytes` → `AddonError` mapping required by FR-5 and
  AC-3 untested.
  - Added `"coverage deployment maps write failures onto the pinned error"` in
    `blood/packages/gdtools/test_addon_tests.blood:354`.
  - The test makes `install_coverage_addon` fail while writing a missing asset
    by placing a symlink to a regular blocker file at
    `addons/gd-tools-coverage`, then asserts the `"unable to write <target>: "`
    message, `GdToolsError`, wrapped exit code 2, absence of the target file
    and `_version.txt`, and unchanged blocker contents.
  - No product code or docs changes were needed.

## Verification (review-fix fast path)

| Layer | Command | Exit | Result |
| --- | --- | --- | --- |
| focused | `cd blood && blood test -k "coverage deployment maps write failures"` | 0 | `picked=1 passed=1` |
| static | `cd blood && blood check && blood lint` | 0 | check ok; lint zero warning-level findings |
| unit | `cd blood && blood test` | 0 | `picked=235 passed=235 failed=0 skipped=0` |
| build/smoke | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | 0 | build ok; `gdtools-dev-smoke-ok` |

The combined configured check chain exited 0; log:
`/tmp/opencode/review-fix-checks.log`.
