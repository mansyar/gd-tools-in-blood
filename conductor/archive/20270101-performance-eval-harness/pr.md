## Summary

Adds an opt-in, informational-only performance evaluation harness that runs
identical argv/cwd/env invocations of the Blood `--release` binary (and
`gdscriptprobe`) against the pinned Python oracle across six workload families
in cold and warm modes. It measures monotonic wall-clock time and portable peak
RSS, enforces exit-code agreement, and emits schema-versioned JSON plus a
readable Markdown comparison with a committed Linux baseline. CI correctness
comparators remain the sole gate; no performance thresholds are introduced.

## Track

- **ID:** `20270101-performance-eval-harness`
- **Type:** `chore`
- **Spec:** [`conductor/archive/20270101-performance-eval-harness/spec.md`](conductor/archive/20270101-performance-eval-harness/spec.md)
- **Plan:** [`conductor/archive/20270101-performance-eval-harness/plan.md`](conductor/archive/20270101-performance-eval-harness/plan.md)
- **Review:** [`conductor/archive/20270101-performance-eval-harness/review.md`](conductor/archive/20270101-performance-eval-harness/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Core CLI, metrics, and deterministic corpora | CLI validation, monotonic timing, portable RSS, aggregation, seeded corpora and manifest | verified | `acba6a9` | 28 mocked unit tests; 200/1000-file seeded manifest |
| 2: Binary provisioning, workloads, and cold/warm execution | `--release` / dev provisioning, pinned Python oracle, six workloads, cold/warm execution | verified | `265b81e` | Minimal `perf_eval.py:main()` wiring recorded as deviation; 19 tests |
| 3: Reporters and committed baseline snapshot | Schema-versioned JSON + Markdown reporting, Linux baseline | verified | `17477b9` | 12-case baseline (6 families x cold/warm); 13 tests |
| 4: Documentation, integrated verification, and disjointness audit | Linux/Windows docs, full comparator/unittest sweep, RM-13 disjointness | verified | `e25321a` | Two stale new-test assertions aligned; 396 tests both layers |
| R1: Review Fixes | Resolve F1–F3 and document F4 accepted debt | verified | `19f725f` | Dev `gdscriptprobe`, bounded Windows timeout, GNU `time` stderr filter, F4 caveat; 401 tests both layers |

## Requirements

- [x] `FR-1` / `AC-1` — full CLI flags and defaults (`--help`, `compat/tests/test_perf_eval.py`)
- [x] `FR-2` / `AC-2` — `--release` and `--compare-dev` binary provisioning with SHA-256 and `blood --version`; dev `gdscriptprobe` for `parse` (`compat/tests/test_perf_workloads.py`, `--compare-dev` parse smoke)
- [x] `FR-3` / `AC-3` — identical argv/cwd/env and exit-code agreement (`compat/tests/test_perf_workloads.py`)
- [x] `FR-4` / `AC-4` — six workload families in JSON/Markdown (`benchmarks/workloads.json`; `coverage` report deviation documented as accepted Low debt F4)
- [x] `FR-5` / `AC-5` — deterministic 200/1000-file corpora and manifest (`benchmarks/corpora/manifest.json`, `manifest --check`)
- [x] `FR-6` / `AC-6` — distinct cold and warm modes with warmups (`compat/tests/test_perf_workloads.py`, 12-case baseline)
- [x] `FR-7` / `AC-7` — wall-clock, peak RSS or explicit null caveat, aggregates and ratios (`compat/tests/test_perf_eval.py`, `test_perf_report.py`)
- [x] `FR-8` / `AC-11` — Linux `/usr/bin/time` and Windows `ctypes`/`psapi` fallback with bounded timeout (`compat/tests/test_perf_eval.py`)
- [x] `FR-9` / `AC-8` — schema-versioned JSON and Markdown tables (`benchmarks/results/linux-baseline.{json,md}`)
- [x] `FR-10` / `AC-9` — `docs/performance-eval.md` Linux/Windows guide and clean RM-13 disjointness gate
- [x] `NFR-1` — informational only; no CI or release gating
- [x] `NFR-2` / `NFR-3` / `AC-10` — strict touch boundary, six comparators, `addon-assets --check`, Godot 4.8 unittest, Blood checks
- [x] `NFR-4` — mocked timing-independent harness tests plus full verification sweep
- [x] `NFR-5` — bounded foreground runtime (`benchmarks/results/linux-baseline.json`)
- [x] `NFR-6` — Python 3.11 standard library only

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| Blood static + unit + builds | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe)` | pass (501/501 tests; lint advisory-only) | `verification/phase-R1.md` |
| Oracle manifest + goldens | `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` | pass (487 files; 482 verified, 0 mismatches) | `verification/phase-R1.md` |
| Six comparators + addon assets | six `compare-native*` commands and `addon-assets --check` | pass (`499`, `994`, `490`, `98`, `19`, `37`; 0 mismatches; 11 pinned `.gd` clean) | `verification/phase-R1.md` |
| Contract unittest | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (401 tests, skipped=26) | `verification/phase-R1.md` |
| Live Godot 4.8 unittest | `GODOT_BIN=... compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (401 tests, skipped=10) | `verification/phase-R1.md` |
| `--compare-dev` parse smoke | `compat/.venv/bin/python -m gdtools_oracle.perf_eval --compare-dev --workloads parse --samples 1 --warmup 0 --modes cold --json /tmp/opencode/perf-review-r1.json` | pass (1 case, `gdscriptprobe-dev`) | `verification/phase-R1.md` |
| RM-13 disjointness | `git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens gd-tools compat/src/gdtools_oracle/cli.py` | pass | `verification/phase-R1.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 2
- **Fixed:** 3 findings (F1 High, F2 Medium, F3 Low)
- **Accepted/deferred:** 1 (F4 Low — `coverage` measures `coverage report --report-format json` on the pinned fixture because Blood has no `coverage plan` subcommand; documented in `docs/performance-eval.md`)

## Deviations and risks

- Minimal `perf_eval.py:main()` wiring in Phases 2/3 to dispatch workloads and reporters; all existing CLI flags and validation preserved.
- Gitignored dev-only probe binaries (`gdscriptprobe`, `lintprobe`, `formatprobe`) built locally for comparator verification; no tracked files changed.
- Committed Linux baseline was measured without `GODOT_BIN`, so 4 `test`/`check` cases measure matched exit-2 Godot-resolution error paths; live Godot 4.8 verification passes separately.
- RSS on this Linux host uses the `time_rss` strategy; null-RSS and Windows nuances are documented explicitly in reports and `docs/performance-eval.md`.

## Follow-ups

- none

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>
```

No migrations, feature flags, or data changes; removing the new files under
`compat/src/gdtools_oracle/perf_*.py`, `compat/tests/test_perf_*.py`,
`benchmarks/`, and `docs/performance-eval.md` fully reverses runtime behavior.
