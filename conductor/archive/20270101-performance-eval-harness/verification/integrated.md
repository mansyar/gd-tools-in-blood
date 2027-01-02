# Integrated Verification: Performance Eval Harness

- **Track:** `20270101-performance-eval-harness`
- **Phase:** 4 — Documentation and integrated verification
- **Date:** 2027-01-02
- **Branch:** `chore/20270101-performance-eval-harness`
- **Base / head commits:** base `322de8e`; head `e25321a` (squashed Phase 4 checkpoint covering `664540b` docs, `615cdd4` test alignment, and evidence files)
- **Result:** verified
- **Phase chain and checkpoints:**
  - Phase 1 (`Core CLI, metrics, and deterministic corpora`) — code `acba6a9`, state `a00654a`, evidence `verification/phase-1.md`
  - Phase 2 (`Binary provisioning, workloads, and cold/warm execution`) — code `265b81e`, state `102c7d0`, evidence `verification/phase-2.md`
  - Phase 3 (`Reporters and committed baseline snapshot`) — code `17477b9`, state `322de8e`, evidence `verification/phase-3.md`
  - Phase 4 (`Documentation and integrated verification`) — `docs/performance-eval.md`, this integrated evidence file, and `verification/phase-4.md`

## Primary verification

Exact Phase 4 verification command (executed segment-by-segment synchronously
in the foreground so every layer's exit code and summary could be recorded
individually; every command exited `0`):

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py
```

- **Combined exit code:** `0` (all segments `0`).
- **Foreground note:** both `unittest discover -s compat/tests` layers exceeded
  the shell's 600 s foreground window and auto-transitioned to tracked
  processes; each finished with exit code `0` before the next layer started
  and before this report was written. No commands were started with background
  execution explicitly requested.
- **Primary independent re-run:** the exact command above was re-run in full by
  the primary agent on checkpoint `e25321a` (exit `0`): `blood check` ok,
  advisory-only `blood lint`, `blood test` `501/501`, `gdtools.main` built;
  `manifest --check` 487 files, `verify` 482 (`mismatches: []`), all six
  comparators (`499`, `994`, `490`, `98`, `19`, `37`) and `addon-assets --check`
  clean; `unittest discover -s compat/tests` `Ran 396 tests in 533.510s — OK
  (skipped=26)` and live Godot 4.8 `Ran 396 tests in 698.038s — OK
  (skipped=10)`; RM-13 disjointness `git diff --exit-code main -- ...` exit `0`.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Prerequisite probe build (setup, outside exact command) | `cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | `ok: built gdscriptprobe.main -> .blood/bin/gdscriptprobe`; `ok: built lintprobe.main -> .blood/bin/lintprobe`; `ok: built formatprobe.main -> .blood/bin/formatprobe` (gitignored dev-only probes absent at Phase 4 start) |
