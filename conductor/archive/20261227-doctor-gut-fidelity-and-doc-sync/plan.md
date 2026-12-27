# `Doctor legacy-GUT fidelity and live doc sync` — Implementation Plan

> **Branch:** `fix/20261227-doctor-gut-fidelity-and-doc-sync`
> **Base:** `main` @ `33a9695bcaf1956ef5be408426a0b6124295ec30`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Additive regression vectors and red proof

- **Goal:** Additive lifecycle fixtures/vectors pin F11/F12 and oracle-equivalent whitespace/directory-kind edges; the existing 37 vectors stay byte-stable; comparator red proof is recorded before any product-code fix.
- **Depends on:** none
- **Covers:** FR-4, FR-5, AC-1, AC-2, AC-3, AC-4
- **Touches:** `compat/fixtures/lifecycle/`, `compat/goldens/lifecycle/`, `compat/tests/`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests -k doctor_legacy_gut` (37-vector comparator stays green; additive comparator records red proof on new vectors only in `verification/phase-1.md`)
- **Status:** verified

- [x] **P1.T1: Add additive lifecycle fixtures for F11 and F12** — covers: FR-4
  - [x] **P1.T1.1: Add `extends   GutTest` and whitespace/tab/CRLF/multiline suite variants without altering existing fixtures**
  - [x] **P1.T1.2: Add a fixture with a plain file at `addons/gut` and no `addons/gut/` directory, plus missing-directory edge**
- [x] **P1.T2: Add additive lifecycle vector document from pinned oracle** — covers: FR-4, AC-1, AC-2, AC-3
  - [x] **P1.T2.1: Register new additive vectors in `compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json` with exact oracle checks; confirm `manifest --check` and `verify` pass with zero golden changes**
  - [x] **P1.T2.2: Assert the existing 37 lifecycle vectors and goldens are byte-identical**
- [x] **P1.T3: Capture red comparator proof** — covers: FR-5, AC-1, AC-2
  - [x] **P1.T3.1: Run the additive comparator (`-k doctor_legacy_gut`) plus `compare-native-lifecycle --binary blood/.blood/bin/gdtools` and record additive mismatches limited to the new F11/F12 vectors in `verification/phase-1.md`**

<!--
**Result:** verified
**Checkpoint:** bab3463
**Evidence:** conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/phase-1.md
-->

## Phase 2: Doctor legacy-GUT fidelity fixes

- **Goal:** Native doctor matches the pinned oracle for F11/F12 and all edge cases, with direct Blood unit tests and a green lifecycle comparator.
- **Depends on:** Phase 1
- **Covers:** FR-1, FR-2, FR-3, FR-5, AC-1, AC-2, AC-3, AC-4, AC-5
- **Touches:** `blood/packages/gdtools/doctor.blood`, `blood/packages/gdtools/*_tests.blood`, `compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json` (single-field red→green toggle `expect_native_mismatches: false` only)
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests -k doctor_legacy_gut`
- **Status:** verified

- [x] **P2.T1: Fix `doctor_has_gut_extends` for arbitrary whitespace** — covers: FR-1, AC-1, AC-3
  - [x] **P2.T1.1: Implement multiline `^\s*extends\s+GutTest(?:\s|$)` semantics in `doctor.blood:250-262`**
- [x] **P2.T2: Fix `doctor_legacy_gut_check` to use directory-kind for `addons/gut`** — covers: FR-2, FR-3, AC-2, AC-3
  - [x] **P2.T2.1: Replace `doctor_file_exists` with a directory-kind predicate at `doctor.blood:315` without changing other checks or `doctor --fix`**
- [x] **P2.T3: Add Blood unit tests and verify green comparator** — covers: FR-5, AC-4, AC-5
  - [x] **P2.T3.1: Add direct unit cases for both functions plus CRLF/tab/multiline/plain-file/missing-dir edges**
  - [x] **P2.T3.2: Run static, unit, build and `compare-native-lifecycle` gate and record checkpoint**

<!--
**Result:** verified
**Checkpoint:** fec031c
**Evidence:** conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/phase-2.md
-->

<!--
Review fixes are appended by `conductor-review` as:

## Phase R1: Review Fixes

- **Goal:** Resolve review findings ...
- **Depends on:** Phase 2
- **Covers:** review findings
- **Touches:** ...
- **Verification:** ...
- **Status:** pending

- [ ] **R1.T1: Resolve <finding ID>** — covers: <finding ID>
-->

## Phase 3: Doc sync, full contract gate and roadmap retirement

- **Goal:** Live docs reconciled, full CI-equivalent comparator/integration gate green, and RM-31 retirement supported by committed evidence.
- **Depends on:** Phase 2
- **Covers:** FR-6, FR-7, FR-8, NFR-1, NFR-2, NFR-3, AC-6, AC-7, AC-8
- **Touches:** `conductor/tech-stack.md`, `README.md`, `docs/native-lifecycle.md`, `conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`
- **Status:** verified

- [x] **P3.T1: Reconcile live docs** — covers: FR-6, AC-7
  - [x] **P3.T1.1: Correct outdated formatter/coverage, style-guide, and status-note claims in `conductor/tech-stack.md` and the remaining-scope claim in `README.md`**
  - [x] **P3.T1.2: Add a legacy-GUT fidelity note to `docs/native-lifecycle.md`; leave archived reviews immutable**
- [x] **P3.T2: Run full CI-equivalent verification and record evidence** — covers: FR-7, NFR-1, NFR-2, AC-6, AC-8
  - [x] **P3.T2.1: Execute every command in the Phase 3 verification gate and write `verification/integrated.md` with outputs and checkout boundaries**
- [x] **P3.T3: Record RM-31 retirement linkage** — covers: FR-8, NFR-3
  - [x] **P3.T3.1: Note the RM-31 retirement handoff to `conductor-roadmap` (executed as `c6857ff`) and confirm no new review findings**

<!--
**Result:** verified
**Checkpoint:** f41c2e9
**Evidence:** conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/integrated.md
-->

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1, F2, F3 without expanding track scope.
- **Depends on:** Phase 3
- **Covers:** F1, F2, F3
- **Touches:** `blood/packages/gdtools/doctor.blood`, `blood/packages/gdtools/doctor_tests.blood`, `compat/tests/test_doctor_legacy_gut_vectors.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`
- **Status:** verified

- [x] **R1.T1: Resolve F1 (stat-based directory check)** — covers: F1, FR-2, AC-2, AC-3
- [x] **R1.T2: Resolve F2 (U+001C–U+001F `\s` parity)** — covers: F2, FR-1, AC-1, AC-3
- [x] **R1.T3: Resolve F3 (Python style guide)** — covers: F3
- [x] **R1.T4: Run full gate and record `verification/phase-R1.md`** — covers: F1, F2, F3, AC-6

<!--
**Result:** verified
**Checkpoint:** 8511be0
**Evidence:** conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/phase-R1.md
-->
