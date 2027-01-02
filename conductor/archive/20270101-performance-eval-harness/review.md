# Review: Add a reusable performance eval harness comparing the Blood binary against the Python oracle

- **Track:** `20270101-performance-eval-harness`
- **Type:** `chore`
- **Branch:** `chore/20270101-performance-eval-harness`
- **Range:** `c852c16b6203a8fb281cce77401516eac8464347..8f4d728`
- **Date:** `2027-01-02T00:15:00Z`
- **Verdict:** `PASS`

## Summary

All four phases plus one review-fix phase (R1) are implemented, independently
verified, and integrated with a clean RM-13 disjointness gate. Round 1 found one
High defect in the documented `--compare-dev` flow, one Medium Windows timeout
gap, and two Low issues (GNU `time` stderr filtering and a `coverage`
spec/workload wording mismatch). Phase R1 resolved F1–F3 and explicitly
documented F4 as accepted Low debt without weakening `spec.md`. The round-2
delta re-review confirmed all resolutions, zero Critical/High regressions, a
clean touch boundary, and clean Python style.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static + unit + build | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | pass | `verification/integrated.md` |
| manifest + golden verify | `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` | pass | `verification/integrated.md` |
| comparators + addon assets | six `compare-native*` commands and `addon-assets --check` | pass | `verification/integrated.md` |
| contract unittest | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (401 tests, skipped=26) | `verification/phase-R1.md` |
| live Godot unittest | `GODOT_BIN=... compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (401 tests, skipped=10) | `verification/phase-R1.md` |
| `--compare-dev` parse smoke | `compat/.venv/bin/python -m gdtools_oracle.perf_eval --compare-dev --workloads parse --samples 1 --warmup 0 --modes cold --json /tmp/opencode/perf-review-r1.json` | pass (1 case, `gdscriptprobe-dev`) | `verification/phase-R1.md` |
| disjointness | `git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py` | pass | `verification/phase-R1.md` |
| style | 80-char line and tab check on six new Python files (`conductor/code_styleguides/python.md`) | pass | round-2 reviewer report |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 / AC-1 | P1.T1, P3.T3 | `test_perf_eval.py`, `test_perf_report.py`, `--help` | covered |
| FR-2 / AC-2 | P2.T1, P2.T5, R1.T1 | `test_perf_workloads.py:319-363,471-551`, `--compare-dev` parse smoke | covered |
| FR-3 / AC-3 | P2.T2, P2.T4 | `test_perf_workloads.py` | covered |
| FR-4 / AC-4 | P2.T3, R1.T4 | `benchmarks/workloads.json`, `docs/performance-eval.md:158-166,267-270` | covered (F4 debt) |
| FR-5 / AC-5 | P1.T4, P1.T5 | `test_perf_eval.py`, `manifest --check` | covered |
| FR-6 / AC-6 | P2.T4, P2.T5 | `test_perf_workloads.py`, 12-case baseline | covered |
| FR-7 / AC-7 | P1.T2, P1.T3, P1.T4, R1.T3 | `test_perf_eval.py:381-395`, `test_perf_report.py` | covered |
| FR-8 / AC-11 | P1.T2, P1.T5, R1.T2, P4.T3 | `test_perf_eval.py:313-379`, `verification/phase-R1.md` | covered |
| FR-9 / AC-8 | P3.T1–P3.T5 | `test_perf_report.py`, baseline snapshots | covered |
| FR-10 / AC-9 | P4.T1, P4.T3 | `docs/performance-eval.md`, disjointness gate | covered |
| NFR-1 | P4.T2 | `verification/integrated.md` | covered |
| NFR-2 / NFR-3 / AC-10 | P4.T2, P4.T3 | disjointness gate and full verification sweep | covered |
| NFR-4 | P1.T5, P2.T5, P3.T4, P4.T2 | mocked `test_perf_*.py`, full verification sweep | covered |
| NFR-5 | P4.T2 | 12-case baseline completed in foreground | covered |
| NFR-6 | all phases | stdlib-only imports; no dependency files touched | covered |

## Findings

### Resolution status (round 2)

- **F1 (High) — resolved** in `19f725f`: `compat/src/gdtools_oracle/perf_workloads.py:282-313,664-672` builds `dev_probe` via `build_probe_binary(release=False)` for `parse` + `--compare-dev`, selects it for the `parse` driver, and errors if missing; unit tests plus `--compare-dev --workloads parse` smoke (`completed 1 case(s)`, `gdscriptprobe-dev`) pass.
- **F2 (Medium) — resolved** in `19f725f`: `compat/src/gdtools_oracle/perf_eval.py:627-683` enforces a monotonic deadline in `_run_with_windows_ctypes`, kills/reaps on expiry and raises `subprocess.TimeoutExpired`; `test_windows_ctypes_enforces_timeout_on_hung_process` passes.
- **F3 (Low) — resolved** in `19f725f`: `compat/src/gdtools_oracle/perf_eval.py:424-445` filters GNU `time` note lines anywhere in stderr; `test_strip_time_stderr_filters_note_after_child_output` passes.
- **F4 (Low, accepted debt) — documented** in `19f725f`: `docs/performance-eval.md:158-166,267-270` records the `coverage report --report-format json` deviation and absence of Blood `coverage plan`; `spec.md` unchanged.

### Critical

- <none>

### High

- **F1 — `--compare-dev` breaks on the default `parse` workload**
  - **File:** `compat/src/gdtools_oracle/perf_workloads.py:263-290,683-696`
  - **What:** `--compare-dev` provisions a dev `gdtools.main` binary and runs
    it with the `parse` family's `gdscriptprobe --batch` argv. `--batch` is an
    unknown command for `gdtools.main` (exit 2) while the Python parse driver
    exits 0, so `assert_exit_code_agreement` aborts the default-workload run.
  - **Why:** `docs/performance-eval.md` promises a third `Dev` row per case
    (FR-2/AC-2); the documented command fails whenever `parse` is selected.
  - **Fix:** provision a dev `gdscriptprobe` via `build_probe_binary(
    release=False)` when `parse` and `--compare-dev` are both active, and map
    the dev binary by workload family in `run_case`.
  - **Requirement:** FR-2 / AC-2
  - **Test gap:** add a `RunCaseTests` case with a populated dev binary plus a
    `--compare-dev` smoke covering the default workload set.

### Medium

- **F2 — Windows ctypes poll loop does not enforce `timeout`**
  - **File:** `compat/src/gdtools_oracle/perf_eval.py:579-631`
  - **What:** `_run_with_windows_ctypes` polls `process.poll()` in a 1 ms loop
    with no deadline; `timeout` is passed only to `communicate()` after the
    child has exited.
  - **Why:** a hung invocation on the Windows/MSI target blocks indefinitely.
  - **Fix:** enforce a `time.perf_counter()` deadline in the polling loop,
    kill and reap the child on expiry, and raise `subprocess.TimeoutExpired`.
  - **Requirement:** FR-8 / AC-11
  - **Test gap:** mocked Windows test with `poll()` always `None` and a short
    timeout asserting kill/timeout.

### Low

- **F3 — GNU `time` non-zero note stripped only from `lines[0]`**
  - **File:** `compat/src/gdtools_oracle/perf_eval.py:424-432`
  - **What:** `_strip_time_stderr` checks only the first stderr line, but GNU
    `time` appends its note after the child's stderr.
  - **Why:** captured stderr retains wrapper noise on non-zero samples.
  - **Fix:** filter matching note lines from anywhere in
    `stderr.splitlines()`.
  - **Requirement:** FR-7 / AC-7
  - **Test gap:** unit test with child stderr followed by the GNU time note.

- **F4 — `coverage` workload measures `coverage report` rather than planner**
  - **File:** `benchmarks/workloads.json:71-84`
  - **What:** the `coverage` family runs `coverage report --report-format json`
    on a pinned fixture; Blood's `coverage` CLI has no `plan` subcommand
    (rationale recorded in `verification/phase-2.md` Notes).
  - **Why:** all six families appear in the reports (AC-4), but FR-4's
    "coverage planner" wording does not match the measured argv.
  - **Fix:** document the deviation explicitly in `docs/performance-eval.md`
    and record as accepted Low debt rather than weakening the approved spec.
  - **Requirement:** FR-4 / AC-4
  - **Test gap:** none.

## Overrides

- <none>

## Plan compliance

All four phases plus Phase R1 carry `Status: verified`, `Result: verified`,
checkpoints (`acba6a9`, `265b81e`, `17477b9`, `e25321a`, `19f725f`) and
evidence paths. Every `[x]` task is implemented; the final code diff stays
within the union of `Touches` plus the recorded deviations (minimal
`perf_eval.py:main()` wiring in Phases 2/3, gitignored dev probe build, two
stale test assertion updates, and the `phase_guard.py` `integrated.md` false
positive). `phase_guard.py --phase R1` returned `ok: true` with
`outside_touches: []` and `state_violations: []`; round-2 reviewer confirmed
the strict touch boundary (only new `perf_*.py`, `test_perf_*.py`,
`benchmarks/`, `docs/performance-eval.md`, and Conductor state) and clean RM-13
disjointness.

## Out of scope

- <none>

## Debt

- **F4 (Low, accepted):** `coverage` measures the `coverage report` path on a
  pinned fixture because the native CLI exposes no `coverage plan` subcommand;
  this keeps argv/exit-code parity across both implementations and all six
  workload families in the committed baseline. To be revisited only if a
  planner CLI is added in a later track.

## Doc sync

`updated` — `docs/performance-eval.md` records the F4 `coverage` caveat and
`conductor/tech-stack.md` notes the R1 hardening (dev probe provisioning,
bounded Windows timeout, GNU `time` stderr filtering); `spec.md` unchanged.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 1 | 1 | 2 | 0 |
| 2 | PASS | 0 | 0 | 0 | 0 (F4 accepted debt) | 3 (F1–F3); F4 documented |
