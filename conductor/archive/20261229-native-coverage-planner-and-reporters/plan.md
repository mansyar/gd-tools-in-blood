# Implement native coverage planner, runtime collection, reporters, and CLI (RM-10) — Implementation Plan

> **Branch:** `feat/20261229-native-coverage-planner-and-reporters`
> **Base:** `main` @ `f65120b`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Frozen Coverage Baselines & Additive Oracle Vectors

- **Goal:** Lock the 13 pinned coverage-plan goldens as byte-stable, inventory upstream coverage CLI/report/diff/playtest expectations, and add opt-in additive coverage vectors that skip until Blood implements each capability.
- **Depends on:** none
- **Covers:** FR-11, NFR-2, AC-1
- **Touches:** `compat/fixtures/coverage/`, `compat/goldens/coverage_additive/`, `compat/tests/test_coverage_additive_vectors.py`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified

- [x] **P1.T1: Inventory frozen coverage goldens** — covers: FR-11, AC-1
  - [x] **P1.T1.1: Confirm 13 `compat/goldens/coverage/plans/*.json` and `baseline.json` hashes remain unchanged**
  - [x] **P1.T1.2: Record upstream planner, CLI, report, diff, and playtest expectation capture helpers**
- [x] **P1.T2: Add additive coverage fixtures and goldens** — covers: FR-11
  - [x] **P1.T2.1: Add `compat/fixtures/coverage/` projects for plan anchors, annotations, thresholds, reports, baseline/diff/patch, and playtest error paths**
  - [x] **P1.T2.2: Add `compat/goldens/coverage_additive/` expectations captured from the pinned Python oracle**
- [x] **P1.T3: Add opt-in additive vector test module** — covers: FR-11, NFR-2
  - [x] **P1.T3.1: Gate Blood comparisons on `GDTOOLS_NATIVE_COMPARE=1` so baseline verification stays green during earlier phases**
  - [x] **P1.T3.2: Cover planner, report formats, coverage CLI subcommands, diff/patch, and live Godot collector paths**
**Result:** verified
**Checkpoint:** ebf216f
**Evidence:** conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-1.md


## Phase 2: `[coverage]` Config, CLI Flag Surface & Validation Rules

