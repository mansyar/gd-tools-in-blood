# Test-Runner Execution & Flag Parity (RM-9a) — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

Complete the execution engine and execution/output CLI surface of `gdtools test`
in pure Blood, matching the pinned `gd-tools` oracle for parallel workers, suite
batching, preflight/import caching, and fail-fast/orphan/duration/compact
behavior. This is the first of two RM-9 tracks; selection/ordering/artifact
index/NDJSON (RM-9b), coverage (RM-10), and watch/`check` (RM-11) follow.

## Problem / Motivation

The native test-runner vertical slice executes serially, publishes no caches,
and rejects 19 deferred flags with exit 2. This blocks coverage planning/runtime
(RM-10), watch/changed (RM-11), and first-release parity (RM-13). Without
concurrent execution and caches, real multi-suite Godot projects remain slow and
the documented divergences cannot be retired.

## Goals & Success Metrics

- **Goal:** Oracle-exact execution parity for `gdtools test` worker pools,
  batching, caching, and execution/output flags.
- **Metric:** Every additive `compare-native-test-runner` vector green with zero
  regressions in the existing 20; `blood check`/`lint`/`test`/`build` green;
  real Godot 4.8 verification proves concurrency, isolation, fail-fast, and
  cache reuse.

## Scope

### In Scope

- Flags: `--parallel`, `--durations`, `--compact`, `--exitfirst`/`-x`,
  `--isolate`, `--strict-orphans`/`--no-strict-orphans`, `--no-cache`.
- Worker pool sizing, batch planning, concurrent Godot dispatch, retryable
  non-isolated batches, env propagation, deterministic result merging.
- Upstream-compatible preflight and import caches under `.gd-tools/native/`.
- Declarative flag-validation rules reachable without deferred flags.
- Additive oracle goldens/vectors, unit tests, docs sync.

### Out of Scope

- `--coverage`/`--min`/`--min-branch`/`--show-uncovered` (RM-10);
  `--watch`/`--changed`/`--base` (RM-11); `--shard`,
  `--random-order`/`--no-random-order`, `--seed`,
  `--snapshot-check`/`--snapshot-update`, `--test` repeatable semantics,
  artifact index publication, NDJSON streaming (RM-9b); completion polish
  (RM-15); Windows concurrency verification (RM-18).

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Accept and validate `--parallel` (bare = 4, integer 1–32, `must be an integer between 1 and 32.`), `--durations` (bare = 10, integer ≥ 0, `must be a non-negative integer (0 shows all tests).`), `--compact`, `--exitfirst`/`-x`, `--isolate=suite`, `--strict-orphans`/`--no-strict-orphans`, `--no-cache`; long `=` forms and error wording follow the shared Click contract. | must |
| FR-2 | Size the worker pool as `max(1, min(cpu_count, ceil(suite_count / 12)))` by default and `max(1, min(cpu_count, parallel, suite_count))` when `--parallel N` is given; `--parallel 1` uses one worker that still batches eligible suites. Plan consecutive chunks of ≤ 12 batch-eligible suites; isolated/non-batch-eligible suites become singleton work items; `--isolate=suite` forces singletons for all suites. | must |
| FR-3 | Dispatch up to K concurrent Godot worker processes with per-run `--timeout`/`--test-timeout` enforcement, process-group cleanup, `GD_TOOLS_WORKER_SLOT` and `GD_TOOLS_STRICT_ORPHANS=1` propagation, retry for retryable non-isolated batches, `--strict-orphans`/`--no-strict-orphans` overriding config `test.strict_orphans`, and `--exitfirst` stopping dispatch of unstarted work while in-flight batches finish. | must |
| FR-4 | Implement upstream-compatible file caches at `.gd-tools/native/preflight-cache` and `.gd-tools/native/import-cache`, keyed by project/Godot/addon/content inputs; `--no-cache` bypasses reads and writes of both; cache reads/writes fail open on corruption, locks, or permission errors; failed imports never update the cache; all files remain under `.gd-tools/native/` for `clean --cache`/`--all`. | must |
| FR-5 | Report the N slowest tests after the run when `--durations` is set (bare = 10, `0` = all), without altering JSON envelope keys. | must |
| FR-6 | With `--compact`, emit one short line per failing test instead of verbose failure dumps and Godot process output; `--json` payloads remain unaffected. | must |
| FR-7 | Merge results deterministically in plan order independent of worker count: JSON envelope, JUnit XML, failure ordering, and exit codes (`--no-exit-code` still suppresses exit 1 only; infrastructure failures remain exit 2). | must |
| FR-8 | Implement declarative flag-validation rules (PRE_CONFIG/POST_CONFIG/PRE_DISPATCH stages) reachable without deferred flags, preserving first-violation-wins messages and warning behavior; deferred flags remain rejected as unknown options with exact `Error: No such option '<flag>'.` exit 2. | must |
| FR-9 | Add additive CLI vectors to `compat/goldens/test_runner/` covering every accepted flag, bare/default values, range/type errors, cache behavior, and output modes; keep all existing 20 vectors byte-stable; gate every phase with `compare-native-test-runner --binary`. | must |
| FR-10 | Sync `docs/native-test-runner.md` (synopsis, options, divergences retired for RM-9a while retaining RM-9b/RM-10/RM-11 divergences) and `docs/cli-contract.md` where required. | should |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Pure Blood product code only: stdlib + locked `pkg/toml`, no Python runtime/FFI/network/subprocess sidecar; `std.sys.Process` only for Godot in `gdtools test`. |
| NFR-2 | Deterministic results regardless of worker count; no surviving child processes on timeout or interrupt; bounded pipe drain on teardown. |
| NFR-3 | Caches fail open, are keyed by content and replaceable, and never fail a test run; `--no-cache` is a complete bypass. |
| NFR-4 | Touch boundary: `blood/packages/gdtools/test_*.blood`, `compat/goldens/test_runner/`, `compat/tests/`, `docs/native-test-runner.md`, `docs/cli-contract.md`, Conductor state; no `gd-tools/` edits; pinned 11 addon `.gd` bytes unchanged; no `compat/src/gdtools_oracle/*` edits. |
| NFR-5 | Every phase verified with static (`blood check`/`lint`), unit (`blood test`), contract (`compare-native-test-runner`, `compare-native`, `addon-assets --check`), plus live Godot 4.8 integration evidence. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | Every new flag parses bare, `=`, and value forms with exact oracle acceptance and exit-2 error messages, including `--parallel 0`/`33`/`abc` and `--durations -1`/`abc`. | FR-1, FR-8 |
| AC-2 | Batch/worker plan matches oracle sizing and isolation rules for 0, 1, 12, 13, and 25 suites with default, `--parallel 1`, `--parallel 4`, and `--isolate=suite`. | FR-2 |
| AC-3 | Concurrent Godot runs finish within `--timeout`/`--test-timeout`, propagate worker env vars, retry retryable non-isolated batches, and enforce `--exitfirst` without killing in-flight work. | FR-3 |
| AC-4 | Preflight and import caches hit on repeat runs, miss on input change, fail open when corrupt/unwritable, never update on failed imports, and are completely bypassed by `--no-cache`. | FR-4 |
| AC-5 | `--durations`, `--durations 0`, and `--compact` produce exact oracle human output while `--json` payloads stay byte-identical. | FR-5, FR-6 |
| AC-6 | JSON envelope, JUnit XML, failures, and exit codes are identical for `--parallel 1`, `--parallel 4`, and default worker counts on the same suite set. | FR-7 |
| AC-7 | Every additive `compare-native-test-runner` vector and all existing 20 vectors pass; `compare-native`, `addon-assets --check`, and `unittest discover -s compat/tests` pass. | FR-9, NFR-5 |
| AC-8 | Real Godot 4.8 integration run exercises `--parallel`, `--isolate=suite`, `--exitfirst`, `--durations`, `--compact`, and cache reuse with no surviving child processes. | FR-2, FR-3, FR-4, NFR-2 |
| AC-9 | Deferred RM-9b/RM-10/RM-11 flags retain exact unknown-option exit-2 rejection; `gd-tools/` and embedded addon bytes are unchanged; docs match shipped behavior. | FR-8, FR-10, NFR-4 |

