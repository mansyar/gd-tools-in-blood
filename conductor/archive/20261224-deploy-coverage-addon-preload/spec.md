# Specification: Deploy Coverage Addon Dependency for the Native Test Runner Engine Preload

**Status:** approved
**Track:** 20261224-deploy-coverage-addon-preload
**Type:** bug
**Priority:** high
**Created:** 2026-12-24
**Depends on:** 20261224-native-test-runner-vertical-slice (complete, merged as `604e806`)

---

## Overview

The shipped `gdtools test` command deploys only the nine bundled files of the
`gd-tools-test` addon. The pinned runner's coverage collector
(`addons/gd-tools-test/gd_tools_native_coverage.gd`) `preload`s
`res://addons/gd-tools-coverage/coverage_core.gd`, and
`gd_tools_test_runner.gd` references the `GdToolsNativeCoverage` global class, so
Godot must resolve the coverage addon for **every** suite — even though this
port deliberately rejects `--coverage` as deferred work. On a project that never
ran the Python-era `gdtools init`, the preload fails and every suite errors out
at compile time.

This track bundles the two `gd-tools-coverage` addon files as generated Blood
assets and syncs them during `gdtools test`, using exactly the semantics already
established for the nine test-addon files, and proves the fix on a fresh project
against real Godot 4.8.

## Problem / Motivation

`conductor/roadmap.md` RM-26 records the defect, captured as a follow-up from the
track that shipped the native test runner. The condition is the project's normal
starting point: `conductor/product.md` scopes the goal as a native replacement
for the pinned `gd-tools` CLI, so a fresh clone has no `addons/` directory until
a gd-tools command puts one there. After the port removed the Python runtime,
`gdtools test` became the only command that deploys anything, and it deploys an
incomplete addon set.

Two consequences:

1. **A released command fails on a clean project.** Users see ten engine errors
   and `exit 2` instead of their test results.
2. **The compatibility harness hides it.** `compat/tests/test_native_test_runner_integration.py`
   stages the coverage addon itself (`COVERAGE_ADDON_FILES` in `setUp`), so the
   real-Godot E2E suite stayed green while the product path was broken.

## Goals & Success Metrics

- A project with no `addons/` directory can run `gdtools test` against a real
  Godot 4.8 engine and get real test results (no compile error, no exit 2).
- The two coverage addon files reach the project **byte-identical** to the
  pinned `gd-tools` snapshot, verified by a dev-only oracle check.
- The compat E2E harness no longer stages the coverage addon; the deployment
  under test is the one the CLI performs.
- Success metric: the fresh-project regression scenario fails on the current
  `main` and passes after the fix, with `picked=0 failed=0` for the affected
  suites and exit 0.

## Bug Details

**Reproduction steps**

```bash
cp -r compat/fixtures/native_test_project /tmp/opencode/rm26-check/proj   # no addons/ present
cd /tmp/opencode/rm26-check/proj
GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 \
  /root/projects/gd-tools-in-blood/blood/.blood/bin/gdtools --json --project . test
```

**Expected behavior** — the addon sync deploys everything the engine needs, all
fixture suites run, the JSON payload reports the real totals (`status`
`"passed"`, zero failures), and the exit code is `0`.

**Actual behavior** — exit `2`; JSON `{"status": "error", "total": 0, ...}` with
the error `"Godot engine errors were reported; …"`; stderr shows

```
SCRIPT ERROR: Compile Error: Failed to compile dep
  at: GDScript::reload (res://addons/gd-tools-test/gd_tools_native_coverage.gd:15)
```

and the run reports `10 failed, 8 passed, 2 skipped`. `addons/gd-tools-test`
exists afterwards; `addons/gd-tools-coverage` does not.

**Root-cause hypothesis** — missing engine dependency, not a runner bug:

- `gd_tools_native_coverage.gd:15` is
  `const CORE := preload("res://addons/gd-tools-coverage/coverage_core.gd")`.
- `gd_tools_test_runner.gd` calls `GdToolsNativeCoverage.activate(...)`,
  `GdToolsNativeCoverage.write()` and `GdToolsNativeCoverage.get_omitted()`
  (lines 796, 1067, 1102), so the collector script is compiled for every suite.
- The port's `test` sync deploys `NATIVE_TEST_ADDON_FILES` (nine files) only;
  upstream deploys the coverage addon from `install_coverage_addon`
  (`COVERAGE_ADDON_FILES` = `coverage.gd`, `coverage_core.gd`) during
  `gd-tools init`.

