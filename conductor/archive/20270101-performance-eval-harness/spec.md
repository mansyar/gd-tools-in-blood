# Performance Eval Harness — Specification

> **Track ID:** `20270101-performance-eval-harness`
> **Type:** chore — **Priority:** medium
> **Depends on:** `20261223-shared-cli-contract`, `20261229-native-coverage-planner-and-reporters`, `20270101-native-watch-and-check-workflow`

## Overview

Add a reusable, informational performance evaluation harness that compares the pure-Blood `gdtools` release binary (and its parser probe) against the pinned Python `gd-tools` oracle on identical inputs. The harness reports median/p95 wall-clock time, peak RSS, and throughput for a representative CLI sweep over both pinned compatibility fixtures and deterministic generated scale corpora, and commits a baseline result snapshot plus methodology documentation.

## Problem / Motivation

All functional parity is measured by the six correctness comparators and live Godot unittests, which report pass/fail but no cost. `conductor/product.md` defers numeric performance targets and makes correctness parity the primary gate, yet portable standalone binaries are a first-release requirement (RM-13) and persistent caches + parallel workers (RM-28/RM-29) exist precisely to make Blood competitive on larger projects. Without a repeatable cross-implementation eval, claims about speed and memory are anecdotal, and regressions or wins from cache/worker changes cannot be quantified on Linux or on the linked `MSI` Windows machine.

## Goals & Success Metrics

- One command produces a reproducible, machine-readable comparison of Blood vs the pinned Python oracle on identical workloads and inputs.
- Cold (fresh copy, `--no-cache`) and warm (repeated on the same directory) runs are both measured so startup overhead and cache/throughput effects are separated.
- Every sampled invocation exits with a matching status on both implementations, so the eval never reports timings for a silently failing command.
- Committed baseline results (JSON + Markdown) and a methodology doc make cross-run and cross-platform comparisons possible.

## Scope

### In Scope

- Standalone harness module `compat/src/gdtools_oracle/perf_eval.py`, invoked as `compat/.venv/bin/python -m gdtools_oracle.perf_eval`.
- Blood `--release` binary provisioning via `blood build gdtools.main --release`, plus `--binary` override for prebuilt executables (needed on `MSI`/Windows), optional `--compare-dev`, and recorded binary SHA-256 plus build flags.
- Pinned Python oracle invocation (`compat/.venv/bin/python` with `PYTHONPATH=gd-tools/src` running `gd_tools.cli:cli`), and `gdscriptprobe` vs the pinned Python `gdtoolkit` parser for the parse workload.
- Representative workload sweep: parser probe, `lint`, `format --check`, `test`, `coverage` planner, and `check`, on pinned `compat/fixtures/` plus deterministic generated 200-file and 1000-file `.gd` corpora.
- Cross-platform timing and peak-RSS sampling (Linux `/usr/bin/time` or `resource.getrusage`; Windows `GetProcessTimes` via `ctypes`), fixed warmup/sample counts, median and p95 aggregation, throughput (files/second), JSON and Markdown reporters.
- Committed baseline snapshot under `benchmarks/results/` and methodology doc `docs/performance-eval.md`.

### Out of Scope

- Numeric performance budgets, CI gating, or pass/fail thresholds — correctness comparators remain the sole CI gate.
- Changes to `gd-tools/`, `compat/src/gdtools_oracle/*` existing files (including `cli.py`), `compat/goldens/*/baseline.json`, pinned addon `.gd` assets, `scripts/release.*`, `.github/workflows/release.yml`, `.gitignore`, `README.md`, `docs/cli-contract.md`, and `conductor/roadmap.md` (owned by in-flight RM-13).
- Profiling/flamegraphs (`blood profile`, `blood bench`) except as an optional follow-up documented in `docs/performance-eval.md`.
- Interactive `watch` benchmarking.

## Functional Requirements

