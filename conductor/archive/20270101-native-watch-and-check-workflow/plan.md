# Implement native watch mode and combined check workflow (RM-11) — Implementation Plan

> **Branch:** `feat/20270101-native-watch-and-check-workflow`
> **Base:** `main` @ `f65120b33f6ac4798ef88b3c32cd4c445980f02b`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Watch/change flags, validation rules, and git change collection

- **Goal:** `gdtools test` accepts and validates `--watch`, `--changed`, and `--base` with exact upstream staged errors, and `--changed` / `--changed --base <ref>` collect the exact upstream git path sets.
- **Depends on:** none
- **Covers:** FR-4, FR-5, AC-3, AC-4, NFR-5
- **Touches:** `blood/packages/gdtools/test_options.blood`, `blood/packages/gdtools/test_options_tests.blood`, `blood/packages/gdtools/test_validation.blood`, `blood/packages/gdtools/test_validation_tests.blood`, `blood/packages/gdtools/changes.blood`, `blood/packages/gdtools/changes_tests.blood`, `compat/fixtures/changed/`, `compat/goldens/changed_additive/`, `compat/tests/test_changed_additive.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 5d33aaf
- **Evidence:** conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-1.md

- [x] **P1.T1: Add watch/change CLI options and upstream help** — covers: FR-4, AC-3
  - [x] **P1.T1.1: Declare `--watch`, `--changed`, `--base` in test options and help text**
  - [x] **P1.T1.2: Add option parsing tests for flag forms and `--base` value**
- [x] **P1.T2: Enforce upstream staged flag validation rules** — covers: FR-4, AC-3
  - [x] **P1.T2.1: Add `--base requires --changed.`, `--changed and --watch`, and `--shard and --watch` PRE_CONFIG rules**
  - [x] **P1.T2.2: Add `--watch` CI=true and forbidden path arguments PRE_DISPATCH rules**
  - [x] **P1.T2.3: Verify first-violation-wins `Error: ` prefix and exit 2**
- [x] **P1.T3: Implement git working-tree and base-ref change collection** — covers: FR-5, AC-4
  - [x] **P1.T3.1: Parse `git status --porcelain` (staged, unstaged, untracked, deleted, renamed)**
  - [x] **P1.T3.2: Resolve `git merge-base <ref> HEAD` and `git diff --name-only`**
  - [x] **P1.T3.3: Emit exit-2 `GitChangeError` outside git or on unknown ref, plus no-change notices**
- [x] **P1.T4: Add additive change-collection vectors** — covers: FR-5, AC-4, NFR-5
  - [x] **P1.T4.1: Build deterministic fixture git repos and expected path sets**
  - [x] **P1.T4.2: Run pinned baseline and additive vector parity**

## Phase 2: Dependency graph, change mapping, and watch scope

- **Goal:** Pure-Blood dependency graph, change-to-suite mapping, and watch-scope resolution reproduce upstream transitive selection and file filtering deterministically.
- **Depends on:** Phase 1
- **Covers:** FR-6, FR-7, AC-5, NFR-1
- **Touches:** `blood/packages/gdtools/watch_scope.blood`, `blood/packages/gdtools/watch_dep_graph.blood`, `blood/packages/gdtools/watch_mapping.blood`, `blood/packages/gdtools/watch_scope_tests.blood`, `blood/packages/gdtools/watch_dep_graph_tests.blood`, `blood/packages/gdtools/watch_mapping_tests.blood`, `compat/fixtures/watch_graph/`, `compat/tests/test_watch_graph_additive.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 306f69f
- **Evidence:** conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-2.md

- [x] **P2.T1: Port watch scope filtering and sorted watched-file snapshot** — covers: FR-7, AC-6
  - [x] **P2.T1.1: Implement suffix/config rules and `WATCH_EXCLUDES` prefix/bare matching**
  - [x] **P2.T1.2: Implement `is_watched_path`, `resolve_watched_files`, and `classify_event`**
- [x] **P2.T2: Port the static GDScript/scene/resource dependency graph** — covers: FR-6, AC-5
  - [x] **P2.T2.1: Parse `preload`/`load`/`extends`/`class_name`, `[ext_resource]`, and `project.godot` autoloads**
  - [x] **P2.T2.2: Resolve `res://`, relative, and absolute paths and build transitive dependency closure**
- [x] **P2.T3: Port change classification and suite selection** — covers: FR-6, AC-5
  - [x] **P2.T3.1: Classify runtime, global-config, and ignored paths**
  - [x] **P2.T3.2: Select transitive suites in discovery order with unmapped fallback and upstream notices**
- [x] **P2.T4: Add deterministic graph/mapping/scope unit and additive vector coverage** — covers: FR-6, FR-7, AC-5, NFR-1
  - [x] **P2.T4.1: Unit-test transitive helpers, scenes, resources, autoloads, excludes, and global config**
  - [x] **P2.T4.2: Compare additive fixture selection against pinned Python oracle**

## Phase 3: Watch event source, coalescer, loop, and TTY hotkeys

