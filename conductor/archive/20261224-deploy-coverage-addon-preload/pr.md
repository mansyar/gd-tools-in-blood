## Summary

`gdtools test` now deploys the two-file `gd-tools-coverage` addon dependency
(`coverage.gd`, `coverage_core.gd`) before Godot imports the fixture, using the
same managed-addon sync semantics as the nine test-addon files. This fixes the
fresh-project compile error and exit 2, and the real-Godot compat regression now
proves deployment on a fixture copy with no pre-staged addons while the
oracle/comparator and documentation cover both addons.

## Track

- **ID:** `20261224-deploy-coverage-addon-preload`
- **Type:** `bug`
- **Spec:** [`conductor/archive/20261224-deploy-coverage-addon-preload/spec.md`](conductor/archive/20261224-deploy-coverage-addon-preload/spec.md)
- **Plan:** [`conductor/archive/20261224-deploy-coverage-addon-preload/plan.md`](conductor/archive/20261224-deploy-coverage-addon-preload/plan.md)
- **Review:** [`conductor/archive/20261224-deploy-coverage-addon-preload/review.md`](conductor/archive/20261224-deploy-coverage-addon-preload/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Bundle the Coverage Addon Assets and Deploy Them From `gdtools test` | Generate and sync the coverage addon byte-identically with managed-file semantics; extend oracle | verified | `ec4216e` | Generated sibling module `coverage_addon_assets.blood`; read/write failure mapping covered |
| 2: Regression Proof on a Fresh Project, Comparator Surface, and Provenance | Remove harness pre-staging, prove real-Godot fresh-project run, extend comparator, document provenance | verified | `8e27196` | Fresh-project scenario passes; full fixture totals pinned; review F1 resolved in `f3b961a` |

## Requirements

- [x] `FR-1` — `gdtools test` syncs both coverage files before the Godot import step
- [x] `FR-2` — Deployed coverage bytes match the pinned snapshot hashes/sizes
- [x] `FR-3` — Managed sync semantics match the existing test addon
- [x] `FR-4` — `_version.txt` is `0.1.0\n` and only rewritten on change
- [x] `FR-5` — Read/write filesystem failures map to `AddonError` (`GdToolsError`, exit 2)
- [x] `FR-6` — Fresh-project real-Godot scenario passes with exit 0 and no compile errors
- [x] `FR-7` — Compat harness no longer pre-stages the coverage addon
- [x] `FR-8` — Docs/provenance describe both addons and still-deferred autoload/coverage scope
- [x] `NFR-1` — Native-only Blood assets/sync; oracle changes stay dev-only
- [x] `NFR-2` — Deterministic order and marker-idempotent sync
- [x] `NFR-3` — Existing nine test-addon assets, markers, and goldens unchanged
- [x] `NFR-4` — No committed binaries; fixture copies use temp directories
- [x] `NFR-5` — Configured static, unit, contract, integration, comparator, and goldens checks pass
- [x] `AC-1` — Fresh project runs suites with real totals and no compile error
- [x] `AC-2` — Coverage files match snapshot hashes and sizes after the run
- [x] `AC-3` — Sync matrix covers unchanged/copy/backup/marker paths and failing-write mapping
- [x] `AC-4` — Regression reproduces pre-fix compile error and passes post-fix without harness staging
- [x] `AC-5` — Docs/provenance updated and full verification chain recorded

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static/unit | `cd blood && blood check && blood lint && blood test` | pass (`blood test` 235/235 after review fix) | `conductor/archive/20261224-deploy-coverage-addon-preload/verification/integrated.md`, `verification/phase-R1.md` |
| build/smoke | `blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass | `verification/integrated.md` |
| contract/oracle | `manifest --check && generate && verify` | pass (487 manifest; 481 checked, mismatches `[]`) | `verification/integrated.md` |
| integration | `GODOT_BIN=... unittest discover -s compat/tests` | pass (113 tests OK) | `verification/integrated.md` |
| comparators/goldens | `compare-native`, `compare-native-test-runner`, `git diff --exit-code -- compat/goldens` | pass (98 / 20 checked, mismatches `[]`; clean) | `verification/integrated.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 1
- **Fixed:** 1 finding (F1: coverage write-failure mapping test)
- **Accepted/deferred:** 0 (deferred scope tracked in RM-10, RM-12, RM-18, RM-27)

## Deviations and risks

- None. Deferred coverage instrumentation/autoload lifecycle (`RM-10`, `RM-12`), Windows (`RM-18`), and CI comparator wiring (`RM-27`) remain documented out of scope.

## Follow-ups

- None.

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

Reverting restores the prior behavior where a fresh project lacks the coverage addon dependency.