| Static + unit + build | `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: check`; `blood lint` advice-only (pre-existing `needless_clone` / `unmarked_copy` / `clone_then_clear` / `shadowed_param` / `unused_needs` / `manual_for_else`, zero errors); `ok listed=0 picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276`; `ok: built gdtools.main -> .blood/bin/gdtools` |
| Contract manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `{"counts": {"gd-tools": 107, "total": 487, "upstream-gdtoolkit-4.8.0": 380}, "mode": "check", "status": "ok"}` |
| Golden verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `{"checked": 482, "mismatches": [], "status": "ok"}` |
| Parser parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `{"checked": 499, "mismatches": [], "status": "ok"}` |
| Linter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 994, "mismatches": [], "status": "ok"}` |
| Formatter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 490, "mismatches": [], "status": "ok"}` |
| CLI contract parity | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "mismatches": [], "status": "ok"}` |
| Native test-runner parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 19, "mismatches": [], "status": "ok"}` |
| Native lifecycle parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 37, "mismatches": [], "profile": "native", "status": "ok", "suites": ["version", "doctor", "init", "addons", "clean", "install-hooks", "completion"]}` |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `{"command": "addon-assets", "errors": [], "mode": "check", "status": "ok"}` — 11 pinned `.gd` assets (9 `gd-tools-test` + 2 `gd-tools-coverage`) byte-identical |
| Oracle unittest discovery | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 396 tests in 641.012s — OK (skipped=26)` (after `615cdd4` fixed two stale harness assertion expectations; first run failed 2/396, fix attempt 1 of ≤2) |
| Live Godot 4.8 unittest discovery | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 396 tests in 730.355s — OK (skipped=10)` |
| RM-13 disjointness gate | `git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py` | 0 | No output / no diff: all RM-13-owned surfaces byte-identical to `main` |

## P4.T1: Documentation audit

`docs/performance-eval.md` documents the full harness methodology:

- **Prerequisites:** `bash compat/bootstrap.sh` → `compat/.venv` (Python 3.11, `gdtoolkit==4.8.0`), pinned read-only `gd-tools/src`, `blood 0.0.19`, optional `GODOT_BIN`, optional GNU `/usr/bin/time` (Linux) or `ctypes`/`psapi` (Windows), and actionable exit-`2` diagnostics.
- **Linux and Windows/MSI invocation:** default `--release` + `gdscriptprobe` build path, `--binary <path>` for the installed `gdtools.exe` (mutually exclusive with `--build-release`; `--compare-dev` with `--binary` requires `--dev-binary`), Windows PowerShell examples including `$env:GODOT_BIN`, auto-selected `compat\.venv\Scripts\python.exe`, and the `parse`-probe / `--workloads lint,format,test,coverage,check` caveat when the Blood toolchain is unavailable on the MSI host.
- **Six workload argv families:** exact input copy, base argv, cold `--no-cache` argv, file count, and Godot requirement for `parse`, `lint`, `format`, `test`, `coverage`, `check` from `benchmarks/workloads.json`; seeded deterministic corpora and manifest digests.
- **Cold/warm methodology and flags:** `--samples` (5), `--warmup` (1), `--modes cold|warm|both`, `--workloads`, `--binary`, `--build-release`, `--compare-dev`/`--dev-binary`, `--python`, `--oracle-src`, `--json`, `--markdown`, `--quiet`, `--write-corpus-manifest`; identical argv/cwd/env, paired exit-code and per-file parse-status agreement gate.
- **Metric definitions:** `median_seconds`, `p95_seconds`, `min`/`max`, `peak_rss_median_bytes`/`peak_rss_max_bytes`, `throughput_files_per_second = files / median_seconds`, and Blood/Python ratio direction (`< 1.0` lower time/RSS; `> 1.0` higher throughput).
- **Caveats:** informational only (no thresholds, no CI gating — NFR-1); null-RSS and `/usr/bin/time` wrapper / `RUSAGE_CHILDREN` / Windows `PeakWorkingSetSize` polling caveats; startup/JIT/cache-host noise; upstream SQLite `cache.sqlite3` vs native fail-open JSON cache (`.gd-tools/cache/{lint,format}/`); Godot-resolution error path without `GODOT_BIN`; dev-only `gdscriptprobe` for `parse`.
- **Schema-versioned outputs and follow-up:** `schema_version: "1.0"` JSON/Markdown fields, atomic writes, `perf_report` re-render command, committed baseline `benchmarks/results/linux-baseline.{json,md}`, and optional `blood profile` / `blood bench` attribution follow-up (`blood guide perf`).

## P4.T3: Disjointness audit against in-flight RM-13

- **Commands:** `git diff --name-only main...HEAD`, `git diff --stat main...HEAD`, `git status --porcelain`, `git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py`; read-only inspection of `conductor/roadmap.md` line 24 (`RM-13`, `## Next`, `track: —`, "Run first-release parity sweep, notices audit, and portable Linux/Windows packaging").
- **Result:** 18 committed files (`11979 insertions(+), 0 deletions(-)`) plus the new `docs/performance-eval.md` (untracked at audit time, committed by Phase 4) — **zero overlaps** with RM-13's touch boundary.
  - Harness source (3): `compat/src/gdtools_oracle/perf_eval.py`, `perf_report.py`, `perf_workloads.py` (all new).
  - Harness unit tests (3): `compat/tests/test_perf_eval.py`, `test_perf_report.py`, `test_perf_workloads.py` (all new).
  - Benchmark data (4): `benchmarks/workloads.json`, `benchmarks/corpora/manifest.json`, `benchmarks/results/linux-baseline.{json,md}` (all new).
  - Documentation (1): `docs/performance-eval.md` (new).
  - Conductor track state (7): `conductor/tracks.md`, `conductor/tracks/20270101-performance-eval-harness/{index.md,metadata.json,plan.md,spec.md,verification/phase-{1,2,3}.md}`.
