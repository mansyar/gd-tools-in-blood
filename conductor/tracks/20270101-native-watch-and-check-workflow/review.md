# Review: Implement native watch mode and combined check workflow (RM-11)

- **Track:** `20270101-native-watch-and-check-workflow`
- **Type:** track
- **Branch:** `feat/20270101-native-watch-and-check-workflow`
- **Range:** `589509d8c536a5ca2eb38ec3bb41f2b3b824614e..9ef431b`
- **Date:** 2027-01-01
- **Verdict:** `BLOCK`

## Summary

The track delivers the staged `check` pipeline, watch/changed validation, dependency graph, coalescer, additive vectors, and documentation with all configured checks passing, but two High-severity live-session/exit-code divergences from the pinned upstream oracle block: `f` (rerun failed suites) cannot match native suite names against path selections, and an error stage followed by a failed test stage downgrades the `check` exit code from 2 to 1. Two Medium and two Low findings are also recorded.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test/build/static/oracle/full matrix | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | pass | `verification/integrated.md` (16-row matrix on `e30d855`; zero non-`conductor/` changes since) |
| additive contract tests | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest compat.tests.test_watch_check_contract` | pass | 30 tests OK (27 additive vectors + 3 baseline SHA-256 checks) |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P5 | `check_command.blood`, `compat/tests/test_check_additive.py`, `compat/tests/test_watch_check_contract.py` | partial (F2) |
| FR-2 | P5 | `check_command.blood`, `compat/fixtures/watch_check_contract/vectors.json` | covered |
| FR-3 | P5 | `check_report.blood`, `check_command_tests.blood`, `compat/goldens/watch_check_additive/` | covered |
| FR-4 | P1 | `test_validation.blood`, `compat/tests/test_changed_additive.py`, `compat/tests/test_watch_check_contract.py` | covered |
| FR-5 | P1, P4 | `changes.blood`, `compat/fixtures/changed/`, `compat/goldens/changed_additive/` | covered |
| FR-6 | P2 | `watch_dep_graph.blood`, `watch_mapping.blood`, `compat/tests/test_watch_graph_additive.py` | partial (F3) |
| FR-7 | P2, P3 | `watch_scope.blood`, `watch_events.blood`, `package.blood` | covered |
| FR-8 | P3 | `watch_coalescer.blood`, `watch_loop.blood`, `watch_loop_tests.blood` | partial (F3) |
| FR-9 | P3, P4 | `watch_keys.blood`, `watch_loop.blood`, `watch_session.blood` | partial (F1) |
| FR-10 | P4 | `watch_session.blood`, `compat/fixtures/watch_session/`, `compat/tests/test_watch_session_additive.py` | partial (F4) |
| FR-11 | P6 | `compat/tests/test_watch_check_contract.py`, `compat/goldens/watch_check_additive/` | covered |
| FR-12 | P7 | `docs/native-watch-and-check.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`, `conductor/roadmap.md` | covered |
| NFR-1 | P2, P3, P5 | `watch_loop_tests.blood`, `check_command_tests.blood` | covered |
| NFR-2 | P3, P4, P6 | upstream/oracle diff check, `compat/tests/test_watch_loop_additive.py` | covered |
| NFR-3 | P7 | `verification/integrated.md` | covered |
| NFR-4 | P1–P7 | `verification/phase-7.md` touch-boundary audit, upstream diff check | covered |
| NFR-5 | P7 | `verification/integrated.md` matrix rows 1–15 | covered |
| NFR-6 | P5 | `check_command.blood`, `compat/tests/test_watch_check_contract.py` | partial (F4) |
| AC-1 | P5 | `compat/fixtures/watch_check_contract/vectors.json`, `compat/goldens/watch_check_additive/` | partial (F2) |
| AC-2 | P5 | `GDTOOLS_NATIVE_COMPARE=1 unittest compat.tests.test_watch_check_contract` | covered |
| AC-3 | P1 | `compat/tests/test_changed_additive.py`, `compat/tests/test_watch_check_contract.py` | covered |
| AC-4 | P1, P4 | `compat/tests/test_changed_additive.py` | covered |
| AC-5 | P2 | `compat/tests/test_watch_graph_additive.py`, `watch_mapping.blood` | partial (F3) |
| AC-6 | P2, P3 | `watch_loop_tests.blood`, `compat/tests/test_watch_loop_additive.py` | partial (F3) |
| AC-7 | P3, P4 | `watch_loop_tests.blood`, `watch_loop_keys.blood`, `compat/tests/test_watch_session_additive.py` | partial (F1) |
| AC-8 | P4 | `compat/tests/test_watch_session_additive.py`, `test_command_tests.blood` | partial (F4) |
| AC-9 | P6 | pinned baseline SHA-256 checks, upstream diff check | covered |
| AC-10 | P7 | `verification/integrated.md` combined command exit 0 | covered |
| AC-11 | P7 | `docs/cli-contract.md`, `docs/native-watch-and-check.md`, `conductor/roadmap.md` | covered |
| AC-12 | P7 | `verification/phase-7.md`, `verification/integrated.md` row 16 | covered |

## Findings

### Critical

- <none>

### High

- **F1 — Live `f` hotkey cannot match failing suite names to path selections**
  - **File:** `blood/packages/gdtools/watch_loop.blood:84`
  - **What:** `watch_failed_suites` compares `result.tests[t].suite` against suite path strings, but `watch_run_result_from_outcome` (`watch_session.blood:36-45`) copies `NativeResultDetail.suite`, which is `NativeSuite.name` (class name or file stem) rather than the `res://` path passed to `watch_loop_record_run` (`watch_session.blood:245,268`). Pure unit tests in `watch_loop_tests.blood:131-141` fabricate path-style suite names, masking the mismatch.
  - **Why:** In a real watch session the match never succeeds; on an overall failed status `watch_failed_suites` falls back to all suites, so `f` reruns the entire project instead of only failed suites (and on an overall passed status with failing tests reports `No failed suites to re-run.`). Upstream `_failed_suites` matches either `suite.name` or `suite.path`. Breaks FR-9/AC-7 and FR-8.
  - **Fix:** Carry both name and path for watch selections (or translate `detail.suite` to the selected suite path in `watch_run_result_from_outcome` using the discovered suites), and make `watch_failed_suites` match a failing test's suite against either the suite name or its path, mirroring upstream `_failed_suites`. Update `watch_loop_tests.blood` to cover name-vs-path mismatch.
  - **Requirement:** FR-9/AC-7
  - **Test gap:** Add a native watch test with two suites where exactly one fails and assert `f` reruns only the failing suite; add a unit test where `WatchTestResult.suite` is a class name while selection holds `res://` paths.

