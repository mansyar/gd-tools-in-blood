# Implement native linter with pinned gdtoolkit parity — Implementation Plan

> **Branch:** `feat/20261224-native-linter`
> **Base:** `main` @ `372c86840b769e7f007903630fa052091806fa7d`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Native lint engine, config, and directives

- **Goal:** `gdtoolkit` is a pure-Blood, tested lint engine matching pinned rules, config semantics, inline directives, issue ordering, and syntax-error results.
- **Depends on:** none
- **Covers:** FR-1, FR-2, FR-3, NFR-1, NFR-2, NFR-3, NFR-4, AC-2
- **Touches:** `blood/packages/gdtoolkit/**`
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified

- [x] **P1.T1: Model pinned lint configuration and safe YAML loading** — covers: FR-2
  - [x] **P1.T1.1: Add exact `DEFAULT_CONFIG` values and typed config access/merge behavior**
  - [x] **P1.T1.2: Add safe YAML loading, missing-default fill, unknown-key tolerance, and validation errors for bad YAML/mappings/types/regexes**
- [x] **P1.T2: Implement all pinned rule families in exact evaluation order** — covers: FR-1
  - [x] **P1.T2.1: Implement design, format, and class-definition-order checks with pinned messages and positions**
  - [x] **P1.T2.2: Implement naming, basic, if/return, and misc checks, including disabled rules and configurable patterns/thresholds**
- [x] **P1.T3: Add directive filtering and syntax-error result API** — covers: FR-3, FR-1
  - [x] **P1.T3.1: Implement `# gdlint: ignore/disable/enable` parsing and pinned line/range filtering**
  - [x] **P1.T3.2: Expose the public lint API returning ordered issues or a structured native parser syntax error**
- [x] **P1.T4: Add engine tests and edge fixtures** — covers: FR-1, FR-2, FR-3
  - [x] **P1.T4.1: Cover every rule/rule family, default vs configured behavior, class ordering, and name patterns**
  - [x] **P1.T4.2: Cover directives, whitespace/tabs/multiline strings, Unicode/CRLF/empty source, malformed config, and syntax errors**

**Result:** verified
**Checkpoint:** e2ac825
**Evidence:** conductor/tracks/20261224-native-linter/verification/phase-1.md

## Phase 2: `gdtools lint` CLI, runner, and report formats

- **Goal:** `gdtools lint` performs deterministic serial linting with pinned discovery, config resolution, result/exit semantics, envelope routing, and exact report bytes.
- **Depends on:** Phase 1
- **Covers:** FR-4, FR-5, FR-6, FR-7, FR-8, FR-9, NFR-1, NFR-2, NFR-3, NFR-4, AC-3, AC-4, AC-5
- **Touches:** `blood/packages/gdtools/**`
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified

- [x] **P2.T1: Implement lint config and path discovery** — covers: FR-5, FR-6
  - [x] **P2.T1.1: Resolve explicit/project-root/cwd-walking `gdlintrc`/`.gdlintrc` and structured config errors**
  - [x] **P2.T1.2: Discover default/explicit paths with `lint.exclude`, recursion, deterministic de-duplication/order, and skipped-file warnings**
- [x] **P2.T2: Implement serial runner and issue mapping** — covers: FR-6, FR-7
  - [x] **P2.T2.1: Execute files serially, preserve pinned result ordering, map syntax errors to `SYNTAX_ERROR`, and skip unreadable/non-UTF-8 files**
  - [x] **P2.T2.2: Accept and validate `--jobs`/`--no-cache`/config job-cache fields without workers or persistent cache, and set exit 0/1/2 semantics**
- [x] **P2.T3: Register and wire the `lint` command** — covers: FR-4, FR-9
  - [x] **P2.T3.1: Parse `lint` paths/options, `--fix` warning/no-op, root flags, help, usage errors, and root `--json` envelope/stderr routing**
- [x] **P2.T4: Implement all four exact report renderers** — covers: FR-8
  - [x] **P2.T4.1: Implement text, JSON, SARIF 2.1.0, and GitHub Actions renderers with pinned ordering, escaping, paths, clean/no-file forms, and bytes**
- [x] **P2.T5: Add CLI and renderer unit tests** — covers: FR-4, FR-5, FR-6, FR-7, FR-8, FR-9
  - [x] **P2.T5.1: Cover CLI parsing/errors/help/envelopes, config discovery, discovery/excludes, exit codes, skip warnings, and jobs/cache flags**
  - [x] **P2.T5.2: Cover exact report bytes, issue sorting, escaping, syntax-error rendering, root JSON conflicts, and fix/no-op side effects**

**Result:** verified
**Checkpoint:** 9425a7b
**Evidence:** conductor/tracks/20261224-native-linter/verification/phase-2.md

## Phase 3: Native probe and strict linter parity comparator

