# Implement native coverage planner, runtime collection, reporters, and CLI (RM-10) — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

This track completes the pure-Blood native coverage capability (`RM-10`) so `gdtools` achieves full upstream parity with `gd-tools` coverage: static GDScript coverage planning (versioned plan JSON with statement and branch anchors), test-stage runtime coverage collection via the pinned Godot addon, coverage JSON parsing/merging, all six report formats with threshold gating, the full `gdtools coverage` command group (`report`, `merge`, `show`, `save-baseline`, `diff`, `run`), and `[coverage]` configuration. It is the last large product vertical slice before the release-parity sweep (`RM-13`), unblocking `RM-11` (watch/check) and giving users a single standalone Blood binary for coverage-guided development and CI.

## Problem / Motivation

Today the Blood binary accepts `[coverage]` config fields and `--coverage`/`--min`/`--min-branch`/`--show-uncovered` on `test` and `check`, but coverage is inert: no plan is generated, no runtime data is collected, no reports are written, and `gdtools coverage` is an unknown command. `docs/cli-contract.md` documents coverage as deferred (`RM-10`). Users cannot measure GDScript coverage, enforce `--min`/`--min-branch` thresholds, produce HTML/LCOV/Cobertura/GitHub Actions reports, diff against a coverage baseline, or playtest-collect coverage — a major functional gap versus Python `gd-tools` and a blocker for a first Blood release. The upstream oracle already pins 13 static plan goldens under `compat/goldens/coverage/`, so the expected behaviour is precise and measurable.

## Goals & Success Metrics

- **Goal:** Full upstream coverage semantics implemented in pure Blood, verified by byte-stable pinned goldens, additive oracle vectors, and a live Godot 4.8 coverage run.
- **Metric:** All 13 pinned `compat/goldens/coverage/plans/*.json` goldens and `baseline.json` remain byte-stable and match Blood-generated plans; all six report formats, all six `gdtools coverage` subcommands, and `test --coverage`/`check --coverage` match upstream stdout/stderr/exit codes and output files on additive vectors; `blood check`, `blood lint`, `blood test`, `blood build`, all six oracle comparators, `addon-assets --check`, and live Godot 4.8 tests pass with no changes to `gd-tools/` or pinned addon `.gd`.

## Scope

### In Scope

- `[coverage]` configuration model (`enabled`, `min_percent`, `format`, `output_dir`, `exclude`, `test_dirs`) with `extra="forbid"` validation and config-to-CLI resolution for `test`, `check`, and `coverage`.
- Static coverage plan generator: `PLAN_VERSION = 10`, `INSTRUMENT_CACHE_VERSION = 1`, versioned plan JSON schema, GDScript AST-based statement/branch anchor extraction, `# gd-tools: no cover` (`start`/`end`) annotations, continuation/illegal line handling, ternary and boolean-operator expression anchors, syntax/empty file skips, deterministic file ordering, content-hash instrument cache, and upstream-threshold-gated process workers.
- Test-stage runtime coverage collection: coverage addon gate refusal message, `GD_TOOLS_COVERAGE_PLAN`/`GD_TOOLS_COVERAGE_OUTPUT`/`GD_TOOLS_NATIVE_COVERAGE` environment propagation into Godot workers, per-suite `suite-XXXX.coverage.json` and merged `coverage.json`, `coverage_data_path` in JSON payloads, `--show-uncovered` panels, `--min`/`--min-branch` threshold footer and exit-code gating, and `check --coverage`.
- Coverage data parsing, validation, merging, summaries, and uncovered-line/branch range formatting (`CoverageData`, `FileCoverage`, `OmittedTarget`, `merge_coverage_data`, `compute_summary`, `compute_file_summaries`, `build_uncovered_summaries`).
- Report generation for all six formats (`html`, `lcov`, `cobertura`, `text`, `json`, `github-actions`), `--report-format` repeatable/comma-separated parsing, deprecated `--format` alias and conflict error, `--output-dir`, `--html-open` interactive behaviour, and GitHub Actions annotations.
- `gdtools coverage` command group: `report`, `merge`, `show`, `save-baseline`, `diff`, `diff --patch` (git merge-base/diff parsing, `--base`, `--show-lines`, `--report-format`, `--fail-on-regression`, `--patch-fail-under`, `--patch-annotations`), and `run` (windowed Godot playtest with `--scene`, `--timeout`, `GD_TOOLS_COVERAGE_PLAYTEST`, `GD_TOOLS_COVERAGE_PLAYTEST_INTERVAL`, `GD_TOOLS_COVERAGE_OUTPUT`).
- Coverage flag-validation rules (including PRE_CONFIG/POST_CONFIG/PRE_DISPATCH exclusivity with `--watch`/`--changed` and `--coverage` gates) and `clean` coverage target parity.
- Additive opt-in oracle vectors and docs sync (`docs/native-coverage.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`, `verification/integrated.md`).

