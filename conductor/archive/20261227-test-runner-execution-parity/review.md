# Review: Test-runner execution and flag parity (RM-9a)

- **Track:** `20261227-test-runner-execution-parity`
- **Type:** `feature`
- **Branch:** `feat/20261227-test-runner-execution-parity`
- **Range:** `897afd1e91892fea4fccac2ce6c3e40d5147a309..fcd76cc`
- **Date:** `2026-12-27T19:14:48Z`
- **Verdict:** `PASS`

## Summary

RM-9a execution and flag parity is implemented in pure Blood with all configured
static, unit, build, contract, and live Godot 4.8 layers green, and all 20
baseline vectors byte-stable alongside 38 additive vectors. Round 1 found no
Critical or High defects; four Medium and three Low findings were resolved at
root cause in one review-fix phase (Phase R1) with targeted Blood unit tests.
The delta re-review returned **PASS** with zero remaining findings and all
FR/NFR/AC requirements covered.

## Verification

Round 1 reused the exact compound verification recorded in
`conductor/tracks/20261227-test-runner-execution-parity/verification/integrated.md`
at `845404f` (`git diff --name-only 845404f..ab1a101 -- . ':!conductor'` empty).
Round 2 re-ran the full compound verification verbatim on the R1 fix checkpoint
`f620bc6` (exit 0; recorded in `verification/phase-R1.md:63-85`); code is
unchanged at `fcd76cc`.

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | pass | `verification/integrated.md` |
| lint | `cd blood && blood lint` | pass (advice-only, pre-existing) | `verification/integrated.md` |
| test | `cd blood && blood test` | pass (346 at round 1; 351 passed, 0 failed at round 2) | `verification/integrated.md`, `verification/phase-R1.md` |
| typecheck | `cd blood && blood check` | pass | `verification/integrated.md` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | `verification/integrated.md` |
| manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass (487) | `verification/integrated.md` |
| goldens | `compat/.venv/bin/python -m gdtools_oracle verify` | pass (482 checked, 0 mismatches) | `verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | pass (98 checked, 0 mismatches) | `verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | pass (20 checked, 0 mismatches; opt-in additive 20 + 38 byte-exact) | `verification/integrated.md` |
| addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | pass (11 pinned `.gd` unchanged) | `verification/integrated.md` |
| integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (152 tests, OK (skipped=1)) | `verification/integrated.md` |
| touch boundary | `git diff --exit-code main -- gd-tools` | pass | `verification/integrated.md` |
| coverage | gate 0 (disabled) | n/a | `conductor/workflow.md` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1, P2.T1, P2.T3 | `test_options_tests.blood`, additive vectors, `compare-native-test-runner` | covered |
| FR-2 | P3.T1, R1.T2, R1.T3 | `test_orchestrator_tests.blood:533,573,588`; effective workers and exact AC-2 sizing | covered |
| FR-3 | P3.T2, R1.T1, R1.T2 | `test_orchestrator_tests.blood:481,533`, live Godot integration; retryable protocol failure and effective-worker slots | covered |
| FR-4 | P4.T1, P4.T2, P4.T3, R1.T4 | `test_preflight_tests.blood:667`, additive cache vectors; non-UTF-8 `.gd` digest fallback | covered |
| FR-5 | P3.T3 | `test_results_tests.blood`, `cli_rm9a_durations*` vectors | covered |
| FR-6 | P3.T3 | `test_results_tests.blood`, `cli_rm9a_compact*` vectors | covered |
| FR-7 | P3.T3 | `native_merge_outcomes`, AC-6 equivalence vectors, comparator | covered |
| FR-8 | P1.T1, P2.T2, P2.T3 | `test_validation_tests.blood`, 3 deferred unknown-option baseline vectors | covered |
| FR-9 | P1.T1–T3, P3.T3 | 38 additive vectors in `compat/fixtures/test_runner/` (recorded location deviation), 20 byte-stable baseline vectors, opt-in comparator | covered |
| FR-10 | P5.T2 | `docs/native-test-runner.md`, `docs/cli-contract.md` diffs | covered |
| NFR-1 | P3.T2, P4.T1 | pure Blood `test_*.blood`, `blood check`/`build`; no sidecar/FFI | covered |
| NFR-2 | P3.T2, P3.T3 | `test_process.blood` bounded drain, live Godot no surviving children | covered |
| NFR-3 | P4.T1, P4.T2, R1.T4 | cache fail-open, `--no-cache`, and non-UTF-8 invalidation tests | covered |
| NFR-4 | P5.T3 | `git diff --exit-code main -- gd-tools`, `addon-assets --check`, no oracle logic edits | covered |
| NFR-5 | P5.T1, P5.T3 | all static/unit/build/contract/live-Godot layers green | covered |
| AC-1 | P1.T3, P2.T1, P2.T3 | `test_options_tests.blood`, `cli_rm9a_*` flag-form/error vectors | covered |
| AC-2 | P3.T1, R1.T3 | `test_orchestrator_tests.blood:573,588` for 0, 1, 12, 13, 25 suites; `verification/integrated.md:58` | covered |
| AC-3 | P3.T2, R1.T1, R1.T2 | `test_orchestrator_tests.blood:481,533`, live Godot concurrency/interrupt tests | covered |
| AC-4 | P4.T2, P4.T3, R1.T4 | cache hit/miss/fail-open/`--no-cache` and non-UTF-8 invalidation tests | covered |
| AC-5 | P3.T3 | `test_results_tests.blood`, `--durations`/`--compact` additive vectors | covered |
| AC-6 | P3.T3 | `--parallel 1`/`4`/default equivalence vectors, comparator | covered |
| AC-7 | P1.T2, P5.T1 | `compare-native`, `compare-native-test-runner`, `verify`, `unittest discover` | covered |
| AC-8 | P4.T3, P5.T1 | live Godot 4.8 152-test integration run | covered |
| AC-9 | P2.T2, P5.T2, P5.T3 | deferred unknown-option vectors, touch-boundary checks, docs sync | covered |

