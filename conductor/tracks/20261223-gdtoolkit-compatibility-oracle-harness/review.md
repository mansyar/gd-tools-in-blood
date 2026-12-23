# Review: Build Pinned gdtoolkit Compatibility Oracle Harness and Baseline Corpus

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Type:** `feature`
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Range:** `474eeb9469fd2675474a7d95ad0769e9f5920e00..c9e271c`
- **Date:** 2026-12-23T14:40:00+07:00
- **Verdict:** `PASS WITH FINDINGS`

## Summary

Round 1 found three Medium and three Low issues (F1–F6). Phase R1 resolved all six substantively with regression tests and unchanged goldens: lazy oracle imports with structured `import_failed` behavior, strict manifest outside-root/unexpected-entry rejection, path-component-aware normalization boundaries, README manifest code alignment, allowlist narrowing with recorded deviation, and staged atomic golden writes with failure coverage.

Round 2 confirms F1–F6 are resolved and scope remains clean. Two Low residual findings remain: the phase-subagent allowlist still permits a broad `compat/.venv/bin/python *` wildcard (F7), and staged golden replacement via `mkstemp` changes replaced/new golden modes from the previous umask-derived behavior (F8). Both are localized mechanical fixes and will be resolved in Phase R2.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check && blood lint` | pass | `verification/integrated.md` at `eb6a3bd`; reused (only `conductor/` changed since) |
| unit | `cd blood && blood test` | pass (20 passed) | `verification/integrated.md` at `eb6a3bd`; reused |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify`; `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (476 goldens, 59 tests) | Phase R1 primary verification at `5f6151f`; reviewer reran in round 2 |
| contract manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass (487 entries) | review round 2 |
| workflow YAML | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` | pass | Phase R1 primary verification at `5f6151f`; reviewer reran in round 2 |
| scope | `git diff --exit-code main -- gd-tools blood`; `git diff --check`; golden/CI/corpus diff checks | pass | Phase R1 primary verification and review round 2 |

Note: live GitHub Actions has not run because the repository has no git remote; Windows remains deferred to RM-18. Coverage gate is disabled by project workflow config.

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1 | `compat/bootstrap.sh`; `compat/tests/test_environment.py` | covered |
| FR-2 | P1.T2, R1.T1 | `compat/corpus/manifest.json`; `compat/tests/test_manifest.py` | covered |
| FR-3 | P1.T3, P2.T3, P3.T3, P4.T2, R1.T1 | `compat/tests/test_cli.py`; `compat/tests/test_goldens.py`; golden drift tests | covered |
| FR-4 | P2.T1 | `formatter_baselines.py`; `compat/goldens/formatter/**`; `test_goldens.py` | covered |
| FR-5 | P3.T1, P3.T2 | `linter_baselines.py`; `compat/goldens/linter/baseline.json`; `test_linter_baselines.py` | covered |
| FR-6 | P4.T1 | `coverage_baselines.py`; `compat/goldens/coverage/**`; `test_coverage_baselines.py` | covered |
| FR-7 | P2.T2 | `parser_baselines.py`; `compat/goldens/parser/baseline.json`; `test_goldens.py` | covered |
| FR-8 | P1.T3, P2–P4 baselines, R1.T1 | `normalization.py`; boundary tests in `test_normalization.py` | covered |
| FR-9 | P5.T1 | `.github/workflows/ci.yml`; Phase 5 evidence | covered |
| FR-10 | P5.T2, P5.T3, R1.T2, R1.T3 | `compat/README.md`; `compat/NOTICE`; plan deviation; Phase R1 evidence | covered |
| NFR-1 | P5.T3 | `git diff --exit-code main -- gd-tools blood`; Blood grep audit | covered |
| NFR-2 | P1.T3, P2.T3, P3.T3, P4.T2, R1.T3 | idempotence/cross-root tests; `generate written: 0`; offline verify | covered |
| NFR-3 | P1.T2, P5.T3 | manifest/LICENSE/PROVENANCE/NOTICE; `.gitignore`; scope audit | covered |
| NFR-4 | P1–P5, R1 | 487-file corpus, 476 goldens; bounded evidence | covered |
| NFR-5 | P5.T2, P5.T3 | README/tech-stack/evidence document Linux-only/RM-18 deferral | covered |
| NFR-6 | P1.T1, P1.T3, P5.T3, R1.T1, R1.T2 | `test_environment.py`, CLI import-failure tests, manifest/golden failure tests | covered |
| AC-1 | P1.T1 | `bootstrap.sh`; `test_environment.py` | covered |
| AC-2 | P1.T2, R1.T1 | `test_manifest.py`; `manifest --check` | covered |
| AC-3 | P1.T3, P2.T3, P3.T3, P4.T2, R1.T1 | `test_cli.py`; `test_goldens.py`; drift tests | covered |
| AC-4 | P2.T1, P2.T3 | `test_goldens.py`; formatter baselines | covered |
| AC-5 | P2.T2, P3.T1–T3 | `test_goldens.py`; `test_linter_baselines.py` | covered |
| AC-6 | P4.T1, P4.T2 | `test_coverage_baselines.py`; coverage goldens | covered |
| AC-7 | P1.T3, P2–P4, R1.T1 | `test_normalization.py`; baseline normalization sections | covered |
| AC-8 | P5.T1 | workflow YAML parse; Phase 5 evidence; Phase R1 evidence | covered |
| AC-9 | P5.T3, R1.T2 | scope audit; `.gitignore`; `NOTICE`; README | covered |

