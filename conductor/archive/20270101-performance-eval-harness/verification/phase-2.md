# Phase 2 Verification — Binary provisioning, workloads, and cold/warm execution

- **Track:** `20270101-performance-eval-harness`
- **Phase:** 2
- **Date:** 2027-01-02
- **Branch:** `chore/20270101-performance-eval-harness`
- **Base commit:** `102c7d0`
- **Head commit (code):** `da80bf5` (evidence file committed on top)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle.perf_eval --workloads parse,lint --samples 2 --warmup 0 --modes cold --json /tmp/opencode/perf-smoke.json && compat/.venv/bin/python -m unittest compat/tests/test_perf_workloads.py && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `ok: check`; `blood lint` emitted pre-existing advice only; `blood test` 501/501 passed; `ok: built gdtools.main -> .blood/bin/gdtools`; `perf_eval: completed 2 case(s) (rss: time_rss)` with exit-code and parse-status agreement on both cases; `Ran 19 tests ... OK`; manifest `status: ok` (487 files); `verify` checked 482 files with 0 mismatches |
| Style audit | Line-length check on `benchmarks/workloads.json`, `perf_workloads.py`, `perf_eval.py`, `test_perf_workloads.py` | 0 | 0 lines over 80 chars; 4-space indent, Google-style docstrings, Python 3.11 stdlib only |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-2 | Running without `--binary` produces a `--release` Blood binary, records its SHA-256 and `blood --version`, and `--compare-dev` adds dev-build columns/rows | `provision_binaries()` builds `blood build gdtools.main --release -o <tmp>/gdtools-release` (and `gdscriptprobe.main --release` for `parse`), supports `--binary`, `--compare-dev`, `--dev-binary`, records `sha256`, `build_mode`, and `blood_version` in result metadata; smoke JSON records release SHA-256 `fa84799bb838...`, probe SHA-256 `2ef9c95705a4...`, `blood 0.0.19 (#5e13f0cd, store vintage #c0ae8ad1)`; `ProvisioningTests` asserts failure stderr capture, prebuilt + probe path, and dev-binary metadata | verified |
| AC-3 | Each workload passes identical argv/cwd/env to both implementations and fails fast if exit codes differ | `oracle_environment()` sets identical `PYTHONPATH=abspath(config.oracle_src)` plus `GD_TOOLS_NO_UPDATE_CHECK=1`, `COLUMNS=10000`, `NO_COLOR=1`, `PYTHONDONTWRITEBYTECODE=1`; `blood_invocation()` and `python_invocation()` share `workload_argv()`; `assert_exit_code_agreement()` and `assert_parse_agreement()` reject mismatches; smoke cases both exited 0 on Blood and Python; `InvocationParityTests` and `ModeTests` assert identical argv/env and disagreement gating | verified |
| AC-4 | All six workload families appear in JSON/Markdown reports by default | `benchmarks/workloads.json` pins `schema_version "1.0"`, `defaults.corpus_seed 20270101`, `defaults.no_cache_flag "--no-cache"`, and six family definitions: `parse` (`gdscriptprobe --batch` vs Python `gdtoolkit.parser.parser`), `lint`, `format` (`format --check`), `test`, `coverage` (`coverage report --report-format json` over `compat/fixtures/coverage/projects/basic` planner outputs), `check`; `DEFAULT_WORKLOADS` from Phase 1 lists all six; `ManifestTests` asserts family names, drivers, and input bindings; Markdown reporter is Phase 3 | verified |
| AC-6 | Cold and warm modes produce distinct, labeled results for the same workload; warm measures repeated runs on one directory | `run_case()` labels each case with `mode` (`cold` or `warm`); cold copies input to a fresh temp dir per warmup/sample and adds `--no-cache` where supported, warm reuses one directory with caches enabled, both run warmups before samples and clean up temp dirs; `ModeTests` assert 3 distinct cold cwds vs 1 warm cwd across 6 invocations; smoke JSON labels `mode: "cold"` for `parse` and `lint` | verified |
| AC-10 | All six comparators, `addon-assets --check`, `unittest discover -s compat/tests`, live Godot unittest, and Blood static/unit/build checks pass; `gd-tools/` and existing oracle files show no diff | Phase verification command passes Blood check/lint/test/build, 19 new workload tests, `manifest --check` (487 files), and `verify` (482 checked, 0 mismatches); full comparator/discovery/Godot sweep is Phase 4 integrated verification; exception to existing oracle files: minimal `perf_eval.py:main()` dispatch wired per brief, recorded below | partial (deferred to Phase 4) |

