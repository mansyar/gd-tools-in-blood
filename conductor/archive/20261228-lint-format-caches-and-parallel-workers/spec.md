# Specification: Persistent lint/format caches and parallel workers (RM-28 + RM-29)

## Overview

Add persistent, versioned per-file result caches and parallel worker execution to the native `gdtools lint` and `gdtools format` commands, retiring the two documented optimization divergences (RM-28 and RM-29) so cache-enabled and `--jobs` invocations behave like the upstream Python CLI while preserving the project's exact JSON envelopes and deterministic output order.

## Problem / Motivation

`lint` and `format` already parse, validate, and honor `-j/--jobs`, `--no-cache`, `lint.jobs`, `lint.cache`, `format.jobs`, and `format.cache`, but execution is strictly serial and no cache is ever read or written. Every invocation re-parses every file in deterministic discovery order. `docs/cli-contract.md`, `docs/native-linter.md`, and `docs/native-formatter.md` explicitly document this as optimization debt (F8 / RM-28 / RM-29), and `clean --cache` / `clean --all` already inventory `.gd-tools/cache` (`tool_cache`) in anticipation of the store. Per `conductor/product.md`, numeric performance targets are deferred: correctness parity and no severe regression on the snapshot corpus are the gates, so caching and workers must never change observable results.

## Goals & Success Metrics

1. Both `lint` and `format` read and write a persistent per-file cache under `.gd-tools/cache/{lint,format}/` with exact upstream invalidation and fail-open error handling.
2. Both commands dispatch uncached work to up to 8 parallel workers using upstream's batch-size thresholds, while producing byte-identical deterministic JSON envelopes, human text, `--diff`, `--check`, `--report-format`, and exit codes relative to serial execution and the upstream oracle.
3. Caching and worker scheduling are pure optimizations: cache corruption, lock contention, read-only directories, or worker failure never changes a successful command's outcome beyond what upstream would produce.

## Scope

**In scope:**
- Shared Blood cache store helper with per-tool directories and versioned payloads.
- Lint issue-list cache and format clean-only cache with exact upstream invalidation keys.
- Upstream `--jobs`/`-j` and `lint.jobs`/`format.jobs` resolution, `--no-cache`, `lint.cache`/`format.cache`, `lint --fix` cache bypass, and `--jobs` cap/threshold dispatch.
- Deterministic aggregation of worker results in discovery order.
- `clean --cache` / `--all` interaction and inventory parity.
- Additive oracle vectors/tests and doc sync retiring the RM-28/RM-29 divergences.

**Out of scope:**
- RM-9b test-runner selection/ordering/snapshot/artifact work (`test_*.blood`, `compat/fixtures/test_runner/`, `compat/goldens/test_runner/`, `compat/tests/test_test_runner_*.py`) — being implemented in parallel on another branch.
- RM-10 coverage, RM-11 watch/check, RM-13 release sweep, RM-14 migrate, RM-15 completion polish, RM-16/17/18 platform and installer work.
- RM-19/RM-20/RM-21 small parity bugs, root `--help` omission (F8), ANSI styling, standalone `gdlint`/`gdformat` binaries.
- Numeric performance benchmarks or speed targets (deferred per `conductor/product.md`).
- Any edits to `gd-tools/`, `compat/src/gdtools_oracle/*`, or pinned addon `.gd` files.

## Functional Requirements