- **F2 — `check` exit code downgraded when an error stage precedes a failed test stage**
  - **File:** `blood/packages/gdtools/check_command.blood:653-658`
  - **What:** `run_check_command` assigns `code = 1` when the test stage status is `failed` and `code = 2` when it is `error`, overwriting a code 2 already set by an earlier error stage (e.g. lint config error at lines 634–637). Upstream `apply_outcome` (`check.py:856`) uses `exit_code = max(exit_code, outcome.code)`.
  - **Why:** With a broken lint config and a failing test (no `--fail-fast`), upstream exits 2 with aggregate JSON `exit_code` 2 and `Check could not complete (see errors above).`, while Blood exits 1 with `exit_code` 1 and `Check failed: ...`. Violates FR-1/AC-1 staged exit-code mapping and FR-3 aggregate JSON parity.
  - **Fix:** Use monotone maximum for stage codes throughout `run_check_command`: `code = if code < 1u8 { 1u8 } else { code }` for failed stages and `code = 2u8` only for error stages (or `max(code, outcome_code)`), matching upstream `apply_outcome`.
  - **Requirement:** FR-1/AC-1
  - **Test gap:** Add an additive `watch_check_contract` vector with an invalid lint config plus a failing test (without `--fail-fast`) expecting exit code 2 and aggregate JSON `exit_code` 2.

### Medium

- **F3 — Live watch loop discards all events after the first per poll tick**
  - **File:** `blood/packages/gdtools/watch_session.blood:329-338`
  - **What:** `watch_snapshot_events` (`watch_session.blood:139-151`) returns a `Vec<FileEvent>` for every watched file whose `(path|mtime_ns|len)` signature changed, but `run_watch_mode` consumes only `events[0]`, discarding all other events on that poll tick. Upstream `watch_loop` calls `changed.add(event.path)` for every event in the batch.
  - **Why:** When multiple watched files change within one 0.1s tick (git checkout, multi-file save), only the first path enters the coalescer's changed list, so dependency-graph selection ignores the other files and their dependent suites are never rerun. Degrades FR-6/AC-5 and FR-8/AC-6 for batch edits.
  - **Fix:** Iterate over all `events` in `run_watch_mode`, feeding each as `Option.Some(event)` into `watch_loop_step` (updating snapshot once), before the `Option.None` step that evaluates the coalescer debounce.
  - **Requirement:** FR-6/AC-5
  - **Test gap:** Add a native watch integration test that modifies two unrelated helper `.gd` files in the same tick and asserts suites depending on both are rerun.

