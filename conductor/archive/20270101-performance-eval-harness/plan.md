# Performance Eval Harness — Implementation Plan

> **Branch:** `chore/20270101-performance-eval-harness`
> **Base:** `main` @ `c852c16b6203a8fb281cce77401516eac8464347`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Core CLI, metrics, and deterministic corpora

- **Goal:** Provide the `python -m gdtools_oracle.perf_eval` entry point with argument parsing, portable monotonic wall-clock and peak-RSS sampling, statistical aggregation, and deterministic 200/1000-file `.gd` corpus generation covered by unit tests.
- **Depends on:** none
- **Covers:** FR-1, FR-7, FR-8, FR-10, NFR-3, NFR-5, NFR-6, AC-1, AC-5, AC-7, AC-11
- **Touches:** `compat/src/gdtools_oracle/perf_eval.py`, `compat/tests/test_perf_eval.py`, `benchmarks/corpora/`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle.perf_eval --help && compat/.venv/bin/python -m unittest compat/tests/test_perf_eval.py`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** acba6a9
- **Evidence:** conductor/tracks/20270101-performance-eval-harness/verification/phase-1.md

- [x] **P1.T1: Implement CLI scaffolding and flag validation** — covers: FR-1, AC-1, NFR-6
  - [x] **P1.T1.1: Define argparse options and defaults** (`--binary`, `--build-release`, `--compare-dev`, `--dev-binary`, `--python`, `--oracle-src`, `--samples`, `--warmup`, `--workloads`, `--modes`, `--json`, `--markdown`, `--quiet`)
  - [x] **P1.T1.2: Validate mutually exclusive options and error exit code 2**
- [x] **P1.T2: Implement portable timing and peak-RSS sampling** — covers: FR-7, FR-8, AC-7, AC-11
  - [x] **P1.T2.1: Monotonic wall-clock measurement via `time.perf_counter_ns`**
  - [x] **P1.T2.2: Linux `/usr/bin/time` or `resource.getrusage` peak RSS; Windows `ctypes` `GetProcessTimes`/process memory fallback with explicit `measurement` caveat and `null` RSS**
- [x] **P1.T3: Implement aggregation and ratio statistics** — covers: FR-7, AC-7
  - [x] **P1.T3.1: Median, p95, min, max, peak-RSS median/max, files/second throughput, Blood/Python ratio**
  - [x] **P1.T3.2: Sample-level exit-code mismatch detection**
- [x] **P1.T4: Implement deterministic scale corpus generator** — covers: FR-5, AC-5, NFR-5
  - [x] **P1.T4.1: Seeded generator for 200-file and 1000-file valid `.gd` project corpora with manifest digest**
  - [x] **P1.T4.2: Commit corpus manifest and seed metadata under `benchmarks/corpora/`**
- [x] **P1.T5: Add unit tests with mocked invocations** — covers: FR-1, FR-7, FR-8, NFR-4, AC-1, AC-5, AC-7, AC-11

## Phase 2: Binary provisioning, workloads, and cold/warm execution

- **Goal:** Execute identical argv/cwd/env invocations of the Blood `--release` binary (and `gdscriptprobe`) against the pinned Python oracle across all six workload families in cold and warm modes, with correctness sanity checks.
- **Depends on:** Phase 1
- **Covers:** FR-2, FR-3, FR-4, FR-6, NFR-2, NFR-3, NFR-6, AC-2, AC-3, AC-4, AC-6, AC-10
- **Touches:** `compat/src/gdtools_oracle/perf_workloads.py`, `compat/tests/test_perf_workloads.py`, `benchmarks/workloads.json`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle.perf_eval --workloads parse,lint --samples 2 --warmup 0 --modes cold --json /tmp/opencode/perf-smoke.json && compat/.venv/bin/python -m unittest compat/tests/test_perf_workloads.py && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 265b81e
- **Evidence:** conductor/tracks/20270101-performance-eval-harness/verification/phase-2.md

- [x] **P2.T1: Implement Blood binary provisioning** — covers: FR-2, AC-2, NFR-6
  - [x] **P2.T1.1: Build `blood build gdtools.main --release -o <tmp>/gdtools-release` when `--binary` absent**
  - [x] **P2.T1.2: Support `--binary` and `--compare-dev`/`--dev-binary`, record SHA-256, build mode, and `blood --version`**
- [x] **P2.T2: Implement pinned Python oracle invocation** — covers: FR-3, NFR-2, AC-3, AC-10
  - [x] **P2.T2.1: `compat/.venv/bin/python` with `PYTHONPATH=gd-tools/src` running `gd_tools.cli:cli`**
  - [x] **P2.T2.2: Parse-workload driver for `gdscriptprobe` vs pinned Python `gdtoolkit` parser**
  - [x] **P2.T2.3: Exit-code agreement check and bootstrap hint on missing venv/src**
- [x] **P2.T3: Define six pinned workload cases** — covers: FR-4, FR-10, AC-4
  - [x] **P2.T3.1: `parse`, `lint`, `format --check`, `test`, `coverage` planner, `check` argv + fixture/corpus bindings in `benchmarks/workloads.json`**
  - [x] **P2.T3.2: Identical per-case input copy for Blood and Python**
- [x] **P2.T4: Implement cold and warm execution modes** — covers: FR-6, AC-6
  - [x] **P2.T4.1: Cold mode fresh temp copy per sample with `--no-cache` where supported**
  - [x] **P2.T4.2: Warm mode single working dir reused across warmup and samples with caches enabled**
  - [x] **P2.T4.3: Warmup before measured samples; temp dir cleanup on all paths**
- [x] **P2.T5: Add unit tests for provisioning, argv parity, and mode behavior** — covers: FR-2, FR-3, FR-4, FR-6, NFR-4, AC-2, AC-3, AC-4, AC-6

## Phase 3: Reporters and committed baseline snapshot

- **Goal:** Emit schema-versioned JSON and a readable Markdown comparison table from real measured samples, and commit the Linux baseline snapshot.
- **Depends on:** Phase 2
- **Covers:** FR-9, NFR-3, NFR-4, AC-8, AC-9, AC-10
- **Touches:** `compat/src/gdtools_oracle/perf_report.py`, `compat/tests/test_perf_report.py`, `benchmarks/results/`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle.perf_eval --json benchmarks/results/linux-baseline.json --markdown benchmarks/results/linux-baseline.md && compat/.venv/bin/python -m unittest compat/tests/test_perf_report.py`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 17477b9
- **Evidence:** conductor/tracks/20270101-performance-eval-harness/verification/phase-3.md

