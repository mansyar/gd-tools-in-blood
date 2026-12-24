# Phase 1 Verification — Bundle the Coverage Addon Assets and Deploy Them From `gdtools test`

- **Track:** 20261224-deploy-coverage-addon-preload
- **Phase:** 1 — Bundle the Coverage Addon Assets and Deploy Them From `gdtools test`
- **Date:** 2026-12-24
- **Branch:** `fix/20261224-deploy-coverage-addon-preload`
- **Base commit:** `08fa2ee59db9f506cb6f7738227e309c01b77970`
- **Head commit:** `d2f8836`
- **Result:** verified

## Summary

`gdtools test` now deploys the coverage addon (`coverage.gd`,
`coverage_core.gd`) from generated Blood assets using the same managed-file
semantics as the nine test-addon files, and the dev-only oracle generates and
verifies both addons.

- The generated module `blood/packages/gdtools/coverage_addon_assets.blood`
  embeds the two coverage files byte-for-byte in pinned `COVERAGE_ADDON_FILES`
  order, reusing the `BundledAddonAsset` struct declared by
  `test_addon_assets.blood` (same `gdtools` namespace) and declaring
  `bundled_coverage_addon_version()` (`"0.1.0\n"`) plus
  `bundled_coverage_addon_assets()`.
- `test_addon.blood` generalizes the sync into a relative-dir-parameterized
  `install_managed_addon(project_root, relative_dir, assets, version_content)`;
  `install_native_test_addon` and the new `install_coverage_addon` are thin
  wrappers.
- `test_command.blood` syncs the coverage addon immediately after the native
  test addon and **before** the Godot import step, mapping `AddonError` to the
  existing exit-2 infrastructure failure and merging both addons' warnings.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | 0 | `ok: check` |
| static | `cd blood && blood lint` | 0 | advice-only output; zero `warning lint[...]` diagnostics |
| unit | `cd blood && blood test` | 0 | `picked=234 passed=234 failed=0 skipped=0` |
| contract | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `"status": "ok"`, `errors: []` for both addon modules |
| contract | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `"status": "ok"`, `total: 481`, **`written: 0`** (zero golden drift) |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 481`, `mismatches: []` |
| integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 112 tests in 437.862s — OK` |

Full gate (one foreground chain, exit `0`):

```bash
cd blood && blood check && blood lint && blood test && cd .. \
  && compat/.venv/bin/python -m gdtools_oracle addon-assets --check \
  && compat/.venv/bin/python -m gdtools_oracle generate \
  && compat/.venv/bin/python -m gdtools_oracle verify \
  && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 \
       compat/.venv/bin/python -m unittest discover -s compat/tests
```

