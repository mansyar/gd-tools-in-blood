# Phase 4 Verification — Preflight/Import Caches & `--no-cache`

- Track: `20261227-test-runner-execution-parity` (RM-9a)
- Phase: `4` — Preflight/Import Caches & `--no-cache`
- Date: 2026-12-28
- Branch: `feat/20261227-test-runner-execution-parity`
- Base commit: `2ed9646`
- Head commit: `e5f8f0e`
- Result: **verified**

## Commands

| Command | Result | Notes |
| --- | --- | --- |
| `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | PASS (exit 0) | `ok: check`; `blood lint` clean of `warning`/`error` (workspace-wide `advice` only); `ok listed=0 picked=346 executed=145 passed=346 failed=0 skipped=0 refused=0 cached=201`; `ok: built gdtools.main -> .blood/bin/gdtools`; comparator `checked: 20`, `mismatches: []`, `status: ok`; `Ran 152 tests`, `OK (skipped=1)` with real Godot 4.8 |
| `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest compat.tests.test_test_runner_additive_vectors.AdditiveNativeComparatorTests -v` | PASS (exit 0) | All 20 baseline and all 38 additive `cli_rm9a_*` vectors byte-exact against the Python oracle (`Ran 1 test`, `OK` in 6.87s) |
| `cd blood && blood check && blood test` (`verify_phase`) | PASS (exit 0) | Covered by first row |

## Acceptance criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-4 — upstream-compatible caches under `.gd-tools/native/preflight-cache` and `.gd-tools/native/import-cache`, keyed by project/Godot/addon/content inputs | PASS | `cache_compute_preflight_key`, `cache_compute_import_key`, `cache_digest_with_stat`, `cache_walk_import_inputs`, GDScript declaration projection in `blood/packages/gdtools/test_preflight.blood`; all files stay under `.gd-tools/native/` for `clean --cache`/`--all` |
| FR-9 / NFR-3 / AC-4 — fail-open on missing/corrupt/unwritable cache entries, invalidation on input change, no cache write on failed import, complete `--no-cache` bypass | PASS | `cache_load_preflight`, `cache_check_import`, `cache_read_text`, `cache_write_text`, `native_run_preflight_cached`, `native_ensure_project_imported`; 5 new Blood unit/live-Godot cache tests in `blood/packages/gdtools/test_preflight_tests.blood`; `cli_rm9a_no_cache` / `cli_rm9a_combined` additive vectors green |
| AC-8 — live Godot 4.8 run with RM-9a options and cache reuse | PASS | `GODOT_BIN=... compat/.venv/bin/python -m unittest discover -s compat/tests` (`Ran 152 tests`, `OK (skipped=1)`), plus `GDTOOLS_NATIVE_COMPARE=1` additive comparator (38/38 green) |

## Evidence paths

- `blood/packages/gdtools/test_preflight.blood` — SHA-256, content-keyed preflight/import cache stores, stat index, fail-open JSON handling, `native_ensure_project_imported`, `native_run_preflight_cached`
- `blood/packages/gdtools/test_command.blood` — `--no-cache` wiring and oracle-exact import error propagation
- `blood/packages/gdtools/test_preflight_tests.blood` — SHA-256 vectors, import/preflight invalidation, fail-open, failed import and `--no-cache` bypass tests
- `compat/goldens/test_runner/` — pinned 20 baseline + 38 additive vectors (byte-stable, unchanged)

## Deviations

| File | Reason |
| --- | --- |
| `blood/packages/gdtools/test_command.blood` | Outside the brief's `Touches` list, but required to wire `options.no_cache` and `godot.version` into `native_ensure_project_imported` / `native_run_preflight_cached` and to propagate import `PreflightError` with the oracle's `GdToolsError` code (otherwise `cli_test_error_import_failure` mismatches). |

## Notes

- Task-level commits: `67020ab` (P4.T1/P4.T2 — fail-open preflight and import caches, `--no-cache` wiring), `2ba472a` (P4.T3 — cache unit and live-Godot tests), `81dd2f6` (lint fix: name `std.Malformed` instead of catch-all in `cache_read_text`), `e5f8f0e` (propagate import errors and align error code with oracle).
- Blood 0.0.19 has no stdlib crypto, so SHA-256 is implemented directly in Blood (`@overflow(wrap)` for 32-bit word arithmetic). The stat index uses `std.sys.Fs.lstat` (`modified.ns`, `len`); missing/corrupt/unwritable index falls back to full content hashing.
- `blood lint` exits 0 with workspace-wide `advice` only; zero `warning`/`error` diagnostics.
- Phase 5 covers docs sync and final integrated verification.

## Primary verification

Primary agent re-ran the exact Phase 4 verification command on the phase
checkpoint and confirmed `phase_guard.py --phase 4` returns `ok: true`:

| Layer | Command | Exit | Result |
| --- | --- | --- | --- |
| static/unit/build + comparator + live Godot | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `ok: check`; 346 passed, 0 failed; built `gdtools.main`; comparator `checked: 20`, `mismatches: []`; `Ran 152 tests`, `OK (skipped=1)` |

Result: pass. The single `outside_touches` file
(`blood/packages/gdtools/test_command.blood`) is accepted as required wiring
for `--no-cache` and import error propagation.
