# Implementation Plan: Shared-CLI repr escaping and discovery order parity (RM-19 + RM-21)

## Overview

Four sequential phases that retire RM-19 and RM-21 while keeping every edited path strictly disjoint from in-flight RM-10 (`20261229-native-coverage-planner-and-reporters`). Each phase has one verifiable outcome and a phase-ending verification command covering static, unit, contract, and (from Phase 2 onward) live Godot layers.

## Phase 1: Unicode-aware `python_str_repr` and generated range table

- **Goal:** `blood/packages/gdtools/config.blood` produces byte-exact pinned-Python `repr()` for arbitrary valid UTF-8 strings, including all non-printable Unicode categories.
- **Depends on:** none
- **Covers:** FR-1, FR-2, FR-3, NFR-1, NFR-2, AC-1, AC-2, AC-3
- **Touches:** `blood/packages/gdtools/config_unicode.blood`, `blood/packages/gdtools/config.blood`, `blood/packages/gdtools/config_repr_tests.blood`
- **Verification:**
  ```bash
  (cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests
  ```
- **Status:** verified
- **Result:** verified
- **Checkpoint:** c067353
- **Evidence:** conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/verification/phase-1.md

Tasks:
- [x] **P1.T1: Generate non-printable Unicode range table from pinned oracle** — covers: FR-2, NFR-1, AC-1
  - [x] **P1.T1.1: Derive sorted codepoint ranges for categories `Cc`, `Cf`, `Cs`, `Co`, `Cn`, `Zl`, `Zp` from `compat/.venv/bin/python` `unicodedata` over `[0, 0x110000)`** — covers: FR-2, AC-1
  - [x] **P1.T1.2: Emit deterministic pure-Blood `config_unicode.blood` with a binary-search range predicate and no runtime Python/FFI dependency** — covers: FR-2, NFR-1, AC-1
- [x] **P1.T2: Rewrite `python_str_repr` over `.chars()` codepoints** — covers: FR-1, FR-3, AC-1, AC-2, AC-3
  - [x] **P1.T2.1: Preserve quote selection, `\\`, chosen quote, `\t`, `\n`, `\r`, and `\xNN` ASCII control escaping** — covers: FR-1, AC-3
  - [x] **P1.T2.2: Escape all non-printable codepoints ≥ U+00A0 as lowercase `\xNN` / `\uNNNN` / `\UNNNNNNNN`, leaving printable Unicode raw** — covers: FR-1, AC-1, AC-2, AC-3
  - [x] **P1.T2.3: Verify `value_repr` / `make_issue` propagate the new repr unchanged through `config show --json`, `config validate --json`, and root JSON error envelopes** — covers: FR-3, AC-2
- [x] **P1.T3: Add Blood unit tests in new `config_repr_tests.blood`** — covers: FR-7, AC-1, AC-2, AC-3
  - [x] **P1.T3.1: Cover both quote branches, ASCII controls, C1 controls, Zl/Zp, Cf, private use, unassigned BMP/astral, U+10FFFF, and printable non-ASCII** — covers: FR-7, AC-1, AC-3
  - [x] **P1.T3.2: Record exact Phase 1 verification output in `verification/phase-1.md`** — covers: NFR-4, AC-8, AC-9, AC-10

## Phase 2: Additive RM-19 contract vectors and red proof

- **Goal:** Byte-exact `input_value` parity is proven against the pinned Python oracle through additive vectors while all 98 pinned contract vectors stay byte-stable.
- **Depends on:** Phase 1
- **Covers:** FR-4, NFR-3, NFR-4, AC-4, AC-5, AC-8, AC-9, AC-10
- **Touches:** `compat/fixtures/config_repr/`, `compat/goldens/config_repr_additive/`, `compat/tests/test_config_repr_vectors.py`, `verification/phase-2.md`
- **Verification:**
  ```bash
  (cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests
  ```
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `6224939`
- **Evidence:** `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/verification/phase-2.md`

Tasks:
- [x] **P2.T1: Author additive config-repr fixtures and pinned expectations** — covers: FR-4, NFR-3, AC-4, AC-5
  - [x] **P2.T1.1: Create `compat/fixtures/config_repr/` invalid TOML files containing non-printable Unicode in string and key positions** — covers: FR-4, AC-2
  - [x] **P2.T1.2: Generate `compat/goldens/config_repr_additive/` expectations from pinned Python and verify exact `input_value` for `config show --json`, `config validate --json`, and root JSON errors** — covers: FR-4, AC-2, AC-4
- [x] **P2.T2: Add additive comparator tests** — covers: FR-4, NFR-3, AC-4, AC-5
  - [x] **P2.T2.1: Add `compat/tests/test_config_repr_vectors.py` following the `GDTOOLS_NATIVE_COMPARE=1` additive pattern using `blood/.blood/bin/gdtools`** — covers: FR-4, NFR-3, AC-5
  - [x] **P2.T2.2: Record a red proof showing an unescaped build fails the additive vector, then the green proof in `verification/phase-2.md`** — covers: AC-5
  - [x] **P2.T2.3: Run an exhaustive codepoint smoke comparison against pinned Python `repr()` for `[0, 0x110000)` excluding surrogates** — covers: AC-1

