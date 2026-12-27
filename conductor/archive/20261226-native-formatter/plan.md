# Implement native formatter with byte parity and safety gates — Implementation Plan

> **Branch:** `feat/20261226-native-formatter`
> **Base:** `main` @ `2b36678a244bb0a667c7ce24bf7876f457358a11`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Native formatter engine, AST view, and core rendering

- **Goal:** `gdtoolkit` has a pure-Blood, tested `format_code` engine that parses with `gdscript`, translates syntax failures, and renders all supported declarations, statements, expressions, annotations, patterns, and types with pinned spacing, indentation, and blank-line layout.
- **Depends on:** none
- **Covers:** FR-1, FR-3, NFR-1, NFR-2, NFR-3, NFR-4, AC-2
- **Touches:** `blood/packages/gdtoolkit/**`
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** a6d5fe6
- **Evidence:** conductor/tracks/20261226-native-formatter/verification/phase-1.md

- [x] **P1.T1: Build formatter source/CST view and error adapter** — covers: FR-3
  - [x] **P1.T1.1: Inspect/traverse the lossless CST and leaves into formatting nodes/tokens with source lines, trivia, and spans**
  - [x] **P1.T1.2: Translate parser failures into structured formatter diagnostics matching the existing pinned error shape; reject unsupported/malformed trees without panics**
- [x] **P1.T2: Implement formatting context and statement/declaration renderers** — covers: FR-1
  - [x] **P1.T2.1: Add formatting context state (indent, output lines, line length, blank-line tracking) and pinned blank-line tables for global/class/block scopes**
  - [x] **P1.T2.2: Render extends/class_name/annotations/signals/enums/classes/vars/consts/properties/accessors/functions and all statements (pass, return, break, breakpoint, continue, expression, docstring, if/elif/else, while, for, match) with pinned indentation and spacing**
- [x] **P1.T3: Implement expression, type, and pattern renderers** — covers: FR-1
  - [x] **P1.T3.1: Render literals (strings/raw/triple/numeric/bool/null), names, node paths, string names, attributes, calls, subscripts, parens, unary/binary/ternary/assignment/await/cast/test expressions, arrays, dicts, lambdas, and type hints with pinned operator/punctuation spacing and precedence-aware layout**
  - [x] **P1.T3.2: Render annotation arguments, match patterns/pattern lists/array/dict patterns, and enum/property/function signatures with pinned token spacing**
- [x] **P1.T4: Add engine unit tests and edge fixtures** — covers: FR-1, FR-3
  - [x] **P1.T4.1: Cover the full construct matrix, blank-line tables, minimal/empty/comment-only sources, CRLF/newline handling, Unicode, tabs/spaces, and repeated formatting idempotence on representative sources**
  - [x] **P1.T4.2: Cover syntax-error inputs and structured error fields without panics; assert `format_code` API defaults/options behavior**

## Phase 2: Wrapping, comments, untouched regions, and safety gates

- **Goal:** formatter output matches pinned line-length wrapping, comment placement, `# gdformat: off/on` preservation, indent options, and all three safety checks report typed violations with correct accept/reject behavior.
- **Depends on:** Phase 1
- **Covers:** FR-2, FR-4, NFR-2, NFR-3, NFR-4, AC-2, AC-3
- **Touches:** `blood/packages/gdtoolkit/**`
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** bc91a98
- **Evidence:** conductor/tracks/20261226-native-formatter/verification/phase-2.md

- [x] **P2.T1: Implement pinned line-length wrapping and continuation layout** — covers: FR-2
  - [x] **P2.T1.1: Implement wrapping decisions for function/class headers, calls, parameters, arrays/dicts, chains, and expressions, including exact-boundary and nested cases**
  - [x] **P2.T1.2: Support configured `max_line_length` and optional `spaces_for_indent` propagation through context/rendering**
- [x] **P2.T2: Implement comments, regions, and final newline behavior** — covers: FR-2
  - [x] **P2.T2.1: Collect and attach inline and standalone comments with pinned offset/indent/order, including EOF/comments-only/blank-line cases**
  - [x] **P2.T2.2: Detect `# gdformat: off/on` marker variants and restore original region lines/bytes exactly, including unclosed/multiple regions**
- [x] **P2.T3: Implement safety checks and typed violations** — covers: FR-4
  - [x] **P2.T3.1: Implement comment-persistence, loosened tree-invariant, and formatting-stability checks with usable violation details/diffs**
  - [x] **P2.T3.2: Expose the public safety API and ensure parse/safety failures are returned cleanly without modifying input state**