- **FR-1 — Harness CLI:** `python -m gdtools_oracle.perf_eval` accepts `--binary <path>` (prebuilt Blood exe), `--build-release` (default when `--binary` absent), `--compare-dev`, `--python <path>` (default `compat/.venv/bin/python`), `--oracle-src <path>` (default `gd-tools/src`), `--samples N` (default 5), `--warmup N` (default 1), `--workloads <comma-list>`, `--modes cold|warm|both` (default `both`), `--json <path>`, `--markdown <path>`, `--quiet`. Reproduces byte-identical JSON given identical inputs and version metadata (timings/ratios excluded from determinism assertion).
- **FR-2 — Blood binary provisioning:** When `--binary` is not passed, build `blood build gdtools.main --release -o <tmp>/gdtools-release` from `blood/`; with `--compare-dev`, also build the dev binary to `<tmp>/gdtools-dev`. Record binary path, SHA-256, build mode, and `blood --version` in the result metadata. On `--binary` with `--compare-dev`, report an error unless a dev binary is also supplied via `--dev-binary`.
- **FR-3 — Python oracle invocation:** Invoke `compat/.venv/bin/python` with `PYTHONPATH=gd-tools/src` running `gd_tools.cli:cli` with the exact same argv, cwd, and relevant environment variables as the Blood invocation; never mutate `gd-tools/` or the pinned venv.
- **FR-4 — Representative workloads:** Define pinned workload cases for `parse` (`gdscriptprobe` vs Python `gdtoolkit` parser over the same `.gd` inputs), `lint`, `format --check`, `test`, `coverage` planner, and `check`, with exact argv and fixture/corpus paths documented in `docs/performance-eval.md`. Each case uses an identical input copy for both implementations.
- **FR-5 — Generated scale corpora:** Deterministically generate 200-file and 1000-file `.gd` project corpora (seeded, checked into `benchmarks/corpora/` or generated on demand with a recorded seed and manifest digest) so startup-dominated and throughput-dominated regimes are both observable. Generated files are valid GDScript for lint/format/parse and form a legal Godot test project for `test`/`check`.
- **FR-6 — Cold and warm modes:** Cold mode copies the workload input to a fresh temp dir per sample and passes `--no-cache` where supported; warm mode reuses one working dir across warmup + samples with caches enabled. Both modes run warmups before measured samples.
- **FR-7 — Metrics & correctness sanity:** Measure wall-clock monotonic elapsed time and peak RSS per invocation on both implementations, reject any sample where exit codes differ between Blood and Python (recording the mismatch as an error), and compute median, p95, min, max, peak-RSS max/median, and throughput (files/second) plus Blood/Python ratio for each case.
- **FR-8 — Portable peak-RSS sampling:** Peak RSS uses `/usr/bin/time -f '%M'` or `resource.getrusage` on Linux and Windows `GetProcessTimes`/`ctypes` (or equivalent documented fallback with `null` RSS and explicit `measurement` field) so the harness runs natively on the linked `MSI` environment without Linux-only tooling.
- **FR-9 — Reporting:** Emit a structured JSON result with `schema_version`, environment metadata (OS, CPU, Python/Blood version, binary hashes, timestamp), and per-case samples/aggregates; emit a Markdown table readable as a committed baseline snapshot under `benchmarks/results/`.
- **FR-10 — Documentation:** Add `docs/performance-eval.md` covering installation prerequisites, exact commands for Linux and Windows, workload definitions, cold/warm methodology, metric definitions and caveats (JIT/startup, SQLite vs JSON cache, Windows RSS nuances), and how to re-run on `MSI`.

## Non-Functional Requirements

- **NFR-1 — Informational only:** The harness never changes exit codes of CI correctness jobs and defines no performance thresholds.
- **NFR-2 — Oracle purity:** No edits to `gd-tools/`, `compat/src/gdtools_oracle/*` existing files, pinned baseline goldens, or pinned addon `.gd` assets; frozen correctness baselines remain byte-stable.
- **NFR-3 — Strictly disjoint touch boundary:** Only new `compat/src/gdtools_oracle/perf_eval.py`, new `compat/tests/test_perf_eval.py`, new `benchmarks/` files, new `docs/performance-eval.md`, and Conductor state. No edits to `README.md`, `conductor/roadmap.md`, `docs/cli-contract.md`, `scripts/release.*`, `.github/workflows/release.yml`, or `.gitignore` (in-flight RM-13 surface).
- **NFR-4 — Verification layers:** Static (`cd blood && blood check && blood lint`), unit (`blood test`, `blood build`), and contract (`compat/.venv/bin/python -m gdtools_oracle` comparators + `unittest discover -s compat/tests` + live Godot 4.8 unittest) remain green; harness unit tests use mocked invocations so they do not depend on timing stability.
- **NFR-5 — Bounded runtime:** Default configuration completes in under five minutes on the Linux evaluation host; sample counts and corpus sizes are configurable.
- **NFR-6 — No new runtime dependencies:** Use only the Python 3.11 standard library plus the existing `compat/.venv` and the pinned Blood toolchain.