## Resolved in round 1 / Phase R1

| Finding | Round 2 confirmation |
| --- | --- |
| F1 Medium — eager pipeline import masked structured failures | Resolved: lazy imports in `cli.py`; import-blocker regression test covers `env --check`, `generate`, `verify` with structured `import_failed` and no traceback. |
| F2 Medium — manifest accepted unexpected/out-of-root entries | Resolved: `_entry_within_source_root()` + `manifest_drift` check; tests cover unexpected existing entry with recomputed counts, cross-source, and `../`. |
| F3 Medium — path-prefix normalization over-replaced | Resolved: boundary-aware longest-first regex; tests preserve `/repository` and `/work/repo` while normalizing valid prefixes. |
| F4 Low — README documented nonexistent error code | Resolved: documented manifest codes match emitted codes; `unlisted_file` removed. |
| F5 Low — allowlist change outside Touches/undocumented | Mostly resolved: deviation recorded and one-time wildcards removed; residual F7 below. |
| F6 Low — golden writes not atomic | Resolved for write failures: staged temp files + `os.replace()`, cleanup, delayed pruning, failure-injection test; residual F8 below. |

## Findings

### Critical

- none

### High

- none

### Medium

- none

### Low

- **F7 — Retained broad oracle Python allowlist wildcard**
  - **File:** `.opencode/agents/conductor-phase.md:123-125`
  - **What:** `compat/.venv/bin/python *` still permits arbitrary Python (`-c`, any script/module) rather than only the actual verification commands.
  - **Why:** Phase-subagent shell allowlist remains broader than the ongoing oracle verification need.
  - **Fix:** Replace with enumerated verification patterns such as `compat/.venv/bin/python -m gdtools_oracle *` and `compat/.venv/bin/python -m unittest discover -s compat/tests *`, and update F5 deviation/evidence wording accordingly.
  - **Requirement:** none
  - **Test gap:** none

- **F8 — Staged golden temp files change target permissions**
  - **File:** `compat/src/gdtools_oracle/goldens.py:105-117`
  - **What:** `tempfile.mkstemp()` creates mode `0600` files, which `os.replace()` applies to golden targets; existing goldens are `0644`, and new goldens no longer respect umask.
  - **Why:** Regenerated goldens become owner-only, potentially breaking shared checkouts/group tooling.
  - **Fix:** Before replacement, preserve an existing target's mode or apply a umask-derived `0o666 & ~umask` mode for new files; add tests for replaced target mode and new-file umask behavior.
  - **Requirement:** none (spec edge cases / FR-3)
  - **Test gap:** Missing mode-preservation/new-file-mode test.

## Overrides

- none

## Plan compliance

Planned phases P1–P5 and review-fix phase R1 report verified checkpoints and evidence. Phase R2 will resolve F7/F8 before completion. Read-only `gd-tools/` and product `blood/` files remain untouched relative to `main`; goldens, corpus, and CI workflow are unchanged by Phase R1.

## Out of scope

- Native Blood parser/linter/formatter/coverage implementation (later tracks).
- Live GitHub Actions execution (no git remote) and Windows validation (RM-18).

## Debt

- none; F7 and F8 are accepted for Phase R2 resolution.

## Doc sync

`pending` — post-review sync after Phase R2 will confirm docs/tech-stack alignment.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 3 | 3 | 0 |
| 2 | PASS WITH FINDINGS | 0 | 0 | 0 | 2 | 6 (F1–F6) |