- [x] **P2.T4: Add wrapping/comment/safety tests and idempotence matrix** — covers: FR-2, FR-4
  - [x] **P2.T4.1: Cover long lines at/below/above limits, unbreakable tokens, comments on wrapped/multiline constructs, multiline strings, regions, and indent modes**
  - [x] **P2.T4.2: Cover all three safety violations, clean-pass cases, formatted-output parse failure, and repeated-format stability across representative corpus constructs**

## Phase 3: `gdtools format` CLI, runner, diffs, and JSON envelope

- **Goal:** `gdtools format` performs deterministic serial native formatting with pinned discovery/config behavior, mode semantics, skip warnings, unified diffs, messages, root JSON envelope, and exit codes.
- **Depends on:** Phase 2
- **Covers:** FR-5, FR-6, FR-7, FR-8, FR-9, NFR-2, NFR-3, NFR-4, AC-4
- **Touches:** `blood/packages/gdtools/**`
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** b9872ed
- **Evidence:** conductor/tracks/20261226-native-formatter/verification/phase-3.md

- [x] **P3.T1: Implement format config/discovery and serial runner** — covers: FR-6, FR-7
  - [x] **P3.T1.1: Use shared project/config/exclude resolution, deterministic `.gd` discovery/dedup, UTF-8 reading, and CRLF/CR normalization; validate `format.jobs`/`format.cache`/`--jobs`/`--no-cache` without workers or cache**
  - [x] **P3.T1.2: Implement per-file format/safety/skip ordering, default write-only-safe-changed mode, check-mode no-write/early safety behavior, and exact `Warning: Skipping ...` warnings with skipped-file accounting**
- [x] **P3.T2: Register and wire the `format` command** — covers: FR-5
  - [x] **P3.T2.1: Register `format` in root help/dispatch; implement `--check`, `--diff`, `--jobs/-j`, `--no-cache`, path handling, `--check`/`--diff` conflict, option validation, and shared config/usage exit-2 errors**
  - [x] **P3.T2.2: Handle root `--json`, `-p/--project`, `-v/-q`, help, and no-files/all-skipped paths in human and JSON modes**
- [x] **P3.T3: Implement unified diff and human/JSON output** — covers: FR-7, FR-8, FR-9
  - [x] **P3.T3.1: Implement exact captured unified diff bytes over normalized split lines and default/check/diff human summaries, messages, verbose lines, and stream routing**
  - [x] **P3.T3.2: Emit the shared v1 root JSON envelope with command `format` and exact data fields/boolean flags, keeping stdout a single valid envelope**
- [x] **P3.T4: Add CLI and runner tests** — covers: FR-5, FR-6, FR-7, FR-8, FR-9
  - [x] **P3.T4.1: Cover parsing/help/errors/conflicts, config fields/excludes/discovery/dedup/order, project vs cwd, bad paths, invalid UTF-8/unreadable inputs, write failures, jobs/cache validation, and no cache/worker side effects**
  - [x] **P3.T4.2: Cover format/check/diff side effects/counts/warnings/diffs/messages, exit 0/1/2, no-files/all-skipped, root JSON envelope/routing, and untouched files on check/diff/safety failure**

## Phase 4: Native probe and strict formatter parity comparator

- **Goal:** A dev-only pure-Blood `formatprobe` and `compare-native-formatter` comparator prove all committed corpus and runner observations match with full compat tests, structured failures, and unchanged goldens.
- **Depends on:** Phase 3
- **Covers:** FR-10, NFR-1, NFR-2, NFR-4, NFR-5, NFR-6, AC-1, AC-5
- **Touches:** `blood/packages/formatprobe/**`, `blood/workspace.blood`, `compat/src/gdtools_oracle/**`, `compat/tests/**`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** a0c4ff1
- **Evidence:** conductor/tracks/20261226-native-formatter/verification/phase-4.md

- [x] **P4.T1: Add the dev-only native format probe and workspace registration** — covers: FR-10
  - [x] **P4.T1.1: Create `formatprobe` batch JSON probe that reads UTF-8 inputs and emits deterministic direct formatter observations (status, exact output bytes/text, structured errors) for the comparator**
- [x] **P4.T2: Implement `compare-native-formatter`** — covers: FR-10
  - [x] **P4.T2.1: Compare all 487 corpus observations against the committed baseline: 460 exact UTF-8 output files and 27 structured failures using existing normalization/mismatch conventions**
  - [x] **P4.T2.2: Materialize runner fixtures, run `gdtools format` in format/check/diff modes, and compare normalized result fields, stderr, diffs, resulting files, and no-write behavior**
