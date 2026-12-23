# Phase 2 Verification — Development binary and Linux smoke

- **Track:** 20261223-foundation-workspace-smoke
- **Phase:** 2 — Development binary and Linux smoke
- **Date:** 2026-12-23
- **Branch:** chore/20261223-foundation-workspace-smoke
- **Base commit:** 51c93bb686ac5580f1e3478bf724d876dd6d5c8f
- **Head commit:** 04f84b6 (phase code/test commits: a0e91bc, 04f84b6)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | 0 | `ok: check` after adding the entrypoint (P2.T1) |
| unit | `cd blood && blood test` | 0 | `ok listed=0 picked=4 executed=1 passed=4 failed=0 skipped=0 refused=0 cached=3` after adding the smoke test (P2.T2) |
| static + unit + build + integration | `cd blood && blood check && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | 0 | `ok: check`; `ok listed=0 picked=4 executed=0 passed=4 failed=0 skipped=0 refused=0 cached=4`; `ok: built gdtools.main -> .blood/bin/gdtools`; stdout `gdtools-dev-smoke-ok` |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-2 | The documented build command produces a runnable `gdtools` development binary on Linux, and the smoke run exits 0 with its expected internal marker. | `blood build gdtools.main -o .blood/bin/gdtools` succeeded and `.blood/bin/gdtools --smoke` exited 0 with stdout `gdtools-dev-smoke-ok`. | pass |
| AC-5 | Linux binary size and cold/warm timings are recorded in verification evidence (Windows withdrawn from this track and deferred to RM-18). | Linux measurements are recorded in the `## Measurements` section below; Windows is deferred to RM-18. | pass (Linux; Windows withdrawn) |

## Requirement Coverage

- **FR-4:** `blood/packages/gdtools/package.blood` declares `entry: "gdtools.main"` and `blood build gdtools.main -o .blood/bin/gdtools` produces a standalone executable.
- **FR-5:** `blood/packages/gdtools/main.blood` exposes the internal `--smoke` path, which uses `gdtoolkit.marker()` and `gdscript.marker()` (through `gdtoolkit`) and prints the internal marker `gdtools-dev-smoke-ok` with exit 0; no gd-tools compatibility command is exposed.
- **FR-8:** Linux timing and binary size measurements are recorded in `## Measurements`; Windows measurements were withdrawn from this track and deferred to RM-18.
- **NFR-1:** All product code and tests remain pure Blood; no Python is invoked by the build, tests, or development binary.

## Evidence

- `blood/packages/gdtools/package.blood` — added `entry: "gdtools.main"`.
- `blood/packages/gdtools/main.blood` — `smoke_message()`, `main()`, and test `"smoke message"`.
- `blood/` verification output recorded in the commands table above.
- Built binary path: `blood/.blood/bin/gdtools` (ignored by `.gitignore`, not committed).

## Measurements

Recorded by the primary agent on Linux (2026-12-23), using millisecond timestamps around each command; cold timings were taken after removing `blood/.blood` (the Blood cache and built artifact), warm timings immediately after.

| Metric | Time (ms) |
| --- | --- |
| Cold `blood check` | 408 |
| Cold `blood test` | 1108 |
| Cold `blood build gdtools.main -o .blood/bin/gdtools` | 735 |
| Cold smoke run (`--smoke`) | 4 |
| Warm `blood check` | 10 |
| Warm `blood test` | 11 |
| Warm `blood build gdtools.main -o .blood/bin/gdtools` | 14 |

- Linux binary: `blood/.blood/bin/gdtools`, size **121,400 bytes**.
- Smoke output: `gdtools-dev-smoke-ok` (exit 0).

## Deviations

- None.

## Notes

- Only the minimal capabilities needed by the temporary entrypoint are declared: `std.sys.Env` (for `std.os.args()`) and `std.sys.Stdio`.
- The verification command's final stdout line is the stable internal marker `gdtools-dev-smoke-ok`; toolchain progress goes to stderr.
- Contract-layer verification is not yet applicable in this phase (no `compat/` harness exists); static, unit, build, and smoke layers passed.

## Primary verification

Verified independently by the primary agent on 2026-12-23 at phase base `51c93bb`:

- Command: `cd blood && blood check && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke`
- Exit code: 0
- Result: `ok: check`; `ok listed=0 picked=4 executed=0 passed=4 failed=0 skipped=0 refused=0 cached=4`; `ok: built gdtools.main -> .blood/bin/gdtools`; stdout `gdtools-dev-smoke-ok`.
- Files changed are confined to `blood/packages/gdtools/**` plus this evidence file; no state or secret violations; the working tree was clean at verification.
- Linux cold/warm timings and binary size were measured and added to `## Measurements` above; Windows measurements were withdrawn from this track and deferred to RM-18.
