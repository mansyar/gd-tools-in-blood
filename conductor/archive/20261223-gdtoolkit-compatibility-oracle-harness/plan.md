# Build Pinned gdtoolkit Compatibility Oracle Harness and Baseline Corpus — Implementation Plan

> **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
> **Base:** `main` @ `474eeb9469fd2675474a7d95ad0769e9f5920e00`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Pinned Oracle Environment, Corpus Manifest, and Harness Skeleton

- **Goal:** Create the isolated Python 3.11 oracle environment, vendor the pinned upstream fixture corpus, and establish the `compat` CLI/manifest/normalization foundation.
- **Depends on:** none
- **Covers:** FR-1, FR-2, partial FR-3, FR-8, AC-1, AC-2, partial AC-3/AC-7
- **Touches:** `.gitignore`, `compat/bootstrap.sh`, `compat/requirements.lock`, `compat/pyproject.toml`, `compat/src/gdtools_oracle/**`, `compat/tests/**`, `compat/corpus/**`, `compat/README.md`
- **Verification:** `bash compat/bootstrap.sh && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Status:** verified

- [x] **P1.T1: Isolated bootstrap and pinned oracle dependencies** — covers: FR-1
  - [x] **P1.T1.1:** Add `compat/bootstrap.sh` that requires `python3.11` (system 3.10 stays default), creates gitignored `compat/.venv`, installs hash-pinned gdtoolkit `4.8.0` and dependencies from a locked requirements file, and installs the read-only gd-tools snapshot for oracle use; fail clearly on missing/wrong Python or version mismatch.
  - [x] **P1.T1.2:** Add exact-pin/version/import checks and document that network is needed only for bootstrap, while `verify` is offline.
- [x] **P1.T2: Pinned corpus and provenance manifest** — covers: FR-2
  - [x] **P1.T2.1:** Vendor all 380 gdtoolkit 4.8.0 `.gd` fixtures under `compat/corpus/upstream-gdtoolkit-4.8.0/` with upstream MIT license/notice and commit provenance; never modify `gd-tools/`.
  - [x] **P1.T2.2:** Implement manifest generation/check covering all 107 gd-tools snapshot `.gd` files in place and 380 vendored fixtures with relative paths, SHA-256 hashes, and provenance; tests detect missing/corrupt inputs.
- [x] **P1.T3: Harness CLI, errors, and normalization framework** — covers: partial FR-3, FR-8, partial AC-3/AC-7
  - [x] **P1.T3.1:** Build `gdtools_oracle` package entry point with `manifest --check`, `generate`, and `verify` command surfaces, deterministic JSON output, structured failures, and nonzero exits for drift/corruption/missing environment.
  - [x] **P1.T3.2:** Implement documented normalization helpers for volatile fields only (temp/checkout paths, timestamps, Python version banners) and unit tests proving exact bytes/order are preserved elsewhere.

**Result:** verified
**Checkpoint:** a40a913
**Evidence:** conductor/tracks/20261223-gdtoolkit-compatibility-oracle-harness/verification/phase-1.md

## Phase 2: Formatter and Parser Diagnostic Baselines

- **Goal:** Capture deterministic formatter output/failure baselines and parser diagnostic baselines for the entire corpus.
- **Depends on:** Phase 1
- **Covers:** FR-4, FR-7, FR-8, AC-4, partial AC-5
- **Touches:** `compat/src/gdtools_oracle/**`, `compat/tests/**`, `compat/goldens/formatter/**`, `compat/goldens/parser/**`, `compat/README.md`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 006acaa
- **Evidence:** conductor/tracks/20261223-gdtoolkit-compatibility-oracle-harness/verification/phase-2.md

- [x] **P2.T1: Formatter baselines** — covers: FR-4
  - [x] **P2.T1.1:** Capture exact formatted bytes for every parseable corpus input through pinned gdtoolkit formatter, and structured failure observations for unparseable inputs.
  - [x] **P2.T1.2:** Capture runner-level format/check/diff observations where gd-tools snapshot runners are callable without Godot; record unavailable surfaces explicitly.
- [x] **P2.T2: Parser diagnostic baselines** — covers: FR-7
  - [x] **P2.T2.1:** Capture structured parser failure records (error kind/message, line, column/offset) for invalid corpus inputs and edge inputs; define stable ordering and normalization.
- [x] **P2.T3: Deterministic golden comparison and tests** — covers: FR-3, FR-8, AC-3, AC-4
  - [x] **P2.T3.1:** Implement golden comparison so `verify` detects missing/altered goldens, and add unit tests for drift, repeat-generation determinism, invalid-input coverage, and normalization behavior.

## Phase 3: Linter Baselines

- **Goal:** Capture deterministic ordered linter baselines across the corpus, configs, syntax errors, and runner renderers.
- **Depends on:** Phase 2
- **Covers:** FR-5, AC-5
- **Touches:** `compat/src/gdtools_oracle/**`, `compat/tests/**`, `compat/goldens/linter/**`, `compat/README.md`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 138f3d6
- **Evidence:** conductor/tracks/20261223-gdtoolkit-compatibility-oracle-harness/verification/phase-3.md

- [x] **P3.T1: Core linter observations** — covers: FR-5
  - [x] **P3.T1.1:** Capture ordered issue records (line/column/rule/message/severity) for all corpus inputs under default settings and representative configured settings, including syntax-error behavior.
- [x] **P3.T2: Runner-level renderer observations** — covers: FR-5
  - [x] **P3.T2.1:** Capture gd-tools lint runner observations for structured JSON/SARIF/GitHub/text formats where available, recording any snapshot API limitations explicitly.
- [x] **P3.T3: Linter determinism tests** — covers: AC-5
  - [x] **P3.T3.1:** Add tests for ordering, normalization, missing/altered linter golden drift, and repeat-generation stability.

## Phase 4: Coverage-Plan Baselines

- **Goal:** Capture deterministic coverage-plan goldens from the gd-tools planner and verify them against committed expected plans.
- **Depends on:** Phase 3
- **Covers:** FR-6, AC-6
- **Touches:** `compat/src/gdtools_oracle/**`, `compat/tests/**`, `compat/goldens/coverage/**`, `compat/README.md`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 7cf29d0
- **Evidence:** conductor/tracks/20261223-gdtoolkit-compatibility-oracle-harness/verification/phase-4.md

- [x] **P4.T1: Coverage planner baselines** — covers: FR-6
  - [x] **P4.T1.1:** Run the gd-tools coverage planner over its plan fixtures under the pinned oracle, capture deterministic plan JSON/error observations, and cross-check the snapshot's committed expected plan JSON.
- [x] **P4.T2: Coverage golden stability tests** — covers: AC-6
  - [x] **P4.T2.1:** Add tests for coverage golden drift, deterministic regeneration, fixture coverage, and failure behavior on malformed/missing inputs.

## Phase 5: CI Contract Job, Documentation, and Scope Audit

- **Goal:** Wire the contract harness into CI, finish documentation/provenance, and prove product/read-only scope is untouched.
- **Depends on:** Phase 4
- **Covers:** FR-9, FR-10, NFR-1..6, AC-8, AC-9
- **Touches:** `.github/workflows/ci.yml`, `compat/README.md`, `compat/NOTICE`, `compat/corpus/**`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 3a3d58f
- **Evidence:** conductor/tracks/20261223-gdtoolkit-compatibility-oracle-harness/verification/phase-5.md

- [x] **P5.T1: Linux contract CI job** — covers: FR-9
  - [x] **P5.T1.1:** Add a separate `contract` job in `.github/workflows/ci.yml` using Python 3.11 setup, pinned bootstrap, and oracle verification; keep the existing Blood job and its no-Python behavior unchanged.
- [x] **P5.T2: Harness documentation and provenance** — covers: FR-10
  - [x] **P5.T2.1:** Complete `compat/README.md` covering Python 3.11 prerequisite, bootstrap, offline verify, regeneration, golden layout, normalization rules, provenance/MIT notices, downstream native-parity usage, and limitations.
- [x] **P5.T3: Final scope, license, and artifact audit** — covers: NFR-1..6, AC-9
  - [x] **P5.T3.1:** Confirm venv/download artifacts are ignored, no Python/`compat` dependency exists in Blood packages, `gd-tools/` and product files are untouched, and workflow/docs are accurate; record live-CI no-remote limitation.

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1–F6 from round 1.
- **Depends on:** Phase 5
- **Covers:** F1, F2, F3, F4, F5, F6
- **Touches:** `compat/src/gdtools_oracle/**`, `compat/tests/**`, `compat/README.md`, `.opencode/agents/conductor-phase.md`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood && git diff --exit-code -- compat/goldens`
- **Status:** verified

- [x] **R1.T1: Resolve F1–F3** — covers: F1, F2, F3
- [x] **R1.T2: Resolve F4 and F6** — covers: F4, F6
- [x] **R1.T3: Resolve F5** — covers: F5

**Result:** verified
**Checkpoint:** 5f6151f
**Evidence:** conductor/tracks/20261223-gdtoolkit-compatibility-oracle-harness/verification/phase-R1.md

## Phase R2: Review Fixes

- **Goal:** Resolve review findings F7–F8 from round 2.
- **Depends on:** Phase R1
- **Covers:** F7, F8
- **Touches:** `.opencode/agents/conductor-phase.md`, `compat/src/gdtools_oracle/goldens.py`, `compat/tests/test_goldens.py`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood && git diff --exit-code -- compat/goldens`
- **Status:** verified

- [x] **R2.T1: Narrow oracle Python shell allowlist** — covers: F7
- [x] **R2.T2: Preserve golden file permissions on staged writes** — covers: F8

**Result:** verified
**Checkpoint:** 650279c
**Evidence:** conductor/tracks/20261223-gdtoolkit-compatibility-oracle-harness/verification/phase-R2.md

## Deviations

- **Track-wide (F5):** commit `a68c87d` extended `.opencode/agents/conductor-phase.md` shell allowlist outside phase Touches to let phase subagents run `compat` bootstrap/python/mkdir/tar commands; Phase R1 removed the one-time mkdir/tar wildcards and narrowed bootstrap, and Phase R2 (`650279c`) replaced the broad `compat/.venv/bin/python *` wildcard with enumerated oracle verification and unittest patterns. Recorded here after review finding F5 and refined after F7.

<!--
The primary appends after acceptance:
**Result:** verified
**Checkpoint:** <short-sha>
**Evidence:** conductor/tracks/<track-id>/verification/phase-1.md
-->
