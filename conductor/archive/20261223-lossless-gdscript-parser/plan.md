# Implement Lossless GDScript Parser with Spans, Trivia, Diagnostics, and Recovery — Implementation Plan

> **Branch:** `feat/20261223-lossless-gdscript-parser`
> **Base:** `main` @ `ef802ab10cc1ba75def821b2ee7562d2fec1856d`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Lossless Lexer, Trivia, and Source Spans

- **Goal:** Implement the pure-Blood lexical layer with full GDScript token
  coverage, lossless trivia, exact byte spans, and oracle-compatible location
  primitives.
- **Depends on:** none
- **Covers:** FR-1, FR-3, NFR-2, NFR-4
- **Touches:** `blood/packages/gdscript/span.blood`,
  `blood/packages/gdscript/token.blood`,
  `blood/packages/gdscript/lexer.blood`,
  `blood/packages/gdscript/lexer_tests.blood`,
  `blood/packages/gdscript/package.blood`, `blood/packages/gdscript/gdscript.blood`
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** e3a460d
- **Evidence:** conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-1.md

- [x] **P1.T1: Define span, location, token, trivia, and diagnostic record types** — covers: FR-1, FR-3
- [x] **P1.T2: Implement the lossless GDScript lexer** covering keywords/identifiers, numbers, strings (single/double/triple/raw/string-name), node paths, operators/punctuation, comments, whitespace/newlines, indentation/dedent synthetics, continuation lines, and CRLF/NUL/edge inputs — covers: FR-1, FR-3, NFR-4
- [x] **P1.T3: Add lossless reconstruction, ordered non-overlapping span invariants, and lexer tests** over declared edge inputs and representative corpus snippets — covers: FR-1, FR-3, NFR-2

## Phase 2: Typed Lossless CST and Full GDScript Grammar Parser

- **Goal:** Implement the full pinned gdtoolkit 4.8.0 grammar as a strict parser
  producing a typed lossless CST and structured diagnostics, with public API and
  source reconstruction.
- **Depends on:** Phase 1
- **Covers:** FR-2, FR-3, FR-4, NFR-3, NFR-6
- **Touches:** `blood/packages/gdscript/cst.blood`,
  `blood/packages/gdscript/parser.blood`,
  `blood/packages/gdscript/diagnostic.blood`,
  `blood/packages/gdscript/parser_tests.blood`,
  `blood/packages/gdscript/gdscript.blood`
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** a417c3a
- **Evidence:** conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-2.md

- [x] **P2.T1: Implement the typed CST node model, tree storage, traversal/query helpers, trivia accessors, source reconstruction, and public `lex`/`parse_strict` API/options types** — covers: FR-2, FR-4, NFR-6
- [x] **P2.T2: Implement full grammar structure parsing** for declarations, annotations, classes/inner classes, functions/lambdas, properties/accessors, signals, enums, constants/variables, statements, expressions/precedence, match patterns, type hints, node paths, and indentation/continuation rules — covers: FR-2, FR-3, NFR-3
- [x] **P2.T3: Implement strict diagnostic construction and unit tests** for grammar families, rejection paths, accepted-input byte round-trip, span/node coverage, and deterministic output — covers: FR-2, FR-3, FR-4, NFR-2

## Phase 3: Oracle Diagnostic Parity and Native Parser Comparator

- **Goal:** Prove native acceptance, exact strict diagnostic records, and
  accepted-input round-trip parity over the entire committed corpus and declared
  parser edges via a dev-only probe and compat comparator.
