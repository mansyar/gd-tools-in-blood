# Phase 3 Verification — Format Clean-Only Cache and Parallel Workers

- Track: `20261228-lint-format-caches-and-parallel-workers`
- Phase: `P3 — Format persistent cache and parallel workers`
- Date: 2026-12-28
- Branch: `feat/20261228-lint-format-caches-and-parallel-workers`
- Base commit: `2ee6c07`
- Phase 2 checkpoint: `005de2c`
- Head commits (code): `ea9a913` (implementation), `c696c98` (tests)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Probe build | `cd blood && blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | `ok: built formatprobe.main -> .blood/bin/formatprobe` |
| Blood check | `(cd blood && blood check && ...)` | 0 | `ok: check` |
| Blood lint | `blood lint` (inside full verification chain) | 0 | Advisory-only workspace baseline; zero warnings or errors in touched files |
| Blood test | `blood test` (inside full verification chain) | 0 | `ok listed=0 picked=373 executed=166 passed=373 failed=0 skipped=0 refused=0 cached=207` (363 baseline + 10 new) |
| Blood build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Native formatter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 490, "mismatches": [], "status": "ok"}` |
| Native compare | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "mismatches": [], "status": "ok"}` |
| Full phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | All layers passed with zero mismatches |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-3 | Schema-1 clean-only format cache with tool versions, `max_line_length`, canonical path, `mtime_ns`, `size`, `sha256`, `clean: true`; stat fast-hit, SHA-256 fallback on `touch`, invalidation on `max_line_length`/tool-version/content change; never cache dirty, `--diff`, `--check` failing, or erroring files | `format_runner.blood`: `FormatCachePayload { clean: true }`, `format_cache_identity` (schema 1, `release_version()`, gdtoolkit `0.1.0`, `max_line_length`), `format_hydrate_hit`, `format_prepare_file`, `run_format_files` (writes only when `target is .Some(_) && !outcome.changed` after warning `continue`); reuses Phase 1 `tool_cache_lookup`/`tool_cache_put`; `"format cache cold warm touch content max_line_length and schema changes match no-cache"`, `"format caches clean results only for default check diff and erroring files"` | verified |
| FR-4 | Bypass on `--no-cache` and `format.cache = false` | `format_command.blood`: `format_use_cache`, `run_format_pipeline`; `"format jobs precedence and cache bypass flags match config and cli"`, `"format command cache honors --no-cache and format.cache=false"` | verified |
| FR-5 | `-j/--jobs` > `format.jobs` > up to 8; keep `BadParameter` exit-2 | `parse_format_jobs` (existing validation preserved), `format_effective_jobs` (fixed cap 8), unchanged `format_help_text` (already documents up-to-8 workers); precedence test | verified |
| FR-6 | Pool only when `jobs > 1`, uncached files `>= 4`, uncached bytes `>= 32768`; resolve cache hits before dispatch; chunk work; serialize parser | `format_runner.blood`: `FORMAT_MIN_FILES_FOR_WORKERS = 4`, `FORMAT_MIN_BYTES_FOR_WORKERS = 32768`, `FormatWorkItem.size` from raw `stat.st_size`, `format_prepare_file`, `format_chunk_work`, `format_run_chunk`, `format_locked_chunk` (`std.sync.Shared.with_mutex` around `gdtoolkit.format_code`/`check_formatting_safety`), `format_dispatch_chunks` | verified |
| FR-7 | Identical JSON envelopes, human text, `--diff`, `--check`, warnings, and exit codes across cache hits, serial, and parallel paths | `"jobs 1 and 4 produce byte-identical format output above worker thresholds"`, `"format cache cold warm touch content max_line_length and schema changes match no-cache"`, `compare-native-formatter` 490/490, `compare-native` 98/98 with zero mismatches | verified |
| NFR-1 | Fail-open on corrupt, locked, stale-identity, or wrong-schema store | `"format cache corrupt locked or stale identity fails open with identical output"`; Phase 1 store helpers fail open; `tool_cache_put` errors ignored | verified |
| NFR-2 | Static, unit, build, and contract comparator layers pass | Full phase verification command exit 0; all layers green | verified |
| NFR-5 | Deterministic discovery-order aggregation; byte-identical repeated runs | `run_format_files` aggregates `FormatPreparedFile` outcomes in discovery order and flattens chunk results in chunk order into discovered order; worker test compares text/JSON/fingerprints and final file bytes | verified |
| AC-3 | Clean run populates `.gd-tools/cache/format/` with `clean: true`; unchanged/touched/invalidated files match `--no-cache` keyed by `max_line_length` and tool versions; dirty/erroring never cached | `"format cache cold warm touch content max_line_length and schema changes match no-cache"`, `"format caches clean results only for default check diff and erroring files"` | verified |
| AC-4 | `--no-cache` bypasses reads and writes; `format.cache = false` disables caching; invalid config values keep exit-2 validation | `"format command cache honors --no-cache and format.cache=false"`, `"format jobs precedence and cache bypass flags match config and cli"` | verified |
| AC-5 | `-j/--jobs` and `format.jobs` CLI precedence, default up to 8, invalid values exit 2 with unchanged messages | `format_effective_jobs`, `parse_format_jobs`, precedence test, existing validation tests in `format_tests.blood` | verified |
| AC-6 | Threshold-gated dispatch at `jobs > 1`, `>= 4` files, `>= 32 KiB`; serial below thresholds; byte-identical ordered results | `"jobs 1 and 4 produce byte-identical format output above worker thresholds"`, `run_format_files` threshold gate | verified |
| AC-7 | Corrupt/locked/read-only cache fails open with unchanged envelopes and exit codes; `clean --cache`/`--all` inventory unchanged | `"format cache corrupt locked or stale identity fails open with identical output"`; Phase 1 `.gd-tools/cache` layout unchanged | verified |
| P3.T1 | Clean-only versioned format cache and invalidation | `format_runner.blood` (`ea9a913`) | verified |
| P3.T2 | Threshold-gated parallel dispatch and CLI wiring | `format_runner.blood`, `format_command.blood` (`ea9a913`) | verified |
| P3.T3 | Unit tests for cache equivalence, workers, bypass, fail-open | `format_tests.blood` (`c696c98`) | verified |

## Evidence Paths

- `blood/packages/gdtools/format_runner.blood` (P3.T1, P3.T2 — `ea9a913`)
- `blood/packages/gdtools/format_command.blood` (P3.T2 — `ea9a913`)
- `blood/packages/gdtools/format_tests.blood` (P3.T3 — `c696c98`)
- `conductor/tracks/20261228-lint-format-caches-and-parallel-workers/verification/phase-3.md` (this report)

## Deviations

- Parallel dispatch uses deterministic bounded fibers (`std.tasks.Tasks.Deterministic` via `std.tasks.for_n_bounded`) with an explicit `Shared<Mutex<u64>>` serializing `gdtoolkit.format_code` and `check_formatting_safety`, rather than OS processes/threads. `blood check` rejects `provide { std.tasks.PoolTasks }` inside non-entry functions (`service_wiring`), and wiring at `main.blood`/`cli.blood` is outside Phase 3 `Touches`. Ordering, parser serialization, and byte-identical output semantics are preserved; wall-clock parallelism is not achieved (no numeric perf target is specified).
- Default worker cap is fixed at `8` without querying `std.os.cpu_count()` because that API needs `std.os.Libc`, which is not in the Blood `Host` capability set. Matches upstream's `min(8, cpu_count or 1)` whenever CPU count is 8 or greater; on smaller machines the cap is higher than `cpu_count`, with no correctness difference.
- `touch` SHA-256 fallback refreshes the stored `(mtime_ns, size)` via `tool_cache_put` (as upstream does) instead of leaving the stale stat on disk; the stat-only fast hit never rewrites.
- `std.sys.Fs` has no mtime setter, so the touch test stages a stale `mtime_ns` entry with an unchanged `sha256` to exercise the fallback path.

## Notes

- `formatprobe` was built locally (`cd blood && blood build formatprobe.main -o .blood/bin/formatprobe`) before running the oracle `compare-native-formatter` command.
- Cache root is `<project_root>/.gd-tools/cache/format` when a project root resolves; outside a project, `format_common_cache_root` mirrors upstream `_fallback_cache_root` (common ancestor of discovered paths, falling back to cwd).
- `blood lint` reports only baseline advisory notes; zero warnings or errors remain in touched files.

## Primary verification

- Verifier: primary agent (independent re-run, not relying on subagent report)
- Date: 2026-12-28
- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools`
- Exit: 0 — **pass**
- `blood check`: `ok: check`; `blood lint`: advisory-only workspace baseline, exit 0, zero warnings in touched files; `blood test`: `ok listed=0 picked=373 executed=166 passed=373 failed=0 skipped=0 refused=0 cached=207`; `blood build gdtools.main -o .blood/bin/gdtools`: `ok`
- `compare-native-formatter`: `checked=490`, `mismatches=[]`, `status=ok`; `compare-native`: `checked=98`, `mismatches=[]`, `status=ok`
- `verify_phase` (`cd blood && blood check && blood test`): exit 0, `ok: check`, 373 passed / 0 failed
- Deterministic `phase_guard.py --phase 3 --reported-commits ea9a913,c696c98`: `ok: true`, `phase_base: 2ee6c07`, clean tree, no state or secret violations, no files outside `Touches`, `can_squash: true`, `evidence.has_primary_verification` false before this append
- Acceptance criteria FR-3, FR-4, FR-5, FR-6, FR-7, NFR-1, NFR-2, NFR-5, AC-3, AC-4, AC-5, AC-6, AC-7, P3.T1, P3.T2, P3.T3 are covered by the unit tests and oracle vectors listed above; deviations (bounded fibers, fixed cap 8, staged stale stat in touch tests) match the accepted Phase 2 Blood 0.0.19 equivalents and are recorded in Deviations above