## Acceptance Criteria

- **AC-1 (FR-1):** `compat/.venv/bin/python -m gdtools_oracle.perf_eval --help` lists all required flags with defaults.
- **AC-2 (FR-2):** Running without `--binary` produces a `--release` Blood binary, records its SHA-256 and `blood --version`, and `--compare-dev` adds dev-build columns/rows.
- **AC-3 (FR-3, FR-7):** Each workload passes identical argv/cwd/env to both implementations and fails fast with a clear diagnostic if exit codes differ.
- **AC-4 (FR-4):** All six workload families (`parse`, `lint`, `format --check`, `test`, `coverage` planner, `check`) appear in the JSON and Markdown reports by default.
- **AC-5 (FR-5):** Generated 200-file and 1000-file corpora are deterministic (same manifest digest across runs) and valid for every workload that consumes them.
- **AC-6 (FR-6):** Cold and warm modes produce distinct, labeled results for the same workload; warm mode measures repeated runs on one directory.
- **AC-7 (FR-7, FR-8):** Each sample records wall-clock seconds, peak RSS (or explicit `null` with measurement caveat), and throughput; median/p95 and Blood/Python ratios are computed correctly on a fixture JSON snapshot.
- **AC-8 (FR-9):** JSON is valid and schema-versioned; Markdown renders a readable comparison table including environment metadata.
- **AC-9 (FR-10, NFR-3):** `docs/performance-eval.md` documents Linux and Windows invocation; `git diff --exit-code main -- README.md conductor/roadmap.md docs/cli-contract.md scripts/release.sh scripts/release.ps1 .github/workflows/release.yml .gitignore compat/goldens` is clean.
- **AC-10 (NFR-2, NFR-4):** All six comparators, `addon-assets --check`, `unittest discover -s compat/tests`, live Godot 4.8 unittest, and Blood static/unit/build checks pass; `gd-tools/` and existing `compat/src/gdtools_oracle/*` files show no diff.
- **AC-11 (FR-8):** Harness launcher path and RSS sampling strategy are portable to the linked `MSI` Windows environment (no `/usr/bin/time` hard dependency on Windows).

## Edge Cases

- `--binary` points to a missing or non-executable file → exit 2 with actionable error.
- `blood build --release` fails → exit 2 with captured stderr; no partial results written.
- `compat/.venv/bin/python` or `gd-tools/src` missing → exit 2 with bootstrap hint (`compat/bootstrap.sh`).
- Non-zero exit codes that are legitimate for a workload (e.g. `lint` finding issues) are fine as long as both implementations agree; mismatches are errors.
- Windows has no `/usr/bin/time` → `resource`/`ctypes` path or explicit `null` RSS with `measurement: "unavailable"`.
- Report output paths already exist → overwritten atomically; temp working dirs always cleaned up.

## Dependencies

- `20261223-shared-cli-contract` (pinned Python oracle + comparator conventions)
- `20261229-native-coverage-planner-and-reporters` (coverage planner workload)
- `20270101-native-watch-and-check-workflow` (`check` workload)

## Open Questions & Assumptions

- **A-1:** Binary startup/cold-cache noise is mitigated by warmups and repeated samples; no numeric performance target is asserted, so noisy hosts only affect reported ratios.
- **A-2:** Windows native execution on the linked `MSI` machine is supported by the harness design; committing Windows numbers is optional and can be done as a follow-up run once the harness is merged, to avoid touching RM-13 files.
- **A-3:** Generated scale corpora are committed as a seed + deterministic generator rather than thousands of checked-in `.gd` files, keeping repository size bounded.

## References

- `conductor/product.md` (performance targets deferred, correctness parity primary gate)
- `compat/README.md`, `compat/bootstrap.sh`, `compat/src/gdtools_oracle/cli.py`
- `.github/workflows/ci.yml` (six comparators + addon-assets check)
- `docs/cli-contract.md` (caches, workers, intentional divergences)
- `blood/packages/gdtools/main.blood`, `blood/workspace.blood`
