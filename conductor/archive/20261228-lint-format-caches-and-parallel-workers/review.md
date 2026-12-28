# Review: Implement persistent lint/format caches and parallel workers (RM-28 + RM-29)

- **Track:** `20261228-lint-format-caches-and-parallel-workers`
- **Type:** `feature`
- **Branch:** `feat/20261228-lint-format-caches-and-parallel-workers`
- **Range:** `e632654125644bfff3e25a81fc7005b45b6388d1..79c96bf`
- **Date:** 2026-12-28
- **Verdict:** `PASS`

## Summary

The full 4-phase implementation is ready: shared fail-open versioned cache store, persistent lint and clean-only format caches with stat fast-hit + SHA-256 fallback, threshold-gated deterministic bounded-fiber dispatch, additive oracle vectors with pinned goldens, and synced user docs. The read-only reviewer audited each phase checkpoint diff (`82488a1..b6d38a2`, `35a4fd9..005de2c`, `2ee6c07..c3fcefe`, `92a0ae2..acc576d`), merged duplicates, then inspected the integration diff `e632654..HEAD` for cross-phase interactions. All FR/NFR/AC requirements are covered and every configured check passes with zero mismatches; only two Low documentation inaccuracies were found (F1, F2), both objective and mechanically fixable.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `cd blood && blood test` | pass | 374 passed, 0 failed, 207 cached (18 new track tests); `verification/integrated.md` |
| coverage | `echo 'coverage gate disabled until Blood tooling exists'` | pass | coverage gate 0 |
| lint | `cd blood && blood lint` | pass | exit 0; advisory-only baseline notes, zero warnings in touched files |
| typecheck | `cd blood && blood check` | pass | `ok: check` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | plus `gdscriptprobe`, `lintprobe`, `formatprobe` |
| corpus | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass | 487 files ok |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify` | pass | 482 checked, 0 mismatches |
| CLI compare | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | pass | 98 checked, 0 mismatches |
| parser compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | pass | 499 checked, 0 mismatches |
| linter compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | pass | 994 checked, 0 mismatches |
| formatter compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | pass | 490 checked, 0 mismatches |
| test-runner compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | pass | 20 checked, 0 mismatches |
| lifecycle compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | pass | 37 checked, 0 mismatches |
| addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | pass | status ok, 0 errors |
| vector harness | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass | 160 tests OK (skipped=17), including 4 additive tests over 18 scenarios/18 pinned goldens |
| touch boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` | pass | upstream snapshot and oracle source untouched |

