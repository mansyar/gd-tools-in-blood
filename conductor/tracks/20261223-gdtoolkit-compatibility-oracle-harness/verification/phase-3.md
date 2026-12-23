# Phase 3 Verification — Linter Baselines

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Phase:** 3 — Linter Baselines
- **Date:** 2026-12-23
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Base commit:** `673fc19`
- **Head commit:** `e779aebcaee3cae44cd9435d900bf4a90db17b95`
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (combined) | `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens` | 0 | All golden generation, verification, unit tests, and golden tree checks passed synchronously in the foreground. |
| Generate | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | 463 golden files across `formatter`, `parser`, `linter`; `written: 0` on regeneration; linter baseline added at `compat/goldens/linter/baseline.json`. |
| Verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 463`, `mismatches: []`, `status: ok`, offline. |
| Unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 47 tests ... OK` (41 existing + 6 linter tests). |
| Golden diff | `git diff --exit-code -- compat/goldens` | 0 | Regeneration matched committed goldens exactly. |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-5 / AC-5 | Capture and commit deterministic linter baselines: ordered issue records (line/column/rule/message/severity) for corpus inputs under default and representative configured settings, including structured syntax-error behavior and runner JSON/SARIF/GitHub/text observations where available. | `compat/goldens/linter/baseline.json` committed; 487 corpus inputs under both declared configs, 6 edge inputs, 3 runner fixtures across 4 captured renderers; ordered issue records and structured Lark syntax-error details; determinism/ordering/drift/normalization tests in `compat/tests/test_linter_baselines.py`; linter root wired into `generate`/`verify`. | met |

## Coverage

- **Core linter API:** `gdtoolkit.linter.lint_code` (pinned gdtoolkit 4.8.0).
- **Corpus:** all 487 manifest `.gd` inputs in manifest source/file order, each observed under two configs.
  - `default`: pinned `gdtoolkit.linter.DEFAULT_CONFIG`; 461 ok, 26 structured syntax errors, 1576 issues across 301 files.
  - `configured`: real `DEFAULT_CONFIG` keys only — `disable=["function-name","unused-variable","trailing-whitespace"]`, `function-arguments-number=5`, `max-file-lines=200`, `max-line-length=80`, `max-returns=3`; 461 ok, 26 structured syntax errors, 1308 issues across 267 files.
- **Issue records:** exact `lint_code` return order, fields `line`, `column`, `rule`, `message`, `severity` (`error`; gdtoolkit linter has no warning severity).
- **Syntax errors:** recorded as `status: "syntax_error"`, empty issues, and canonical structured Lark error detail via `describe_error` with sorted expected/allowed sets.
- **Edge inputs:** 6 declared cases covering clean input, function-name, unused-variable, long-line/config threshold behavior, configured thresholds, and dedent syntax error, each under both configs.
- **Runner renderers:** `gd_tools.lint_runner.run_lint` on 3 explicit temp fixture paths with `jobs=1`, `use_cache=False`, isolated cache, explicit `DEFAULT_CONFIG`; captured `format_lint_text`, `format_lint_json`, `format_lint_sarif`, `format_lint_github_actions`, plus result errors/warnings/stdout/stderr. 3 files checked, 4 errors, 0 warnings.
- **Limitations recorded in golden:** text renderer writes to shared `gd_tools.output.console` and returns `None` (captured via pinned 10000-column non-TTY Rich Console); Lark `str(exc)` can be hash-seed-dependent for expected-token sets, so runner uses deterministic `DedentError` while direct observations use canonical `describe_error`; explicit paths/order and isolated cache bypass filesystem discovery order, gdlintrc/project-root discovery, persistent cache, parallel scheduling, CLI dispatch, live terminal styling, and Godot-dependent integration.

## Evidence Paths

- `compat/goldens/linter/baseline.json`
- `compat/src/gdtools_oracle/linter_baselines.py`
- `compat/src/gdtools_oracle/paths.py`
- `compat/src/gdtools_oracle/goldens.py`
- `compat/src/gdtools_oracle/pipeline.py`
- `compat/tests/test_linter_baselines.py`
- `compat/tests/test_cli.py`
- `compat/tests/test_goldens.py`
- `compat/README.md`

## Deviations

None.

## Notes

- `compat/goldens/linter/baseline.json` is ~31,813 lines; stable JSON formatting uses sorted keys, 2-space indent, UTF-8, and a trailing newline.
- Only documented volatile fields are normalized: runner temp/checkout paths via `checkout-root` and `temp-paths`; structured Lark expected/allowed sets sorted by `describe_error`. Issue order/messages and corpus content are preserved exactly.
- Manifest hash verification was not extended for goldens: existing `verify` independently enumerates and checks all golden roots, and `compat/goldens/linter` was added to `GOLDEN_ROOTS` so missing/altered/unexpected linter goldens are detected.
- New tests cover corpus/edge/config observations, runner formats and ordering, repeat-generation/cross-root determinism, missing/altered/unexpected linter golden drift with CLI nonzero exits, ordering stability, normalization, and rejection of unsupported config keys.
- Commit landed: `e779aebcaee3cae44cd9435d900bf4a90db17b95` (`feat(compat): add deterministic linter baselines and runner observations`).
- This evidence file is intentionally left uncommitted for the primary state commit.

## Primary verification

- **Date:** 2026-12-23
- **Command:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens`
- **Exit code:** 0
- **Result:** `generate` reported 463 goldens across `formatter`, `parser`, and `linter` with `written: 0` (idempotent regeneration); `verify` checked 463 with `mismatches: []` and `status: ok`; 47 unit tests passed; `git diff --exit-code -- compat/goldens` reported no changes.
- **Scope check:** Phase 3 changes were limited to `compat/README.md`, `compat/src/gdtools_oracle/**`, `compat/tests/**`, and `compat/goldens/linter/baseline.json`; no Conductor state/secret violations, no `gd-tools/` or Blood changes.
- **Acceptance:** FR-5 / AC-5 verified with ordered default/configured linter observations across all 487 corpus inputs, edge cases, structured syntax errors, and runner JSON/SARIF/GitHub/text observations with documented limitations.
