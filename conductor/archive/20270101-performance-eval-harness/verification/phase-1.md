# Phase 1 Verification — Core CLI, metrics, and deterministic corpora

- **Track:** `20270101-performance-eval-harness`
- **Phase:** 1
- **Date:** 2027-01-02
- **Branch:** `chore/20270101-performance-eval-harness`
- **Base commit:** `a00654a`
- **Head commit (code):** `5cc5e51` (evidence file committed on top)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle.perf_eval --help && compat/.venv/bin/python -m unittest compat/tests/test_perf_eval.py` | 0 | `ok: check`; `blood lint` emitted pre-existing advice only; `blood test` 501/501 passed; `ok: built gdtools.main -> .blood/bin/gdtools`; `--help` listed all required flags and defaults; 28 unit tests OK in 0.437s |
| Corpus manifest generation | `compat/.venv/bin/python -m gdtools_oracle.perf_eval --write-corpus-manifest benchmarks/corpora/manifest.json` | 0 | Wrote seed `20270101`, generator v1, digests for 200/1000-file corpora |
| Corpus format validity | `compat/.venv/bin/gdformat --check scripts test` and `compat/.venv/bin/gdlint scripts test` in generated `gd_200` corpus | 0 | `201 files would be left unchanged`; `Success: no problems found` |
| Disjointness audit | `git diff --exit-code a00654a -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py` | 0 | No edits to protected surfaces |
| Style audit | Line-length check on `perf_eval.py` and `test_perf_eval.py` | 0 | 0 lines over 80 chars; 4-space indent, Google-style docstrings |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | `--help` lists all required flags with defaults | `--help` output shows `--binary`, `--build-release`, `--compare-dev`, `--dev-binary`, `--python`, `--oracle-src`, `--samples`, `--warmup`, `--workloads` (`parse,lint,format,test,coverage,check`), `--modes {cold,warm,both}`, `--json`, `--markdown`, `--quiet`, with `ArgumentDefaultsHelpFormatter` defaults; `CliParsingTests` asserts flags, defaults, and exit 2 on conflicts | verified |
| AC-5 | Generated 200/1000-file corpora deterministic and valid for workloads | `benchmarks/corpora/manifest.json`: seed `20270101`, generator v1; 200-file digest `3c3cde1245ce4aeca4e7a2c5fab8533fdb35cbf45c0b724ae137ca5458669fa2` (`file_count` 203, `gd_file_count` 201); 1000-file digest `0bfa2eec14765f82f2fda70f38c4517d88805319ee2ef250c18cbfd48d6e372e` (`file_count` 1003, `gd_file_count` 1001); `CorpusTests` assert identical regeneration, digest match, `verify_corpus`, and tamper detection; generated `.gd` files pass `gdformat --check` and `gdlint`, `project.godot` + `gd-tools.toml` + smoke suite form a legal Godot test project | verified |
| AC-7 | Wall-clock seconds, RSS or `null` + measurement caveat, throughput; median/p95 and ratios on fixture JSON | `MeasurementTests` and `AggregationTests` (28 total tests OK) exercise `time.perf_counter_ns`, GNU `/usr/bin/time -f '%M'` peak RSS, `resource.getrusage` and Windows `ctypes` fallback, `percentile`/`aggregate_samples`/`compute_ratios` on a fixed 5-sample fixture, and `detect_exit_code_mismatches`/`assert_exit_code_agreement`; `InvocationMeasurement.to_dict()` records `measurement` and `rss_caveat` | verified |
| AC-11 | Portable launcher path and RSS strategy on Windows without `/usr/bin/time` | `select_rss_strategy('win32')` returns Windows `ctypes` `GetProcessTimes`/`GetProcessMemoryInfo` path with polling and `RSS_UNAVAILABLE` `null`-RSS caveat fallback; `default_python()` selects `compat/.venv/Scripts/python.exe` on Windows; `TIME_BINARY` is only probed on POSIX; mocked Windows tests and `select_rss_strategy` tests pass | verified |

Phase 1 covers FR-1, FR-7, FR-8, FR-10, NFR-3, NFR-5, NFR-6, AC-1, AC-5, AC-7, AC-11. Workload execution, reporting, and documentation are deferred to Phases 2–4 per `plan.md`; `perf_eval.py` exposes reusable APIs (`PerfConfig`, `InvocationMeasurement`, `measure_invocation`, `aggregate_samples`, `compute_ratios`, `generate_corpus`, `load_corpus_manifest`, `verify_corpus`, `environment_metadata`, `write_json_atomic`) for those phases.

## Evidence Paths

- `compat/src/gdtools_oracle/perf_eval.py` — stdlib-only harness core (1259 lines, <=80 chars/line)
- `compat/tests/test_perf_eval.py` — 28 mocked unit tests (566 lines, <=80 chars/line)
- `benchmarks/corpora/manifest.json` — committed seed, generator version, and corpus digests
- Commits: `14bfc6d` (`feat(perf-eval): add core CLI, portable timing, metrics, and corpus generator`), `5cc5e51` (`test(perf-eval): add mocked unit tests for CLI, metrics, and corpora`)

## Deviations

- None. All changes are within the Phase 1 `Touches` paths. An auxiliary `--write-corpus-manifest` CLI option was added inside `perf_eval.py` to regenerate `benchmarks/corpora/manifest.json` reproducibly.

## Notes

- Full `compat/.venv/bin/python -m unittest discover -s compat/tests` was run before the native binary existed: 364 tests, 3 failures, all from pre-existing tests requiring `blood/.blood/bin/gdtools`. The Phase 1 verification command subsequently built that binary; full discovery is part of Phase 4 integrated verification.
- `blood lint` prints pre-existing advisory diagnostics for `blood/` sources and exits 0; no Blood sources were changed in Phase 1.

## Primary verification

Re-run independently by the primary agent after the phase subagent reported:

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle.perf_eval --help && compat/.venv/bin/python -m unittest compat/tests/test_perf_eval.py
```

- Exit code: `0`
- Result: PASS — `ok: check`; advisory-only `blood lint`; `blood test` `501/501 passed, 0 failed`; `ok: built gdtools.main -> .blood/bin/gdtools`; `--help` lists all required options and defaults; `Ran 28 tests ... OK`.

Deterministic guard: `phase_guard.py --track 20270101-performance-eval-harness --phase 1 --phase-base a00654a --reported-commits 14bfc6d,5cc5e51,1949a60` returned `"ok": true`, `"outside_touches": []`, `"state_violations": []`, `"secret_violations": []`, `"can_squash": true`.
