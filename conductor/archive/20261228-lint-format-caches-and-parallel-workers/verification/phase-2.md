# Phase 2 Verification — Lint Issue-List Cache and Parallel Workers

- Track: `20261228-lint-format-caches-and-parallel-workers`
- Phase: `P2 — Lint cache and parallel workers`
- Date: 2026-12-28
- Branch: `feat/20261228-lint-format-caches-and-parallel-workers`
- Base commit: `35a4fd9`
- Phase 1 checkpoint: `b6d38a2`
- Head commits (code): `ddbdf53` (implementation), `0bf9e18` (tests)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood check | `(cd blood && blood check ...)` | 0 | `ok: check` |
| Blood lint | `blood lint` (inside full verification chain) | 0 | Advisory-only baseline notes; zero warnings or errors in touched files |
| Blood test | `blood test` (inside full verification chain) | 0 | `ok listed=0 picked=367 executed=161 passed=367 failed=0 skipped=0 refused=0 cached=206` (363 baseline + 4 new) |
| Blood build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Native linter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 994, "mismatches": [], "status": "ok"}` |
| Native compare | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "mismatches": [], "status": "ok"}` |
| Full phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | All layers passed with zero mismatches |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-2 | Schema-1 versioned issue-list cache with tool versions, normalized whole-config SHA-256, canonical path, `mtime_ns`, `size`, `sha256`, `issues`; stat fast-hit; SHA-256 fallback on `touch`; rebind issue paths; rewrite only on miss/fallback | `lint_runner.blood`: `LINT_CACHE_SCHEMA_VERSION = 1`, `lint_config_hash` (all 34 `gdtoolkit.LintConfig` fields; set-valued `disable`/`excluded_directories` sorted), `lint_cache_identity` (schema 1, `release_version()`, gdtoolkit `0.1.0`, config hash), `lint_hydrate_hit`, `lint_prepare_file`, `run_lint_files`; reuses Phase 1 `tool_cache_lookup`/`tool_cache_put`; `lint cache cold warm touch content config and schema changes match no-cache` | verified |
| FR-4 | Bypass on `--no-cache`, `--fix`, `lint.cache = false` | `lint_command.blood`: `lint_use_cache`, `lint_effective_jobs`, `run_lint_pipeline`; `lint jobs precedence and cache bypass flags match config and cli` | verified |
| FR-5 | `-j/--jobs` > `lint.jobs` > `min(8, cpu_count or 1)`; BadParameter exit-2 | `parse_lint_jobs` (existing validation preserved), `lint_effective_jobs` (default cap 8), `lint_help_text` updated to `"Number of parallel lint workers (default: up to 8)."`; precedence test | verified |
| FR-6 | Pool only when `jobs > 1`, uncached files `>= 4`, uncached bytes `>= 32768`; chunk work; serialize parser | `lint_runner.blood`: `LINT_MIN_FILES_FOR_WORKERS = 4`, `LINT_MIN_BYTES_FOR_WORKERS = 32768`, `lint_chunk_work`, `lint_dispatch_chunks` (`std.tasks.Tasks.Deterministic` + `std.tasks.for_n_bounded`), `lint_locked_chunk` (`std.sync.Shared<std.sync.Mutex<u64>>` around `gdtoolkit.lint_code`) | verified |
| FR-7 | Byte-identical output and exit codes | `jobs 1 and 4 produce byte-identical lint output above worker thresholds` (text/JSON/fingerprints); `compare-native-linter` 994/994 and `compare-native` 98/98 with zero mismatches | verified |
| NFR-1 | Fail-open on corrupt, locked, stale-identity, or wrong-schema store | `corrupt locked or stale identity lint cache fails open with identical output`; Phase 1 store helpers; `lint_hydrate_hit` returns `.None` on malformed payload | verified |
| NFR-5 | Deterministic discovery-order aggregation | `run_lint_files` collects work outcomes in discovery order and flattens chunk results in chunk order; discovery-order and parity tests | verified |
| AC-1/2/4/5/6/7 | Cache invalidation, bypass, job precedence, deterministic parallel parity, fail-open, unchanged envelopes | Four new `lint_tests.blood` tests plus full oracle parity | verified |
| P2.T1 | Issue-list cache and invalidation | `lint_runner.blood` (`ddbdf53`) | verified |
| P2.T2 | Threshold-gated parallel dispatch and CLI wiring | `lint_runner.blood`, `lint_command.blood` (`ddbdf53`) | verified |
| P2.T3 | Unit tests for cache equivalence, workers, bypass, fail-open | `lint_tests.blood` (`0bf9e18`) | verified |

## Evidence Paths

- `blood/packages/gdtools/lint_runner.blood` (P2.T1, P2.T2 — `ddbdf53`)
- `blood/packages/gdtools/lint_command.blood` (P2.T2 — `ddbdf53`)
- `blood/packages/gdtools/lint_tests.blood` (P2.T3 — `0bf9e18`)
- `conductor/tracks/20261228-lint-format-caches-and-parallel-workers/verification/phase-2.md` (this report)

## Deviations

- Parallel dispatch uses deterministic bounded fibers (`std.tasks.Tasks.Deterministic` via `std.tasks.for_n_bounded`) with an explicit `Shared<Mutex<u64>>` serializing `gdtoolkit.lint_code`, rather than OS threads. `blood check` rejects `provide { std.tasks.PoolTasks }` inside non-entry functions (`service_wiring: cannot provide layer std.tasks.PoolTasks in a non-entry function without holding its service`), and wiring at `main.blood`/`cli.blood` is outside Phase 2 `Touches`. Ordering, parser serialization, and byte-identical output semantics are preserved; wall-clock parallelism is not achieved (no numeric perf target is specified).
- Default worker cap is fixed at `8` without querying `std.os.cpu_count()` because that API needs `std.os.Libc`, which is not in the Blood `Host` capability set. Matches upstream's `min(8, cpu_count or 1)` whenever CPU count is 8 or greater; on smaller machines the cap is higher than `cpu_count`, with no correctness difference.
- `touch` SHA-256 fallback refreshes the stored `(mtime_ns, size)` via `tool_cache_put` (as upstream does) instead of leaving the stale stat on disk; the stat-only fast hit never rewrites.
- `std.sys.Fs` has no mtime setter, so the touch test stages a stale `mtime_ns` entry with an unchanged `sha256` to exercise the fallback path.

## Notes

- `lintprobe` was built locally (`cd blood && blood build lintprobe.main -o .blood/bin/lintprobe`) before running the oracle `compare-native-linter` command.
- Cache root is `<project_root>/.gd-tools/cache/lint` when a project root resolves; outside a project, `lint_common_cache_root` mirrors upstream `_fallback_cache_root` (common ancestor of discovered paths, falling back to cwd).
- `blood lint` reports only baseline advisory notes; zero warnings or errors remain in touched files.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools`
- Exit code: `0`
- Result: **pass** — independently re-run by the primary agent at `d457ce0` with a clean working tree. `blood check` ok; `blood lint` advisory-only (exit 0); `blood test` `ok listed=0 picked=367 executed=161 passed=367 failed=0 skipped=0 refused=0 cached=206`; `blood build gdtools.main -o .blood/bin/gdtools` ok; `compare-native-linter` 994/994 and `compare-native` 98/98 with zero mismatches. Phase guard confirmed clean tree, no state/secret violations, no files outside `Touches`, evidence present, and `can_squash: true`. Reported deviations are accepted as smallest safe equivalents under the Blood 0.0.19 capability model (deterministic bounded fibers with serialized parser, fixed cap 8, staged stale stat for touch tests); all CLI/parity acceptance criteria pass.