## Findings

### Critical

- <none>

### High

- <none>

### Medium

- **[RESOLVED in R1] F1 — Unattributed worker result entries silently dropped**
  - **File:** `blood/packages/gdtools/test_orchestrator.blood:920-950`
  - **What:** `native_batch_outcomes_from_process` filters `result.tests` by batch suite names without detecting entries whose suite is absent from the batch; the pinned Python oracle (`gd-tools/src/gd_tools/native_test/orchestrator.py:1423-1443`) returns a retryable protocol failure for any unattributed entry.
  - **Why:** A worker result containing an error entry for an unknown/mismatched suite is silently discarded, which can turn a worker protocol error into a false pass instead of retrying/reporting.
  - **Fix:** Before distributing tests, scan `result.tests` for any entry whose suite is absent from `batch.suites` and return `native_batch_failure_outcomes` with a `native_protocol_diagnostics` message `Native worker reported an unattributed error entry <suite>/<name>: <message>` and `retryable=true`, matching `orchestrator.py:1423-1443`.
  - **Requirement:** FR-3, FR-7
  - **Test gap:** Add a Blood unit test calling `native_batch_outcomes_from_process` with an extra error entry for an unknown suite and assert retryable protocol failure.

- **[RESOLVED in R1] F2 — `GD_TOOLS_WORKER_SLOT` uses raw `--parallel` instead of effective workers**
  - **File:** `blood/packages/gdtools/test_orchestrator.blood:450-453,548-551,1275`
  - **What:** Isolated/serial suite execution computes `index % exec.parallel` with raw `--parallel` (`None -> slot 0`), and `native_run_serial` passes `cpu_count=1` to `native_worker_count`; Python uses `index % context.parallel` where `context.parallel = default_worker_count(len(suites), parallel=parallel)` with real CPU count.
  - **Why:** With multiple suites and `--parallel N` where effective workers < N (or default CPU-limited dispatch), Blood's `worker_slot` values differ from the oracle, diverging from worker env propagation and event/diagnostic records.
  - **Fix:** Compute effective workers once with `native_worker_count(suites.len(), native_cpu_count(), exec.parallel)` and pass it through `NativeExecutionOptions`/context; use `index % effective_workers` in `native_execute_suite`, `native_execute_suite_parallel`, `native_run_serial`, and batch slot assignment.
  - **Requirement:** FR-3, AC-3
  - **Test gap:** Add an oracle-checked multi-suite `--isolate=suite --parallel` vector asserting `GD_TOOLS_WORKER_SLOT` in worker event/diagnostic output under a constrained CPU count.

- **[RESOLVED in R1] F3 — AC-2 worker/batch sizing vectors claimed in evidence are absent**
  - **File:** `conductor/tracks/20261227-test-runner-execution-parity/verification/integrated.md:58`
  - **What:** AC-2 evidence claims `native_worker_count`/`native_plan_batches` vectors for 0, 1, 12, 13, 25 suites with default, `--parallel 1`, `--parallel 4`, `--isolate=suite`, but no such unit tests or vectors exist in `blood/packages/gdtools` or `compat/fixtures/test_runner`.
  - **Why:** Worker-pool sizing and batch/isolation planning for the required suite counts have no verification, so AC-2 is unproven despite being marked PASS.
  - **Fix:** Add Blood unit tests for `native_worker_count` and `native_plan_batches` covering 0, 1, 12, 13, 25 suites across default, `--parallel 1`, `--parallel 4`, and `--isolate=suite`, and point `integrated.md:58` and `phase-3.md` at the real tests.
  - **Requirement:** AC-2, FR-2
  - **Test gap:** Add the AC-2 unit tests/vectors described above.