Configured checks were freshness-reused from integrated commit `7d32f0c` (`git diff --name-only 7d32f0c..HEAD -- . ':!conductor'` empty).

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1, P4.T1 | `tool_cache_tests.blood`, `cli_tests.blood`, `test_lint_format_cache_vectors.py`, `verification/integrated.md` | covered |
| FR-2 | P2.T1, P2.T3 | `lint_tests.blood`, `test_lint_format_cache_vectors.py`, `compat/goldens/lint_format_cache/` | covered |
| FR-3 | P3.T1, P3.T3 | `format_tests.blood`, `test_lint_format_cache_vectors.py`, `compat/goldens/lint_format_cache/` | covered |
| FR-4 | P2.T1, P3.T1, P2.T3, P3.T3 | `lint_tests.blood`, `format_tests.blood`, bypass vectors `lint-no-cache`, `lint-fix-bypass`, `format-no-cache`, `config-cache-false` | covered |
| FR-5 | P2.T2, P3.T2, P2.T3, P3.T3 | `lint_tests.blood`, `format_tests.blood`, `compare-native*` | covered |
| FR-6 | P2.T2, P3.T2, P2.T3, P3.T3 | `lint_tests.blood`, `format_tests.blood`, `*-jobs-1-4` vectors | covered |
| FR-7 | P2.T2, P3.T2, P2.T3, P3.T3, P4.T1 | `compare-native`, `compare-native-linter`, `compare-native-formatter`, `test_lint_format_cache_vectors.py` | covered |
| FR-8 | P4.T1 | `test_lint_format_cache_vectors.py`, `vectors.json`, 18 pinned goldens, touch boundary check | covered |
| FR-9 | P4.T2 | `docs/cli-contract.md`, `docs/native-linter.md`, `docs/native-formatter.md`, `verification/phase-4.md` | covered (Low F1, F2) |
| NFR-1 | P1.T1, P1.T2, P2.T1, P3.T1, P2.T3, P3.T3 | `tool_cache_tests.blood`, `lint_tests.blood`, `format_tests.blood`, `corrupt-cache`, `readonly-cache` vectors | covered |
| NFR-2 | P2.T2, P3.T2, P4.T2 | `verification/integrated.md` check table | covered |
| NFR-3 | P4.T2 | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`, `git diff --name-only e632654..HEAD` | covered |
| NFR-4 | P4.T1, P4.T2 | `blood test`, `verify`, `manifest --check`, `addon-assets --check`, all six `compare-native*` suites | covered |
| NFR-5 | P2.T2, P3.T2, P2.T3, P3.T3 | `lint_tests.blood`, `format_tests.blood`, `*-jobs-1-4` vectors | covered |
| AC-1 | P2.T1, P2.T3, P4.T1 | `lint_tests.blood`, `lint-cold-warm.json`, `lint-touch.json` | covered |
| AC-2 | P2.T1, P2.T3, P4.T1 | `lint_tests.blood`, `lint-content-change.json`, `lint-config-change.json` | covered |
| AC-3 | P3.T1, P3.T3, P4.T1 | `format_tests.blood`, `format-cold-warm.json`, `format-touch.json`, `format-content-change.json`, `format-max-line-length-change.json` | covered |
| AC-4 | P2.T1, P3.T1, P2.T3, P3.T3, P4.T1 | `lint_tests.blood`, `format_tests.blood`, bypass vectors | covered |
| AC-5 | P2.T2, P3.T2, P2.T3, P3.T3 | `lint_tests.blood`, `format_tests.blood`, exit-2 job parser tests | covered |
| AC-6 | P2.T2, P3.T2, P2.T3, P3.T3, P4.T1 | jobs 1 vs 4 byte-identical unit tests, `*-jobs-1-4` vectors, fixture size assertion | covered |
| AC-7 | P1.T1, P1.T2, P2.T1, P3.T1, P4.T1 | `tool_cache_tests.blood`, `cli_tests.blood`, `corrupt-cache`, `readonly-cache`, `clean-cache`, `clean-all` vectors | covered |
| AC-8 | P4.T1, P4.T2 | `verification/integrated.md`, all configured checks pass | covered |
| AC-9 | P4.T2 | touch-boundary git checks, three docs diff | covered (Low F1, F2) |

## Findings

### Critical

- <none>

### High

- <none>

### Medium

- <none>

### Low

- **F1 — Formatter cache doc misstates persisted payload**
  - **File:** `docs/native-formatter.md:139-147`
  - **What:** Stated each cache entry binds "the formatted result" and a SHA-256 fallback hit "refreshes the stored stat/digest/payload", and called the identity component "format mode". Native format entries store only `{"clean":true}` (`FormatCachePayload` in `format_runner.blood`), never formatted text, per FR-3/AC-3.
  - **Why:** Documentation contradicts clean-only caching semantics.
  - **Fix:** Use `"format"` tool tag, `clean: true` verdict, and "refreshes the stored stat/digest".
  - **Requirement:** FR-3, FR-9
  - **Test gap:** none
- **F2 — Worker cap wording claims a hard cap on explicit `-j/--jobs`**
  - **File:** `docs/cli-contract.md:61-68,198,202`, `docs/native-linter.md:192,214`, `docs/native-formatter.md:51,60,152`
  - **What:** Changed lines said `-j/--jobs` and `lint.jobs`/`format.jobs` "caps the worker count at 8" / "capped at 8". `lint_effective_jobs` and `format_effective_jobs` return an explicit `-j` value unbounded; `workers = min(jobs, work.len())` matches upstream. Only the default is capped at 8.
  - **Why:** Documentation claims a hard worker cap that does not exist for explicit values above 8.
  - **Fix:** Reword to state the default is capped at 8 and an explicit `-j/--jobs` value may dispatch up to the uncached file count.
  - **Requirement:** FR-5, FR-9
  - **Test gap:** none

## Overrides

- <none>

## Plan compliance

All 4 planned phases and all 36 checked tasks (including subtasks) are marked `[x]`/`verified` with matching checkpoints and evidence (`b6d38a2`, `005de2c`, `c3fcefe`, `acc576d`). No task was marked complete without verification.

## Out of scope

- <none>

## Debt

- <none>

## Doc sync

`none` — review fixes F1/F2 corrected wording in `docs/cli-contract.md`, `docs/native-linter.md`, and `docs/native-formatter.md` (committed in `0e655ea`, evidence `verification/phase-R1.md`); no additional changes to `spec.md`, `tech-stack.md`, `product.md`, or `product-guidelines.md` were needed.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 0 | 2 | 2 (F1, F2) — final verdict PASS |
