# Phase 1 Verification — Shared Fail-Open Cache Store

- Track: `20261228-lint-format-caches-and-parallel-workers`
- Phase: `P1 — Shared fail-open cache store and invalidation helpers`
- Date: 2026-12-28
- Branch: `feat/20261228-lint-format-caches-and-parallel-workers`
- Base commit: `82488a1`
- Head commit (code): `7ce0c12`
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood check | `(cd blood && blood check)` | 0 | `ok: check` |
| Blood lint | `blood lint` (inside full verification chain) | 0 | Advisory-only `needless_clone`/`swappable_str_params` notes (existing baseline plus test-fixture clones); zero errors; `tool_cache.blood` clean |
| Blood test | `blood test` (inside full verification chain) | 0 | `ok listed=0 picked=363 executed=158 passed=363 failed=0 skipped=0 refused=0 cached=205` (356 baseline + 7 new) |
| Blood build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Oracle verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `{"checked": 482, "mismatches": [], "status": "ok"}` |
| Native compare | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "mismatches": [], "status": "ok"}` |
| Full phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | All layers passed with no mismatches |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-1 | Blood-native versioned per-file cache store under `.gd-tools/cache/{lint,format}/` with canonical resolved-path keys and fail-open `get`/`set` | `tool_cache.blood`: `TOOL_CACHE_SCHEMA_VERSION = 1`, `ToolCacheEntry` (`@derive(std.Json)`), `tool_cache_dir`, `tool_cache_canonical_key` (`std.path.resolve`), `tool_cache_get`, `tool_cache_set`; `tool_cache_tests.blood` covers both tool dirs | verified |
| NFR-1 | Fail-open purity on I/O, lock, or corrupt payload: degrade to empty cache with no stderr noise or new exit codes | `tool_cache_get` returns `.None`, `tool_cache_set`/`tool_cache_put` return `false` on any `std.sys.IoError`, `std.Malformed`, `std.json.Bad`; non-blocking `std.os.FlockMode.ExclusiveNonBlocking`; tests for corrupt JSON, wrong schema, missing/mistyped fields, blocked cache dir, and lock contention | verified |
| NFR-5 | Determinism: cache lookup/read has no timing-dependent output; pure stat/SHA-256 decisions | `tool_cache_lookup` stat `(mtime_ns, size)` fast-hit then `cache_hash_file` SHA-256 fallback; no rewrite on hit; deterministic `<sha256(canonical_key)>.json` filenames; full oracle `verify` and `compare-native` report zero mismatches | verified |
| AC-7 | Corrupt, locked, or read-only cache stores fail open with unchanged envelopes/exit codes; `clean --cache`/`clean --all` inventory/removal of `.gd-tools/cache` unchanged | Fail-open tests above plus untouched `clean.blood` (`tool_cache` target at `.gd-tools/cache`); full verification chain including oracle parity passes | verified |
| P1.T1 | Canonical keys, per-tool dirs, versioned atomic `get`/`set`, shared SHA-256/stat helpers | `tool_cache_key`, `tool_cache_dir`, `tool_cache_entry_path`, direct `std.sys.Fs.with_lock` calls in `tool_cache_get`/`tool_cache_set`, `cache_write_text` (atomic), reuse of `cache_sha256`, `cache_hash_text`, `cache_hash_file`, `cache_stat_signature` from `test_preflight.blood`; `tool_cache_encode`/`tool_cache_decode` for typed payloads | verified |
| P1.T2 | Unit tests for failure modes and path/stat invalidation | 7 `test` blocks in `tool_cache_tests.blood`: corrupt/wrong-schema/missing-fields, unwritable dir, lock contention, path-spelling canonicalization, touch SHA-256 hit without rewrite + refresh, changed bytes invalidation, tool dir isolation | verified |

## Evidence Paths

- `blood/packages/gdtools/tool_cache.blood` (P1.T1 — `d4035b8`)
- `blood/packages/gdtools/tool_cache_tests.blood` (P1.T2 — `7ce0c12`)
- `conductor/tracks/20261228-lint-format-caches-and-parallel-workers/verification/phase-1.md` (this report)

## Deviations

- Internal cache layout uses JSON entries `<sha256(canonical_key)>.json` plus a `.lock` file under `.gd-tools/cache/{lint,format}/` rather than upstream SQLite `cache.sqlite3`, per spec A-2 (layout is a free implementation choice). Invalidation semantics, fail-open behavior, and `clean.blood`'s `tool_cache` target at `.gd-tools/cache` are preserved unchanged.
- `std.path.resolve` requires existing intermediate path components (unlike Python `Path.resolve(strict=False)`), so path-spelling tests create the traversed `sub` directory.

## Notes

- Tests stage the read-only/unwritable condition by placing a regular file where the cache directory belongs (permissions alone do not fail under root).
- `tool_cache_lookup` returns `ToolCacheLookup.Hit { entry, fast }`: `fast = true` for stat-only hits (no rewrite), `fast = false` for SHA-256 fallback after a stat change; Phase 2/3 callers can refresh stored stat via `tool_cache_put` on `fast = false`.
- `blood lint` reports advisory `needless_clone` notes on test-fixture `.clone()` calls; these are non-fatal and match the existing workspace baseline.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools`
- Exit code: `0`
- Result: **pass** — independently re-run by the primary agent on branch `feat/20261228-lint-format-caches-and-parallel-workers` at `7c80727` with a clean working tree. `blood check` ok; `blood lint` advisory-only (exit 0); `blood test` `ok listed=0 picked=363 executed=158 passed=363 failed=0 skipped=0 refused=0 cached=205`; `blood build gdtools.main -o .blood/bin/gdtools` ok; oracle `verify` 482/482 and `compare-native` 98/98 with zero mismatches. Phase guard confirmed clean tree, no state/secret violations, no files outside `Touches`, evidence present, and `can_squash: true`.
