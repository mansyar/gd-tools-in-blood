# Fix Click `--` group-reparse and root `--help` framing parity (RM-20 + F8) — Implementation Plan

> **Branch:** `fix/20270102-cli-dashdash-reparse-and-root-help-parity`
> **Base:** `main` @ `ebd2c10e06c4121128fe42e34675f72b40f547fc`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Click group reparse and exact root help in Blood

- **Goal:** Root and `config` dispatch reproduce Click's `Group.resolve_command` after `--`, and `gdtools --help` emits the exact pinned upstream 14-command help bytes, covered by Blood unit tests and `compare-native`.
- **Depends on:** none
- **Covers:** FR-1, FR-2, FR-3, FR-4, NFR-3, NFR-4, AC-1, AC-2, AC-3, AC-4, AC-5, AC-6
- **Touches:** `blood/packages/gdtools/cli.blood`, `blood/packages/gdtools/root_help.blood`, `blood/packages/gdtools/cli_tests.blood`, `blood/packages/gdtools/root_help_tests.blood`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 1b5e4bb
- **Evidence:** conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/phase-1.md

- [x] **P1.T1: Implement Click-style after-`--` group reparse at root** — covers: FR-1, FR-3, AC-1, AC-2, AC-3, AC-5
  - [x] **P1.T1.1: Detect option-like first token after `--` and reparse remaining tokens as root group options**
  - [x] **P1.T1.2: Emit Click `BadOptionUsage` for `--json=x` and missing argument errors for `-p`/`--project`**
  - [x] **P1.T1.3: Handle `-- -v`, `-- --help`, `-- --version`, unknown options, and non-option tokens as `NoSuchCommand`/help**
  - [x] **P1.T1.4: Preserve root `--json` envelope framing for reparse outcomes**
- [x] **P1.T2: Apply the same reparse rule to `config` dispatch** — covers: FR-2, AC-4
  - [x] **P1.T2.1: `config -- --` and option-like first tokens reparse as config group options**
  - [x] **P1.T2.2: Non-option-like first tokens yield `NoSuchCommand` using the original token**
- [x] **P1.T3: Emit exact pinned upstream root `--help` text** — covers: FR-4, AC-6
  - [x] **P1.T3.1: Add `root_help.blood` holding the byte-exact upstream help string (options + 14-command list)**
  - [x] **P1.T3.2: Wire root `--help` to return that text verbatim**
- [x] **P1.T4: Add Blood unit tests for reparse and help bytes** — covers: FR-1, FR-2, FR-3, FR-4, NFR-4, AC-1..AC-6

## Phase 2: Additive parity vectors with frozen baselines intact

- **Goal:** Pin FR-1..FR-4 against the live pinned Python oracle through additive opt-in vectors without modifying any frozen baseline or oracle module.
- **Depends on:** Phase 1
- **Covers:** FR-5, NFR-2, NFR-3, AC-7, AC-11
- **Touches:** `compat/fixtures/contract_additive/`, `compat/goldens/contract_additive/`, `compat/tests/test_contract_additive_dashdash.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m unittest compat/tests/test_contract_additive_dashdash.py && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && git diff --exit-code main -- compat/goldens/contract/baseline.json`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 0e60bab
- **Evidence:** conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/phase-2.md

- [x] **P2.T1: Author additive fixtures and golden vectors** — covers: FR-5, AC-7
  - [x] **P2.T1.1: Root after-`--` option-like cases (`-- --json=x`, `-- --project`, `-- -p`, `-- -v`, `-- --help`, `-- --bogus`, `-- lint`)**
  - [x] **P2.T1.2: `config -- --`, `config -- --help`, `config -- bogus`, and root `--json` framing cases**
  - [x] **P2.T1.3: Exact root `--help` stdout comparison case**
- [x] **P2.T2: Add opt-in test runner comparing Blood binary and pinned Python oracle** — covers: FR-5, NFR-3, AC-7
- [x] **P2.T3: Confirm frozen baseline and oracle invariance** — covers: NFR-2, AC-7, AC-11

## Phase 3: Documentation, roadmap retirement, and integrated verification

- **Goal:** Retire F8 and RM-20 in docs/roadmap and prove full parity, disjointness, and clean integrated verification.
- **Depends on:** Phase 2
- **Covers:** FR-6, NFR-1, NFR-2, NFR-3, NFR-5, AC-8, AC-9, AC-10, AC-11
- **Touches:** `docs/cli-contract.md`, `conductor/roadmap.md`, `verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** e5ff90d
- **Evidence:** conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/phase-3.md
- **Integrated evidence:** conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/integrated.md

- [x] **P3.T1: Sync `docs/cli-contract.md`** — covers: FR-6, NFR-5, AC-8
  - [x] **P3.T1.1: Replace the abbreviated root help block with the exact 14-command upstream text**
  - [x] **P3.T1.2: Retire F8 and F6 from intentional divergences/limits; state that `migrate` stays RM-14 while advertised in help**
- [x] **P3.T2: Retire RM-20 in `conductor/roadmap.md`** — covers: FR-6, AC-9
- [x] **P3.T3: Record integrated verification evidence** — covers: NFR-1, NFR-2, NFR-3, AC-10, AC-11

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1 (High), F2 (Medium), and F4 (Low) without expanding the strict touch boundary.
- **Depends on:** Phase 3
- **Covers:** F1, F2, F4 (FR-3, NFR-2, NFR-4, AC-5)
- **Touches:** `blood/packages/gdtools/cli.blood`, `blood/packages/gdtools/cli_tests.blood`, `compat/fixtures/contract_additive/`, `compat/goldens/contract_additive/`, `compat/tests/test_contract_additive_dashdash.py`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** b06eef2
- **Evidence:** conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/phase-R1.md

- [x] **R1.T1: Resolve F1 — validate `--project`/`-p` path values during reparse** — covers: F1, FR-3, AC-5
- [x] **R1.T2: Resolve F2 — skip `--project`/`-p` option values when detecting `--`** — covers: F2, FR-3, NFR-4
- [x] **R1.T3: Add additive vectors and unit tests for F1/F2 and wrap F4 lines** — covers: F1, F2, F4, NFR-2