- [x] **P3.T1: Implement schema-versioned JSON reporter** — covers: FR-9, AC-8
  - [x] **P3.T1.1: Environment metadata (OS, CPU, Python/Blood version, binary hashes, timestamp) and per-case samples/aggregates**
  - [x] **P3.T1.2: Atomic write to `--json` path**
- [x] **P3.T2: Implement Markdown comparison reporter** — covers: FR-9, AC-8
  - [x] **P3.T2.1: Environment header and per-case median/p95 wall time, peak RSS, throughput, Blood/Python ratio table**
  - [x] **P3.T2.2: Explicit caveats for `null` RSS and cold/warm definitions**
- [x] **P3.T3: Wire reporters into main CLI entry point** — covers: FR-1, FR-9, AC-1, AC-8
- [x] **P3.T4: Add reporter unit tests on a fixed JSON fixture** — covers: FR-9, NFR-4, AC-8
- [x] **P3.T5: Generate and commit Linux baseline snapshot** — covers: FR-9, NFR-3, AC-8, AC-9

## Phase 4: Documentation and integrated verification

- **Goal:** Document methodology and Windows/MSI invocation, and prove full parity, disjointness, and clean integrated verification.
- **Depends on:** Phase 3
- **Covers:** FR-10, NFR-1, NFR-2, NFR-3, NFR-4, AC-9, AC-10, AC-11
- **Touches:** `docs/performance-eval.md`, `verification/integrated.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** e25321a
- **Evidence:** conductor/tracks/20270101-performance-eval-harness/verification/phase-4.md

- [x] **P4.T1: Write `docs/performance-eval.md`** — covers: FR-10, AC-9, AC-11
  - [x] **P4.T1.1: Prerequisites, Linux and Windows/MSI commands, `--binary` usage**
  - [x] **P4.T1.2: Workload argv table, cold/warm methodology, metric definitions, caveats, and optional `blood profile` follow-up**
- [x] **P4.T2: Record integrated verification evidence** — covers: NFR-1, NFR-2, NFR-3, NFR-4, AC-10
- [x] **P4.T3: Audit disjointness against in-flight RM-13** — covers: NFR-2, NFR-3, AC-9, AC-10

## Phase R1: Review Fixes

- **Goal:** Resolve round-1 review findings F1–F3 and document accepted debt F4.
- **Depends on:** Phase 4
- **Covers:** F1, F2, F3, F4, FR-2, FR-4, NFR-6, AC-4, AC-11
- **Touches:** `compat/src/gdtools_oracle/perf_eval.py`, `compat/src/gdtools_oracle/perf_workloads.py`, `compat/tests/test_perf_eval.py`, `compat/tests/test_perf_workloads.py`, `docs/performance-eval.md`, `verification/phase-R1.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle.perf_eval --compare-dev --workloads parse --samples 1 --warmup 0 --modes cold --json /tmp/opencode/perf-review-r1.json && git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** 19f725f
- **Evidence:** conductor/tracks/20270101-performance-eval-harness/verification/phase-R1.md

- [x] **R1.T1: Resolve F1 (High) dev parse binary mismatch** — provision a dev `gdscriptprobe` for `--compare-dev` and select the dev probe for parse-family cases; add `RunCaseTests` coverage and `--compare-dev` smoke. — covers: F1, FR-2, NFR-6, AC-4
- [x] **R1.T2: Resolve F2 (Medium) Windows ctypes timeout** — enforce a deadline in `_run_with_windows_ctypes` polling, kill/reap and raise `subprocess.TimeoutExpired`; add mocked timeout test. — covers: F2, AC-11
- [x] **R1.T3: Resolve F3 (Low) GNU time stderr note filtering** — filter the non-zero exit note anywhere in stderr lines and add unit test. — covers: F3, NFR-3
- [x] **R1.T4: Document F4 (Low) coverage planner caveat** — explicitly note in `docs/performance-eval.md` that the `coverage` workload uses `coverage report --report-format json` on the pinned fixture because Blood has no `coverage plan` subcommand, and record accepted debt. — covers: F4, FR-4, AC-4