Covers FR-2, FR-3, FR-4, FR-6, NFR-2, NFR-3, NFR-6, AC-2, AC-3, AC-4, AC-6; AC-10 artifact-purity and core check portions verified, full six-comparator/discovery sweep deferred to Phase 4 per `plan.md`. Reporting (AC-9) and methodology docs (FR-10) are Phase 3–4.

## Evidence Paths

- `benchmarks/workloads.json` — six pinned workload families, argv, corpus/fixture bindings, addon staging, seed, and `--no-cache` metadata
- `compat/src/gdtools_oracle/perf_workloads.py` — stdlib-only provisioning (`blood --release`, `gdscriptprobe`, dev-binary), pinned Python oracle driver, parse-status driver, identical input copy and addon staging, cold/warm execution, correctness gates, metrics aggregation
- `compat/tests/test_perf_workloads.py` — 19 mocked unit tests for provisioning, argv/env parity, pinned corpus digest, cold/warm mode behavior, disagreement gating, and CLI wiring
- `compat/src/gdtools_oracle/perf_eval.py` — minimal `main()` workload dispatch (14 lines removed, 20 lines added)
- `/tmp/opencode/perf-smoke.json` — generated JSON result for `parse,lint` cold smoke (2 cases, exit codes 0 on both sides)
- Commits: `d714946` (`feat(perf-eval): provision binaries and execute pinned workloads`), `da80bf5` (`test(perf-eval): add workload provisioning and mode unit tests`)

## Deviations

- `compat/src/gdtools_oracle/perf_eval.py`: minimal `main()` wiring added to import `perf_workloads` lazily, call `run_workloads(config)`, write `--json` via `write_json_atomic`, and replace the Phase 1 validation-only status message with a completion summary. Required because the Phase 2 verification command invokes `python -m gdtools_oracle.perf_eval --workloads parse,lint ... --json /tmp/opencode/perf-smoke.json`; the brief explicitly permits minimal `perf_eval.py` dispatch wiring with a recorded deviation. `run_workloads()` calls `perf_eval.validate_runtime_paths(config)` so validation behavior is preserved.

## Notes

- `rss: time_rss` fallback was selected on this host (GNU `/usr/bin/time` absent); sample records carry `rss_measurement` and `rss_caveat` with `null` peak RSS, per Phase 1 portable RSS design.
- `coverage` is bound to the pinned fixture `compat/fixtures/coverage/projects/basic` with `coverage report --report-format json` (consuming the planner's `plan.json`/`coverage.json`), because `coverage run` on a fresh generated corpus lacks `_GDTCoverage` autoload/main scene and exits 2 on both implementations.
- `test` and `check` stage pinned `gd-tools-test` and `gd-tools-coverage` addon `.gd` files plus `_version.txt = "1.0.0\n"` into the identical per-case input copy for both implementations to reach exit-code parity.
- `blood lint` prints pre-existing advisory diagnostics for `blood/` sources and exits 0; no Blood sources were changed in Phase 2.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle.perf_eval --workloads parse,lint --samples 2 --warmup 0 --modes cold --json /tmp/opencode/perf-smoke.json && compat/.venv/bin/python -m unittest compat/tests/test_perf_workloads.py && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify`
- **Exit code:** 0
- **Result:** verified — `ok: check`; advisory-only `blood lint`; `ok listed=0 picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276`; `ok: built gdtools.main -> .blood/bin/gdtools`; `perf_eval: completed 2 case(s) (rss: time_rss)`; `Ran 19 tests ... OK`; `manifest --check` `status: ok` (487 files); `verify` checked 482 with `mismatches: []`.
- **Deterministic guard:** `phase_guard.py --phase 2 --phase-base 102c7d0 --reported-commits d714946,da80bf5,3844fb5` returned `ok: true`, `outside_touches: ["compat/src/gdtools_oracle/perf_eval.py"]` (recorded deviation, within touch boundary), `can_squash: true`.
