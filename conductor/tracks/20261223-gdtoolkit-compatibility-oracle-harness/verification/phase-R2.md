# Phase R2 Verification — Review Fixes

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Phase:** R2 — Review Fixes
- **Date:** 2026-12-23
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Phase base:** `baa0df8`
- **Head commit:** `0e6e692`
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (combined) | `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood && git diff --exit-code -- compat/goldens` | 0 | `generate` wrote 0 of 476 goldens; `verify` checked 476 with no mismatches; all 61 unit tests passed; workflow YAML parsed; whitespace, read-only/product scope, and golden-tree diffs were clean. |
| Oracle generate | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `status: ok`, `total: 476`, `written: 0` (idempotent; no golden changes). |
| Oracle verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `status: ok`, `checked: 476`, `mismatches: []`. |
| Unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 61 tests ... OK` (2 new mode regression tests). |
| Workflow YAML | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` | 0 | Valid YAML; `linux` and `contract` jobs intact. |
| Whitespace | `git diff --check` | 0 | No whitespace errors. |
| Read-only/product diff | `git diff --exit-code main -- gd-tools blood` | 0 | No changes relative to `main`. |
| Golden diff | `git diff --exit-code -- compat/goldens` | 0 | Committed goldens unchanged. |

## Review findings resolved

| Finding | Resolution | Tests |
| --- | --- | --- |
| F7 (Low) | `.opencode/agents/conductor-phase.md` no longer permits the broad `compat/.venv/bin/python *` wildcard. The allowlist now enumerates only oracle verification/tests: `compat/.venv/bin/python -m gdtools_oracle *`, exact `compat/.venv/bin/python -m unittest discover -s compat/tests`, and the same unittest command with trailing args. Existing Blood/git/bootstrap entries and `permissions` YAML structure are unchanged. | No test gap; allowlist recorded here. |
| F8 (Low) | `write_golden_files()` now stages each changed golden into a same-directory temp file, applies the existing target's `stat.S_IMODE(path.stat().st_mode)` before `os.replace()`, or applies `0o666 & ~umask` for new targets (querying umask and restoring it in a `finally` block). Staged atomic behavior, failure cleanup, and prune-after-success remain intact; docstring updated. | `test_goldens.GoldenGenerationTests.test_replacement_preserves_existing_golden_mode` (sets existing golden mode `0o640`, changes bytes, asserts mode remains `0o640` and bytes updated); `test_goldens.GoldenGenerationTests.test_new_golden_respects_current_umask` (sets umask `0o027`, restores in `finally`, asserts new golden mode `0o640`). Existing failure-injection test still passes. |

## Allowed oracle shell patterns (F7 evidence)

- `compat/.venv/bin/python -m gdtools_oracle *`
- `compat/.venv/bin/python -m unittest discover -s compat/tests`
- `compat/.venv/bin/python -m unittest discover -s compat/tests *`

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| NFR-6 / AC-3 | Golden generation remains deterministic and staged/atomic; existing target permissions are preserved and new targets respect umask. | F8 fix plus 2 new mode regression tests; combined verification exit 0. | met |
| NFR-3 / NFR-6 | Phase-subagent oracle Python shell permissions are narrowed to verification/test surfaces without broad wildcard. | F7 allowlist entries above; `.opencode/agents/conductor-phase.md`. | met |
| NFR-2 / NFR-3 | Deterministic idempotent generation, unchanged goldens, untouched `gd-tools/` and `blood/`. | `generate` `written: 0`, `verify` 476/0 mismatches, `git diff --exit-code` commands exit 0. | met |

## Evidence Paths

- `.opencode/agents/conductor-phase.md`
- `compat/src/gdtools_oracle/goldens.py`
- `compat/tests/test_goldens.py`

## Deviations

- None beyond Phase Touches.

## Notes

- Commits:
  - `8a84851` — `fix(conductor): narrow oracle shell allowlist patterns`
  - `0e6e692` — `fix(compat): preserve golden file modes on staged writes`
- Findings resolved: F7, F8 (2/2).
- Golden files unchanged; `compat/goldens/**` has no diff.
- This evidence file is intentionally left uncommitted for the primary state commit.

## Primary verification

- **Date:** 2026-12-23
- **Command:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood && git diff --exit-code -- compat/goldens`
- **Exit code:** 0
- **Observed:** `generate` wrote 0 of 476 goldens; `verify` checked 476 with zero mismatches; unit tests ran 61 tests `OK`; workflow YAML parsed; whitespace, read-only/product scope, and golden diffs were clean.
- **Review:** Diff inspected for F7/F8: allowlist now enumerates only `gdtools_oracle *` and unittest command patterns (broad Python wildcard removed); staged golden writes preserve existing target mode via `stat.S_IMODE` and use `0o666 & ~umask` (restored in `finally`) for new targets. New mode regression tests and existing failure-injection test pass.

