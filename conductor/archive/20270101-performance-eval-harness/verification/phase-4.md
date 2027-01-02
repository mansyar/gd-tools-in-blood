# Phase 4 Verification — Documentation and integrated verification

- **Track:** `20270101-performance-eval-harness`
- **Phase:** 4
- **Date:** 2027-01-02
- **Branch:** `chore/20270101-performance-eval-harness`
- **Base commit:** `322de8e`
- **Head commit (code):** `615cdd4` (evidence files committed on top)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Prerequisite probe build (setup) | `cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | Three gitignored dev probes built (`ok: built ...` ×3); no tracked changes |
| Static + unit + build | `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: check`; `blood lint` advice-only; `blood test` `ok listed=0 picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276`; `ok: built gdtools.main -> .blood/bin/gdtools` |
| Oracle manifest + verify + six comparators + addon assets | `compat/.venv/bin/python -m gdtools_oracle manifest --check && ... && compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | manifest 487 ok; verify 482 / `[]`; parser 499 / `[]`; linter 994 / `[]`; formatter 490 / `[]`; compare-native 98 / `[]`; test-runner 19 / `[]`; lifecycle 37 / `[]`; addon-assets 11 pinned `.gd` files, `errors: []` |
| Oracle unittest discovery | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 396 tests in 641.012s — OK (skipped=26)` (after `615cdd4` fix attempt 1 of ≤2) |
| Live Godot 4.8 unittest discovery | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 396 tests in 730.355s — OK (skipped=10)` |
| RM-13 disjointness gate | `git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py` | 0 | No output / no diff; full `git diff --name-only main...HEAD` = 18 committed files + `docs/performance-eval.md`, zero RM-13 overlaps |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-10 | `docs/performance-eval.md` covers prerequisites, Linux and Windows invocation, workloads, cold/warm methodology, metric definitions and caveats (JIT/startup, SQLite vs JSON cache, Windows RSS nuances), and re-run on `MSI` | `docs/performance-eval.md` (`664540b`); P4.T1 audit in `verification/integrated.md` | verified |
| NFR-1 | Informational only; no CI exit-code changes or performance thresholds | `perf_eval.py` has no budget/threshold check; `docs/performance-eval.md` and `benchmarks/results/linux-baseline.md` state informational-only; `.github/workflows/ci.yml` untouched | verified |
| NFR-2 | Oracle purity; frozen baselines byte-stable | `git diff --name-only main...HEAD` shows only new `perf_*.py` in `compat/src/gdtools_oracle/`; manifest 487, verify 482, six comparators and `addon-assets --check` all `mismatches: []` / `errors: []` | verified |
| NFR-3 | Strictly disjoint touch boundary against RM-13 | P4.T3 audit in `verification/integrated.md`; exact `git diff --exit-code main -- ...` exit `0` | verified |
| NFR-4 | All static, unit, build, comparator, unittest, and live Godot 4.8 layers green; harness tests timing-independent | Commands table above; `compat/tests/test_perf_*.py` use fixed fixtures and mocked invocations (phases 1–3 evidence) | verified |
| AC-9 | `docs/performance-eval.md` documents Linux and Windows invocation; disjointness diff clean | `docs/performance-eval.md`; P4.T1 + P4.T3 in `verification/integrated.md` | verified |
| AC-10 | All six comparators, `addon-assets --check`, both unittest layers, live Godot 4.8 unittest, and Blood static/unit/build checks pass; pinned files clean | Commands table; P4.T3 purity audit | verified |
| AC-11 | Launcher path and RSS strategy portable to linked `MSI` Windows (no `/usr/bin/time` hard dependency) | `select_rss_strategy("win32") == windows_ctypes` (`perf_eval.py:386-388`), `_run_with_windows_ctypes`, `EXE_SUFFIX`, Windows tests `test_perf_eval.py:266,310,339`; Windows/MSI `--binary gdtools.exe` docs | verified |

Covers FR-10, NFR-1, NFR-2, NFR-3, NFR-4, AC-9, AC-10, AC-11.

## Evidence Paths

- `docs/performance-eval.md` — Phase 4 documentation (`664540b`).
- `verification/integrated.md` — integrated verification matrix, P4.T1 documentation audit, P4.T3 RM-13 disjointness and Windows portability audit.
- `verification/phase-{1,2,3}.md` — prior phase-gated evidence (`acba6a9`/`a00654a`, `265b81e`/`102c7d0`, `17477b9`/`322de8e`).
- `benchmarks/workloads.json`, `benchmarks/corpora/manifest.json`, `benchmarks/results/linux-baseline.{json,md}` — workload definitions, corpus digests, committed Linux baseline.
- `blood/.blood/bin/{gdtools,gdscriptprobe,lintprobe,formatprobe}` — gitignored binaries built for verification.

## Deviations

- Prerequisite probe build outside the literal exact verification command: `gdscriptprobe`, `lintprobe`, and `formatprobe` were absent from gitignored `blood/.blood/bin/`; built via the brief's authorized setup command before running the exact verification chain. No tracked files changed by setup.
- Two stale assertions in permitted new `compat/tests/test_perf_eval.py` and `test_perf_workloads.py` (from Phase 1/2, predating Phase 3's `perf_eval.main()` dispatch/reporter wiring) were updated in `615cdd4` to mock `run_workloads`, call `validate_runtime_paths(parse_args([]))` explicitly, and assert the enriched schema-versioned report fields. Full details in `verification/integrated.md` Deviations; first fix attempt (≤2 allowed), no production `perf_*.py` changed.

## Notes

- `blood lint` emits pre-existing advisory diagnostics across unrelated packages and exits `0`; no Blood sources changed in Phase 4.
- Harness is informational only (NFR-1); correctness comparators remain the sole CI gate.
- Exact verification command was executed segment-by-segment synchronously in the foreground to capture per-layer exit codes and summaries; every command exited `0`. Both `unittest discover` layers exceeded the 600 s foreground window and auto-transitioned to tracked processes that completed with exit code `0` before this report was written; no commands were launched with background execution requested.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py`
- **Exit code:** 0
- **Result:** All 14 verification segments exit `0`; FR-10, NFR-1..4, AC-9..11 verified; RM-13 disjointness gate clean.
