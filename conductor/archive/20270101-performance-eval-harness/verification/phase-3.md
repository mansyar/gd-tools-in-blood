# Phase 3 Verification — Reporters and committed baseline snapshot

- **Track:** `20270101-performance-eval-harness`
- **Phase:** 3
- **Date:** 2027-01-02
- **Branch:** `chore/20270101-performance-eval-harness`
- **Base commit:** `faf45e1`
- **Head commit (code):** `eda8969` (evidence file committed on top)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle.perf_eval --json benchmarks/results/linux-baseline.json --markdown benchmarks/results/linux-baseline.md && compat/.venv/bin/python -m unittest compat/tests/test_perf_report.py` | 0 | `ok: check`; `blood lint` emitted pre-existing advice only; `blood test` `ok listed=0 picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276`; `ok: built gdtools.main -> .blood/bin/gdtools`; `perf_eval: completed 12 case(s) (rss: time_rss)`; `Ran 13 tests ... OK` |
| Style audit | Line-length check on `perf_report.py`, `perf_eval.py`, `test_perf_report.py` | 0 | 0 lines over 80 chars; 4-space indent, Google-style docstrings, Python 3.11 stdlib only |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-9 / AC-8 | Structured JSON with `schema_version`, environment metadata (OS, CPU, Python/Blood version, binary hashes, timestamp), per-case samples/aggregates; readable Markdown comparison table including environment metadata | `perf_report.py` reuses `perf_eval.SCHEMA_VERSION` (`"1.0"`), `write_json_atomic`, and `RSS_CAVEATS`; `build_json_report()` emits `report: {schema_version, generated_at, caveats}`, `environment` with OS, os_release, platform, architecture, `cpu` (from `/proc/cpuinfo` → `AMD EPYC Processor (with IBPB)`), cpu_count, python_version, blood_version, timestamp, binary_hashes (release/probe SHA-256), and RSS fields, preserving all `cases` samples/aggregates; `render_markdown_report()` emits environment header, binary-hash table, 11-column per-case median/p95 wall time, peak RSS, throughput, and four Blood/Python ratio columns; `write_json_report`/`write_markdown_report` write atomically via sibling temp file + fsync + `os.replace`; baseline JSON/Markdown both carry timestamp `2027-01-01T20:41:52Z` | verified |
| NFR-4 / AC-10 (layer portion) | Static, unit, build, and mocked harness unit-test layers pass; tests do not depend on timing stability | Phase verification exits 0 with `blood check`, advisory-only `blood lint`, 501/501 `blood test`, `blood build gdtools.main`, and `Ran 13 tests ... OK`; `test_perf_report.py` uses a fixed `_fixture_result()` and mocked `perf_eval.main`, with 13 tests covering schema, metadata, atomic/deterministic writes, table metrics/ratios, caveats, and CLI wiring; full comparator/discovery/live-Godot sweep is Phase 4 | partial (full sweep deferred to Phase 4) |
| NFR-3 / AC-9 (touch-boundary portion) | Strictly disjoint touch boundary; pinned files clean | Phase 3 changes are confined to `compat/src/gdtools_oracle/perf_report.py`, `compat/tests/test_perf_report.py`, `benchmarks/results/linux-baseline.{json,md}`, this evidence file, and the minimal permitted `perf_eval.py:main()` reporter wiring (recorded below); `gd-tools/`, existing oracle files other than the permitted wiring, pinned goldens, addon `.gd`, `README.md`, `conductor/roadmap.md`, `docs/cli-contract.md`, `scripts/release.*`, `.github/workflows/release.yml`, and `.gitignore` are untouched; `docs/performance-eval.md` and the full `git diff --exit-code main` check are Phase 4 | partial (docs and full diff gate deferred to Phase 4) |
| AC-9 / baseline snapshot | Committed Linux baseline under `benchmarks/results/` covering all six workload families and explicit caveats | `benchmarks/results/linux-baseline.json` and `.md` committed at `eda8969`; 12 cases = `parse`, `lint`, `format`, `test`, `coverage`, `check` × `cold`/`warm`, each with 1 warmup and 5 measured invocations per side, non-null `time_rss` peak RSS; Markdown states cold/warm definitions, RSS measurement, Blood/Python ratio semantics, explicit "Null RSS caveat", and the Godot-resolution caveat | verified |

Covers FR-9, NFR-3, NFR-4, AC-8, AC-9, AC-10. Reporting requirements are complete; documentation (`docs/performance-eval.md`) and the full six-comparator/discovery/Godot sweep remain Phase 4 per `plan.md`.

## Evidence Paths

- `compat/src/gdtools_oracle/perf_report.py` — schema-versioned JSON and Markdown reporters, environment metadata, caveat generation, atomic writes, and `--json`/`--markdown` CLI entry point
- `compat/src/gdtools_oracle/perf_eval.py` — minimal `main()` reporter wiring (deviation)
- `compat/tests/test_perf_report.py` — 13 `unittest` tests on a fixed JSON fixture (metadata, schema, atomic/reproducible writes, Markdown table/caveats, CLI wiring)
- `benchmarks/results/linux-baseline.json` and `benchmarks/results/linux-baseline.md` — committed Linux baseline snapshot (12 cases, 5 samples/side)
- Commits: `e06b76c` (`feat(perf-eval): emit schema-versioned JSON and Markdown reports`), `a6a8734` (`test(perf-eval): add reporter unit tests on fixed JSON fixture`), `eda8969` (`chore(perf-eval): commit Linux baseline snapshot`)

## Deviations

- `compat/src/gdtools_oracle/perf_eval.py`: `P3.T3` requires wiring both reporters into `main()`. Minimal change: lazy-import `perf_report, perf_workloads`, generate a single `perf_report.utc_timestamp()` shared by both reporters, call `write_json_report` for `--json` and `write_markdown_report` for `--markdown`, and catch `(PerfConfigError, perf_report.PerfReportError)` → exit 2. All existing flags, defaults, and validation are preserved; `write_json_atomic` remains imported for `perf_report.py` use. Explicitly permitted by the brief's `P3.T3` note.

## Notes

- `rss: time_rss` is available on this host (`/usr/bin/time -f '%M'`), so baseline peak RSS values are non-null. Both reports nevertheless carry an explicit null-RSS caveat covering hosts/fallbacks where RSS is unavailable, and `benchmarks/results/linux-baseline.md` defines cold vs warm modes and ratio semantics.
- The exact Phase 3 verification command sets no `GODOT_BIN`, and `godot` is not on PATH. Consequently the 4 `test`/`check` cases (cold and warm) exited 2 on both implementations at Godot resolution; both reports flag this explicitly with `GODOT_BIN` re-run advice. A Godot 4.8 binary is available at `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` for the Phase 4 live-Godot sweep.
- `blood lint` prints pre-existing advisory diagnostics for `blood/` sources and exits 0; no Blood sources were changed in Phase 3.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle.perf_eval --json benchmarks/results/linux-baseline.json --markdown benchmarks/results/linux-baseline.md && compat/.venv/bin/python -m unittest compat/tests/test_perf_report.py`
- **Exit code:** 0
- **Result:** verified — `ok: check`; advisory-only `blood lint`; `ok listed=0 picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276`; `ok: built gdtools.main -> .blood/bin/gdtools`; `perf_eval: completed 12 case(s) (rss: time_rss)`; `Ran 13 tests ... OK`.
