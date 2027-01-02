# Phase R1 Verification — Review Fixes (round 1)

- **Track:** `20270101-performance-eval-harness`
- **Phase:** R1
- **Date:** 2027-01-02
- **Branch:** `chore/20270101-performance-eval-harness`
- **Base commit:** `0d17571`
- **Head commit (code):** `d030e84` (evidence file committed on top)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood static + unit + four builds | `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | `ok: check`; `blood lint` advice-only; `blood test` `ok listed=0 picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276`; four `ok: built ...` lines |
| Oracle manifest + verify + six comparators + addon assets | `compat/.venv/bin/python -m gdtools_oracle manifest --check && ... && compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | manifest 487 ok; verify 482 / `mismatches: []`; parser 499 / `[]`; linter 994 / `[]`; formatter 490 / `[]`; compare-native 98 / `[]`; test-runner 19 / `[]`; lifecycle 37 / `[]`; addon-assets 11 pinned `.gd` files, `errors: []` |
| Oracle unittest discovery | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 401 tests in 508.789s — OK (skipped=26)` (includes 5 new F1–F3 tests) |
| Live Godot 4.8 unittest discovery | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 401 tests in 675.490s — OK (skipped=10)` |
| `--compare-dev` parse smoke (F1) | `compat/.venv/bin/python -m gdtools_oracle.perf_eval --compare-dev --workloads parse --samples 1 --warmup 0 --modes cold --json /tmp/opencode/perf-review-r1.json` | 0 | `perf_eval: completed 1 case(s) (rss: time_rss)`; `binaries.dev_probe` = `gdscriptprobe-dev` (`build_mode: dev`), dev sample argv uses `gdscriptprobe-dev --batch scripts/corpus_*.gd`, `case.dev` and `case.dev_ratios` populated |
| RM-13 disjointness gate | `git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py` | 0 | No output / no diff; `git diff --name-only main...HEAD` contains only the approved `perf_*`, `benchmarks/`, `docs/performance-eval.md`, and Conductor state files |
| Targeted perf unit tests (pre-chain check) | `compat/.venv/bin/python -m unittest compat/tests/test_perf_eval.py compat/tests/test_perf_workloads.py` | 0 | `Ran 52 tests in 0.563s — OK` |
| Full exact Phase R1 verification chain (Primary verification) | See `## Primary verification` | 0 | All 13 chained segments exited 0 in one tracked foreground-started process (auto-transitioned to background after 120 s; completed before this report was written) |

## Acceptance Criteria

| ID | Criterion / Finding | Evidence | Status |
| --- | --- | --- | --- |
| F1 (High) | `--compare-dev` with `parse` must not run `gdtools.main` with `gdscriptprobe --batch` argv | `perf_workloads.py:provision_binaries` builds `dev_probe` via `build_probe_binary(release=False)` when `need_probe and config.compare_dev`; `run_case` selects `dev_key = "dev_probe" if driver == "parse" else "dev"` and errors if missing; `test_perf_workloads.py` covers provisioning, dev-probe selection, and missing-probe guard; `--compare-dev --workloads parse` smoke `/tmp/opencode/perf-review-r1.json` shows `gdscriptprobe-dev` in `samples.dev` with matching `--batch` argv and populated `case.dev` | verified |
| F2 (Medium) | Windows ctypes polling must honor `timeout`, kill and reap child, and raise `TimeoutExpired` | `perf_eval.py:_run_with_windows_ctypes` computes `deadline = time.perf_counter() + timeout`, checks it inside `while process.poll() is None`, breaks on expiry, calls `process.kill()` (tolerating `OSError`) and `process.communicate()`, closes the handle, then raises `subprocess.TimeoutExpired`; `test_perf_eval.py:test_windows_ctypes_enforces_timeout_on_hung_process` mocks `poll()` always `None` and asserts `TimeoutExpired`, one `kill`, one `communicate`, `CloseHandle`, and one `sleep` | verified |
| F3 (Low) | GNU `time` non-zero note lines must be filtered anywhere in stderr, not only `lines[0]` | `perf_eval.py:_strip_time_stderr` filters `"Command exited with non-zero status "` and `"Command terminated by signal "` lines across `stderr.splitlines(keepends=True)`, preserving child stderr byte-for-byte when no note matched; `test_perf_eval.py:test_strip_time_stderr_filters_note_after_child_output` puts child stderr before both note forms | verified |
| F4 (Low, accepted debt) | Document that `coverage` measures `coverage report --report-format json` instead of a coverage planner | `docs/performance-eval.md` Workload definitions and Caveats item 7 explicitly state the pinned fixture `compat/fixtures/coverage/projects/basic`, the absence of a Blood `coverage plan` subcommand, and that this is accepted Low review debt (F4) without weakening `spec.md` | verified |
| FR-2 | Harness supports `--compare-dev` dev-binary comparison | `provision_binaries`/`run_case` dev-family selection and `--compare-dev` parse smoke above; non-parse workloads continue using `dev` (`gdtools-dev`) | verified |
| FR-4 | Coverage workload executes both implementations on the pinned fixture with parity checks | `docs/performance-eval.md` F4 caveat; `coverage report --report-format json` path unchanged; full comparator and unittest layers green | verified |
| NFR-3 | Strictly disjoint touch boundary against RM-13 | `git diff --exit-code main -- ...` exit `0`; only permitted `perf_*`, `docs/performance-eval.md`, `benchmarks/`, and Conductor state changed on this branch | verified |
| NFR-6 | Portable launcher/RSS strategy across Linux and Windows | `perf_eval.py` timeout deadline uses `time.perf_counter()` (no monotonic-platform assumptions), `select_rss_strategy` unchanged; Windows timeout unit test passes | verified |
| AC-4 | `--compare-dev` works across all requested workloads including `parse` with exit-code agreement | `--compare-dev --workloads parse` smoke completed 1 case with `case.dev` / `case.dev_ratios`; unit tests for provisioning and selection pass | verified |
| AC-11 | Windows launch/RSS path robust and timeout-bounded | F2 deadline enforcement + `test_windows_ctypes_enforces_timeout_on_hung_process`, Windows ctypes tests in `test_perf_eval.py`, `EXE_SUFFIX` handling | verified |

