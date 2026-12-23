# Review: Build Pinned gdtoolkit Compatibility Oracle Harness and Baseline Corpus

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Type:** `feature`
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Range:** `474eeb9469fd2675474a7d95ad0769e9f5920e00..cadca98`
- **Date:** 2026-12-23T14:12:41+07:00
- **Verdict:** `PASS WITH FINDINGS`

## Summary

The pinned oracle environment, corpus manifest, deterministic formatter/parser/linter/coverage goldens, contract CI job, provenance documentation, and scope boundaries match the approved spec and plan on the main paths. No Critical or High findings were identified. Three Medium findings remain: eager pipeline imports mask structured environment failures, manifest validation accepts unexpected entries, and path-prefix normalization lacks path boundaries. Three Low findings cover stale README error-code documentation, an unrecorded subagent allowlist change outside plan Touches, and non-atomic golden writes. All six are localized and will be resolved in Phase R1.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check && blood lint` | pass | `verification/integrated.md` at `eb6a3bd`; reused (only `conductor/` changed since) |
| unit | `cd blood && blood test` | pass (20 passed) | `verification/integrated.md` at `eb6a3bd`; reused |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify` and `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (476 goldens, 53 tests) | Phase 5 primary verification at `3a3d58f`; reused per freshness rule |
| workflow YAML | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` | pass | Phase 5 primary verification at `3a3d58f`; reused |
| scope | `git diff --exit-code main -- gd-tools blood`; `git diff --check` | pass | Phase 5 primary verification at `3a3d58f`; reused |
| freshness | `git diff --name-only eb6a3bd..HEAD -- . ':!conductor'` | pass (empty) | review round 1 |

Note: live GitHub Actions has not run because the repository has no git remote; Windows remains deferred to RM-18. Coverage gate is disabled by project workflow config.

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1 | `compat/bootstrap.sh`; `compat/tests/test_environment.py` | covered |
| FR-2 | P1.T2 | `compat/corpus/manifest.json`; `compat/tests/test_manifest.py` | covered |
| FR-3 | P1.T3, P2.T3, P3.T3, P4.T2 | `compat/tests/test_cli.py`; golden drift tests | covered |
| FR-4 | P2.T1 | `formatter_baselines.py`; `compat/goldens/formatter/**`; `test_goldens.py` | covered |
| FR-5 | P3.T1, P3.T2 | `linter_baselines.py`; `compat/goldens/linter/baseline.json`; `test_linter_baselines.py` | covered |
| FR-6 | P4.T1 | `coverage_baselines.py`; `compat/goldens/coverage/**`; `test_coverage_baselines.py` | covered |
| FR-7 | P2.T2 | `parser_baselines.py`; `compat/goldens/parser/baseline.json`; `test_goldens.py` | covered |
| FR-8 | P1.T3, P2–P4 baselines | `normalization.py`; `test_normalization.py` | partial (F3) |
| FR-9 | P5.T1 | `.github/workflows/ci.yml`; Phase 5 evidence | covered |
| FR-10 | P5.T2, P5.T3 | `compat/README.md`; `compat/NOTICE`; scope audit | covered |
| NFR-1 | P5.T3 | `git diff --exit-code main -- gd-tools blood`; Blood grep audit | covered |
| NFR-2 | P1.T3, P2.T3, P3.T3, P4.T2 | idempotence/cross-root tests; offline verify | covered |
| NFR-3 | P1.T2, P5.T3 | manifest/LICENSE/PROVENANCE/NOTICE; `.gitignore`; scope audit | covered |
| NFR-4 | P1–P5 | 487-file corpus, 476 goldens; bounded evidence | covered |
| NFR-5 | P5.T2, P5.T3 | README/tech-stack/evidence document Linux-only/RM-18 deferral | covered |
| NFR-6 | P1.T1, P1.T3, P5.T3 | `test_environment.py`, CLI error tests, Phase 5 evidence | partial (F1, F2) |
| AC-1 | P1.T1 | `bootstrap.sh`; `test_environment.py` | covered |
| AC-2 | P1.T2 | `test_manifest.py`; `test_cli.py` manifest tests | partial (F2) |
| AC-3 | P1.T3, P2.T3, P3.T3, P4.T2 | `test_cli.py`; `test_goldens.py`; drift tests | covered |
| AC-4 | P2.T1, P2.T3 | `test_goldens.py`; formatter baselines | covered |
| AC-5 | P2.T2, P3.T1–T3 | `test_goldens.py`; `test_linter_baselines.py` | covered |
| AC-6 | P4.T1, P4.T2 | `test_coverage_baselines.py`; coverage goldens | covered |
| AC-7 | P1.T3, P2–P4 | `test_normalization.py`; baseline normalization sections | partial (F3) |
| AC-8 | P5.T1 | workflow YAML parse; Phase 5 evidence | covered |
| AC-9 | P5.T3 | scope audit; `.gitignore`; `NOTICE`; README | covered |

## Findings

### Critical

- none

### High

- none

### Medium