- **Explicit exclusions verified absent from the diff:** `README.md`, `conductor/roadmap.md`, `docs/cli-contract.md`, `scripts/release.sh`, `scripts/release.ps1`, `.github/workflows/release.yml`, `.gitignore`, `compat/goldens`, `gd-tools`, `compat/src/gdtools_oracle/cli.py`, all other existing `compat/src/gdtools_oracle/*` files, and pinned addon `.gd` assets.
- **AC-11 Windows portability audit:** `select_rss_strategy("win32")` returns `windows_ctypes` before any `/usr/bin/time` probe (`compat/src/gdtools_oracle/perf_eval.py:386-388`); `_run_with_windows_ctypes()` uses `GetProcessTimes` + `psapi.GetProcessMemoryInfo` (`perf_eval.py:579`); `_require_executable()` accepts executables under `os.name == "nt"` (`perf_eval.py:327`); `EXE_SUFFIX = ".exe"` on Windows (`perf_workloads.py:25`); Windows behavior is asserted in `compat/tests/test_perf_eval.py:266,310,339`. Windows/MSI usage with `--binary <installed gdtools.exe>` is documented in `docs/performance-eval.md`.

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-10 | `docs/performance-eval.md` covers prerequisites, Linux and Windows invocation, workload definitions, cold/warm methodology, metric definitions and caveats (JIT/startup, SQLite vs JSON cache, Windows RSS nuances), and how to re-run on `MSI` | `docs/performance-eval.md` sections Prerequisites, Linux invocation, Windows/MSI invocation, Workload definitions, Cold/warm methodology and flags, Metrics/reports/caveats, Optional deeper profiling; P4.T1 audit above | verified |
| NFR-1 | Harness is informational only; never changes exit codes of CI correctness jobs and defines no performance thresholds | `perf_eval.py` reports aggregates/ratios with no budget or threshold check; `docs/performance-eval.md` and `benchmarks/results/linux-baseline.md` state informational-only and correctness comparators as sole gate; `.github/workflows/ci.yml` untouched (`git diff --exit-code main` clean) | verified |
| NFR-2 | Oracle purity: no edits to `gd-tools/`, existing `compat/src/gdtools_oracle/*`, pinned baseline goldens, or pinned addon `.gd` assets; frozen correctness baselines byte-stable | `git diff --name-only main...HEAD` lists only new `perf_*.py` under `compat/src/gdtools_oracle/`; manifest 487, verify 482, all six comparators (`499`, `994`, `490`, `98`, `19`, `37`), and `addon-assets --check` all report `mismatches: []` / `errors: []` | verified |
| NFR-3 | Strictly disjoint touch boundary; no edits to RM-13 surfaces (`README.md`, `conductor/roadmap.md`, `docs/cli-contract.md`, `scripts/release.*`, `.github/workflows/release.yml`, `.gitignore`) | P4.T3 audit: 18 committed files + `docs/performance-eval.md`, zero RM-13 overlaps; exact `git diff --exit-code main -- ...` gate exit `0` | verified |
| NFR-4 | Static, unit, build, contract, unittest, and live Godot 4.8 unittest layers remain green; harness unit tests use mocked invocations so they do not depend on timing stability | Commands table: `blood check` / advisory-only `blood lint` / `blood test` 501/501 / `blood build gdtools.main`; all nine oracle comparators exit `0`; both `unittest discover -s compat/tests` layers exit `0`; `compat/tests/test_perf_*.py` use fixed fixtures and mocked invocations (phases 1–3 evidence) | verified |
| AC-9 | `docs/performance-eval.md` documents Linux and Windows invocation; `git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens` is clean | P4.T1 audit + exact disjointness gate exit `0` (extended with `gd-tools` and `compat/src/gdtools_oracle/cli.py`) | verified |
| AC-10 | All six comparators, `addon-assets --check`, `unittest discover -s compat/tests`, live Godot 4.8 unittest, and Blood static/unit/build checks pass; `gd-tools/` and existing `compat/src/gdtools_oracle/*` files show no diff | Commands table (`0` on every segment) + P4.T3 NFR-2 purity audit | verified |
| AC-11 | Harness launcher path and RSS sampling strategy are portable to the linked `MSI` Windows environment (no `/usr/bin/time` hard dependency on Windows) | P4.T3 AC-11 portability audit (`select_rss_strategy("win32") == windows_ctypes`, `EXE_SUFFIX`, `_run_with_windows_ctypes`, Windows tests `test_perf_eval.py:266,310,339`); Windows/MSI `--binary gdtools.exe` invocation in `docs/performance-eval.md` | verified |