- **FR-1** Shared cache store: implement a Blood-native versioned per-file cache store under `.gd-tools/cache/lint/` and `.gd-tools/cache/format/` with canonical resolved-path keys and fail-open `get`/`set` semantics (corrupt, locked, or unwritable stores behave as an empty cache and never fail the command). Cache-file creation and internal layout may differ from upstream SQLite, but `clean --cache` and `clean --all` must continue to inventory and remove `.gd-tools/cache` (`tool_cache`) with unchanged payloads.
- **FR-2** Lint cache payload: schema version `1`, tool versions (`gd_tools_version`, `gdtoolkit_version`), normalized whole-config SHA-256 `config_hash`, canonical `path`, `mtime_ns`, `size`, `sha256`, and serialized `issues`. Invalidate on any schema/version/config/path mismatch; fast-hit on `(mtime_ns, size)` equality without rewriting; on stat mismatch compare `sha256` content hash so a `touch` still hits without rewriting; on miss re-lint and atomically cache all issues (rebound to the current invocation's path spelling).
- **FR-3** Format cache payload: schema version `1`, tool versions, `max_line_length`, canonical `path`, `mtime_ns`, `size`, `sha256`, and `clean: true`. Cache only clean verdicts; invalidate on schema/version/`max_line_length`/path mismatch; fast-hit on `(mtime_ns, size)` equality; on stat mismatch compare `sha256`; never cache a file that needs formatting, is `--diff`/`--check` failing, or has a syntax/safety error.
- **FR-4** Bypass rules: `--no-cache` skips all reads and writes for the command; `lint --fix` also disables caching so the linter always sees current file contents. Config `lint.cache = false` / `format.cache = false` disables cached reads (matching upstream); explicit `--no-cache` takes precedence.
- **FR-5** Worker count resolution: `-j/--jobs INTEGER >= 1` overrides `lint.jobs` / `format.jobs`; default is `min(8, cpu_count or 1)`; invalid values keep the existing `BadParameter` exit-2 contract. `lint.cache`, `format.cache`, `lint.jobs`, and `format.jobs` remain validated with `extra="forbid"`.
- **FR-6** Parallel dispatch: resolve cache hits before dispatching work; dispatch remaining uncached files to up to `jobs` workers only when `jobs > 1`, uncached file count `>= 4`, and total uncached source bytes `>= 32768` (upstream `_PROCESS_POOL_MIN_FILES` / `_PROCESS_POOL_MIN_TOTAL_BYTES`); otherwise process serially. Chunk work so worker startup is amortized, serialize parser calls if the parser is not thread-safe, and aggregate results in deterministic discovery order.
- **FR-7** Output and exit-code invariance: cache hits, serial execution, and parallel execution must produce identical JSON envelopes, human text, `--diff`, `--check`, `--report-format`, issue ordering, warning lines, and exit codes for the same file set and state. Only cache-file creation may differ between native and upstream.
- **FR-8** Additive oracle vectors and tests: add opt-in additive vectors for cold run, warm hit, `touch` (stat mismatch, same content), content change, config/`gdlintrc` change, `max_line_length` change, `--no-cache`, `lint --fix`, `--jobs 1` vs `--jobs 4`, `clean --cache`, and fail-open corrupt/read-only store; verify with `compare-native-linter`, `compare-native-formatter`, `compare-native`, and the project unit suite without modifying the frozen 20 baseline vector inputs or oracle source.
- **FR-9** Documentation sync: update `docs/cli-contract.md`, `docs/native-linter.md`, and `docs/native-formatter.md` to remove the RM-28/RM-29 serial/no-cache divergences and describe cache layout, invalidation, worker thresholds, and `--jobs` behavior.

## Non-Functional Requirements

- **NFR-1** Fail-open purity: cache reads/writes and worker pool creation degrade gracefully to serial uncached execution on any I/O, lock, or corrupt-payload error; no new failure exit codes or stderr noise.
- **NFR-2** Verification layers: static (`cd blood && blood check && blood lint`), unit (`cd blood && blood test`), build (`cd blood && blood build gdtools.main -o .blood/bin/gdtools`), and contract comparators (`compare-native-linter`, `compare-native-formatter`, `compare-native`, `verify`, `manifest --check`, plus additive vectors) must pass; pinned addon `.gd` assets remain byte-exact (`addon-assets --check`).
- **NFR-3** Touch boundary: only `blood/packages/gdtools/*cache*.blood`, `lint_*.blood`, `format_*.blood`, `clean.blood`, `cli.blood`, `cli_tests.blood`, `discovery_tests.blood`, `compat/goldens/` (non-test_runner), `compat/tests/` (non-test_test_runner_*), and the three docs plus Conductor state. No edits to `gd-tools/`, `compat/src/gdtools_oracle/*`, pinned addon `.gd`, or RM-9b's in-flight files.
- **NFR-4** No regressions: all existing comparator baselines, CLI contract vectors, goldens, and live Godot 4.8 compat tests remain green; no numeric performance target is asserted.
- **NFR-5** Determinism: worker dispatch may vary in timing but never in output byte content or issue ordering; repeated runs on unchanged inputs are byte-identical.

## Acceptance Criteria

- **AC-1** (FR-1, FR-2) A cold `lint` run populates `.gd-tools/cache/lint/`; a warm run with unchanged `(mtime_ns, size)` returns the same JSON envelope without rewriting the entry; a `touch` with unchanged content still hits via `sha256`.
- **AC-2** (FR-2) Changing file content, `gdlintrc` config, or cache schema/tool versions invalidates lint entries and produces fresh issues with the same output as a `--no-cache` run.
- **AC-3** (FR-3) A clean `format` run populates `.gd-tools/cache/format/` with `clean: true`; unchanged, touched, and invalidated files behave as in AC-1/AC-2 keyed by `max_line_length` and tool versions; dirty or erroring files are never cached as clean.
- **AC-4** (FR-4) `--no-cache` bypasses cache reads and writes for both commands; `lint --fix` bypasses lint cache; config `lint.cache`/`format.cache` false disables caching while invalid values keep exit-2 validation.
- **AC-5** (FR-5) `-j/--jobs` and `lint.jobs`/`format.jobs` resolve with CLI precedence, default `min(8, cpu_count or 1)`, and invalid values exit 2 with unchanged messages.
- **AC-6** (FR-6, NFR-5) With `jobs > 1`, `>= 4` uncached files and `>= 32 KiB`, work is dispatched to workers; below either threshold execution stays serial; both paths produce byte-identical ordered results.
- **AC-7** (FR-7, NFR-1) Corrupt, locked, or read-only cache stores and worker failures fail open to uncached serial execution with unchanged envelopes and exit codes; `clean --cache` and `clean --all` inventory/remove `.gd-tools/cache` as before.
- **AC-8** (FR-8, NFR-2, NFR-4) All static, unit, build, comparator (`compare-native-linter`, `compare-native-formatter`, `compare-native`, `verify`, `manifest --check`), additive vector, and `addon-assets --check` checks pass; `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` is clean.
- **AC-9** (FR-9, NFR-3) Docs no longer claim caching/workers are unimplemented; touch boundary respected with no RM-9b or upstream edits.

## Edge Cases

- Cache entry with malformed JSON, wrong schema, missing/mistyped fields, or non-list issues → treated as a miss and overwritten on success.
- Relative vs absolute or `..` path spellings for the same file → canonical resolved path key; cached issues rebound to the invocation's display path.
- `touch` changing only `mtime_ns` while `size` and content stay identical → sha256 fallback hit without cache rewrite.
- File removed between discovery and cache lookup/read → existing I/O warning behavior preserved.
- `lint --fix` → warning line preserved, cache bypassed even if `lint.cache` is true.
- `format --check` / `--diff` with cached clean files → clean verdict still valid; no diff emitted; dirty files must be re-formatted/checked from source.
- `gdlintrc` set-valued YAML options → normalized config hash independent of hash seed and insertion order.
- Concurrent `lint` and `format` invocations → separate per-tool directories and atomic writes; no cross-tool corruption.
- Empty file set or single file → no worker pool; serial path unchanged.
- `--jobs` larger than file count → capped dispatch; no empty workers or output reordering.

## Dependencies

- `20261224-native-linter` (complete, merged)
- `20261226-native-formatter` (complete, merged)
- Upstream Python oracle (read-only snapshot): `gd-tools/src/gd_tools/{tool_cache_store,lint_runner,format_runner}.py`, `gd-tools/src/gd_tools/commands/{lint,format}.py`
- Independent of in-flight `20261228-test-runner-selection-ordering-artifacts` (RM-9b); disjoint `Touches` required.

## Open Questions & Assumptions

- **A-1** Blood's available concurrency primitives determine whether workers are subprocesses or Blood-native isolated tasks; observable behavior must still match upstream thresholds (`jobs > 1`, `>= 4` files, `>= 32 KiB`), `jobs` cap, and deterministic aggregation.
- **A-2** Internal cache storage (SQLite via `pkg/bsqlite` vs JSON/stat-index files) is a free implementation choice; cache-file creation may differ from upstream as already documented in `docs/cli-contract.md`, while invalidation semantics and public CLI behavior must match.
- **A-3** No numeric performance target or benchmark gate; per `conductor/product.md`, correctness parity is primary.

## References

- `conductor/roadmap.md` (RM-28, RM-29)
- `conductor/product.md` (Open Questions & Assumptions)
- `docs/cli-contract.md`, `docs/native-linter.md`, `docs/native-formatter.md`
- `gd-tools/src/gd_tools/{tool_cache_store,lint_runner,format_runner}.py`
- `gd-tools/src/gd_tools/commands/{lint,format}.py`
- `blood/packages/gdtools/{lint_command,lint_runner,format_command,format_runner,clean,cli,test_preflight}.blood`
- `compat/goldens/`, `compat/tests/`, `compat/src/gdtools_oracle/cli.py`
