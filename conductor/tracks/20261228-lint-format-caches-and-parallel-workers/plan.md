# Persistent lint/format caches and parallel workers (RM-28 + RM-29) — Implementation Plan

> **Branch:** `feat/20261228-lint-format-caches-and-parallel-workers`
> **Base:** `main` @ `e632654125644bfff3e25a81fc7005b45b6388d1`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Shared fail-open cache store and invalidation helpers

- **Goal:** A reusable Blood-native versioned per-file cache store under `.gd-tools/cache/{lint,format}/` with canonical path keys, fail-open reads/writes, and shared hashing/stat helpers that both lint and format can call.
- **Depends on:** none
- **Covers:** FR-1, NFR-1, NFR-5, AC-7
- **Touches:** `blood/packages/gdtools/tool_cache.blood`, `blood/packages/gdtools/tool_cache_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools`
- **Status:** pending

- [ ] **P1.T1: Implement shared versioned fail-open cache store** — covers: FR-1
  - [ ] **P1.T1.1:** Canonical resolved-path keys and per-tool `.gd-tools/cache/{lint,format}/` directories
  - [ ] **P1.T1.2:** Versioned payload `get`/`set` with atomic writes; fail open on corrupt, locked, or read-only stores
  - [ ] **P1.T1.3:** Reuse pure-Blood SHA-256, `(mtime_ns, size)` stat fast-hit, and sha256 fallback helpers matching `test_preflight.blood`
- [ ] **P1.T2: Add unit tests for store and invalidation primitives** — covers: FR-1, NFR-1
  - [ ] **P1.T2.1:** Corrupt JSON, wrong schema, missing fields, read-only directory, and lock contention degrade to empty cache
  - [ ] **P1.T2.2:** Path spelling normalization and stat-only fast hit without cache rewrite

<!--
**Result:** verified
**Checkpoint:** <short-sha>
**Evidence:** conductor/tracks/20261228-lint-format-caches-and-parallel-workers/verification/phase-1.md
-->

## Phase 2: Lint persistent cache and parallel workers

- **Goal:** `gdtools lint` reads/writes versioned issue-list cache entries, bypasses cache on `--no-cache`/`--fix`, and dispatches uncached work to up to 8 parallel workers at upstream thresholds with byte-identical ordered output.
- **Depends on:** Phase 1
- **Covers:** FR-2, FR-4, FR-5, FR-6, FR-7, NFR-1, NFR-2, NFR-5, AC-1, AC-2, AC-4, AC-5, AC-6, AC-7
- **Touches:** `blood/packages/gdtools/lint_command.blood`, `blood/packages/gdtools/lint_runner.blood`, `blood/packages/gdtools/lint_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools`
- **Status:** pending

- [ ] **P2.T1: Implement lint issue-list cache and invalidation** — covers: FR-2, FR-4
  - [ ] **P2.T1.1:** Normalized whole-config SHA-256 (set-valued YAML normalized independent of hash seed), tool versions, schema `1`, canonical path, `mtime_ns`, `size`, `sha256`, serialized issues
  - [ ] **P2.T1.2:** Stat fast hit, sha256 fallback on `touch`, rebind hydrated issues to invocation display path, rewrite only on miss
  - [ ] **P2.T1.3:** Bypass reads and writes on `--no-cache`, `lint --fix`, or `lint.cache = false`
- [ ] **P2.T2: Implement threshold-gated parallel lint dispatch** — covers: FR-5, FR-6, FR-7, NFR-5
  - [ ] **P2.T2.1:** CLI `-j/--jobs` over `lint.jobs` over `min(8, cpu_count or 1)`; keep `BadParameter` exit-2 validation
  - [ ] **P2.T2.2:** Resolve cache hits before dispatch; pool only when `jobs > 1`, uncached files `>= 4`, and total uncached bytes `>= 32768`; chunk work and serialize non-thread-safe parser calls
  - [ ] **P2.T2.3:** Aggregate issues, warnings, `--report-format`, human text, and exit codes in deterministic discovery order
- [ ] **P2.T3: Add lint cache and worker unit tests** — covers: FR-2, NFR-1, AC-1, AC-2, AC-6
  - [ ] **P2.T3.1:** Cold/warm/touch/content-change/config-change/schema-change equivalence to `--no-cache`
  - [ ] **P2.T3.2:** `--jobs 1` vs `--jobs 4` byte-identical output; `--fix` and `--no-cache` bypass; fail-open on corrupt store

<!--
**Result:** verified
**Checkpoint:** <short-sha>
**Evidence:** conductor/tracks/20261228-lint-format-caches-and-parallel-workers/verification/phase-2.md
-->

## Phase 3: Format persistent cache and parallel workers