## Edge Cases

- `--parallel`/`--durations` bare vs `=` vs missing value vs non-integer/out-of-range; `--isolate` invalid choice; `--strict-orphans`/`--no-strict-orphans` interaction with `[test] strict_orphans`.
- Zero discovered suites with `--parallel`, `--durations`, or `--compact`; `--exitfirst` with concurrent in-flight batches; retryable batch failures under concurrency.
- `--timeout` and `--test-timeout` expiry in a worker; process-group cleanup; `--compact` combined with `--json`; `--no-exit-code` with infrastructure failure.
- Corrupt, locked, read-only, or missing cache directories; cache key invalidation on `project.godot`, Godot binary, addon bytes, or test-source changes; failed import leaving cache untouched.

## Dependencies

- **Tracks:** `20261224-native-test-runner-vertical-slice`, `20261223-shared-cli-contract`, `20261223-gdtoolkit-compatibility-oracle-harness` (all archived complete).
- **External:** none (live Godot 4.8 binary for integration verification only).

## Open Questions & Assumptions

- **Assumption:** Upstream `DEFAULT_BATCH_SIZE = 12`, `min(cpu_count, ...)` worker sizing, `.gd-tools/native/{preflight-cache,import-cache}` paths, env vars, and error strings in the read-only `gd-tools/` snapshot are authoritative.
- **Assumption:** Blood's `std.sys.Process` supports the required concurrent child processes on Linux; Windows concurrency verification remains RM-18.
- **Assumption:** The pinned 11 embedded `.gd` addon files already implement the batch/isolated worker protocol; only the native orchestrator changes.

## References

- `conductor/roadmap.md` (RM-9), `docs/native-test-runner.md`, `docs/cli-contract.md`
- Read-only oracle: `gd-tools/src/gd_tools/commands/test.py`, `test_validation.py`, `native_test/{orchestrator,command,preflight_cache,import_cache}.py`
- `compat/goldens/test_runner/baseline.json`, `compat/src/gdtools_oracle/test_runner_compare.py`