## Phase 3: RM-21 decision, docs, and additive discovery-order proof

- **Goal:** Sorted-order traversal is formally documented as an intentional pure-Blood divergence and verified by an additive discovery-order vector.
- **Depends on:** Phase 2
- **Covers:** FR-5, FR-6, FR-7, NFR-2, AC-6, AC-7
- **Touches:** `docs/cli-contract.md`, `compat/fixtures/discovery_order/`, `compat/goldens/discovery_order_additive/`, `compat/tests/test_discovery_order_vectors.py`, `blood/packages/gdtools/discovery_order_tests.blood`, `verification/phase-3.md`
- **Verification:**
  ```bash
  (cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests
  ```
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `4c8ce3f`
- **Evidence:** `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/verification/phase-3.md`

Tasks:
- [x] **P3.T1: Document RM-21 accepted divergence and RM-19 repr rules** — covers: FR-6, AC-7
  - [x] **P3.T1.1: Update `input_value` repr note in `docs/cli-contract.md` with full Unicode-category escaping** — covers: FR-6, AC-7
  - [x] **P3.T1.2: Replace RM-21 "Medium debt / may still differ" wording in `docs/cli-contract.md` with the accepted intentional sorted-order divergence decision** — covers: FR-5, FR-6, AC-7
- [x] **P3.T2: Add additive discovery-order vector and Blood unit tests** — covers: FR-5, FR-7, NFR-2, AC-6
  - [x] **P3.T2.1: Create `compat/fixtures/discovery_order/`, `compat/goldens/discovery_order_additive/`, and `compat/tests/test_discovery_order_vectors.py` for mixed-case nested trees with hidden/ignored entries** — covers: FR-5, AC-6
  - [x] **P3.T2.2: Add `blood/packages/gdtools/discovery_order_tests.blood` verifying deterministic sorted traversal** — covers: FR-7, AC-6
  - [x] **P3.T2.3: Record Phase 3 verification in `verification/phase-3.md`** — covers: NFR-4, AC-6, AC-7

## Phase 4: Roadmap retirement and integrated verification

- **Goal:** Retire RM-19 and RM-21 in the roadmap and prove full parity and strict RM-10 disjointness across every configured verification layer.
- **Depends on:** Phase 3
- **Covers:** FR-6, NFR-2, NFR-3, NFR-4, NFR-5, AC-8, AC-9, AC-10, AC-11, AC-12
- **Touches:** `conductor/roadmap.md`, `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/verification/integrated.md`
- **Verification:**
  ```bash
  (cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json
  ```
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `ca415a8`
- **Evidence:** `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/verification/integrated.md`, `verification/phase-4.md`

Tasks:
- [x] **P4.T1: Retire RM-19 and RM-21 in `conductor/roadmap.md`** — covers: FR-6, AC-7
- [x] **P4.T2: Run the exact Phase 4 verification command and capture results in `verification/integrated.md`** — covers: NFR-2, NFR-3, NFR-4, NFR-5, AC-8, AC-9, AC-10, AC-11
- [x] **P4.T3: Audit the track diff against RM-10's touch boundary and record the result in `verification/integrated.md`** — covers: NFR-2, AC-11, AC-12

## Result

- **Status:** verified

## Checkpoint

- **Commit:** `ca415a8`

## Evidence

- `verification/phase-1.md`, `verification/phase-2.md`, `verification/phase-3.md`, `verification/phase-4.md`, `verification/integrated.md`

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1–F5 (round 1 verdict `BLOCK`).
- **Depends on:** Phase 4
- **Covers:** F1, F2, F3, F4, F5
- **Touches:** `compat/tests/test_config_repr_vectors.py`, `compat/tests/test_discovery_order_vectors.py`, `blood/packages/gdtools/config_unicode.blood`, `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/spec.md`, `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/verification/phase-2.md`, `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/verification/phase-3.md`, `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/verification/phase-R1.md`
- **Verification:**
  ```bash
  (cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json
  ```
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `3ab173c`
- **Evidence:** `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/verification/phase-R1.md`

Tasks:
- [x] **R1.T1: Fix F1 (High) — correct exhaustive codepoint assertion and verification claims** — covers: F1, AC-1, NFR-4
- [x] **R1.T2: Fix F2/F3 (Low) — align AC-2 and AC-3 wording with pinned oracle behavior** — covers: F2, F3, AC-2, AC-3
- [x] **R1.T3: Fix F4 (Low) — derive binary-search upper bound from range table length** — covers: F4, FR-2
- [x] **R1.T4: Fix F5 (Low) — fail on missing additive golden instead of self-capturing** — covers: F5, AC-6
- [x] **R1.T5: Run Phase R1 verification and record `verification/phase-R1.md`** — covers: F1–F5, AC-12