Covers FR-10, NFR-1, NFR-2, NFR-3, NFR-4, AC-9, AC-10, AC-11.

## Evidence paths

- `docs/performance-eval.md` — harness methodology, Linux/Windows-MSI invocation, workload argv table, flags, metrics, caveats, optional `blood profile` follow-up.
- `verification/integrated.md` — this integrated Phase 4 report (P4.T1 documentation audit, P4.T2 verification matrix, P4.T3 RM-13 disjointness and Windows portability audit).
- `verification/phase-1.md`, `verification/phase-2.md`, `verification/phase-3.md`, `verification/phase-4.md` — phase-gated evidence.
- `benchmarks/workloads.json`, `benchmarks/corpora/manifest.json`, `benchmarks/results/linux-baseline.{json,md}` — pinned workload definitions, corpus digests, and committed Linux baseline snapshot.
- `compat/src/gdtools_oracle/perf_{eval,report,workloads}.py`, `compat/tests/test_perf_{eval,report,workloads}.py` — harness implementation and mocked unit tests.
- `blood/.blood/bin/{gdtools,gdscriptprobe,lintprobe,formatprobe}` — gitignored built binaries used by the verification matrix.
- Raw Phase 4 Blood layer output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d3062e5d001G9XX5Q9SIXYWdc.out`.
- Raw first (failed, pre-fix) `unittest discover` output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d307c995001rD17n2ythTH4tr.out`.
- Raw passing `unittest discover` output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d31538c80019N4surdNsxLUY1.out`.
- Raw live Godot 4.8 `unittest discover` output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d31f20750015E6ZCQ5aZGXk8X.out`.

## Deviations

- **Prerequisite probe build outside the literal exact command:** `blood/.blood/bin/` contained `gdtools` but not `gdscriptprobe`, `lintprobe`, or `formatprobe` at Phase 4 start, so the exact verification command's three probe-based comparators required first building those gitignored dev-only probes via `cd blood && blood build <probe>.main -o .blood/bin/<probe>` (authorized by the brief's prerequisite setup). No tracked file was changed by this setup step.
- **Two stale harness unit-test assertions fixed (`615cdd4`):** full `unittest discover -s compat/tests` (first run) exposed two Phase-1/2 assertions that predated Phase 3's permitted `perf_eval.main()` dispatch/reporter wiring: `test_perf_eval.py:243` expected `"configuration validated"` and called the real `main([])`/`main(["--quiet"])` sweep (791 s), while `test_perf_workloads.py:459` expected `run_workloads`'s raw stub dict to equal the now-enriched schema-versioned JSON report. Both assertions were updated within the brief's permitted `compat/tests/test_perf_*.py` files to mock `run_workloads`, call `validate_runtime_paths(parse_args([]))` explicitly, and assert the schema-versioned report fields; no production `perf_*.py` or oracle file changed. This is fix attempt 1 of at most 2 per the retry policy.
- No deviations outside the brief's permitted `Touches` / External Inputs paths: `docs/performance-eval.md`, `verification/integrated.md`, `verification/phase-4.md`, and the two permitted new `compat/tests/test_perf_*.py` files.

## Notes

- `blood lint` prints pre-existing advisory diagnostics across unrelated packages and exits `0`; no Blood sources were changed in Phase 4.
- The harness is informational only (NFR-1): no numeric thresholds, no CI gating; correctness comparators remain the sole parity gate.
- The committed Linux baseline has no `GODOT_BIN`, so its four `test`/`check` cases measure only the matched exit-`2` Godot-resolution error path; `docs/performance-eval.md` documents setting `GODOT_BIN` for full runner measurements, and the Phase 4 live-Godot unittest layer exercises the Godot path.
- Phase 4 evidence is committed separately from base `322de8e` so the recorded phase base stays stable; primary owns plan state completion, review, and PR.