Covers F1–F4, FR-2, FR-4, NFR-3, NFR-6, AC-4, AC-11.

## Evidence Paths

- `compat/src/gdtools_oracle/perf_eval.py` (`d030e84`) — F2 deadline/kill/reap/timeout and F3 stderr note filtering.
- `compat/src/gdtools_oracle/perf_workloads.py` (`d030e84`) — F1 dev probe provisioning and per-family dev binary selection.
- `compat/tests/test_perf_eval.py`, `compat/tests/test_perf_workloads.py` (`d030e84`) — five new tests covering F1–F3.
- `docs/performance-eval.md` (`d030e84`) — F1 dev probe docs and F4 accepted-debt coverage planner caveat.
- `/tmp/opencode/perf-review-r1.json` — exact-command `--compare-dev --workloads parse` smoke output with `binaries.dev_probe` and populated `case.dev`.
- `conductor/tracks/20270101-performance-eval-harness/review.md` — review findings F1–F4.
- `blood/.blood/bin/{gdtools,gdscriptprobe,lintprobe,formatprobe}` — gitignored binaries built inside the exact verification command.

## Deviations

- None. All changes stayed within Phase R1 `Touches`; no `plan.md`, `spec.md`, `review.md`, metadata, registry, RM-13 path, golden, addon `.gd`, or `gd-tools/` file was edited.

## Notes

- `blood lint` emits pre-existing advisory diagnostics across unrelated packages and exits `0`; no Blood sources changed in Phase R1.
- The exact verification command was launched once in the foreground with the default 120 s harness timeout; its two `unittest discover` layers exceeded that window and auto-transitioned to a tracked background process that completed exit `0` before this report was written. No command was launched with background execution requested and no check was retried.
- F4 remains accepted Low debt: `coverage` times `coverage report --report-format json` on the pinned fixture because Blood has no `coverage plan` subcommand; the approved specification is intentionally not weakened.
- `perf_report._binary_hashes` lists release/dev/probe hashes only; the new `binaries.dev_probe` hash appears in JSON result metadata, which is sufficient for F1 identification and avoids touching `perf_report.py` outside `Touches`.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle.perf_eval --compare-dev --workloads parse --samples 1 --warmup 0 --modes cold --json /tmp/opencode/perf-review-r1.json && git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py`
- **Exit code:** 0
- **Result:** All 13 chained verification segments exited `0`; F1–F3 resolved, F4 documented as accepted debt; FR-2, FR-4, NFR-3, NFR-6, AC-4, AC-11 verified; RM-13 disjointness gate clean.
- **Primary re-run:** primary agent independently executed the exact command above (tracked foreground-started process, auto-transitioned to background after 120 s, completed exit `0`): `ok: check`, advisory-only `blood lint`, `blood test` 501/501, four `ok: built ...`, manifest 487, verify 482 / `mismatches: []`, six comparators `499`/`994`/`490`/`98`/`19`/`37` all `mismatches: []`, `addon-assets --check` `errors: []`, `Ran 401 tests ... OK (skipped=26)` plain and `Ran 401 tests ... OK (skipped=10)` with live Godot 4.8, `--compare-dev --workloads parse` `perf_eval: completed 1 case(s)`, and clean RM-13 disjointness gate. `phase_guard.py --track 20270101-performance-eval-harness --phase R1 --phase-base 0d17571 --reported-commits d030e84,3574a3b` returned `ok: true`, `outside_touches: []`, `state_violations: []`, `can_squash: true`, `has_primary_verification: true`.