Saved output:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2a6aafcf6001UjbgFjur605Dk5.out`
(`CHAIN_EXIT=0`).

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-1 | `gdtools test` syncs `coverage.gd`, `coverage_core.gd` into `<project_root>/addons/gd-tools-coverage/` before the Godot import step, deterministic order | `install_coverage_addon(root.clone())?` in `test_command.blood::test_execute`, called right after the native test addon and before `native_import_project`; asset order is pinned by `bundled_coverage_addon_assets()` | pass |
| FR-2 | Deployed bytes byte-identical to the pinned snapshot, proven by SHA-256/size in the oracle | `addon-assets --check`: `coverage.gd` = `4c991eb3…c24d237` / 21634 B, `coverage_core.gd` = `227aece5…c35914` / 22301 B — both match the pinned upstream digests; `verify` re-extracts the embedded payloads | pass |
| FR-3 | Identical files untouched (content + mtime), missing copied, differing backed up to `.backups/<name>.bak` with a warning then overwritten, unmanaged untouched | `test_addon_tests.blood` coverage matrix (inode + mtime stability, `.backups/coverage_core.gd.bak` + warning text, unmanaged `pre_run_hook.gd` and project file preserved); shares `install_managed_addon` with the proven test-addon sync | pass |
| FR-4 | `addons/gd-tools-coverage/_version.txt` written as `0.1.0\n` and only rewritten when bytes differ | `coverage_addon_version_content()` → `bundled_coverage_addon_version()` = `"0.1.0\n"`; version-marker idempotence test (`version_written` true once, then stable); oracle pins the marker as the Blood package version (`0.1.0`) distinctly from upstream `1.0.0` | pass |
| FR-5 | Failed filesystem op surfaces as `AddonError` with `GdToolsError` code and exit 2, never a panic | `install_coverage_addon` propagates `AddonError`; failure test asserts message `unable to read <path>: …`, code `GdToolsError`, exit `2`, first file still deployed, version marker deferred; `test_command.blood` maps it to the existing exit-2 infrastructure failure | pass |
| NFR-1 | Native-only product; oracle additions dev-only | `coverage_addon_assets.blood` / `test_addon.blood` / `test_command.blood` reference no Python, `compat/`, or `gd-tools/` at runtime; only `compat/` dev tooling reads the snapshot | pass |
| NFR-2 | Deterministic order, atomic staged writes, idempotent second run | `std.sys.Fs` staged writers via `addon_write_bytes`/`atomic_write_bytes`; order pinned; identical-run tests prove no content/mtime churn | pass |
| NFR-3 | No regression: nine test-addon files keep bytes/hashes and `0.1.0\n` marker; goldens valid or oracle-regenerated | `addon-assets --check` reports the nine unchanged digests; `generate` wrote **0** files; committed `test_addon_assets.blood` not rewritten by `addon-assets` (`written: false`) | pass |
| AC-2 | After the run, both coverage files exist and match pinned hashes/sizes | `addon-assets --check` digest table (identical to snapshot); deployed bytes equal the embedded payloads by the shared sync path; real-Godot deployment proof lands in Phase 2 | pass (asset + sync layer) |
| AC-3 | Unit matrix: untouched/identical, missing-copied, modified-backed-up-then-overwritten, version-marker idempotence, `AddonError` for a failing write | Six coverage tests in `test_addon_tests.blood`; `blood test` `passed=234 failed=0` | pass |

Phase-2 scope (not claimed here): FR-6, FR-7, FR-8, NFR-4, NFR-5, AC-1, AC-4,
AC-5.

## Evidence Paths

- Gate log: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2a6aafcf6001UjbgFjur605Dk5.out`
- Pre-fix lint log (4 warnings, now resolved):
  `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2a6a8823f001qy50YzG4kEltA4.out`
- Generated asset module: `blood/packages/gdtools/coverage_addon_assets.blood`
- Generator: `compat/src/gdtools_oracle/addon_assets.py`; unit tests: `compat/tests/test_addon_assets.py`

## Deviations

None. Every changed file is inside the brief's `Touches`;
`test_command_tests.blood` was in `Touches` but needed no change.

## Notes

- `blood lint` flagged four `warning lint[clone_in_loop]` from the first cut of
  the generic sync (`target.clone()`/`project_root.clone()`/`relative_dir.clone()`
  inside the per-asset loop). Rewriting them to the same borrow/move shape the
  original loop used brought lint back to advice-only exit `0`; `blood check`
  and `blood test` stay green.
- `addon-assets --check` and `generate` both confirm **zero drift** on the nine
  existing test-addon files and on the committed goldens (`written: 0`), so no
  `compat/goldens/**` was touched.
- Commits: `5aa8605` (oracle + generated module + oracle tests), `d2f8836`
  (Blood sync + unit matrix). This evidence file is left uncommitted for the
  primary's state commit.

## Primary verification

Independently re-run by the primary on head `d2f8836` (one foreground shell
chain, `CHAIN_EXIT=0`, log `/tmp/opencode/phase1-primary.log`):

- Guard: clean working tree (only this evidence file untracked), no state or
  secret violations, every changed file inside the plan's `Touches`,
  `can_squash: true`; `git diff --name-only 08fa2ee..HEAD -- gd-tools compat/goldens`
  empty (upstream snapshot and committed goldens untouched).
- `cd blood && blood check` → `ok: check`.
- `cd blood && blood lint` → exit 0, advice-only; `grep -c "warning lint\["` = 0,
  including the four new `clone_in_loop` sites in the generalized sync.
- `cd blood && blood test` → `picked=234 executed=94 passed=234 failed=0
  skipped=0 refused=0 cached=140`.
- `gdtools_oracle addon-assets --check` → `"status": "ok"` for both addon
  modules; `generate` → `"total": 481, "written": 0` (zero drift, no golden
  rewritten); `verify` → `checked: 481, mismatches: []`.
- `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64
  compat/.venv/bin/python -m unittest discover -s compat/tests` →
  `Ran 112 tests in 448.454s — OK`.
- AC review: FR-1/FR-2/FR-3/FR-4/FR-5, NFR-1/NFR-2/NFR-3 and AC-2/AC-3 are
  backed by named tests and by the digest table in this file; AC-2's real-Godot
  deployment proof is deliberately deferred to Phase 2 (FR-6/FR-7, AC-1/AC-4),
  which the plan assigns there. No evidence-free acceptance.