- **Depends on:** Phase 2
- **Covers:** FR-5, FR-8, AC-1, AC-2, AC-3, AC-6, NFR-2
- **Touches:** `blood/packages/gdscript/parser.blood`,
  `blood/packages/gdscript/diagnostic.blood`,
  `blood/packages/gdscript/parser_tests.blood`,
  `blood/packages/gdscriptprobe/package.blood`,
  `blood/packages/gdscriptprobe/main.blood`, `blood/workspace.blood`,
  `compat/src/gdtools_oracle/cli.py`,
  `compat/src/gdtools_oracle/parser_compare.py`,
  `compat/tests/test_parser_compare.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 35ebeb6
- **Evidence:** conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-3.md

- [x] **P3.T1: Add the dev-only `gdscriptprobe` workspace member with deterministic observation JSON** for parse status, strict diagnostic records, and lossless round-trip output — covers: FR-8
- [x] **P3.T2: Extend `compat` with `compare-native-parser --binary PATH`** over all 487 corpus entries and 12 edge inputs against `compat/goldens/parser/baseline.json`, with missing/invalid binary and mismatch failures plus unit tests — covers: FR-8, AC-6
- [x] **P3.T3: Reconcile parser/diagnostic behavior to exact oracle parity** for acceptance (461/26 and 5/7), all diagnostic fields/messages/locations/token history, and corpus round-trip; add targeted tests for fixed parity gaps — covers: FR-5, AC-1, AC-2, AC-3, NFR-2

## Phase 4: Error Recovery, Error Nodes, and Configurable Safety Limits

- **Goal:** Implement `parse_recover` with lossless error nodes, boundary
  synchronization, multiple ordered diagnostics, and configurable depth and
  diagnostic limits that never trap or loop.
- **Depends on:** Phase 3
- **Covers:** FR-6, FR-7, NFR-4, AC-4, AC-5
- **Touches:** `blood/packages/gdscript/parser.blood`,
  `blood/packages/gdscript/recovery.blood`,
  `blood/packages/gdscript/recovery_tests.blood`,
  `blood/packages/gdscript/gdscript.blood`
- **Verification:** `cd blood && blood check && blood lint && blood test`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 24a99f1
- **Evidence:** conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-4.md

- [x] **P4.T1: Implement recovering parse mode** with error nodes, strict-compatible first diagnostic, ordered multi-error reporting, synchronization at newline/indent/declaration/statement boundaries, guaranteed progress, and lossless reconstruction — covers: FR-6, AC-4, NFR-4
- [x] **P4.T2: Implement configurable `max_nesting_depth` and `max_diagnostics` options** with generous defaults, structured limit diagnostics, diagnostic truncation, and reconstructible trees — covers: FR-7, AC-5
- [x] **P4.T3: Add recovery, multi-error, fuzz-like malformed-input, and limit tests** proving no traps/hangs, deterministic diagnostics, trivia preservation, and reconstructibility — covers: FR-6, FR-7, AC-4, AC-5, NFR-4

## Phase 5: Parser Contract Docs, CI Parity, and Scope Audit

- **Goal:** Document the parser contract, wire native parser parity into CI with
  pinned tooling, and verify the full Blood/compat/scope regression suite.
- **Depends on:** Phase 4
- **Covers:** FR-9, FR-10, NFR-1, NFR-5, NFR-6, AC-7, AC-8, AC-9
- **Touches:** `docs/parser-contract.md`, `README.md`, `blood/README.md`,
  `compat/README.md`, `.github/workflows/ci.yml`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 3b0c7ad
- **Evidence:** conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-5.md

- [x] **P5.T1: Write `docs/parser-contract.md` and update `README.md`/`blood/README.md`/`compat/README.md`** with public API, grammar/trivia/CST model, spans/locations, diagnostic schema, recovery/limits, parity/divergence policy, probe/comparator workflow, and Linux/RM-18 limits; tech-stack dated note is recorded in primary doc sync — covers: FR-9, NFR-6, AC-7
- [x] **P5.T2: Add native parser parity to CI** with pinned Blood/Python tooling, keeping the Linux Blood job Python-free and preserving existing contract checks — covers: FR-10, AC-8
- [x] **P5.T3: Run the full Blood, probe/comparator, contract, CI-YAML, git-diff, and scope audit** confirming no product Python/`compat` dependency, unchanged `gd-tools/`, unchanged goldens, and recorded evidence — covers: FR-10, NFR-1, NFR-5, AC-8, AC-9

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1–F7 from `review.md`.
- **Depends on:** Phase 5
- **Covers:** F1, F2, F3, F4, F5, F6, F7
- **Touches:** `blood/packages/gdscript/parser.blood`,
  `blood/packages/gdscript/cst.blood`,
  `blood/packages/gdscript/parser_tests.blood`,
  `blood/packages/gdscript/recovery_tests.blood`,
  `compat/src/gdtools_oracle/parser_compare.py`,
  `compat/tests/test_parser_compare.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 1c28b72
- **Evidence:** conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-R1.md

- [x] **R1.T1: Resolve F1 assignment target accepts top-level call expression** — covers: F1
- [x] **R1.T2: Resolve F2 annotation argument accepts bare `as` cast** — covers: F2
- [x] **R1.T3: Resolve F3 keyword-as-name handling** — covers: F3
- [x] **R1.T4: Resolve F4 trailing trivia ordering** — covers: F4
- [x] **R1.T5: Resolve F5 pattern expected terminal names** — covers: F5
- [x] **R1.T6: Resolve F6/F7 Python line-length style findings** — covers: F6, F7

## Phase R2: Review Fixes

- **Goal:** Resolve round-2 review findings F8–F11 from `review.md`.
- **Depends on:** Phase R1
- **Covers:** F8, F9, F10, F11
- **Touches:** `blood/packages/gdscript/parser.blood`,
  `blood/packages/gdscript/parser_tests.blood`,
  `blood/packages/gdscript/recovery_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 37adced
- **Evidence:** conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-R2.md

- [x] **R2.T1: Resolve F8 keyword atoms over-accepted after `return`** — covers: F8
- [x] **R2.T2: Resolve F9 `get`/`set` generic type hints in class vars** — covers: F9
- [x] **R2.T3: Resolve F10 context-sensitive assignment-target expected set** — covers: F10
- [x] **R2.T4: Resolve F11 context-sensitive pattern-atom expected sets** — covers: F11
