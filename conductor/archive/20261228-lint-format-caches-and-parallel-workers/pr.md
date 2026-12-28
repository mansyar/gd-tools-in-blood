## Summary

Implements persistent, fail-open, versioned per-file caches for `gdtools lint` and `gdtools format` plus threshold-gated parallel workers, closing RM-28 and RM-29. Lint caches serialized issue lists keyed by normalized whole-config hash and tool versions; format caches only `clean: true` verdicts keyed by `max_line_length`. Both use stat `(mtime_ns, size)` fast hits with SHA-256 fallback on touch, bypass on `--no-cache`/`cache = false` (`lint --fix` also bypasses), and dispatch uncached work to up to 8 deterministic bounded fibers with serialized `gdtoolkit` parser calls. Output remains byte-identical to upstream/serial execution; `clean --cache`/`--all` keep removing `.gd-tools/cache`.

## Track

- **ID:** `20261228-lint-format-caches-and-parallel-workers`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261228-lint-format-caches-and-parallel-workers/spec.md`](conductor/archive/20261228-lint-format-caches-and-parallel-workers/spec.md)
- **Plan:** [`conductor/archive/20261228-lint-format-caches-and-parallel-workers/plan.md`](conductor/archive/20261228-lint-format-caches-and-parallel-workers/plan.md)
- **Review:** [`conductor/archive/20261228-lint-format-caches-and-parallel-workers/review.md`](conductor/archive/20261228-lint-format-caches-and-parallel-workers/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Shared fail-open cache store and invalidation helpers | Reusable Blood-native versioned per-file cache store under `.gd-tools/cache/{lint,format}/` | verified | `b6d38a2` | JSON entries `<sha256(canonical_key)>.json` + `.lock` (A-2 native layout), canonical path keys, stat fast-hit + SHA-256 fallback |
| 2: Lint persistent cache and parallel workers | Versioned lint issue-list cache, bypass flags, threshold-gated parallel dispatch | verified | `005de2c` | Deterministic bounded fibers + `Shared<Mutex<u64>>` parser serialization; fixed default cap 8 |
| 3: Format persistent cache and parallel workers | Clean-only versioned format cache, bypass flags, threshold-gated parallel dispatch | verified | `c3fcefe` | Same Blood 0.0.19 fiber/cap accommodations; never caches dirty, `--diff`, or erroring files |
| 4: Additive oracle vectors, clean parity, docs, and integrated verification | Additive opt-in vectors, docs sync, full integrated verification | verified | `acc576d` | 18 scenarios/18 pinned goldens, 4 additive tests, RM-28/RM-29 doc divergences removed |

## Requirements

- [x] `FR-1` — Shared versioned fail-open cache store (test: `blood/packages/gdtools/tool_cache_tests.blood`, `blood/packages/gdtools/cli_tests.blood`)
- [x] `FR-2` — Lint issue-list cache with canonical path, config/tool-version identity, stat + SHA-256 validation (`lint_tests.blood`, `compat/tests/test_lint_format_cache_vectors.py`)
- [x] `FR-3` — Clean-only format cache (`format_tests.blood`, `test_lint_format_cache_vectors.py`)
- [x] `FR-4` — `--no-cache`, `lint.cache = false`, `format.cache = false`, `lint --fix` bypass (unit tests + vectors)
- [x] `FR-5` — `-j/--jobs` over config over default up to 8, `BadParameter` exit 2 (`lint_tests.blood`, `format_tests.blood`)
- [x] `FR-6` — Threshold gate `jobs > 1`, `>= 4` uncached files, `>= 32768` uncached bytes
- [x] `FR-7` — Byte-identical ordered output vs `--no-cache` and upstream (`compare-native*`)
- [x] `FR-8` — Additive opt-in oracle vectors with pinned goldens (`compat/fixtures/lint_format_cache/`, `compat/goldens/lint_format_cache/`, `compat/tests/test_lint_format_cache_vectors.py`)
- [x] `FR-9` — Synced `docs/cli-contract.md`, `docs/native-linter.md`, `docs/native-formatter.md`
- [x] `NFR-1` — Fail-open on corrupt/locked/read-only cache stores
- [x] `NFR-2` — No new external dependency or sidecar
- [x] `NFR-3` — `gd-tools/`, `compat/src/gdtools_oracle/*`, frozen goldens, and pinned addon `.gd` files untouched
- [x] `NFR-4` — Full configured static, unit, corpus, contract, comparator, and addon-assets checks pass
- [x] `NFR-5` — `--jobs 1` vs `--jobs 4` byte-identical output
- [x] `AC-1`..`AC-9` — All acceptance criteria covered; see `review.md` requirements table

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check && blood lint` | pass | `conductor/archive/20261228-lint-format-caches-and-parallel-workers/verification/integrated.md` |
| unit | `cd blood && blood test` | pass (374 passed / 0 failed) | `verification/integrated.md` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | `verification/integrated.md` |
| corpus/contract | `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` | pass (487 files; 482 checked, 0 mismatches) | `verification/integrated.md` |
| comparators | `compare-native`, `compare-native-parser`, `compare-native-linter`, `compare-native-formatter`, `compare-native-test-runner`, `compare-native-lifecycle` | pass (98/499/994/490/20/37, 0 mismatches) | `verification/integrated.md` |
| vectors | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (160 tests OK, skipped=17; 4 additive over 18 scenarios/goldens) | `verification/integrated.md` |
| addon assets / touch boundary | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` and `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` | pass | `verification/integrated.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 1
- **Fixed:** 2 Low findings (F1, F2 — documentation wording inaccuracies)
- **Accepted/deferred:** 0 (see `review.md`)

## Deviations and risks

- Native JSON entries `<sha256(canonical_key)>.json` + `.lock` under `.gd-tools/cache/{lint,format}/` instead of upstream SQLite `cache.sqlite3` (spec A-2 permits native layout; invalidation, fail-open, and `clean --cache` parity preserved).
- Deterministic bounded fibers (`std.tasks.Tasks.Deterministic` + `std.tasks.for_n_bounded`) with `Shared<Mutex<u64>>` serializing non-thread-safe `gdtoolkit` parser calls instead of OS process pools (`PoolTasks` cannot be provided in non-entry functions due to `service_wiring`).
- Default worker cap fixed at 8 (`std.os.cpu_count()` requires `std.os.Libc`, outside Blood `Host` capability set); explicit `-j/--jobs` values remain unbounded up to uncached file count, matching upstream.
- `touch` fallback refreshes stored `(mtime_ns, size)` via `tool_cache_put`; `std.sys.Fs` has no mtime setter so touch tests stage a stale `mtime_ns` with unchanged `sha256`.
- Additive harness normalizes upstream completion-ordered result lists and implementation-specific `clean` freed bytes (SQLite vs JSON); frozen baseline manifests and oracle sources are untouched.

## Follow-ups

- none

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migrations, feature flags, or data changes; cached files under `.gd-tools/cache/` are disposable and removable with `gdtools clean --cache`.