- **Goal:** Parse and validate `[coverage]` config with upstream `CoverageConfig` semantics and implement coverage flag validation/exit codes without activating execution yet.
- **Depends on:** Phase 1
- **Covers:** FR-1, FR-9, NFR-2, AC-2, AC-9
- **Touches:** `blood/packages/gdtools/config_schema.blood`, `blood/packages/gdtools/config_tests.blood`, `blood/packages/gdtools/test_options.blood`, `blood/packages/gdtools/test_options_tests.blood`, `blood/packages/gdtools/test_validation.blood`, `blood/packages/gdtools/test_validation_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified

- [x] **P2.T1: Implement `[coverage]` config schema** — covers: FR-1, AC-2
  - [x] **P2.T1.1: Model `enabled`, `min_percent`, `format`, `output_dir`, `exclude`, `test_dirs` with `extra="forbid"`**
  - [x] **P2.T1.2: Validate format membership and `min_percent` bounds with upstream error strings**
  - [x] **P2.T1.3: Add Blood unit tests for valid/invalid config files**
- [x] **P2.T2: Implement coverage CLI options and config fallbacks** — covers: FR-1, AC-2
  - [x] **P2.T2.1: Add `--coverage`, `--min`, `--min-branch`, `--show-uncovered`, `--no-coverage-cache` to `test` and `check` option parsing**
  - [x] **P2.T2.2: Resolve CLI values over `[coverage]` config defaults**
  - [x] **P2.T2.3: Add option parsing and fallback tests**
- [x] **P2.T3: Implement coverage flag validation rules** — covers: FR-9, AC-9
  - [x] **P2.T3.1: Mirror PRE_CONFIG/POST_CONFIG/PRE_DISPATCH exclusivity with `--watch`/`--changed` and coverage addon gate**
  - [x] **P2.T3.2: Preserve upstream `Error: ` prefix and first-violation-wins ordering**
  - [x] **P2.T3.3: Add validation rule tests**
**Result:** verified
**Checkpoint:** 901788f
**Evidence:** conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-2.md


## Phase 3: Static Coverage Plan Generator & Instrument Cache

- **Goal:** Generate `PLAN_VERSION = 10` coverage plans byte-identically to upstream for all 13 pinned fixtures with content-keyed cache reuse.
- **Depends on:** Phase 2
- **Covers:** FR-2, AC-1
- **Touches:** `blood/packages/gdtools/coverage_plan.blood`, `blood/packages/gdtools/coverage_plan_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage`
- **Status:** verified

- [x] **P3.T1: Implement plan JSON schema and versioned cache** — covers: FR-2, AC-1
  - [x] **P3.T1.1: Implement `generate_plan`, `write_plan_json`, `read_plan_json`, `parse_plan_payload` with `PLAN_VERSION = 10` and `INSTRUMENT_CACHE_VERSION = 1`**
  - [x] **P3.T1.2: Use fail-open content-hash instrument cache with `(mtime_ns, size)` fast hits and source `sha256` fallback**
  - [x] **P3.T1.3: Match `compat/goldens/coverage/plans/*.json` key order and values byte-for-byte**
- [x] **P3.T2: Implement GDScript anchor and annotation extraction** — covers: FR-2
  - [x] **P3.T2.1: Port statement/branch anchor visitor, ternary/boolean-operator anchors, and class-member handling**
  - [x] **P3.T2.2: Port `# gd-tools: no cover` line/`start`/`end` annotations, continuation lines, and illegal-line detection**
  - [x] **P3.T2.3: Emit `tracked`, `syntax_skip`, `empty_skip`, and `skipped` file states with sorted deterministic paths**
- [x] **P3.T3: Implement threshold-gated parallel planning and unit tests** — covers: FR-2, NFR-6
  - [x] **P3.T3.1: Dispatch process workers only at ≥4 files and ≥32 KiB with `min(8, cpu_count or 1)` workers**
  - [x] **P3.T3.2: Add Blood unit tests for cache invalidation, malformed sources, and empty projects**
**Result:** verified
**Checkpoint:** 47fc6ad
**Evidence:** conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-3.md


## Phase 4: Coverage Data Model & Six Report Formats

- **Goal:** Parse, merge, summarize, and render coverage data identically to upstream across all six formats with exact threshold gating.
- **Depends on:** Phase 3
- **Covers:** FR-4, FR-5, NFR-5, AC-5
- **Touches:** `blood/packages/gdtools/coverage_data.blood`, `blood/packages/gdtools/coverage_data_tests.blood`, `blood/packages/gdtools/coverage_report.blood`, `blood/packages/gdtools/coverage_report_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage`
- **Status:** verified

- [x] **P4.T1: Implement coverage JSON parsing, merging, and summaries** — covers: FR-4, NFR-5
  - [x] **P4.T1.1: Implement `parse_coverage_payload`, `read_coverage_json`, `write_coverage_json`, `merge_coverage_data`**
  - [x] **P4.T1.2: Implement `compute_summary`, `compute_file_summaries`, omitted targets, and `_format_line_ranges`**
  - [x] **P4.T1.3: Add unit tests for empty, duplicate, corrupt, and merged payloads**
- [x] **P4.T2: Implement six report renderers and format selection** — covers: FR-5, AC-5
  - [x] **P4.T2.1: Render `html`, `lcov`, `cobertura`, `text`, `json`, and `github-actions` reports**
  - [x] **P4.T2.2: Implement `--report-format` repeatable/comma-separated parsing, deprecated `--format` alias, and conflict/empty/unknown errors**
  - [x] **P4.T2.3: Implement uncovered panels, GitHub Actions annotations, and `--html-open` gated on interactive stdout**
  - [x] **P4.T2.4: Implement `--min`/`--min-branch` threshold footer and pass/fail return codes**
**Result:** verified
**Checkpoint:** 1da9634
**Evidence:** conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-4.md


## Phase 5: Test & Check Stage Runtime Coverage Collection

- **Goal:** Collect runtime coverage through the pinned Godot coverage addon during `test --coverage` and `check --coverage`, publish artifacts, and gate exit codes on thresholds.
- **Depends on:** Phase 4
- **Covers:** FR-3, NFR-2, AC-3, AC-4
- **Touches:** `blood/packages/gdtools/test_command.blood`, `blood/packages/gdtools/test_command_tests.blood`, `blood/packages/gdtools/test_orchestrator.blood`, `blood/packages/gdtools/test_orchestrator_tests.blood`, `blood/packages/gdtools/test_process.blood`, `blood/packages/gdtools/test_process_tests.blood`, `blood/packages/gdtools/test_io.blood`, `blood/packages/gdtools/test_io_tests.blood`, `blood/packages/gdtools/test_protocol.blood`, `blood/packages/gdtools/test_protocol_tests.blood`, `blood/packages/gdtools/test_results.blood`, `blood/packages/gdtools/test_results_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified

- [x] **P5.T1: Generate and propagate coverage plan/output env** — covers: FR-3
  - [x] **P5.T1.1: Generate instrumented plan before suite dispatch and set `GD_TOOLS_COVERAGE_PLAN`, `GD_TOOLS_COVERAGE_OUTPUT`, `GD_TOOLS_NATIVE_COVERAGE` in isolated and batched workers**
  - [x] **P5.T1.2: Enforce `check_coverage_addon_gate` refusal wording when the coverage addon is missing**
- [x] **P5.T2: Collect, merge, and publish coverage artifacts** — covers: FR-3, AC-3
  - [x] **P5.T2.1: Read per-suite `suite-XXXX.coverage.json` events and merge into run `coverage.json`**
  - [x] **P5.T2.2: Expose `coverage_data_path` on JSON payloads and include realized coverage files in the artifact index**
  - [x] **P5.T2.3: Print `--show-uncovered` panels and apply `--min`/`--min-branch` threshold footer and exit code**
- [x] **P5.T3: Wire `check --coverage` and add Blood/oracle tests** — covers: FR-3, FR-9, AC-4
  - [x] **P5.T3.1: Reuse test-stage collection in `check --coverage` with upstream failure semantics**
  - [x] **P5.T3.2: Add Blood unit tests for env propagation, addon gate, and threshold failures**
**Result:** verified
**Checkpoint:** abcdf70
**Evidence:** conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-5.md


## Phase 6: `gdtools coverage` Command Group & Diff/Patch

- **Goal:** Deliver the full `gdtools coverage` CLI group with baseline, diff, and git-backed patch coverage matching upstream outputs and errors.
- **Depends on:** Phase 4
- **Covers:** FR-6, FR-7, NFR-2, AC-6, AC-7
- **Touches:** `blood/packages/gdtools/cli.blood`, `blood/packages/gdtools/coverage_command.blood`, `blood/packages/gdtools/coverage_command_tests.blood`, `blood/packages/gdtools/coverage_diff.blood`, `blood/packages/gdtools/coverage_diff_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage`
- **Status:** verified

- [x] **P6.T1: Register `coverage` command group and basic subcommands** — covers: FR-6, AC-6
  - [x] **P6.T1.1: Register `coverage` in root CLI help and dispatch `report`, `merge`, `show`, `save-baseline`**
  - [x] **P6.T1.2: Match upstream option names, help text, stdout/stderr, and exit codes**
  - [x] **P6.T1.3: Add Blood unit tests for report/merge/show/baseline flows**
- [x] **P6.T2: Implement `coverage diff` and `diff --patch`** — covers: FR-7, AC-7
  - [x] **P6.T2.1: Compare current coverage with saved baseline (`--base`, `--show-lines`, `--report-format`, `--fail-on-regression`)**
  - [x] **P6.T2.2: Compute git merge-base/diff changed lines for `--patch` and enforce `--patch-fail-under` and `--patch-annotations`**
  - [x] **P6.T2.3: Emit exact upstream incompatibility errors and handle detached HEAD/merge-base failure**
**Result:** verified
**Checkpoint:** b7581a0
**Evidence:** conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-6.md


## Phase 7: Playtest Runner & Clean/Help Parity

- **Goal:** Implement `gdtools coverage run` windowed playtest coverage and align `clean` and root help with the delivered coverage surface.
- **Depends on:** Phase 6
- **Covers:** FR-8, FR-10, AC-8, AC-10
- **Touches:** `blood/packages/gdtools/coverage_playtest.blood`, `blood/packages/gdtools/coverage_playtest_tests.blood`, `blood/packages/gdtools/clean.blood`, `blood/packages/gdtools/cli_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage`
- **Status:** verified

- [x] **P7.T1: Implement `coverage run` playtest** — covers: FR-8, AC-8
  - [x] **P7.T1.1: Resolve `--scene` or `run/main_scene` from `project.godot` and emit `[Error] No scene to playtest.` when absent**
  - [x] **P7.T1.2: Propagate `GD_TOOLS_COVERAGE_PLAYTEST`, `GD_TOOLS_COVERAGE_PLAYTEST_INTERVAL`, and `GD_TOOLS_COVERAGE_OUTPUT`; launch windowed Godot with `--timeout` auto-close**
  - [x] **P7.T1.3: Generate reports and apply `--min`/`--min-branch` gating after playtest exit**
- [x] **P7.T2: Align `clean` and root help** — covers: FR-10, AC-10
  - [x] **P7.T2.1: Ensure `clean --cache`/`--all` inventory `.gd-tools/coverage` consistently with upstream targets**
  - [x] **P7.T2.2: Verify root `--help` advertises `coverage` and update CLI help tests**
**Result:** verified
**Checkpoint:** f107389
**Evidence:** conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-7.md


## Phase 8: Integrated Verification & Doc Sync

- **Goal:** Record full end-to-end verification evidence and sync all documentation to the delivered coverage surface.
- **Depends on:** Phase 7
- **Covers:** FR-11, FR-12, NFR-1, NFR-2, NFR-3, NFR-4, NFR-5, NFR-6, AC-1, AC-11, AC-12
- **Touches:** `docs/native-coverage.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`, `conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`
- **Status:** verified

- [x] **P8.T1: Run full verification matrix and record evidence** — covers: FR-11, NFR-2, NFR-3, NFR-4, AC-11
  - [x] **P8.T1.1: Run the exact Phase 8 verification command and capture results in `verification/integrated.md`**
  - [x] **P8.T1.2: Confirm pinned coverage goldens, `gd-tools/`, `compat/src/gdtools_oracle/*`, and addon `.gd` are byte-unchanged**
- [x] **P8.T2: Sync documentation** — covers: FR-12, AC-12
  - [x] **P8.T2.1: Write `docs/native-coverage.md` describing planner, config, CLI, layout, caches, and verification**
  - [x] **P8.T2.2: Retire coverage-deferred notices in `docs/cli-contract.md`, `docs/native-test-runner.md`, and `README.md`**
**Result:** verified
**Checkpoint:** 1f2a78b
**Evidence:** conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-8.md