**Regression test that must fail before the fix and pass after it** — a
`GODOT_BIN`-gated compat integration scenario that copies
`compat/fixtures/native_test_project/` to a temp directory **without** staging
any addon, runs the built `gdtools test`, and asserts exit 0 plus the expected
suite results. Before the fix it reproduces the compile error above.

## Scope

### In Scope

- Bundle `addons/gd-tools-coverage/coverage.gd` (21,634 bytes, sha256
  `4c991eb3…`) and `coverage_core.gd` (22,301 bytes, sha256 `227aece5…`) from the
  pinned snapshot as deterministic generated Blood constants.
- Sync that addon during `gdtools test` with the established managed-file
  semantics: byte-identical files untouched (mtime preserved), missing files
  copied, differing files backed up to `addons/gd-tools-coverage/.backups/<name>.bak`
  with a warning and then overwritten, `_version.txt` written as `0.1.0\n` only
  when its bytes differ, unmanaged files preserved.
- Extend the dev-only oracle (`addon-assets`, `generate`, `verify`) and its unit
  tests to cover both addons and their hashes.
- Extend the compat comparator so an installed project's coverage addon files
  are hash/size-compared against the snapshot, with the `_version.txt` marker
  pinned separately.
- Stop the compat E2E harness from staging the coverage addon, and add the
  fresh-project regression scenario.
- Update `docs/native-test-runner.md`, `compat/README.md`, `compat/NOTICE`
  (and `blood/README.md` if the addon list is described there) to record the
  second addon, its provenance, and the `_version.txt` divergence.

### Out of Scope

- Coverage planning, instrumentation runs, thresholds, or reports (`--coverage`
  stays a rejected deferred flag): RM-10.
- `_GDTCoverage` autoload registration in `project.godot` and the general
  lifecycle commands (`init`, `addons`, `doctor`, `clean`): RM-12.
- `REMOVED_COVERAGE_FILES` stale-file removal and the editor plugin addon:
  RM-12.
- Parallel/batching, caches, artifact index, watch, changed, sharding, snapshots
  and the other deferred parity flags: RM-9/RM-11.
- Windows validation: RM-18. CI comparator wiring: RM-27.
- Reworking the `"; "`-joined infrastructure error text: verified faithful to
  upstream `_raise_for_native_error`, which joins every nonempty test message.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | `gdtools test` syncs the coverage addon (`coverage.gd`, `coverage_core.gd`) into `<project_root>/addons/gd-tools-coverage/` before the Godot import step, in a deterministic name order. | Must |
| FR-2 | The deployed bytes of both coverage files are byte-identical to the pinned `gd-tools` snapshot (`1d8cbac…`), proven by SHA-256/size checks in the dev-only oracle. | Must |
| FR-3 | Sync semantics match the existing test addon: identical files untouched (content and mtime), missing files copied, differing files backed up to `.backups/<name>.bak` with a warning and then overwritten, unmanaged files untouched. | Must |
| FR-4 | `addons/gd-tools-coverage/_version.txt` is written as `0.1.0\n` (the Blood `gdtools` package version) and only rewritten when its bytes differ. | Must |
| FR-5 | A failed filesystem operation during coverage sync surfaces as `AddonError` with the pinned `GdToolsError` code and exit status 2, never a panic. | Must |
| FR-6 | The fresh-project scenario passes: a copy of the fixture project with no `addons/` directory runs `gdtools test` against real Godot 4.8 with exit 0 and no engine compile errors. | Must |
| FR-7 | The compat E2E harness no longer stages the coverage addon for the scenarios that exercise addon deployment; the deployment under test is the CLI's own. | Must |
| FR-8 | Docs and provenance (`docs/native-test-runner.md`, `compat/README.md`, `compat/NOTICE`, `blood/README.md`) describe both managed addons, the byte-identical file sets, the `_version.txt` divergence, and the still-deferred autoload/coverage surface. | Must |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Native-only: the generated assets and sync remain pure Blood with no Python, `compat/`, or `gd-tools/` runtime dependency; the oracle additions stay dev-only. |
| NFR-2 | Deterministic: stable file order, atomic writes via `std.sys.Fs` staged writers, and an idempotent second run (no content or mtime churn on identical files). |
| NFR-3 | No regression: the nine existing test-addon files keep byte-identical content, hashes, and the `0.1.0\n` marker; existing oracle goldens stay valid or are regenerated only through the oracle. |
| NFR-4 | Resource discipline: no committed binaries, tests copy small fixtures into temp directories, and verification stays within the documented ~2.3 GB practical memory budget. |
| NFR-5 | Quality gates: `blood check`, `blood lint` (no new warnings), `blood test`, oracle `generate`/`verify`, compat unittest with `GODOT_BIN`, and both native comparators pass. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | `gdtools test` run against the fixture copy with no pre-existing `addons/` directory exits 0 with no `Compile Error` output and reports the fixture's real totals. | FR-1, FR-6 |
| AC-2 | After that run, `addons/gd-tools-coverage/{coverage.gd,coverage_core.gd}` exist and match the pinned snapshot hashes and sizes. | FR-1, FR-2 |
| AC-3 | A unit-test matrix over the sync paths proves untouched/identical, missing-copied, modified-backed-up-then-overwritten, and version-marker idempotence for the coverage addon, including the `AddonError` mapping for a failing write. | FR-3, FR-4, FR-5 |
| AC-4 | Before the fix the new regression scenario fails with the compile error from Bug Details; after the fix it passes, and it runs without the harness pre-staging the coverage addon. | FR-6, FR-7 |
| AC-5 | Docs, `compat/NOTICE`, and the oracle/README provenance record both addons and the marker divergence; the full verification chain (static, unit, oracle generate/verify, compat unittest, both comparators, goldens) passes with evidence recorded. | FR-8, NFR-1, NFR-3, NFR-5 |

