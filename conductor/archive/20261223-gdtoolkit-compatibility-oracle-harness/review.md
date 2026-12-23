# Review: Build Pinned gdtoolkit Compatibility Oracle Harness and Baseline Corpus

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Type:** `feature`
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Range:** `474eeb9469fd2675474a7d95ad0769e9f5920e00..e1fbb9e`
- **Date:** 2026-12-23T15:10:00+07:00
- **Verdict:** `PASS`

## Summary

Round 1 found three Medium and three Low issues (F1–F6). Phase R1 resolved all six substantively with regression tests and unchanged goldens: lazy oracle imports with structured `import_failed` behavior, strict manifest outside-root/unexpected-entry rejection, path-component-aware normalization boundaries, README manifest code alignment, allowlist narrowing with recorded deviation, and staged atomic golden writes with failure coverage.

Round 2 confirmed F1–F6 resolved and found two Low residual issues: broad `compat/.venv/bin/python *` allowlist wildcard (F7) and staged golden replacement changing target permissions (F8). Phase R2 resolved both with enumerated oracle allowlist patterns, mode-preserving umask-aware staged writes, and two new regression tests.

Round 3 confirms F7 and F8 are resolved with no new findings. Delta `baa0df8..650279c` is confined to Phase R2 Touches plus evidence; state commit `e1fbb9e` updates only `plan.md` and `metadata.json`. Fresh post-review verification on the final tree passes all layers.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check && blood lint` | pass | fresh post-review run at `e1fbb9e` (advice-only lint) |
| unit | `cd blood && blood test` | pass (20 passed) | fresh post-review run at `e1fbb9e` |
| build/smoke | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass (`gdtools-dev-smoke-ok`) | fresh post-review run at `e1fbb9e` |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify`; `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (476 goldens, 61 tests) | fresh post-review run at `e1fbb9e`; Phase R2 primary verification at `650279c`; reviewer reran in round 3 |
| contract generate | `compat/.venv/bin/python -m gdtools_oracle generate` | pass (`total: 476`, `written: 0`) | fresh post-review run at `e1fbb9e` |
| contract manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass (487 entries) | review round 2 |
| workflow YAML | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` | pass | fresh post-review run at `e1fbb9e` |
| scope | `git diff --exit-code main -- gd-tools blood`; `git diff --check`; golden/CI/corpus diff checks | pass | fresh post-review run at `e1fbb9e` |

Note: live GitHub Actions has not run because the repository has no git remote; Windows remains deferred to RM-18. Coverage gate is disabled by project workflow config.

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1 | `compat/bootstrap.sh`; `compat/tests/test_environment.py` | covered |
| FR-2 | P1.T2, R1.T1 | `compat/corpus/manifest.json`; `compat/tests/test_manifest.py` | covered |
| FR-3 | P1.T3, P2.T3, P3.T3, P4.T2, R1.T1, R2.T2 | `compat/tests/test_cli.py`; `compat/tests/test_goldens.py`; golden drift tests | covered |
| FR-4 | P2.T1 | `formatter_baselines.py`; `compat/goldens/formatter/**`; `test_goldens.py` | covered |
| FR-5 | P3.T1, P3.T2 | `linter_baselines.py`; `compat/goldens/linter/baseline.json`; `test_linter_baselines.py` | covered |
| FR-6 | P4.T1 | `coverage_baselines.py`; `compat/goldens/coverage/**`; `test_coverage_baselines.py` | covered |
| FR-7 | P2.T2 | `parser_baselines.py`; `compat/goldens/parser/baseline.json`; `test_goldens.py` | covered |
| FR-8 | P1.T3, P2–P4 baselines, R1.T1 | `normalization.py`; boundary tests in `test_normalization.py` | covered |
| FR-9 | P5.T1 | `.github/workflows/ci.yml`; Phase 5 evidence | covered |
| FR-10 | P5.T2, P5.T3, R1.T2, R1.T3 | `compat/README.md`; `compat/NOTICE`; plan deviation; Phase R1 evidence | covered |
| NFR-1 | P5.T3 | `git diff --exit-code main -- gd-tools blood`; Blood grep audit | covered |
| NFR-2 | P1.T3, P2.T3, P3.T3, P4.T2, R1.T3, R2.T2 | idempotence/cross-root tests; `generate written: 0`; offline verify | covered |
| NFR-3 | P1.T2, P5.T3, R2.T1, R2.T2 | manifest/LICENSE/PROVENANCE/NOTICE; `.gitignore`; allowlist; umask/mode tests; scope audit | covered |
| NFR-4 | P1–P5, R1, R2 | 487-file corpus, 476 goldens; bounded evidence | covered |
| NFR-5 | P5.T2, P5.T3 | README/tech-stack/evidence document Linux-only/RM-18 deferral | covered |
| NFR-6 | P1.T1, P1.T3, P5.T3, R1.T1, R1.T2, R2.T1, R2.T2 | `test_environment.py`, CLI import-failure tests, manifest/golden/mode/failure tests, narrowed allowlist | covered |
| AC-1 | P1.T1 | `bootstrap.sh`; `test_environment.py` | covered |
| AC-2 | P1.T2, R1.T1 | `test_manifest.py`; `manifest --check` | covered |
| AC-3 | P1.T3, P2.T3, P3.T3, P4.T2, R1.T1, R2.T2 | `test_cli.py`; `test_goldens.py`; mode tests; drift tests | covered |
| AC-4 | P2.T1, P2.T3 | `test_goldens.py`; formatter baselines | covered |
| AC-5 | P2.T2, P3.T1–T3 | `test_goldens.py`; `test_linter_baselines.py` | covered |
| AC-6 | P4.T1, P4.T2 | `test_coverage_baselines.py`; coverage goldens | covered |
| AC-7 | P1.T3, P2–P4, R1.T1 | `test_normalization.py`; baseline normalization sections | covered |
| AC-8 | P5.T1 | workflow YAML parse; Phase 5 evidence; Phase R1 evidence | covered |
| AC-9 | P5.T3, R1.T2 | scope audit; `.gitignore`; `NOTICE`; README | covered |

