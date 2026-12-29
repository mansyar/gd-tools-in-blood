# Phase 1 Verification — Frozen Coverage Baselines & Additive Oracle Vectors

- Track: `20261229-native-coverage-planner-and-reporters`
- Phase: `P1 — Frozen Coverage Baselines & Additive Oracle Vectors`
- Date: 2026-12-29
- Branch: `feat/20261229-native-coverage-planner-and-reporters`
- Base commit: `f65120b`
- Head commit (code): `e645d52`
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Environment bootstrap | `bash compat/bootstrap.sh` | 0 | Installed pinned Python 3.11.18 venv at `compat/.venv` with `gd_tools` 1.0.0, `gdtoolkit` 4.8.0, `gdtools_oracle` 0.1.0 |
| Native binary build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools`; required by baseline `unittest discover` parity tests |
| Golden generation | `GDTOOLS_UPDATE_COVERAGE_GOLDENS=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage_additive` | 0 | `Ran 42 tests ... OK`; captured 39 pinned additive oracle goldens |
| Additive vector check | `compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage_additive` | 0 | `Ran 42 tests ... OK`; all 39 vectors + 3 metadata/inventory tests pass |
| Oracle manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `{"counts": {"gd-tools": 107, "total": 487, "upstream-gdtoolkit-4.8.0": 380}, "manifest": "compat/corpus/manifest.json", "mode": "check", "status": "ok"}` |
| Oracle verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `{"checked": 482, "mismatches": [], "status": "ok"}` |
| Unittest discovery | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 205 tests in 532.191s`, `OK (skipped=17)` (163 baseline + 42 additive) |
| Frozen boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/coverage` | 0 | No upstream, oracle-source, or pinned-golden modifications |
| Full phase verification | `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | All three layers passed with zero mismatches |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-11 | Preserve the 13 pinned coverage goldens byte-stable; add opt-in additive coverage vectors under `compat/fixtures/coverage/`, an additive golden directory, and `compat/tests/` without editing `compat/src/gdtools_oracle/*` | `compat/fixtures/coverage/inventory.json` records SHA-256 hashes of all 13 pinned goldens and 12 plan files, plus upstream CLI/report/diff/playtest surface; `compat/fixtures/coverage/vectors.json` catalogs 39 vectors; 39 pinned oracle goldens under `compat/goldens/coverage_additive/`; `compat/tests/test_coverage_additive_vectors.py` gates native comparisons on `GDTOOLS_NATIVE_COMPARE=1`; frozen-boundary `git diff --exit-code` clean | verified |
| NFR-2 | Verification covers all configured layers (Phase 1 gate: manifest, verify, unittest discovery, additive vectors) | Exact Phase 1 verification command exited 0; additive vector suite ran 42 tests OK; Blood build/bootstrap prerequisites run explicitly | verified |
| AC-1 | Blood-generated plans for all 13 pinned fixtures match `compat/goldens/coverage/plans/*.json` byte-for-byte and produce the same `compat/goldens/coverage/baseline.json` observations (`verify` and `manifest --check` pass) | `compat/goldens/coverage` unchanged from `main`; `verify` reports `482` checked with zero mismatches; `manifest --check` reports `status: ok`; `test_coverage_baselines.py` passes inside unittest discovery | verified |
| P1.T1 | Inventory frozen coverage goldens and upstream expectation capture helpers | `compat/fixtures/coverage/inventory.json`, `compat/fixtures/coverage/README.md` | verified |
| P1.T2 | Add additive coverage fixtures and pinned oracle goldens | `compat/fixtures/coverage/vectors.json`, 14 project fixture files under `compat/fixtures/coverage/projects/`, 39 goldens under `compat/goldens/coverage_additive/` | verified |
| P1.T3 | Add opt-in additive vector test module gated on `GDTOOLS_NATIVE_COMPARE=1` | `compat/tests/test_coverage_additive_vectors.py` (619 lines; 39 dynamic vector tests + 3 metadata/inventory tests); native comparison additionally gated per-vector by capability probes of `blood/.blood/bin/gdtools` | verified |

## Evidence Paths

- `compat/fixtures/coverage/inventory.json` (P1.T1 — `588a380`)
- `compat/fixtures/coverage/README.md` (P1.T1 — `588a380`)
- `compat/fixtures/coverage/vectors.json` (P1.T2 — `4e608e2`)
- `compat/fixtures/coverage/projects/` (P1.T2 — `4e608e2`)
- `compat/goldens/coverage_additive/` (39 pinned oracle goldens — `4e608e2`)
- `compat/tests/test_coverage_additive_vectors.py` (P1.T3 — `e645d52`)
- `conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-1.md` (this report)

## Deviations

- None. All changes are confined to the Phase 1 `Touches` plus this verification report.

## Notes

- The fresh worktree required `bash compat/bootstrap.sh` before oracle commands and `cd blood && blood build gdtools.main -o .blood/bin/gdtools` before full `unittest discover`, because two baseline parity tests require the native binary; both setup commands are allowed and exited 0.
- Additive vectors cover planner API, `[coverage]` config/schema validation, all six report formats plus aliases/conflicts, `merge`, `show`, `save-baseline`, `diff`/`--patch`, and `coverage run` error/fake-Godot collector paths. Volatile fields are normalized (`<WORK>`, `<TIMESTAMP>`, `<MTIME_NS>`) and cache dirs plus `plan.meta.json` are excluded from captures.
- Opt-in native comparison (`GDTOOLS_NATIVE_COMPARE=1 ... -k coverage_additive`) intentionally exposes 2 red-proof failures for `config_validate_invalid_format` and `config_validate_invalid_min_percent`: native `config validate` currently omits the `Schema Errors:` lines. Those are Phase 2 work and are excluded from the Phase 1 gate.
- `GDTOOLS_UPDATE_COVERAGE_GOLDENS=1` refreshes additive goldens; golden writes precede expectation assertions so a catalog change cannot silently leave stale goldens behind.

## Primary verification

- Command: `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests`
- Exit code: `0`
- Result: **pass** — `manifest --check` `status: ok` (487 entries), `verify` 482/482 with zero mismatches, `unittest discover` 205 tests `OK (skipped=17)`.
