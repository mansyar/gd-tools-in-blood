# Phase 4 Verification — Coverage-Plan Baselines

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Phase:** 4 — Coverage-Plan Baselines
- **Date:** 2026-12-23
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Base commit:** `fc49992`
- **Head commit:** `f08b6c0c3405a6f47c5c1ff9a2f7fcdd9226ef3c`
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (combined) | `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens` | 0 | All golden generation, verification, unit tests, and golden tree checks passed synchronously in the foreground. |
| Generate | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | 476 golden files across `formatter`, `parser`, `linter`, `coverage`; `written: 0` on verification run; 13 coverage goldens added (`baseline.json` + 12 plan files). |
| Verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 476`, `mismatches: []`, `status: ok`, offline. |
| Unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 53 tests ... OK` (47 existing + 6 coverage tests). |
| Golden diff | `git diff --exit-code -- compat/goldens` | 0 | Regeneration matched committed goldens exactly. |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-6 / AC-6 | Run the gd-tools coverage planner over its plan fixtures under the pinned oracle, capture deterministic plan JSON and error observations, cross-check the snapshot's committed expected plans, and verify committed coverage-plan goldens against regeneration. | `compat/goldens/coverage/baseline.json` and `compat/goldens/coverage/plans/*.json` committed; all 8 declared planner fixtures captured in isolated temp projects with exact `write_plan_json` bytes and semantic cross-check against snapshot `*.expected.json`; malformed/missing/invalid inputs record structured failure observations; determinism, fixture coverage, drift, and malformed/missing-input tests in `compat/tests/test_coverage_baselines.py`; coverage root wired into `generate`/`verify`. | met |

## Coverage

- **Core planner API:** `gd_tools.coverage.plan_generator.generate_plan`, `write_plan_json`, and `read_plan_json` under the pinned gd-tools snapshot; plan schema version 10, `generated_by: "gd-tools"`.
- **Declared snapshot fixtures:** exactly 8 names (`simple`, `branches`, `loops`, `match_stmt`, `nested`, `edge_cases`, `edge_cases_advanced`, `ternary_anchors`), matching `gd-tools/tools/generate_expected_plans.py`. Each fixture is copied alone into an isolated temporary project root before `generate_plan(str(project), jobs=1)`.
  - `compat/goldens/coverage/plans/<name>.json` stores exact compact `write_plan_json` bytes (no trailing newline).
  - `baseline.json` records fixture source/expected/plan hashes and sizes, plan metadata (`files: 1`, `generated_by`, `plan_version`), captured stdout/stderr, and cross-check status.
  - All 8 cross-checks against committed `gd-tools/tests/fixtures/plans/<name>.expected.json` are `status: "compared"`, `method: "json_semantic_equality"`, `semantic_equal: true`, `bytes_equal: false` (snapshot expected plans are pretty-printed while `write_plan_json` emits compact JSON).
  - Missing snapshot sources or missing expected plans are recorded explicitly as `missing_source` / `missing_expected_plan` and covered by tests.
- **Edge plan files:** 4 additional plan files (`malformed_gdscript.json`, `no_trackable_points.json`, `empty_project.json`, `missing_project.json`) capture empty plans (`{"version":10,"generated_by":"gd-tools","files":[]}`) for those inputs.
- **Failure observations:** ordered records for malformed GDScript, no trackable points, empty project, missing project, invalid `jobs`, `read_plan_json` missing file, invalid JSON, and outdated plan version. Malformed/no-point files emit skip warnings (captured with `COLUMNS=10000` pinned), empty/missing project discovery yields an empty plan, `jobs < 1` raises `ValueError`, and `read_plan_json` failures raise `CoveragePlanError` with exit code 2.
- **Normalization:** only temporary directory prefixes in captured warnings/error messages are normalized to `<TEMP_DIR>`; plan JSON bytes, fixture/observation ordering, and non-path messages are preserved exactly.
- **Limitations recorded in README:** this phase covers plan generation/serialization/reading only; runtime coverage instrumentation, playtest execution, cache behavior, project exclusion/autoload discovery outside isolated fixtures, and CLI coverage subcommands are not captured. `multiline_elif.gd` is not in the declared 8-fixture planner regeneration set.

## Evidence Paths

- `compat/goldens/coverage/baseline.json`
- `compat/goldens/coverage/plans/`
- `compat/src/gdtools_oracle/coverage_baselines.py`
- `compat/src/gdtools_oracle/paths.py`
- `compat/src/gdtools_oracle/goldens.py`
- `compat/src/gdtools_oracle/pipeline.py`
- `compat/tests/test_coverage_baselines.py`
- `compat/tests/test_cli.py`
- `compat/tests/test_goldens.py`
- `compat/README.md`

## Deviations

None.

## Notes

- Added `COVERAGE_GOLDEN_DIR = Path("compat/goldens/coverage")` to `paths.py`, extended `GOLDEN_ROOTS`, and changed `GENERATORS` to `("formatter", "parser", "linter", "coverage")`; existing formatter/parser/linter golden bytes were unchanged.
- New tests cover all 8 fixture plans, exact independent reproduction with `write_plan_json` and JSON semantic comparison to snapshot expected plans, missing fixture/expected records, all failure observations and normalization, repeat/cross-root determinism, missing/altered/unexpected coverage golden drift with CLI nonzero exits and pruning, and `build_golden_files` coverage inclusion.
- Coverage baseline pins `COLUMNS=10000` only during planner calls and restores the prior environment afterward, preventing Rich terminal-width wrapping from varying captured warnings.
- Commit landed: `f08b6c0c3405a6f47c5c1ff9a2f7fcdd9226ef3c` (`feat(compat): add coverage-plan golden baselines`).
- This evidence file is intentionally left uncommitted for the primary state commit.

## Primary verification

- **Date:** 2026-12-23T13:58:00+07:00
- **Command:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens`
- **Exit code:** 0
- **Observed:** `generate` reported `status: ok`, `total: 476`, `written: 0` across generators `formatter`, `parser`, `linter`, `coverage`; `verify` reported `status: ok`, `checked: 476`, `mismatches: []`; unittest ran 53 tests `OK`; golden diff clean.
- **Guard:** `phase_guard.py --track 20261223-gdtoolkit-compatibility-oracle-harness --phase 4 --reported-commits f08b6c0c3405a6f47c5c1ff9a2f7fcdd9226ef3c` exited 0 with `ok: true`, clean working tree, no state/secret violations, no files outside Touches, and `can_squash: true`.
- **Scope review:** changes are confined to `compat/src/gdtools_oracle/**`, `compat/tests/**`, `compat/goldens/coverage/**`, and `compat/README.md`; 13 coverage goldens are committed and all 8 declared planner fixtures have semantic expected-plan cross-checks. No `gd-tools/`, `blood/`, or CI changes. Acceptance criterion AC-6/FR-6 is met.