## Resolved in round 1 / Phase R1

| Finding | Round 3 confirmation |
| --- | --- |
| F1 Medium — eager pipeline import masked structured failures | Resolved: lazy imports in `cli.py`; import-blocker regression test covers `env --check`, `generate`, `verify` with structured `import_failed` and no traceback. |
| F2 Medium — manifest accepted unexpected/out-of-root entries | Resolved: `_entry_within_source_root()` + `manifest_drift` check; tests cover unexpected existing entry with recomputed counts, cross-source, and `../`. |
| F3 Medium — path-prefix normalization over-replaced | Resolved: boundary-aware longest-first regex; tests preserve `/repository` and `/work/repo` while normalizing valid prefixes. |
| F4 Low — README documented nonexistent error code | Resolved: documented manifest codes match emitted codes; `unlisted_file` removed. |
| F5 Low — allowlist change outside Touches/undocumented | Resolved: deviation recorded; one-time wildcards removed in R1; broad Python wildcard replaced by enumerated oracle verification/test patterns in R2 (F7). |
| F6 Low — golden writes not atomic | Resolved: staged temp files + `os.replace()`, failure cleanup, delayed pruning, failure-injection test; permission preservation completed in R2 (F8). |

## Resolved in round 2 / Phase R2

| Finding | Round 3 confirmation |
| --- | --- |
| F7 Low — retained broad oracle Python allowlist wildcard | Resolved: allowlist enumerates `gdtools_oracle *` and unittest command patterns only; no arbitrary Python `-c`/script execution. |
| F8 Low — staged golden temp files changed target permissions | Resolved: existing target modes preserved via `stat.S_IMODE`; new targets use `0o666 & ~umask` with finally-restored umask; mode-preservation and umask tests pass alongside existing failure-injection test. |

## Findings

### Critical

- none

### High

- none

### Medium

- none

### Low

- none

## Overrides

- none

## Plan compliance

Planned phases P1–P5 and review-fix phases R1–R2 are verified with checkpoints and evidence under `verification/`. Read-only `gd-tools/` and product `blood/` files remain untouched relative to `main`; goldens, corpus, and CI workflow are unchanged by review fixes. Final fresh verification passes static, unit, build/smoke, contract (476 goldens, 61 tests), YAML, whitespace, scope, and golden-diff checks.

## Out of scope

- Native Blood parser/linter/formatter/coverage implementation (later tracks).
- Live GitHub Actions execution (no git remote) and Windows validation (RM-18).

## Debt

- none

## Doc sync

`updated` — reviewed final fixes at `e1fbb9e`; fresh post-review verification (Blood static/unit/build/smoke, 476 goldens, 61 oracle tests, YAML, scope/golden diffs) passes. `conductor/tech-stack.md` and `compat/README.md` remain accurate; no product/doc edits required by F7/F8. `verification/integrated.md` records the post-review verification.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 3 | 3 | 0 |
| 2 | PASS WITH FINDINGS | 0 | 0 | 0 | 2 | 6 (F1–F6) |
| 3 | PASS | 0 | 0 | 0 | 0 | 2 (F7–F8) |
