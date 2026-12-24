# Implementation Plan: Deploy Coverage Addon Dependency for the Native Test Runner Engine Preload

**Track:** 20261224-deploy-coverage-addon-preload
**Spec:** `conductor/tracks/20261224-deploy-coverage-addon-preload/spec.md`
**Branch:** `fix/20261224-deploy-coverage-addon-preload`
**Base:** `main`
**Created:** 2026-12-24

Verification layers come from `conductor/workflow.md`: static
(`cd blood && blood check && blood lint`), unit (`cd blood && blood test`),
contract (compat oracle parity, required because `compat/` exists), integration
(real Godot 4.8 E2E). Retries: 2.

---

## Phase 1: Bundle the Coverage Addon Assets and Deploy Them From `gdtools test`

**Goal:** `gdtools test` deploys the coverage addon (`coverage.gd`,
`coverage_core.gd`) byte-identically from generated Blood assets into a project
root using the same managed-file semantics as the nine test-addon files, with
the dev-only oracle able to generate and verify both addons.

**Depends on:** none
**Covers:** FR-1, FR-2, FR-3, FR-4, FR-5, NFR-1, NFR-2, NFR-3, AC-2, AC-3
**Touches:**
- `blood/packages/gdtools/coverage_addon_assets.blood`
- `blood/packages/gdtools/test_addon.blood`
- `blood/packages/gdtools/test_addon_tests.blood`
- `blood/packages/gdtools/test_command.blood`
- `blood/packages/gdtools/test_command_tests.blood`
- `compat/src/gdtools_oracle/addon_assets.py`
- `compat/src/gdtools_oracle/cli.py`
- `compat/tests/test_addon_assets.py`

**Verification:**
```bash
cd blood && blood check && blood lint && blood test && cd .. \
  && compat/.venv/bin/python -m gdtools_oracle addon-assets --check \
  && compat/.venv/bin/python -m gdtools_oracle generate \
  && compat/.venv/bin/python -m gdtools_oracle verify \
  && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 \
       compat/.venv/bin/python -m unittest discover -s compat/tests
```

**Status:** verified | **Result:** verified | **Checkpoint:** ec4216e | **Evidence:** conductor/tracks/20261224-deploy-coverage-addon-preload/verification/phase-1.md

- [x] **P1.T1: Extend the dev-only addon-assets generator to both managed addons** — covers: FR-2, NFR-1, NFR-3
    - [x] **P1.T1.1: Teach the oracle generator about the coverage addon (`COVERAGE_ADDON_FILES`, snapshot dir, digests) while keeping one deterministic source of truth for both byte sets, and extend its unit tests to cover the second addon's names, hashes, and module round-trip.**
    - [x] **P1.T1.2: Emit the generated Blood module for the coverage addon (sibling module to `test_addon_assets.blood`, in pinned `COVERAGE_ADDON_FILES` order) and prove `addon-assets --check`, `generate`, and `verify` are all green with zero drift on the existing nine-file set.**
- [x] **P1.T2: Deploy the coverage addon from `gdtools test`** — covers: FR-1, FR-3, FR-4, FR-5, AC-3
    - [x] **P1.T2.1: Generalize the managed-addon sync in `test_addon.blood` to a second addon (path, asset list, backup dir, `0.1.0\n` marker) and call it from `test_command.blood` before the Godot import step, propagating `AddonError` as the existing exit-2 infrastructure failure.**
    - [x] **P1.T2.2: Add unit tests for the coverage-addon sync matrix: missing files copied, identical files left with unchanged mtime, modified files backed up to `.backups/<name>.bak` and overwritten, `_version.txt` written once and then untouched, unmanaged files preserved, and a failing write mapped to `AddonError` with code `GdToolsError` and exit 2.**

---

## Phase 2: Regression Proof on a Fresh Project, Comparator Surface, and Provenance

**Goal:** the original failure is covered by a real-Godot regression scenario
that runs a fixture copy with no pre-staged addons, the compat harness stops
masking the defect, the comparator checks the installed coverage addon against
the snapshot, and the delivered surface is documented.

**Depends on:** Phase 1
**Covers:** FR-6, FR-7, FR-8, NFR-2, NFR-4, NFR-5, AC-1, AC-4, AC-5
**Touches:**
- `compat/tests/test_native_test_runner_integration.py`
- `compat/src/gdtools_oracle/test_runner_compare.py`
- `compat/tests/test_test_runner_compare.py`
- `compat/goldens/test_runner/**`
- `docs/native-test-runner.md`
- `compat/README.md`
- `compat/NOTICE`
- `blood/README.md`

**Verification:**
```bash
(cd blood && blood check && blood lint && blood test \
  && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) \
  && compat/.venv/bin/python -m gdtools_oracle manifest --check \
  && compat/.venv/bin/python -m gdtools_oracle generate \
  && compat/.venv/bin/python -m gdtools_oracle verify \
  && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 \
       compat/.venv/bin/python -m unittest discover -s compat/tests \
  && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools \
  && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools \
  && git diff --exit-code -- compat/goldens
```

**Status:** verified | **Result:** verified | **Checkpoint:** 8e27196 | **Evidence:** conductor/tracks/20261224-deploy-coverage-addon-preload/verification/phase-2.md

- [x] **P2.T1: Fresh-project regression and comparator coverage** — covers: FR-6, FR-7, AC-1, AC-4
    - [x] **P2.T1.1: Add a `GODOT_BIN`-gated integration scenario that copies `compat/fixtures/native_test_project/` with no `addons/` directory, runs the built CLI, and asserts exit 0, the fixture's real totals, and both coverage files present with snapshot hashes; remove the harness pre-staging (`stage_coverage_addon`) from the scenarios that exercise addon deployment so the CLI's own sync is what runs.**
    - [x] **P2.T1.2: Extend the installed-addon comparator (and its unit tests) to cover the coverage addon's two files by hash/size against the snapshot, pinning the `0.1.0\n` marker separately, and regenerate any affected `compat/goldens/test_runner/**` data only through the oracle.**
- [x] **P2.T2: Documentation, provenance, and final audit** — covers: FR-8, NFR-2, NFR-4, NFR-5, AC-5
    - [x] **P2.T2.1: Update `docs/native-test-runner.md` (managed addons table, sync semantics, why the engine needs the coverage addon, still-deferred autoload/coverage surface), `compat/README.md` and `compat/NOTICE` (second addon provenance, byte-identical file set, marker divergence), and `blood/README.md` if it enumerates deployed files.**
    - [x] **P2.T2.2: Final audit: native-only check over the touched Blood files (no Python/`compat/`/`gd-tools/` runtime reference), confirm the nine test-addon hashes and marker are unchanged, confirm `gd-tools/` is untouched, confirm `--coverage` and the other deferred flags still reject with exit 2, and record every verification command with its exit code in the phase evidence.**

---

## Deferred / Follow-ups

- `_GDTCoverage` autoload registration in `project.godot`, `init`/`addons`/
  `doctor`/`clean` lifecycle commands, and `REMOVED_COVERAGE_FILES` cleanup:
  RM-12 (plus RM-10 for real coverage runs).
- Real coverage planning, thresholds, and reports: RM-10.
- CI wiring for the native comparators: RM-27.
- Windows validation of the addon sync path: RM-18.