- **[RESOLVED in R1] F4 — Non-UTF-8 `.gd` file gets the `"absent"` import-cache digest**
  - **File:** `blood/packages/gdtools/test_preflight.blood:1346-1360`
  - **What:** `cache_digest_import_file` calls `cache_read_text` (`771-779`), which maps `std.Malformed` to `.None`, so any non-UTF-8 `.gd` file receives digest `"absent"`, identical to a missing/unreadable file. Python `import_cache.py::_digest_file` returns `"absent"` only on `OSError` and falls back to full-file `_hash_file(path)` on `UnicodeDecodeError`.
  - **Why:** Two different non-UTF-8 `.gd` bodies (or a valid-to-invalid UTF-8 edit with an updated stat signature) produce the same `"absent"` digest, so the import cache key does not change and stale cached declaration data is reused.
  - **Fix:** Read `cache_read_bytes(path)` first; return `"absent"` only when bytes are `.None`. When bytes are present but UTF-8 decoding fails, return `cache_sha256(bytes.view_of())`; otherwise run `cache_gd_declaration_projection` on the decoded text as today.
  - **Requirement:** FR-4, NFR-3, AC-4
  - **Test gap:** Add a cache invalidation unit test that changes a non-UTF-8 `.gd` file's bytes and asserts the computed import cache key changes.

### Low

- **[RESOLVED in R1] F5 — Stale header comment in `test_command.blood`**
  - **File:** `blood/packages/gdtools/test_command.blood:6-12`
  - **What:** Header still describes "sequential per-suite execution" and "the rejection of the deferred RM-9/10/11 flags" after RM-9a added concurrent batch dispatch and accepted `--parallel`, `--durations`, `--compact`, `--exitfirst/-x`, `--isolate=suite`, `--strict-orphans/--no-strict-orphans`, and `--no-cache`.
  - **Why:** Stale documentation misstates shipped execution behavior and accepted flag surface.
  - **Fix:** Update the pipeline description to concurrent batch/worker execution and list only the still-deferred RM-9b/RM-10/RM-11 flags.
  - **Requirement:** FR-10
  - **Test gap:** none

- **[RESOLVED in R1] F6 — Dead `NativeRunContext.worker_slot` field**
  - **File:** `blood/packages/gdtools/test_orchestrator.blood:22-40`
  - **What:** `NativeRunContext.worker_slot: str` and its constructor parameter are dead after `native_suite_env` was changed to accept `worker_slot: u64`; `test_command.blood:502` still passes `"0"`.
  - **Why:** Leftover pre-RM-9a field can mislead readers into thinking context worker slot still controls `GD_TOOLS_WORKER_SLOT`.
  - **Fix:** Remove `worker_slot` from `NativeRunContext` and drop the `"0"` argument at `test_command.blood:502`.
  - **Requirement:** none
  - **Test gap:** none

- **[RESOLVED in R1] F7 — Stale additive-vector module docstring**
  - **File:** `compat/tests/test_test_runner_additive_vectors.py:20-24`
  - **What:** Docstring says the pinned baseline still contains two pre-RM-9a expectations (`cli_test_flag_parallel_unknown` and `cli_test_flag_compact_unknown`) declaring those flags unknown, but Phase 2 retired those divergent expectations.
  - **Why:** Newly added documentation contradicts the actual baseline expectations and reconciliation tests.
  - **Fix:** Replace lines 20-24 with a note that the two contradictory legacy expectations were retired in favor of pinned oracle output.
  - **Requirement:** FR-9
  - **Test gap:** none

## Overrides

- <none>

## Plan compliance

All 5 phases have `Result: verified`, checkpoint commits, and evidence files;
all 21 planned tasks are marked `[x]`. No task was silently dropped. The round-1 AC-2 evidence gap (F3) was closed in Phase R1 with real
Blood unit tests and corrected evidence. Branch-level deviations from the plan's `Touches` were
recorded and validated in `phase-2.md`, `phase-3.md`, `phase-4.md`, and
`integrated.md`.

## Out of scope

Coverage (RM-10), watch/changed (RM-11), RM-9b selection/ordering/artifact
index/NDJSON, completion polish (RM-15), Windows concurrency (RM-18), and
`gd-tools/` upstream edits were not treated as defects. The five recorded
deviations were validated as non-defective.

## Debt

- <none; all 7 round-1 findings resolved and verified in R1>

## Doc sync

`none` — no post-review documentation changes needed. Docs were synced in Phase 5 (P5.T2) and comments updated in R1.T5; no spec, tech-stack, product, or product-guideline contract changed after review.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 4 | 3 | 0 |
| 2 (delta re-review) | PASS | 0 | 0 | 0 | 0 | 7 |