- **Goal:** Direct observations and CLI runner fixtures compare strictly against the committed linter baseline, with full compat test coverage for pass/fail/error paths.
- **Depends on:** Phase 2
- **Covers:** FR-10, NFR-2, NFR-5, NFR-6, AC-1, AC-5, AC-6
- **Touches:** `blood/packages/lintprobe/**`, `blood/workspace.blood`, `compat/src/gdtools_oracle/**`, `compat/tests/**`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build lintprobe.main -o .blood/bin/lintprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools`
- **Status:** verified

- [x] **P3.T1: Add the dev-only native lint probe and workspace registration** — covers: FR-10
  - [x] **P3.T1.1: Build a batch JSON probe emitting direct linter observations for provided configs/inputs, including structured syntax errors**
- [x] **P3.T2: Implement `compare-native-linter`** — covers: FR-10
  - [x] **P3.T2.1: Materialize configs/edge inputs and compare all 487×2 + 6×2 direct observations with path/error normalization**
  - [x] **P3.T2.2: Run the CLI against runner fixtures and compare results, four report formats, normalized paths, exit codes, and JSON envelopes**
- [x] **P3.T3: Register comparator CLI and unit tests** — covers: FR-10
  - [x] **P3.T3.1: Add command/help/error handling and structured mismatch output for missing/invalid binaries and malformed child output**
  - [x] **P3.T3.2: Add compat tests for passing dummies, direct/fixture mismatches, deterministic reports, missing binaries, and normalization**
- [x] **P3.T4: Reconcile any parity gaps without changing pinned goldens** — covers: FR-10

**Result:** verified
**Checkpoint:** 5582909
**Evidence:** conductor/tracks/20261224-native-linter/verification/phase-3.md

## Phase 4: CI enforcement, documentation, and final verification

- **Goal:** linter parity is enforced in CI, docs describe the shipped behavior and intentional limits, and the full static/unit/contract/scope gates pass.
- **Depends on:** Phase 3
- **Covers:** FR-10, FR-11, FR-12, NFR-1, NFR-6, AC-6, AC-7
- **Touches:** `.github/workflows/ci.yml`, `README.md`, `blood/README.md`, `docs/cli-contract.md`, `docs/native-linter.md`, `compat/README.md`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build lintprobe.main -o .blood/bin/lintprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))" && git diff --exit-code origin/main -- gd-tools compat/goldens`
- **Status:** verified

- [x] **P4.T1: Wire linter probe build and comparator into CI contract job** — covers: FR-11
  - [x] **P4.T1.1: Add build step for `lintprobe` and run `compare-native-linter` beside parser parity**
  - [x] **P4.T1.2: Validate workflow YAML and confirm existing parser/contract steps remain intact**
- [x] **P4.T2: Update product and compatibility documentation** — covers: FR-12
  - [x] **P4.T2.1: Document lint engine API, config/gdlintrc resolution, rules, directives, CLI options, envelopes, exit codes, formats, and errors**
  - [x] **P4.T2.2: Document comparator commands/evidence, intentional divergences (structured config errors, ANSI styling), serial/no-cache behavior, and follow-up debt**
- [x] **P4.T3: Run final parity and scope audit** — covers: FR-10, FR-11, FR-12, NFR-1, NFR-6
  - [x] **P4.T3.1: Run all configured static/unit/contract checks, comparator, manifest verification, and confirm `gd-tools/` and goldens are untouched**
  - [x] **P4.T3.2: Record follow-up cache/parallel-performance debt at completion and prepare phase evidence**

**Result:** verified
**Checkpoint:** 26f3ce2
**Evidence:** conductor/tracks/20261224-native-linter/verification/phase-4.md

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1–F2 from round 1 while preserving pinned parity and documented scope limits.
- **Depends on:** Phase 4
- **Covers:** F1, F2
- **Touches:** `blood/packages/gdtoolkit/regex.blood`, `blood/packages/gdtoolkit/config.blood`, `blood/packages/gdtoolkit/tests.blood`, `blood/packages/gdtools/lint_runner.blood`, `blood/packages/gdtools/lint_tests.blood`, `docs/native-linter.md`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build lintprobe.main -o .blood/bin/lintprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && git diff --exit-code origin/main -- gd-tools compat/goldens`
- **Status:** verified

- [x] **R1.T1: Resolve F1 naming regex Python semantics** — covers: F1
- [x] **R1.T2: Resolve F2 skipped-file warning bytes** — covers: F2

**Result:** verified
**Checkpoint:** da50412
**Evidence:** conductor/tracks/20261224-native-linter/verification/phase-R1.md

<!--
The primary appends after acceptance:
**Result:** verified
**Checkpoint:** <short-sha>
**Evidence:** conductor/tracks/20261224-native-linter/verification/phase-1.md
-->