- **F1 — Eager pipeline import masks structured environment failures**
  - **File:** `compat/src/gdtools_oracle/cli.py:9-18`
  - **What:** `cli.py` eagerly imports `pipeline.py`, which transitively imports `gdtoolkit`/`gd_tools`/`lark` through the baseline modules. When an oracle dependency is missing or broken, the CLI raises an unhandled `ModuleNotFoundError` instead of emitting the documented structured JSON `import_failed` error from `check_environment()`.
  - **Why:** Violates NFR-6 and the README/P1.T3.1 failure contract; the structured `import_failed` handling is unreachable for import failures.
  - **Fix:** Lazy-import pipeline/baseline modules inside `_dispatch` or generate/verify functions so `cli.py` and `environment.py` import cleanly without the oracle stack, and add a test that blocks `gdtoolkit`/`gd_tools`/`lark` and asserts nonzero exit + structured `import_failed` JSON without traceback.
  - **Requirement:** NFR-6
  - **Test gap:** Missing test for structured `env --check` failure when oracle imports are unavailable.

- **F2 — Manifest validation accepts unexpected entries**
  - **File:** `compat/src/gdtools_oracle/manifest.py:341-391`
  - **What:** `_validate_manifest_files()` verifies expected files are present and listed files exist with matching hashes, but never rejects listed paths absent from `expected_files` (including paths outside the source root). A tampered manifest with an extra existing-file entry and adjusted counts/totals passes `manifest --check`.
  - **Why:** Weakens AC-2/NFR-6 manifest integrity; added non-corpus paths are never reported as drift.
  - **Fix:** Compare `set(listed) - set(expected_files)`, report a structured drift/invalid error for unexpected entries, reject paths outside the source root, and add tests for extra existing-file and cross-source entries.
  - **Requirement:** AC-2, NFR-6
  - **Test gap:** Missing unexpected-entry and outside-source manifest tests.

- **F3 — Path-prefix normalization over-replaces without path boundaries**
  - **File:** `compat/src/gdtools_oracle/normalization.py:81-94`
  - **What:** `_replace_paths()` uses raw `str.replace` for path variants. A checkout root `/repo` rewrites `/repository` to `<CHECKOUT_ROOT>sitory`.
  - **Why:** Violates FR-8's guarantee that only documented volatile fields are replaced and all other bytes are preserved.
  - **Fix:** Use boundary-aware regex replacement that requires a path separator or non-path character after the candidate (escaped, longest-first), while preserving `/repo`, `/repo/file`, and prefix followed by quote/separator behavior; add regression tests for `/repository`.
  - **Requirement:** FR-8, AC-7
  - **Test gap:** Missing prefix-boundary normalization tests.

### Low

- **F4 — README documents nonexistent manifest error code**
  - **File:** `compat/README.md:50-53`
  - **What:** README lists `unlisted_file`, but `manifest.py` emits `manifest_missing_entry` for files on disk absent from the manifest; `unlisted_file` is never produced.
  - **Why:** Documents a nonexistent CLI contract.
  - **Fix:** Replace `unlisted_file` with `manifest_missing_entry` or regenerate the documented code list from `manifest.py`.
  - **Requirement:** FR-10
  - **Test gap:** none

- **F5 — Subagent allowlist change is outside plan Touches and undocumented**
  - **File:** `.opencode/agents/conductor-phase.md:120-131`
  - **What:** Commit `a68c87d` added broad phase-subagent shell allowlist entries (`bash compat/bootstrap.sh *`, `compat/.venv/bin/python *`, `mkdir ...`, `tar -xzf ... *`) outside every phase's Touches list, with no recorded deviation. `python` and `tar` patterns are broad wildcards.
  - **Why:** Breaks Touches/deviation discipline and broadens phase-subagent execution permissions without plan review.
  - **Fix:** Record an explicit deviation in plan/phase evidence and narrow/remove one-time wildcard entries no longer needed; retain only the minimal permissions required for ongoing oracle verification.
  - **Requirement:** none
  - **Test gap:** none

- **F6 — Golden writes are not actually atomic per file**
  - **File:** `compat/src/gdtools_oracle/goldens.py:72-95`
  - **What:** `write_golden_files()` claims "atomically per file" but calls `path.write_bytes(data)` directly; interruption mid-loop leaves a partially updated golden tree, and pruning then compounds drift.
  - **Why:** Conflicts with the spec edge-case requirement for no partial/misleading golden updates.
  - **Fix:** Write each changed golden to a temporary file in the same directory and `os.replace()` it; prune only after all writes succeed; update docstring and add a failure-injection test asserting existing goldens stay byte-for-byte unchanged.
  - **Requirement:** none (spec edge cases / FR-3)
  - **Test gap:** Missing partial-write failure test.

## Overrides

- none

## Plan compliance

All five planned phases report verified results, checkpoints, and evidence; all 32 checkbox tasks are marked complete and implemented. The only out-of-touches change is `.opencode/agents/conductor-phase.md` at `a68c87d` (finding F5); it will be documented as a deviation and narrowed in Phase R1. Read-only `gd-tools/` and product `blood/` files remain untouched relative to `main`.

## Out of scope

- Native Blood parser/linter/formatter/coverage implementation (later tracks).
- Live GitHub Actions execution (no git remote) and Windows validation (RM-18).

## Debt

- none; all six findings are accepted for Phase R1 resolution.

## Doc sync

`pending` — post-review sync will update README/docs and tech-stack if needed after Phase R1.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 3 | 3 | 0 |
