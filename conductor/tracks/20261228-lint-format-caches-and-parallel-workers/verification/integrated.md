# Integrated Verification — 20261228-lint-format-caches-and-parallel-workers

- Track: `20261228-lint-format-caches-and-parallel-workers` — Implement persistent lint/format caches and parallel workers (RM-28 + RM-29)
- Branch: `feat/20261228-lint-format-caches-and-parallel-workers`
- Final code checkpoint: `acc576d` (Phase 4 squash: `2dc2b2c`, `adee328`, `5cb232c`)
- Date: 2026-12-28
- Result: **pass**

## Freshness Reuse

`git diff --name-only acc576d..HEAD -- . ':!conductor'` is empty; no non-`conductor/` file changed since the final phase checkpoint. All configured verification layers were executed by the primary agent at `acc576d` in the Phase 4 `## Primary verification` run (source: `conductor/tracks/20261228-lint-format-caches-and-parallel-workers/verification/phase-4.md`). No remaining configured verification layers need to be run.

## Layers and Results

| Layer | Command | Exit | Summary / Source |
| --- | --- | --- | --- |
| Static check | `cd blood && blood check` | 0 | `ok: check` — reused from `phase-4.md`, `acc576d` |
| Static lint | `cd blood && blood lint` | 0 | Advisory-only baseline notes; zero warnings in touched files — reused from `phase-4.md`, `acc576d` |
| Unit tests | `cd blood && blood test` | 0 | `ok listed=0 picked=374 executed=167 passed=374 failed=0 skipped=0 refused=0 cached=207` (356 baseline + 18 new track tests) — reused from `phase-4.md`, `acc576d` |
| Builds | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` (plus `gdscriptprobe`, `lintprobe`, `formatprobe`) | 0 | All binaries built — reused from `phase-4.md`, `acc576d` |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `"status": "ok"`, `total: 487` |
| Contract verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482`, `mismatches: []` |
| CLI native compare | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []` |
| Parser compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499`, `mismatches: []` |
| Linter compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 994`, `mismatches: []` |
| Formatter compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490`, `mismatches: []` |
| Test runner compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 20`, `mismatches: []` |
| Lifecycle compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked: 37`, `mismatches: []` |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `"status": "ok"`, `errors: []` |
| Additive contract vectors | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 160 tests in 586.649s`, `OK (skipped=17)`, including 4 additive tests over 18 scenarios/18 pinned oracle goldens |
| Touch boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` | 0 | Upstream snapshot and oracle source untouched |

Exact Phase 4 verification chain (exit 0 at `acc576d`):

```sh
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle
```

## Phase Summaries

- Phase 1 (`b6d38a2`): shared fail-open versioned cache store under `.gd-tools/cache/{lint,format}/`, canonical path keys, stat fast-hit + SHA-256 fallback helpers; `verification/phase-1.md`.
- Phase 2 (`005de2c`): `lint` versioned issue-list cache, `--no-cache`/`lint --fix`/`lint.cache=false` bypass, `-j/--jobs` threshold-gated deterministic bounded-fiber dispatch; `verification/phase-2.md`.
- Phase 3 (`c3fcefe`): clean-only `format` cache, `max_line_length`/version/content invalidation, `--no-cache`/`format.cache=false` bypass, threshold-gated deterministic bounded-fiber dispatch; `verification/phase-3.md`.
- Phase 4 (`acc576d`): `clean --cache`/`--all` parity preserved, 18 additive opt-in oracle vectors with pinned goldens, RM-28/RM-29 doc divergences removed; `verification/phase-4.md`.

## Accepted Deviations

- Blood 0.0.19 uses JSON entries `<sha256(canonical_key)>.json` plus `.lock` under `.gd-tools/cache/{lint,format}/` instead of upstream SQLite `cache.sqlite3` (spec A-2 permits native-native layout; invalidation and fail-open semantics preserved).
- Deterministic bounded fibers (`std.tasks.Tasks.Deterministic` + `std.tasks.for_n_bounded`) with `Shared<Mutex<u64>>` serializing non-thread-safe `gdtoolkit` parser calls, instead of OS processes/threads (`std.tasks.PoolTasks` cannot be provided in non-entry functions due to `service_wiring`).
- Default worker cap fixed at 8 (`std.os.cpu_count()` requires `std.os.Libc`, absent from the Blood `Host` capability set); matches upstream `min(8, cpu_count or 1)` on hosts with >= 8 CPUs.
- `touch` fallback refreshes stored `(mtime_ns, size)` via `tool_cache_put`; `std.sys.Fs` has no mtime setter so touch unit tests stage a stale `mtime_ns` entry with unchanged `sha256`.
- Additive vector harness normalizes upstream completion-ordered result lists and implementation-specific `clean` freed byte counts (SQLite vs JSON); frozen baseline manifests, oracle sources, and `gd-tools/` are untouched.

## Conclusion

All 4 phases and 36 checked tasks are verified; every configured verification layer passed with zero mismatches. Integrated verification: **PASS**.
