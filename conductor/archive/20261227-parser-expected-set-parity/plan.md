# Parser expected-set parity (issues #1–#4) — Implementation Plan

> **Branch:** `fix/20261227-parser-expected-set-parity`
> **Base:** `main` @ `d614932c11645e116d15dc80d2678878b67e4d07`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file.

## Phase 1: Additive oracle diagnostic vectors

- **Goal:** exact golden vectors for all four issue reproductions exist and fail
  against the current parser (red proof), with existing 499 checks byte-stable.
- **Depends on:** none
- **Covers:** FR-5, AC-5
- **Touches:** `compat/goldens/parser/*`, `compat/fixtures/parser/*`,
  `compat/tests/test_parser*.py`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests -k parser`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 4ba6349
- **Evidence:** conductor/tracks/20261227-parser-expected-set-parity/verification/phase-1.md

- [x] **P1.T1: Add six exact oracle diagnostic vectors for issues #1–#4** — covers: FR-5
  - [x] **P1.T1.1:** Add semicolon expression and return cases (#1, #2) and inline lambda cases (#3)
  - [x] **P1.T1.2:** Add comparison-operator and attribute-dot pattern cases (#4)
- [x] **P1.T2: Record red-proof comparator mismatch baseline** — covers: AC-5

## Phase 2: Suite-kind context for semicolon statements and returns

- **Goal:** replace previous-token suite inference with a shared explicit
  suite-kind context helper; fix issues #1 and #2.
- **Depends on:** Phase 1
- **Covers:** FR-1, FR-2, NFR-1, AC-1, AC-2
- **Touches:** `blood/packages/gdscript/parser.blood`,
  `blood/packages/gdscript/tests/*`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` (record phase evidence showing remaining mismatches limited strictly to issues #3 and #4)
- **Status:** verified
- **Result:** verified
- **Checkpoint:** c5966e6
- **Evidence:** conductor/tracks/20261227-parser-expected-set-parity/verification/phase-2.md

- [x] **P2.T1: Introduce shared explicit suite-kind context helper** — covers: NFR-1
- [x] **P2.T2: Fix `expected_expr_tail_after_stmt` for indented-suite semicolons** — covers: FR-1, AC-1
- [x] **P2.T3: Fix `expected_return_keyword_error` and add exact Blood diagnostics tests** — covers: FR-2, AC-2

## Phase 3: Inline lambda return-keyword failure point

- **Goal:** reproduce the oracle failure token, location, and expected set for
  inline lambda return-keyword errors (issue #3).
- **Depends on:** Phase 2
- **Covers:** FR-3, AC-3
- **Touches:** `blood/packages/gdscript/parser.blood`,
  `blood/packages/gdscript/tests/*`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` (record phase evidence showing remaining mismatches limited strictly to issue #4)
- **Status:** verified
- **Result:** verified
- **Checkpoint:** e55f01f
- **Evidence:** conductor/tracks/20261227-parser-expected-set-parity/verification/phase-3.md

- [x] **P3.T1: Distinguish inline lambda suites in the return-keyword path** — covers: FR-3
- [x] **P3.T2: Add exact Blood diagnostic tests for both inline lambda cases** — covers: AC-3

## Phase 4: Pattern context dimensions, integrated verification, and issue closure

- **Goal:** add comparison/dot dimensions to `PatternAtomContext` (issue #4),
  prove full zero-mismatch parity and zero regressions, sync docs, and close
  issues #1–#4 with linked evidence.
- **Depends on:** Phase 3
- **Covers:** FR-4, FR-5, NFR-2, NFR-3, AC-4, AC-5
- **Touches:** `blood/packages/gdscript/parser.blood`,
  `blood/packages/gdscript/tests/*`, `compat/goldens/parser/*`,
  `docs/parser-contract.md`,
  `conductor/tracks/20261227-parser-expected-set-parity/verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools`
- **Status:** verified
- **Result:** verified — 499/0 `compare-native-parser`, 0/7 exact vector drift, 319 Blood tests, 135 compat/Godot tests, issues #1–#4 closed
- **Checkpoint:** `772a1ca`
- **Evidence:** `conductor/tracks/20261227-parser-expected-set-parity/verification/phase-4.md`

- [x] **P4.T1: Add `allow_plus`/`allow_tilde` to `PatternAtomContext` and propagate** — covers: FR-4
- [x] **P4.T2: Add exact Blood pattern diagnostic tests** — covers: AC-4
- [x] **P4.T3: Record integrated verification, sync docs, and close issues #1–#4** — covers: FR-5, NFR-2, NFR-3, AC-5