## Edge Cases

- Project already has a coverage addon from the Python-era `init`: identical
  files must be left byte-for-byte and mtime-untouched; a locally modified file
  must be backed up before replacement, never silently discarded.
- `addons/gd-tools-coverage/` exists with unrelated extra files: preserved.
- `_version.txt` already correct: not rewritten (mtime stable across runs).
- Read-only or failing target directory: `AddonError`, exit 2, no partial file
  left behind (staged write + replace).
- `--coverage` / deferred coverage flags: unchanged rejection, exit 2, with no
  instrumentation attempt.
- Missing autoload: the suites must still compile and run, because coverage
  instrumentation is only activated when a coverage plan is supplied.

## Dependencies

- Track `20261224-native-test-runner-vertical-slice` — complete and merged
  (`604e806`); provides the test addon sync, generated-asset pattern, oracle
  `addon-assets` command, comparators, and the fixture project.
- External: Godot 4.8 stable Linux at
  `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` (not committed).
- Read-only reference: `gd-tools/` snapshot at `1d8cbac…`, specifically
  `src/gd_tools/addons/gd-tools-coverage/` and `src/gd_tools/init.py`.

## Open Questions & Assumptions

- **Assumption:** the coverage autoload is not required for suites to run;
  verification must confirm this on the fixed build (a run with the addon files
  present and no `[autoload]` entry still reports the fixture's real totals).
- **Assumption:** the marker divergence established for the test addon
  (`0.1.0\n` instead of upstream `1.0.0\n`) applies to the coverage addon too;
  the comparator pins it separately, mirroring the round-1 decision.
- **Assumption:** upstream's `REMOVED_COVERAGE_FILES` cleanup stays out of
  scope here and moves with the lifecycle commands (RM-12); the tracked gap is
  recorded in the spec rather than silently dropped.
- **Open:** whether the generated module for the coverage addon should live in
  the existing `test_addon_assets.blood` or a sibling module — a plan-level
  implementation choice, decided by whichever keeps the oracle single-source and
  the diff reviewable.

## References

- `conductor/roadmap.md` RM-26
- `conductor/archive/20261224-native-test-runner-vertical-slice/` (spec, plan,
  review, verification, PR #6)
- `docs/native-test-runner.md`, `docs/cli-contract.md`
- `gd-tools/src/gd_tools/init.py` (`COVERAGE_ADDON_FILES`,
  `install_coverage_addon`, `_remove_stale_addon_files`,
  `register_coverage_autoload`), `gd-tools/src/gd_tools/addons/gd-tools-coverage/`
- `gd-tools/src/gd_tools/addons/gd-tools-test/gd_tools_native_coverage.gd`,
  `gd_tools_test_runner.gd`
- `compat/tests/test_native_test_runner_integration.py`
  (`COVERAGE_ADDON_FILES`, `stage_coverage_addon`)
- `compat/src/gdtools_oracle/addon_assets.py`,
  `compat/src/gdtools_oracle/test_runner_compare.py`