### Out of Scope

- `RM-11` watch/check (`--watch`, `--changed`, combined `check` loop), `RM-13` first-release packaging/notices, `RM-14`..`RM-18` (migration, completion polish, macOS, installer/code-signing, Windows CI/MSI), and `RM-19`..`RM-21` (Unicode repr escaping, Click `--` group reparse, raw traversal order).
- Root `--help` omissions (F8), ANSI styling, and standalone `gdlint`/`gdformat` binaries.
- Modifying `gd-tools/`, `compat/src/gdtools_oracle/*`, or pinned addon `.gd` assets; no changes to the 13 existing `compat/goldens/coverage/plans/*` goldens or `compat/goldens/coverage/baseline.json`.
- Numeric performance targets (`conductor/product.md` defers them; correctness parity is the gate).

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Parse and validate `[coverage]` in `gdtools.toml` with upstream `CoverageConfig` fields (`enabled`, `min_percent`, `format`, `output_dir`, `exclude`, `test_dirs`, `extra="forbid"`); resolve CLI overrides and config fallbacks for `test`, `check`, and `coverage` with upstream error wording and exit codes. | must |
| FR-2 | Implement the static coverage plan generator (`PLAN_VERSION = 10`, `INSTRUMENT_CACHE_VERSION = 1`): `generate_plan`, `write_plan_json`, `read_plan_json`, `parse_plan_payload`, versioned instrument cache with `sha256` source hashes/mtime fast hits, AST visitor for statement/branch anchors, `# gd-tools: no cover` and `start`/`end` annotations, continuation/illegal lines, ternary/boolean-operator anchors, `syntax_skip`/`empty_skip`/`skipped` file states, config excludes/test_dirs, deterministic sorted paths, and process workers gated by `_DEFAULT_JOBS = min(8, cpu_count or 1)`, `_PROCESS_POOL_MIN_FILES = 4`, `_PROCESS_POOL_MIN_TOTAL_BYTES = 32768`. | must |
| FR-3 | Implement test-stage coverage collection: `check_coverage_addon_gate` refusal message when the coverage addon is absent/misconfigured, `GD_TOOLS_COVERAGE_PLAN`/`GD_TOOLS_COVERAGE_OUTPUT`/`GD_TOOLS_NATIVE_COVERAGE` propagation into isolated and batched Godot workers, per-suite `suite-XXXX.coverage.json` and merged `coverage.json` in the run artifact layout, `coverage_data_path` on JSON payloads, `--coverage`/`--min`/`--min-branch`/`--show-uncovered` on `test`, threshold footer and exit-code gating, and `check --coverage`. | must |
| FR-4 | Implement coverage JSON parsing and merging: `parse_coverage_payload`, `read_coverage_json`, `write_coverage_json`, `merge_coverage_data`, `compute_summary`, `compute_file_summaries`, `build_uncovered_summaries`, `_format_line_ranges`, and omitted-target handling with deterministic key order and identical numeric rounding to upstream. | must |
| FR-5 | Implement all six report formats (`html`, `lcov`, `cobertura`, `text`, `json`, `github-actions`) via `generate_report`, repeatable/comma-separated `--report-format` with exact validation errors, deprecated `--format` alias and mutual-exclusion error, `--output-dir`, `--html-open` gated on `isatty`, uncovered panels, and GitHub Actions annotations. | must |
| FR-6 | Implement `gdtools coverage report`, `merge`, `show`, and `save-baseline` with upstream flags (`--min`, `--min-branch`, `--compact`, `--output`, `--base`, `--show-lines`, `--report-format`, `--html-open`, `--output-dir`) and exact help/usage/error text. | must |
| FR-7 | Implement `gdtools coverage diff` and `diff --patch`: baseline load/save, `--fail-on-regression`, `--show-lines`, `--report-format`; for `--patch` use git merge-base + diff to compute changed lines, `--patch-fail-under`, `--patch-annotations`, and the upstream incompatibility errors (`--patch-fail-under requires --patch`, `--patch-annotations requires --patch`, `--show-lines is not compatible with --patch`). | must |
| FR-8 | Implement `gdtools coverage run` playtest: `GD_TOOLS_COVERAGE_PLAYTEST=1`, `GD_TOOLS_COVERAGE_PLAYTEST_INTERVAL`, `GD_TOOLS_COVERAGE_OUTPUT`, `--scene`, `--timeout`, `--min`, `--min-branch`, `--report-format`; resolve main scene from `project.godot` when `--scene` is omitted, launch windowed Godot subprocess, auto-close on timeout, surface the upstream `[Error] No scene to playtest.` diagnostic, and generate reports. | must |
| FR-9 | Implement coverage flag validation rules in `test_validation.blood` (PRE_CONFIG exclusive rules for coverage/watch/changed, POST_CONFIG threshold rules, PRE_DISPATCH addon gate) with upstream `Error: ` prefix, first-violation-wins order, and exact messages. | must |
| FR-10 | Keep `clean` coverage/baseline targets consistent with `.gd-tools/coverage` output layout and update root CLI help/usage for the `coverage` command group. | should |
| FR-11 | Preserve the 13 pinned `compat/goldens/coverage/plans/*` goldens and `baseline.json` byte-stable; add additive opt-in coverage vectors (planner, CLI, reports, diff/patch, playtest error paths, live Godot) under `compat/fixtures/coverage/`, an additive golden directory, and `compat/tests/` without editing `compat/src/gdtools_oracle/*`. | must |
| FR-12 | Sync `docs/native-coverage.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, and `README.md` to retire coverage-deferred notices and document the delivered surface, layout, divergences, and verification commands; commit `verification/integrated.md`. | must |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Cache and environment handling fail open on unwritable, corrupt, or locked stores; user-facing coverage failures report upstream diagnostics rather than panics. |
| NFR-2 | Verification covers all configured layers: `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools`; all six `gdtools_oracle` comparators + `addon-assets --check`; `verify` and `manifest --check`; additive coverage vectors; live Godot 4.8 unittest discovery. |
| NFR-3 | Touch boundary: only `blood/packages/gdtools/*.blood`, additive `compat/fixtures/coverage/`, `compat/goldens/coverage_additive/`, `compat/tests/`, `docs/`, `README.md`, and Conductor state. Never edit `gd-tools/`, `compat/src/gdtools_oracle/*`, pinned addon `.gd`, or existing `compat/goldens/coverage/` files. |
| NFR-4 | No regressions in parser/linter/formatter/test-runner/doctor/lifecycle behaviour, existing goldens, or `blood test` suite; `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` stays clean. |
| NFR-5 | Deterministic output across hash seeds, filesystem traversal orders, and locales; sorted plan/report paths and byte-stable JSON key order. |
| NFR-6 | Worker usage stays within upstream thresholds (`min(8, cpu_count or 1)` workers; ≥4 files and ≥32 KiB total bytes before spawning a process pool) so memory-constrained CI remains viable. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | Blood-generated plans for all 13 pinned fixtures match `compat/goldens/coverage/plans/*.json` byte-for-byte and produce the same `compat/goldens/coverage/baseline.json` observations (`verify` and `manifest --check` pass). | FR-2, FR-11 |
| AC-2 | Invalid `[coverage]` config (`extra="forbid"`, bad `format`, bad `min_percent`) and invalid `--report-format`/`--format` combinations emit exact upstream errors and exit codes. | FR-1, FR-5 |
| AC-3 | `test --coverage` with the pinned addon on a live Godot 4.8 project generates instrumented plan, per-suite and merged `coverage.json`, `coverage_data_path`, and `--show-uncovered` panels identical to upstream; missing coverage addon prints the upstream gate refusal. | FR-3, FR-9 |
| AC-4 | `--min` and `--min-branch` (CLI and `[coverage].min_percent`) fail with the upstream threshold footer and exit code on below-threshold runs, and pass on at-threshold runs. | FR-1, FR-3, FR-5 |
| AC-5 | All six report formats produce byte-identical output/files to upstream on identical merged coverage JSON, including `github-actions` annotations and `html` report layout (modulo documented timestamps/paths). | FR-4, FR-5 |
| AC-6 | `coverage report`, `merge`, `show`, and `save-baseline` match upstream stdout/stderr/exit codes and output files on additive vectors. | FR-6 |
| AC-7 | `coverage diff` detects regressions/additions against a saved baseline with `--fail-on-regression` and `--show-lines`; `--patch` computes changed-line coverage from git merge-base and enforces `--patch-fail-under` and `--patch-annotations` with exact upstream error messages. | FR-7 |
| AC-8 | `coverage run` resolves `run/main_scene`, emits `[Error] No scene to playtest.` when absent, propagates playtest env vars, honours `--timeout` auto-close, and generates reports with threshold gating. | FR-8 |
| AC-9 | Coverage flags conflicting with `--watch`/`--changed` and addon-gate failures emit upstream `Error: ` messages with first-violation-wins ordering. | FR-9 |
| AC-10 | `clean --cache` / `--all` inventory `.gd-tools/coverage` and root `--help` advertises `coverage`. | FR-10 |
| AC-11 | Full verification passes: `blood check && blood lint && blood test && blood build`, all six comparators + `addon-assets --check`, pinned coverage goldens + additive vectors, live Godot 4.8 unittest discovery, and `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` is clean. | NFR-2, NFR-3, NFR-4 |
| AC-12 | Docs are updated (`docs/native-coverage.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`) to reflect delivered coverage support, and `verification/integrated.md` records the exact commands and results. | FR-12 |

## Edge Cases

- Empty project, missing `project.godot`, malformed GDScript syntax, no trackable statements, and `# gd-tools: no cover` (`start` without `end`, `end` without `start`, nested ranges, inline trailing comments).
- Multi-line statements/continuations, ternary and boolean-operator expression anchors, `match` statements, nested functions/classes, and CRLF line endings.
- `PLAN_VERSION` or `INSTRUMENT_CACHE_VERSION` mismatch, corrupt/legacy JSON cache, unwritable `.gd-tools`, and locked SQLite/WAL cache.
- Empty coverage JSON, missing `source_files`, duplicate `res://` paths, omitted targets, and coverage percentages with 0 denominators.
- `--min=0`, `--min-branch=0`, `--format`/`--report-format` conflicts, empty format string, unknown format, `--show-lines` with `--patch`, `--patch-*` without `--patch`, `--html-open` in non-interactive shells.
- Git worktree/detached HEAD and merge-base failure for `coverage diff --patch`; playtest timeout and missing main scene; `--scene` with invalid `res://` path.
- Concurrent worker processes writing `suite-XXXX.coverage.json` into the run artifact directory and merging deterministically.

## Dependencies

- **Tracks:** `20261227-test-runner-execution-parity`, `20261228-test-runner-selection-ordering-artifacts`, `20261228-lint-format-caches-and-parallel-workers` (all archived complete on `main`).
- **External:** Pinned Python `gd-tools` snapshot and `compat/.venv` oracle; live Godot 4.8 binary at `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` for collector proof; `git` for `coverage diff --patch`.

## Open Questions & Assumptions

- **Assumption:** Internal cache storage (SQLite vs JSON) and cache-file naming are implementation choices; cached data and external CLI outputs must match upstream byte-for-byte where documented, per the Blood-native-store precedent from `RM-28 + RM-29`.
- **Assumption:** Additive oracle vectors are opt-in via `GDTOOLS_NATIVE_COMPARE=1` where they extend existing comparator runs, with all baseline vectors and existing coverage goldens unchanged; a dedicated `compat/tests/test_coverage_additive_vectors.py` drives coverage-specific cases without editing `compat/src/gdtools_oracle/*`.
- **Assumption:** No numeric performance target applies (`conductor/product.md`); correctness parity and bounded worker thresholds are the gates.
- **Assumption:** Pinned addon `.gd` coverage assets already implement the upstream `GD_TOOLS_COVERAGE_*` protocol and remain byte-exact under `addon-assets --check`.

## References

- `conductor/roadmap.md` (`RM-10`), `conductor/product.md`, `conductor/workflow.md`
- `docs/cli-contract.md`, `docs/native-test-runner.md`, `docs/native-linter.md`, `docs/native-formatter.md`, `compat/README.md`
- `compat/goldens/coverage/baseline.json`, `compat/goldens/coverage/plans/*.json`, `compat/src/gdtools_oracle/coverage_baselines.py`, `compat/tests/test_coverage_baselines.py`
- `gd-tools/src/gd_tools/coverage/*.py`, `gd-tools/src/gd_tools/commands/{coverage,test,check}.py`, `gd-tools/src/gd_tools/config.py`, `gd-tools/src/gd_tools/addons/gd-tools-coverage/*.gd`
- `blood/packages/gdtools/{test_*,lint_*,format_*,clean,cli,main}.blood`
