# Implement Shared CLI Contract for Config, Discovery, Exclusions, JSON Envelopes, and Exit Codes — Implementation Plan

> **Branch:** `feat/20261223-shared-cli-contract`
> **Base:** `main` @ `80fa19f`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Contract Oracle Baselines and Native Compare Command

- **Goal:** Extend the pinned `compat/` oracle with deterministic full-matrix contract goldens and a dev-only native-binary comparison command, without changing product code.
- **Depends on:** none
- **Covers:** FR-9, AC-7, NFR-3, NFR-6
- **Touches:** `compat/src/gdtools_oracle/**`, `compat/tests/**`, `compat/goldens/contract/**`, `compat/README.md`
- **Verification:** `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** c94191e
- **Evidence:** conductor/tracks/20261223-shared-cli-contract/verification/phase-1.md

- [x] **P1.T1: Add full-matrix contract oracle baseline and generator** — covers: FR-9
  - [x] **P1.T1.1: Capture config, project-root, discovery, schema, CLI, envelope, error, and exit vectors** from the pinned gd-tools snapshot (`--quiet`/`--json` or disabled update/addon checks to avoid network), registering a `contract` generator and committed golden root.
  - [x] **P1.T1.2: Add determinism, drift, missing/altered/unexpected golden, and normalization tests**; ensure repeat generation writes zero changes and exact bytes are preserved except documented placeholders.
- [x] **P1.T2: Add dev-only native comparison command and documentation** — covers: FR-9, AC-7
  - [x] **P1.T2.1: Implement `compare-native --binary PATH`** to execute committed CLI contract vectors against a supplied native binary, compare strict JSON/TOML/schema/envelope/exit surfaces (exit-only for permitted simpler human output), report `checked`/`mismatches` JSON, and fail nonzero on mismatches or missing binary; include dummy-executable tests.
  - [x] **P1.T2.2: Document contract golden layout, vector strictness rules, normalization, and native comparison limitations** in `compat/README.md`.

## Phase 2: Native Config Model, Project Root, and Config Command Handlers

- **Goal:** Implement the pure-Blood config foundation: `pkg/toml` dependency, project root resolution, config model/defaults/validation, exact TOML/JSON/schema serialization, path warnings, and `config show/validate/schema` command handler behavior.
- **Depends on:** Phase 1
- **Covers:** FR-1, FR-2, FR-3, FR-4, FR-5, AC-1, AC-2, AC-3, NFR-1, NFR-2, NFR-4
- **Touches:** `blood/packages/gdtools/package.blood`, `blood/packages/gdtools/config*.blood`, `blood/packages/gdtools/project_root*.blood`, `blood/package.lock`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 3846a4d
- **Evidence:** `conductor/tracks/20261223-shared-cli-contract/verification/phase-2.md`

- [x] **P2.T1: Implement config model, validation, serialization, and schema data** — covers: FR-2, FR-3, FR-4, FR-5
  - [x] **P2.T1.1: Add `pkg/toml` dependency/lock and implement all config sections/defaults**, `$schema`, unknown-key/extra-field rejection, Pydantic-compatible coercions and messages, `test.runtime="gut"` handling, coverage format/range rules, and source-compatible schema/load error classification and path warnings.
  - [x] **P2.T1.2: Implement deterministic JSON/TOML/schema serializers and `config schema --output/-o` file behavior**, with pure Blood tests verified against the oracle contract vectors.
- [x] **P2.T2: Implement project root and config command handlers** — covers: FR-1, FR-3, FR-4, FR-5, AC-1, AC-2, AC-3
  - [x] **P2.T2.1: Implement explicit/upward `project.godot` root resolution with source-compatible errors**, and `config show`/`validate`/`schema` handler results including option conflicts, data payloads, warnings, and exit codes; test all oracle config/root vectors in pure Blood.

## Phase 3: Native File Discovery and Exclusions

- **Goal:** Implement the pure-Blood `.gd` discovery and hybrid exclusion algorithm matching the source behavior and oracle vectors.
- **Depends on:** Phase 2
- **Covers:** FR-6, AC-4, NFR-2, NFR-4
- **Touches:** `blood/packages/gdtools/discovery*.blood`
- **Verification:** `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** bb404a7
- **Evidence:** conductor/tracks/20261223-shared-cli-contract/verification/phase-3.md

