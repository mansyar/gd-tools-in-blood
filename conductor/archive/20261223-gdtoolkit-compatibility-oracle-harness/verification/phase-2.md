# Phase 2 Verification — Formatter and Parser Diagnostic Baselines

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Phase:** 2 — Formatter and Parser Diagnostic Baselines
- **Date:** 2026-12-23
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Base commit:** `c8184a13328624efa6bfb7e758c408af003cf3c8`
- **Head commit:** `0a6809088d57a827791a1f2f379dc2b6d08ec15b`
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (combined) | `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens` | 0 | All golden generation, verification, unit tests, and golden tree checks passed synchronously in the foreground. |
| Generate | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | 462 golden files, `written: 0` on idempotent rerun; formatter 487 corpus records (460 output files, 27 structured errors), parser 487 corpus records (26 errors, 461 ok) plus 12 edge inputs (5 ok, 7 errors); runner format/check/diff modes captured. |
| Verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 462`, `mismatches: []`, `status: ok`, offline. |
| Unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 41 tests ... OK`. |
| Golden diff | `git diff --exit-code -- compat/goldens` | 0 | Regeneration matched committed goldens exactly. |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-3 | `compat` CLI can generate goldens and verify committed goldens; verify exits 0 when unchanged and nonzero when a golden is missing or altered. | `generate`/`verify` CLI chain passed; `compat/tests/test_cli.py::test_verify_nonzero_on_golden_drift` and `compat/tests/test_goldens.py::test_golden_drift_detects_missing_altered_and_unexpected` cover missing, altered, and unexpected goldens. | met (formatter/parser goldens) |
| AC-4 | Formatter baselines are committed, deterministic on repeat generation, and include exact bytes/structured failures. | 460 raw UTF-8 output files plus `compat/goldens/formatter/baseline.json` committed; 27 structured failure records; repeat-generation and exact-byte tests in `compat/tests/test_goldens.py`; runner format/check/diff observations normalized and committed. | met |
| AC-5 | Linter and parser diagnostic baselines are committed, ordered, deterministic, and cover invalid syntax cases. | `compat/goldens/parser/baseline.json` committed with 26 ordered corpus failures and 12 edge inputs (7 errors, 5 ok), sorted expected/allowed canonical messages; parser ordering/determinism tests in `compat/tests/test_goldens.py`. Linter half remains Phase 3. | partial (parser complete; linter pending Phase 3) |
| AC-7 | Normalization rules cover documented volatile fields only and are covered by harness tests. | Runner temp/checkout paths and warnings normalized to placeholders; corpus outputs preserved exactly; tests in `compat/tests/test_normalization.py` and `compat/tests/test_goldens.py`. | met (Phase 2 scope) |

## Evidence Paths

- `compat/goldens/formatter/baseline.json`
- `compat/goldens/formatter/outputs/` (460 exact formatted UTF-8 `.gd` files)
- `compat/goldens/parser/baseline.json`
- `compat/src/gdtools_oracle/diagnostics.py`
- `compat/src/gdtools_oracle/formatter_baselines.py`
- `compat/src/gdtools_oracle/parser_baselines.py`
- `compat/src/gdtools_oracle/goldens.py`
- `compat/src/gdtools_oracle/pipeline.py`
- `compat/src/gdtools_oracle/paths.py`
- `compat/tests/test_goldens.py`
- `compat/tests/test_cli.py`
- `compat/README.md`

## Deviations

None.

## Notes

- Formatter error count 27 = 26 Lark `UnexpectedToken` parse failures plus `empty_func.gd` raising `IndexError` in the pinned formatter; all are captured as structured failure observations rather than harness errors.
- Parser diagnostics use deterministic canonical messages with sorted `expected`/`allowed` set members to avoid Lark set-iteration nondeterminism while preserving token history order.
- Runner observations invoke `gd_tools.format_runner.run_format` in `format`, `check`, and `diff` modes on synthetic temp fixtures with `jobs=1`, `use_cache=False`, and an isolated temp cache. Godot-dependent execution is recorded under `runner.unavailable_surfaces`; default project-root discovery, persistent cache behavior, and CLI terminal/JSON rendering are recorded as runner limitations.
- Commits landed: `c8cd2ed` (formatter baselines), `05ef992` (parser diagnostic baselines), `0a68090` (deterministic golden verification, tests, docs).
- This evidence file is intentionally left uncommitted for the primary state commit.

## Primary verification

- **Date:** 2026-12-23
- **Command:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens`
- **Exit code:** 0
- **Result:** Independent rerun passed: `generate` wrote 0 changed files across 462 goldens (`formatter`, `parser`); `verify` checked 462 with no mismatches; 41 unit tests passed; `git diff --exit-code -- compat/goldens` reported no changes.
- **Scope check:** Phase guard reported clean tree, no state/secret violations, no changes outside Touches, and `can_squash: true` for `c8cd2ed,05ef992,0a68090` against base `c8184a1`.
- **Coverage review:** Formatter baseline covers 487 corpus inputs (460 exact UTF-8 outputs + 27 structured failures) plus normalized format/check/diff runner observations. Parser baseline covers 26 ordered corpus failures and 12 declared edge inputs (7 errors, 5 ok). Missing/altered/unexpected golden drift tests pass. Linter half of AC-5 remains scheduled for Phase 3.