- **Goal:** Blood-native event source, debounce/coalescing state machine, watch loop, and TTY key dispatch reproduce upstream run scheduling and interactive commands without a real terminal in tests.
- **Depends on:** Phase 2
- **Covers:** FR-7, FR-8, FR-9, AC-6, AC-7, NFR-1, NFR-2
- **Touches:** `blood/packages/gdtools/watch_events.blood`, `blood/packages/gdtools/watch_coalescer.blood`, `blood/packages/gdtools/watch_loop.blood`, `blood/packages/gdtools/watch_keys.blood`, `blood/packages/gdtools/watch_loop_tests.blood`, `compat/tests/test_watch_loop_additive.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 6634787
- **Evidence:** conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-3.md

- [x] **P3.T1: Implement Blood-native in-scope event source** — covers: FR-7, AC-6, NFR-2
  - [x] **P3.T1.1: Poll with 0.1s ticks, filter suffixes/excludes, and emit modified/created/moved/deleted events**
  - [x] **P3.T1.2: Use atomic-save move destination paths and never raise from event callbacks**
- [x] **P3.T2: Port `RunCoalescer` debounce state machine** — covers: FR-8, AC-6, NFR-1
  - [x] **P3.T2.1: Implement 0.5s debounce, pending/running/dirty-during-run/due-immediately transitions**
  - [x] **P3.T2.2: Add injectable-clock tests for bursts and mid-run changes**
- [x] **P3.T3: Port watch loop and key dispatch** — covers: FR-8, FR-9, AC-7, NFR-1, NFR-2
  - [x] **P3.T3.1: Implement injectable event/clock/sleep/output loop and failure-tolerant rerun reporting**
  - [x] **P3.T3.2: Implement `a`/`f`/`r`/Enter/`q` dispatch, TTY-only activation, `CI=true` bypass, and safe cbreak restore**
- [x] **P3.T4: Add loop and key-dispatch additive vectors** — covers: FR-8, FR-9, AC-6, AC-7
  - [x] **P3.T4.1: Drive hotkeys and coalescer with deterministic injected clocks and key sources**
  - [x] **P3.T4.2: Verify banner, keys hint, and clean Ctrl+C/q exit 0**

## Phase 4: Watch session and test-runner integration

- **Goal:** `gdtools test --watch` and `gdtools test --changed` execute narrowed suites through the native pipeline with forwarded flags, preserved session seed, and exact upstream notices.
- **Depends on:** Phase 3
- **Covers:** FR-5, FR-6, FR-10, AC-4, AC-5, AC-8, NFR-5
- **Touches:** `blood/packages/gdtools/watch_session.blood`, `blood/packages/gdtools/test_command.blood`, `blood/packages/gdtools/test_command_tests.blood`, `blood/packages/gdtools/test_orchestrator.blood`, `compat/fixtures/watch_session/`, `compat/goldens/watch_session_additive/`, `compat/tests/test_watch_session_additive.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 171dbb4
- **Evidence:** conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-4.md

- [x] **P4.T1: Implement `--changed` suite narrowing in the native test command** — covers: FR-5, FR-6, AC-4, AC-5
  - [x] **P4.T1.1: Wire `collect_changed_files` and `select_for_changes` into discovery**
  - [x] **P4.T1.2: Emit no-change, selection-count, ignored, and unmapped-fallback notices**
- [x] **P4.T2: Implement `run_watch_mode` session orchestration** — covers: FR-9, FR-10, AC-8
  - [x] **P4.T2.1: Validate Godot startup, print banner, re-resolve watched files each snapshot, and preserve session seed**
  - [x] **P4.T2.2: Forward all execution flags and narrow multi-suite runs via exact `suite_paths`**
  - [x] **P4.T2.3: Report per-run failures without aborting; exit 0 on clean Ctrl+C or `q`**
- [x] **P4.T3: Wire `test` dispatch to watch mode and add additive session vectors** — covers: FR-10, AC-8, NFR-5
  - [x] **P4.T3.1: Dispatch watch after config/flag/env validation with watch JSON payload**
  - [x] **P4.T3.2: Verify additive narrowed-run and live Godot compat results**

## Phase 5: Combined `check` staged pipeline and aggregate reporting