- [x] **P3.T1: Implement single/multi-root discovery and exclusion matching** — covers: FR-6, AC-4
  - [x] **P3.T1.1: Implement directory walk/prevention of excluded basenames, relative path-prefix excludes, single-file cwd/segment matching, mixed separators, case-insensitive `.gd`, missing/non-`.gd` empty results, first-seen deduplication, source traversal order, no `.gitignore` honoring, and no symlink-directory following; add pure Blood tests covering the declared oracle discovery fixture matrix.**

## Phase 4: Native CLI Framing, JSON Envelope, Exit Mapping, and Command Integration

- **Goal:** Wire the native binary to the shared CLI contract: exact envelope serialization, error/exit mapping, global options, root parse error handling, `config` dispatch, hidden `--smoke`, and zero mismatches against oracle CLI vectors.
- **Depends on:** Phase 3
- **Covers:** FR-7, FR-8, AC-5, AC-6, AC-7, NFR-1, NFR-2
- **Touches:** `blood/packages/gdtools/envelope*.blood`, `blood/packages/gdtools/cli*.blood`, `blood/packages/gdtools/main.blood`, `blood/packages/gdtools/config_command*.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && git diff --exit-code -- compat/goldens`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 1f78baf
- **Evidence:** conductor/tracks/20261223-shared-cli-contract/verification/phase-4.md

- [x] **P4.T1: Implement envelope, error records, and exit mapping** — covers: FR-7
  - [x] **P4.T1.1: Implement envelope v1 builder/serializer, exception-class error entries/hints, source exit mapping, stderr routing, root-position `--json` detection, parse-error envelopes, command-local `--json` separation, and fallback `CommandError`; add pure Blood tests matching oracle envelope vectors.**
- [x] **P4.T2: Implement root CLI framing and config integration** — covers: FR-7, FR-8, AC-5, AC-6, AC-7
  - [x] **P4.T2.1: Implement global flags/help/conflict/unknown behavior, `config` command dispatch, explicit project root wiring, hidden internal `--smoke`, minimal capabilities (`Env`, `Stdio`, `Fs`), and update `main.blood`; verify native binary parity with `compare-native` and preserve existing smoke/build/CI behavior.**

## Phase 5: Contract Documentation, Divergence Notes, and Scope Audit

- **Goal:** Document the shared CLI contract and intentional divergences, update workspace docs, and run the final contract/Blood/scope audit.
- **Depends on:** Phase 4
- **Covers:** FR-10, NFR-5, NFR-6, AC-8
- **Touches:** `docs/cli-contract.md`, `blood/README.md`, `compat/README.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 0f64d5c
- **Evidence:** conductor/tracks/20261223-shared-cli-contract/verification/phase-5.md

- [x] **P5.T1: Document contract, divergences, and usage** — covers: FR-10
  - [x] **P5.T1.1: Write `docs/cli-contract.md` and update `blood/README.md`/`compat/README.md`** covering config/discovery/envelope/exit contract, no-network update-check divergence, deferred version/doctor surface, hidden temporary `--smoke`, oracle generation/compare workflow, and intentional Linux-first/RM-18 limits.
- [x] **P5.T2: Perform scope and parity audit** — covers: FR-10, NFR-5, NFR-6, AC-8
  - [x] **P5.T2.1: Verify full Blood/oracle/native parity commands, workflow YAML, git hygiene, unchanged `gd-tools/`, `gdscript`, `gdtoolkit`, `linux` CI job, and package/capability/notice boundaries; record evidence.**

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1–F6 and F8–F10, and record the production-API ordering contract for F7, without expanding product capabilities.
- **Depends on:** Phase 5
- **Covers:** F1, F2, F3, F4, F5, F6, F7, F8, F9, F10
- **Touches:** `blood/packages/gdtools/config*.blood`, `blood/packages/gdtools/project_root*.blood`, `blood/packages/gdtools/envelope*.blood`, `blood/packages/gdtools/cli*.blood`, `blood/packages/gdtools/discovery*.blood`, `compat/src/gdtools_oracle/**`, `compat/tests/**`, `compat/goldens/contract/**`, `docs/cli-contract.md`, `blood/README.md`, `compat/README.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** ff0ea36
- **Evidence:** conductor/tracks/20261223-shared-cli-contract/verification/phase-R1.md

- [x] **R1.T1: Resolve F1–F5 and F8 config/root parity findings** — covers: F1, F2, F3, F4, F5, F8
- [x] **R1.T2: Resolve F6 CLI option-syntax parity finding** — covers: F6
- [x] **R1.T3: Resolve F7 ordering contract/test and F9/F10 documentation findings** — covers: F7, F9, F10