- **Goal:** `gdtools format` reads/writes clean-only versioned cache entries, bypasses on `--no-cache`/`format.cache = false`, and dispatches uncached work to up to 8 parallel workers at upstream thresholds with byte-identical ordered output.
- **Depends on:** Phase 2
- **Covers:** FR-3, FR-4, FR-5, FR-6, FR-7, NFR-1, NFR-2, NFR-5, AC-3, AC-4, AC-5, AC-6, AC-7
- **Touches:** `blood/packages/gdtools/format_command.blood`, `blood/packages/gdtools/format_runner.blood`, `blood/packages/gdtools/format_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools`
- **Status:** pending

- [ ] **P3.T1: Implement format clean-only cache and invalidation** — covers: FR-3, FR-4
  - [ ] **P3.T1.1:** Schema `1`, tool versions, `max_line_length`, canonical path, `mtime_ns`, `size`, `sha256`, `clean: true`
  - [ ] **P3.T1.2:** Stat fast hit, sha256 fallback on `touch`, invalidation on `max_line_length`/tool-version/content change; never cache dirty, `--diff`, or erroring files
  - [ ] **P3.T1.3:** Bypass cache on `--no-cache` or `format.cache = false`
- [ ] **P3.T2: Implement threshold-gated parallel format dispatch** — covers: FR-5, FR-6, FR-7, NFR-5
  - [ ] **P3.T2.1:** CLI `-j/--jobs` over `format.jobs` over `min(8, cpu_count or 1)`; keep `BadParameter` exit-2 validation
  - [ ] **P3.T2.2:** Resolve cache hits before dispatch; pool only when `jobs > 1`, uncached files `>= 4`, and total uncached bytes `>= 32768`; serialize non-thread-safe parser calls
  - [ ] **P3.T2.3:** Aggregate formatted bytes, `--check`/`--diff` output, warnings, and exit codes in deterministic discovery order
- [ ] **P3.T3: Add format cache and worker unit tests** — covers: FR-3, NFR-1, AC-3, AC-6
  - [ ] **P3.T3.1:** Cold/warm/touch/content-change/`max_line_length`-change equivalence to `--no-cache`
  - [ ] **P3.T3.2:** `--jobs 1` vs `--jobs 4` byte-identical output; dirty and erroring files never cached; fail-open on corrupt store

<!--
**Result:** verified
**Checkpoint:** <short-sha>
**Evidence:** conductor/tracks/20261228-lint-format-caches-and-parallel-workers/verification/phase-3.md
-->

## Phase 4: Additive oracle vectors, clean parity, docs, and integrated verification

- **Goal:** Full contract and additive cache/worker verification passes across all comparators, `clean --cache` parity holds, and documentation no longer claims lint/format caching or workers are unimplemented.
- **Depends on:** Phase 3
- **Covers:** FR-1, FR-8, FR-9, NFR-2, NFR-3, NFR-4, AC-7, AC-8, AC-9
- **Touches:** `blood/packages/gdtools/clean.blood`, `blood/packages/gdtools/cli_tests.blood`, `compat/fixtures/lint_format_cache/`, `compat/goldens/lint_format_cache/`, `compat/tests/test_lint_format_cache_vectors.py`, `docs/cli-contract.md`, `docs/native-linter.md`, `docs/native-formatter.md`, `conductor/tracks/20261228-lint-format-caches-and-parallel-workers/verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`
- **Status:** pending

- [ ] **P4.T1: Verify clean cache parity and additive vectors** — covers: FR-1, FR-8, AC-7, AC-8
  - [ ] **P4.T1.1:** `clean --cache`/`--all` inventory and removal of `.gd-tools/cache` (`tool_cache`) unchanged
  - [ ] **P4.T1.2:** Additive opt-in vectors for cold, warm, `touch`, content/config/`max_line_length` change, `--no-cache`, `--fix`, `--jobs 1/4`, `clean --cache`, corrupt/read-only store
  - [ ] **P4.T1.3:** Keep `compat/src/gdtools_oracle/*` and `gd-tools/` untouched; preserve frozen baseline inputs
- [ ] **P4.T2: Sync docs and record integrated evidence** — covers: FR-9, NFR-2..4, AC-8, AC-9
  - [ ] **P4.T2.1:** Remove RM-28/RM-29 serial/no-cache divergences from `docs/cli-contract.md`, `docs/native-linter.md`, `docs/native-formatter.md`; document cache layout, invalidation, worker thresholds, and fail-open behavior
  - [ ] **P4.T2.2:** Record full verification output in `verification/integrated.md` and confirm touch boundary excludes RM-9b files

<!--
**Result:** verified
**Checkpoint:** <short-sha>
**Evidence:** conductor/tracks/20261228-lint-format-caches-and-parallel-workers/verification/integrated.md
-->