- **Goal:** `gdtools check` runs format → lint → test with exact option forwarding, fail-fast/skip reasons, aggregate exit codes, and all four report formats.
- **Depends on:** Phase 4
- **Covers:** FR-1, FR-2, FR-3, AC-1, AC-2, NFR-1, NFR-6
- **Touches:** `blood/packages/gdtools/check_command.blood`, `blood/packages/gdtools/check_report.blood`, `blood/packages/gdtools/check_command_tests.blood`, `blood/packages/gdtools/cli.blood`, `compat/fixtures/check/`, `compat/goldens/check_additive/`, `compat/tests/test_check_additive.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 4903fa4
- **Evidence:** conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-5.md

- [x] **P5.T1: Implement check CLI options and sequential stage execution** — covers: FR-1, FR-2, AC-1
  - [x] **P5.T1.1: Declare paths, `--skip-*`, `--coverage`, `--changed`, `--fail-fast`, `--no-cache`, `-j/--jobs`, `--report-format`**
  - [x] **P5.T1.2: Execute format → lint → test with shared file discovery and option forwarding**
  - [x] **P5.T1.3: Map pass/fail/error/all-skipped/config-error to exit 0/1/2 and exact skip/fail-fast reasons**
- [x] **P5.T2: Implement aggregate JSON, text, SARIF, and GitHub Actions reports** — covers: FR-3, AC-2, NFR-6
  - [x] **P5.T2.1: Emit exact envelope data keys and text summary/status lines**
  - [x] **P5.T2.2: Emit SARIF via `format_sarif_report` and GitHub Actions annotations with stderr summary**
- [x] **P5.T3: Add check additive vectors and unit tests** — covers: FR-1, FR-2, FR-3, AC-1, AC-2
  - [x] **P5.T3.1: Cover all-skip usage error, config error, fail-fast, stage failure, and all-pass**
  - [x] **P5.T3.2: Compare all four report formats against additive pinned-Python expectations**

## Phase 6: Full additive oracle parity and pinned-baseline protection

- **Goal:** Every oracle comparator, additive vector, and pinned baseline passes with zero edits to upstream or oracle sources.
- **Depends on:** Phase 5
- **Covers:** FR-11, AC-9, NFR-2, NFR-3, NFR-5
- **Touches:** `compat/fixtures/watch_check_contract/`, `compat/goldens/watch_check_additive/`, `compat/tests/test_watch_check_contract.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 99352fa
- **Evidence:** conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-6.md

- [x] **P6.T1: Consolidate additive watch/check contract vectors** — covers: FR-11, AC-9
  - [x] **P6.T1.1: Add opt-in additive CLI vectors under `GDTOOLS_NATIVE_COMPARE=1`**
  - [x] **P6.T1.2: Verify pinned golden and corpus byte-stability**
- [x] **P6.T2: Run full verification matrix** — covers: AC-9, NFR-2, NFR-3, NFR-5
  - [x] **P6.T2.1: Execute all oracle comparators, addon-assets check, and both unittest suites**
  - [x] **P6.T2.2: Assert zero diff in `gd-tools/`, `compat/src/gdtools_oracle/`, and pinned baselines**

## Phase 7: Documentation and roadmap sync with integrated verification

- **Goal:** Documentation, README, and roadmap accurately describe the delivered watch/check/changed workflow and all integrated checks pass on the final tree.
- **Depends on:** Phase 6
- **Covers:** FR-12, AC-10, AC-11, AC-12, NFR-3, NFR-4
- **Touches:** `docs/native-watch-and-check.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`, `conductor/roadmap.md`, `conductor/tracks/20270101-native-watch-and-check-workflow/verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** e30d855
- **Evidence:** conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-7.md

- [x] **P7.T1: Document native watch/check/changed workflow** — covers: FR-12, AC-11
  - [x] **P7.T1.1: Add `docs/native-watch-and-check.md` and sync `docs/cli-contract.md` + `docs/native-test-runner.md`**
  - [x] **P7.T1.2: Correct stale `README.md` status and coverage/deferred claims**
- [x] **P7.T2: Retire roadmap items and audit touch boundary** — covers: FR-12, AC-11, AC-12, NFR-4
  - [x] **P7.T2.1: Retire RM-11 and stale shipped roadmap rows**
  - [x] **P7.T2.2: Confirm all edits remain inside NFR-4 touch boundary**
- [x] **P7.T3: Record integrated verification evidence** — covers: AC-10, NFR-3, NFR-5
  - [x] **P7.T3.1: Capture final full-matrix results in `verification/integrated.md`**

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1, F2, F3, F4, F5, F6.
- **Depends on:** Phase 7
- **Covers:** F1, F2, F3, F4, F5, F6
- **Touches:** `blood/packages/gdtools/watch_loop.blood`, `blood/packages/gdtools/watch_loop_tests.blood`, `blood/packages/gdtools/watch_session.blood`, `blood/packages/gdtools/check_command.blood`, `blood/packages/gdtools/test_command.blood`, `compat/fixtures/watch_check_contract/`, `compat/goldens/check_additive/`, `compat/goldens/watch_check_additive/`, `compat/tests/test_watch_check_contract.py`, `compat/tests/test_watch_session_additive.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 2b6541e
- **Evidence:** conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-R1.md

- [x] **R1.T1: Resolve F1 (live `f` failed-suite name/path mismatch)** — covers: F1
- [x] **R1.T2: Resolve F2 (check exit code monotone max)** — covers: F2
- [x] **R1.T3: Resolve F3 (consume all watch events per tick)** — covers: F3
- [x] **R1.T4: Resolve F4 (watch infrastructure error stream)** — covers: F4
- [x] **R1.T5: Resolve F5 and F6 (dead branches and `-j=2` validation)** — covers: F5, F6

## Phase R2: Review Fixes

- **Goal:** Resolve review finding N1 (direct unit coverage for monotone check stage exit-code max).
- **Depends on:** Phase R1
- **Covers:** N1
- **Touches:** `blood/packages/gdtools/check_command_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** d692e92
- **Evidence:** conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-R2.md

- [x] **R2.T1: Resolve N1 (direct `check_max_stage_code` unit tests)** — covers: N1