- [x] **P4.T3: Register comparator CLI and compat tests** — covers: FR-10
  - [x] **P4.T3.1: Add `compare-native-formatter --probe PATH --binary PATH` command/help/argument validation and deterministic structured JSON output for missing/invalid binaries, malformed child output, missing baseline, and mismatches**
  - [x] **P4.T3.2: Add compat tests for passing dummies, corpus/fixture mismatches, normalization, missing/malformed inputs, determinism, and missing baseline handling**
- [x] **P4.T4: Reconcile parity gaps without changing pinned goldens** — covers: FR-10
  - [x] **P4.T4.1: Fix engine/CLI/probe discrepancies found by full corpus and runner comparisons, re-run all tests, and verify `gd-tools/` and `compat/goldens/` remain unchanged**

## Phase 5: CI enforcement, documentation, and final verification

- **Goal:** Formatter parity is enforced in CI, docs describe shipped behavior and intentional limits, and all static/unit/contract/scope gates pass.
- **Depends on:** Phase 4
- **Covers:** FR-11, FR-12, NFR-1, NFR-5, NFR-6, AC-6, AC-7
- **Touches:** `.github/workflows/ci.yml`, `README.md`, `blood/README.md`, `docs/cli-contract.md`, `docs/native-formatter.md`, `compat/README.md`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))" && git diff --exit-code origin/main -- gd-tools compat/goldens`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 8915e0a
- **Evidence:** conductor/tracks/20261226-native-formatter/verification/phase-5.md

- [x] **P5.T1: Wire formatter probe build and comparator into CI contract job** — covers: FR-11
  - [x] **P5.T1.1: Add `formatprobe` build and `compare-native-formatter` step beside parser/linter parity; keep existing contract/unit checks intact**
  - [x] **P5.T1.2: Validate workflow YAML and confirm no Python enters product binary build/check steps**
- [x] **P5.T2: Update product and compatibility documentation** — covers: FR-12
  - [x] **P5.T2.1: Document formatter engine API, safety checks, config/CLI options, modes, diffs, warnings, JSON envelope, exit codes, and errors in `docs/native-formatter.md`, `docs/cli-contract.md`, `blood/README.md`, and `README.md`**
  - [x] **P5.T2.2: Document `formatprobe`/comparator usage/evidence, intentional divergences (serial no-cache/no-worker execution, structured config errors, ANSI styling), and deferred cache/parallel follow-up debt in `compat/README.md` and docs**
- [x] **P5.T3: Run final parity and scope audit** — covers: FR-10, FR-11, FR-12, NFR-1, NFR-5, NFR-6
  - [x] **P5.T3.1: Run all configured static/unit/contract/comparator/manifest/CI checks and confirm `gd-tools/` and goldens are untouched**
  - [x] **P5.T3.2: Record follow-up cache/parallel-performance debt at completion and prepare phase evidence**

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1–F4 from round 1.
- **Depends on:** Phase 5
- **Covers:** F1, F2, F3, F4
- **Touches:** `blood/packages/gdtoolkit/formatter.blood`, `blood/packages/gdtoolkit/formatter_tests.blood`, `blood/packages/gdtoolkit/formatter_phase2_tests.blood`, `blood/packages/gdtools/format_command.blood`, `blood/packages/gdtools/format_tests.blood`, `docs/native-formatter.md`, `docs/cli-contract.md`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))" && git diff --exit-code origin/main -- gd-tools compat/goldens`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** a8062be
- **Evidence:** conductor/tracks/20261226-native-formatter/verification/phase-R1.md

- [x] **R1.T1: Fix F1 visual width to count Unicode code points** — covers: F1, FR-1, FR-2, NFR-2
  - [x] **R1.T1.1: Update `fmt_visual_length` in `blood/packages/gdtoolkit/formatter.blood` to iterate code points with tab width 4 and add a boundary wrapping test against pinned gdtoolkit 4.8.0**
- [x] **R1.T2: Fix F2 quiet suppression of no-files message** — covers: F2, FR-8, FR-9
  - [x] **R1.T2.1: Thread `options.quiet` into `format_human_output` and envelope warnings in `blood/packages/gdtools/format_command.blood` and add human/`--json` `-q` tests**
- [x] **R1.T3: Fix F3 and F4 documentation inaccuracies** — covers: F3, F4, FR-12, AC-7
  - [x] **R1.T3.1: Correct default discovery, no-files stdout/stderr routing, and envelope warnings claims in `docs/native-formatter.md` and `docs/cli-contract.md`**

