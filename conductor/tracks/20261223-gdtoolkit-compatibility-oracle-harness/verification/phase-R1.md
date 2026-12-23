# Phase R1 Verification — Review Fixes

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Phase:** R1 — Review Fixes
- **Date:** 2026-12-23
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Phase base:** `0c6123f`
- **Head commit:** `001fbd9c4345badfedba68f0a5eb17a019535a35`
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (combined) | `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood && git diff --exit-code -- compat/goldens` | 0 | `generate` wrote 0 of 476 goldens; `verify` checked 476 with no mismatches; all 59 unit tests passed; workflow YAML parsed; whitespace, read-only/product scope, and golden-tree diffs were clean. |
| Oracle generate | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `status: ok`, `total: 476`, `written: 0` (idempotent; no golden changes). |
| Oracle verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `status: ok`, `checked: 476`, `mismatches: []`. |
| Unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 59 tests ... OK` (6 new regression tests). |
| Workflow YAML | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` | 0 | Valid YAML; `linux` and `contract` jobs intact. |
| Whitespace | `git diff --check` | 0 | No whitespace errors. |
| Read-only/product diff | `git diff --exit-code main -- gd-tools blood` | 0 | No changes relative to `main`. |
| Golden diff | `git diff --exit-code -- compat/goldens` | 0 | Committed goldens unchanged. |

## Review findings resolved

| Finding | Resolution | Tests |
| --- | --- | --- |
| F1 (Medium) | `cli.py` no longer imports `pipeline.py` eagerly; `generate`/`verify` lazy-import inside dispatch after the environment check so missing `gdtoolkit`/`gd_tools`/`lark` imports produce structured JSON `import_failed` without traceback. | `test_cli.CliTests.test_import_failure_reports_structured_import_failed` (subprocess import blocker for `gdtoolkit`, `gd_tools`, `lark`; checks `env --check`, `generate`, `verify`: nonzero exit, JSON `status: error`, `import_failed`, no traceback). |
| F2 (Medium) | `_validate_manifest_files()` rejects paths outside the source root (`manifest_invalid`) and unexpected existing-file entries (`manifest_drift`) while preserving expected-record missing/hash checks; source root passed from manifest provenance. | `test_manifest` tests for extra existing non-corpus file entry (with recomputed `file_count`/totals), cross-source entry, and `../` outside-root entry. |
| F3 (Medium) | `_replace_paths()` uses escaped, longest-first, path-component-boundary regex (`(?<![\w.\-])... (?![\w.\-])`) so `/repository` and `/work/repo` stay untouched while `/repo`, `/repo/file`, and quoted/separated forms normalize. | `test_normalization.NormalizationTests.test_checkout_root_respects_path_component_boundaries` plus existing normalization tests. |
| F4 (Low) | `compat/README.md` documents emitted manifest codes (`manifest_missing`, `manifest_invalid`, `manifest_drift`, `manifest_missing_entry`, `missing_file`, `hash_mismatch`, `license_missing`, `notice_missing`, `corpus_missing`) and removes nonexistent `unlisted_file`. | Documentation check; no test gap. |
| F5 (Low) | `.opencode/agents/conductor-phase.md` allowlist narrowed: removed one-time `mkdir -p compat/corpus/upstream-gdtoolkit-4.8.0` and `tar -xzf /tmp/opencode/gdtoolkit-4.8.0.tar.gz *` entries; narrowed `bash compat/bootstrap.sh *` to exact `bash compat/bootstrap.sh`; retained `compat/.venv/bin/python *` only for oracle verification/tests. Track-wide deviation remains recorded in `plan.md`. | No test gap; recorded here. |
| F6 (Low) | `write_golden_files()` stages every changed golden in a same-directory temp file, then applies `os.replace()` after all writes succeed; failures clean staged temp files, and unexpected files are pruned only after all replacements succeed. Docstring updated. | `test_goldens.GoldenGenerationTests.test_write_failure_leaves_existing_golden_tree_unchanged` injects a late write failure and asserts existing golden bytes (and an unexpected file) remain unchanged. |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| NFR-6 / AC-2 / AC-3 | Structured failures remain actionable for broken oracle imports, manifest unexpected/out-of-source entries, and golden generation failures; no partial golden updates. | F1/F2/F6 fixes and regression tests; combined verification exit 0. | met |
| FR-8 / AC-7 | Normalization rewrites only documented volatile path prefixes with path-component boundaries. | Boundary regression test and existing exact-byte preservation tests pass. | met |
| FR-10 | README documents actual manifest error codes and allowlist narrowing recorded. | `compat/README.md`; this evidence section for F5. | met |
| NFR-2 / NFR-3 | Deterministic idempotent generation, unchanged goldens, untouched `gd-tools/` and `blood/`. | `generate` `written: 0`, `verify` 476/0 mismatches, `git diff --exit-code` commands exit 0. | met |

## Evidence Paths

- `compat/src/gdtools_oracle/cli.py`
- `compat/src/gdtools_oracle/manifest.py`
- `compat/src/gdtools_oracle/normalization.py`
- `compat/src/gdtools_oracle/goldens.py`
- `compat/tests/test_cli.py`
- `compat/tests/test_manifest.py`
- `compat/tests/test_normalization.py`
- `compat/tests/test_goldens.py`
- `compat/README.md`
- `.opencode/agents/conductor-phase.md`

## Deviations

- None beyond Phase Touches; `.opencode/agents/conductor-phase.md` was explicitly in this phase's Touches for F5.

## Notes

- Commits:
  - `00fbf8c` — `fix(compat): resolve F1-F3 oracle review findings`
  - `f965f99` — `fix(compat): resolve F4 and F6 oracle review findings`
  - `001fbd9` — `fix(conductor): narrow phase subagent oracle shell allowlist`
- Findings resolved: F1, F2, F3, F4, F5, F6 (6/6).
- Golden files unchanged; `compat/goldens/**` has no diff.
- This evidence file is intentionally left uncommitted for the primary state commit.

## Primary verification

- **Date:** 2026-12-23
- **Command:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood && git diff --exit-code -- compat/goldens`
- **Exit code:** 0
- **Observed:** `generate` reported `status: ok`, `total: 476`, `written: 0`; `verify` reported `checked: 476`, `mismatches: []`, `status: ok`; unit tests reported `Ran 59 tests ... OK`; workflow YAML parsed; whitespace, read-only/product, and golden-tree diff checks exited 0.
- **Guard:** `phase_guard.py --phase R1 --reported-commits 00fbf8c,f965f99,001fbd9` reported `ok: true`, all changed product/doc/agent files in Touches, evidence file present, no state/secret violations, `can_squash: true`.
- **Review:** Diff inspected for F1–F6: lazy pipeline imports in `cli.py`, manifest outside-root/unexpected-entry rejection in `manifest.py`, boundary-aware path regex in `normalization.py`, staged atomic golden writes in `goldens.py`, README code alignment, and allowlist narrowing in `.opencode/agents/conductor-phase.md`. All findings have regression coverage or recorded documentation evidence as described above.