- **F4 — Watch infrastructure errors routed to stderr instead of stdout**
  - **File:** `blood/packages/gdtools/watch_session.blood:214-215`
  - **What:** `watch_execute_run` invokes `test_execute_with_paths(false, ...)`; on an in-run infrastructure error `test_infrastructure_failure` (`test_command.blood:78-85`) emits `Error: <message>` via `test_error_line` to stderr (`test_command.blood:72-74`). Upstream runner catches `GdToolsError` and emits `Error: {exc}` via `output()` to stdout before returning status `error`.
  - **Why:** In watch mode, mid-run infrastructure failures (e.g. Godot import/preflight failure) write the error to the wrong stream relative to the pinned oracle, contradicting NFR-6 stream parity for interactive chatter.
  - **Fix:** Route the watch session's infrastructure error line to stdout (e.g. pass a watch-mode output sink or handle the error in `watch_execute_run`) while keeping one-shot test error lines on stderr.
  - **Requirement:** FR-10/AC-8
  - **Test gap:** Add a native watch test triggering a mid-run infrastructure error and assert `Error: ...` appears on stdout with status `error` in the run line.

### Low

- **F5 — Unreachable `discovery_error` branches and unused `WatchEventSource`**
  - **File:** `blood/packages/gdtools/check_command.blood:590`
  - **What:** `discovery_error: Option<str> = .None` is never assigned `.Some`, making the `discovery_error` branches at lines 601–605 and 624–628 unreachable because `discover_gd_files_many` returns `Vec<str>` with no failure path; similarly `WatchEventSource` in `watch_events.blood:105-243` is not used by the live watch loop (only `watch_loop_tests.blood:91`), as documented in `verification/integrated.md:60`.
  - **Why:** Dead code and comments imply the spec's shared-discovery-failure edge case is handled as a stage error, whereas Blood silently succeeds; no runtime failure occurs because discovery cannot fail, so impact is maintenance/clarity only.
  - **Fix:** Remove the unreachable `discovery_error` branches (or document that Blood shared discovery is infallible), and mark `WatchEventSource` explicitly as test-only or wire it into the live session if the linear use-after-move constraint is resolved.
  - **Requirement:** NFR-1
  - **Test gap:** none

- **F6 — `-j=2` accepted where Click rejects with BadParameter**
  - **File:** `blood/packages/gdtools/check_command.blood:157-166`
  - **What:** `-j=2` is accepted by `parse_check_leaf_args`: `split_long_option` splits at `=` so name `-j` with explicit `2` is parsed as `jobs=2`; Click's short-option parser treats the value as `=2` and rejects it with BadParameter (`Invalid value for '--jobs' / '-j': '=2' is not a valid integer range.`).
  - **Why:** Small argument-validation divergence from the pinned Click oracle for malformed short-option syntax; no impact on documented option forms.
  - **Fix:** Remove the `!arg.starts_with("-j=")` exclusion at line 166 so `-j=2` falls through to the unknown/BadParameter path, or explicitly return the upstream BadParameter message.
  - **Requirement:** FR-2/AC-1
  - **Test gap:** Add a contract vector for `gdtools check -j=2` asserting the upstream BadParameter message and exit 2.

## Overrides

- <none>

## Plan compliance

All 7 phase checkpoints (`5d33aaf`, `306f69f`, `6634787`, `171dbb4`, `4903fa4`, `99352fa`, `e30d855`) are recorded as verified in `plan.md` with phase verification docs and the integrated verification report. Phase-to-requirement mapping matches the brief. NFR-4 touch boundary is clean: `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` passes, and `verification/phase-7.md` audits the name-only diff. Two documented intentional divergences remain (two frozen pre-RM-11 NoSuchOption strings and live snapshot polling instead of linear `WatchEventSource` due to Blood use-after-move). The two High findings are behavioral divergences not covered by existing additive vectors.

## Out of scope

- <none>

## Debt

- <none yet; deferred findings will be recorded here after fix rounds if unresolved>

## Doc sync

`pending` — post-review sync pending after review fixes.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 2 | 2 | 2 | 0 |
