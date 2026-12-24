## Summary

Adds the first native `gdtools test` vertical slice to the Blood product: the
command now resolves a Godot 4.5+ engine, auto-syncs the 9-file GDScript test
addon, imports the project, runs protocol-v4 preflight, discovers and filters
native suites, executes one Godot process per suite in discovery order, and
reports JUnit XML plus the shared JSON envelope/human output with exit codes
0/1/2/130. Everything is pure Blood — no Python, `compat/`, or `gd-tools/`
runtime dependency — and the deterministic surfaces are pinned by oracle
goldens plus real Godot 4.8 end-to-end tests.

## Track

- **ID:** `20261224-native-test-runner-vertical-slice`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261224-native-test-runner-vertical-slice/spec.md`](conductor/archive/20261224-native-test-runner-vertical-slice/spec.md)
- **Plan:** [`conductor/archive/20261224-native-test-runner-vertical-slice/plan.md`](conductor/archive/20261224-native-test-runner-vertical-slice/plan.md)
- **Review:** [`conductor/archive/20261224-native-test-runner-vertical-slice/review.md`](conductor/archive/20261224-native-test-runner-vertical-slice/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Test-Runner Oracle Baseline, Fixture Project, and Real Godot 4.8 Setup | Deterministic oracle baselines, fixture project, pinned Godot 4.8 | verified | `345a3e4` | dev-only `compat/` work; 481 goldens, 18 test-runner CLI vectors, real-Godot fixture |
| 2: Test Command Parsing, Discovery/Filtering, and Godot Resolution | Option/model parsing, validation, discovery, resolution | verified | `b812e13` | reworked once to drop a Python-flavoured helper name (AC-9) |
| 3: Bundled Addon Assets, Protocol Models, and Result/JUnit Shaping | Generated addon constants, addon sync, protocol v4, JUnit/JSON shaping | verified | `460812b` | `_version.txt` deliberately `0.1.0\n` (Blood package version); reworked once for that marker |
| 4: Process Orchestration, Preflight, Suite Execution, and Interrupts | Process group control, import, preflight, sequential suites, interrupts | verified | `8c9d9f6` | synthetic `<process>` errors keep one bad suite from aborting the run |
| 5: Integrate gdtools test CLI, Reporting, and End-to-End Verification | Wire `test` into the root CLI plus reporting and E2E | verified | `8cdccc5` | reworked once to add the real-signal interrupt E2E and last-wins `--test` |
| 6: Documentation, Divergence Notes, and Final Scope Audit | Contract docs, provenance, native-only audit | verified | `3a0b1e3` | `docs/native-test-runner.md` created; `compat/NOTICE` records addon provenance |
| R1: Review Fixes | Fix review findings F1–F3 | verified | `4b2d89e` | import/preflight interrupts → exit 130; character-based truncation; `attempts: 1` |
| R2: round-2 fast path | Fix finding F4 (dead assertion) | verified | `9e3b992` | test-only change |

## Requirements

- [x] `FR-1` — `gdtools test` registered in the root CLI with shared option/parse rules (test: `blood/packages/gdtools/test_options_tests.blood`)
- [x] `FR-2` — `--runtime`/config `gut` rejected with the migration message, exit 2
- [x] `FR-3` — PATHS override test dirs, dedup/sorted resolution, CLI tags replace config tags
- [x] `FR-4` — pinned regex discovery semantics incl. `GutTest`/missing-base/invalid-file errors
- [x] `FR-5` — `--suite`/`--test`/`--tag` filtering and the no-suite error
- [x] `FR-6` — Godot resolution priority chain and `>=4.5.0` gate with actionable errors
- [x] `FR-7` — headless project import with the effective process timeout
- [x] `FR-8` — protocol v4 preflight manifest/invocation/strict result validation
- [x] `FR-9` — sequential per-suite Godot processes with protocol env and exit consistency
- [x] `FR-10` — capture/timeout/crash/protocol handling with process-group kill and status precedence
- [x] `FR-11` — per-test timeout/retries and native→result status mapping with flaky attempts
- [x] `FR-12` — 9 addon files embedded byte-for-byte as generated constants (`compat/tests/test_addon_assets.py`)
- [x] `FR-13` — addon auto-sync with backups, mtime preservation and idempotent `_version.txt`
- [x] `FR-14` — atomic JUnit XML matching the pinned bytes
- [x] `FR-15` — single-line root `--json` envelope with pinned payload/failure key order
- [x] `FR-16` — exit map 0/1/2/130 and `--no-exit-code` scope
- [x] `FR-17` — SIGINT/SIGTERM in import, preflight and execution → exit 130, no orphans (real-signal E2E)
- [x] `FR-18` — deferred RM-9/10/11 flags rejected, no fake parallelism/coverage/watch semantics
- [x] `FR-19` — `docs/cli-contract.md` + `docs/native-test-runner.md`, oracle fixtures, real-Godot tests
- [x] `NFR-1` — pure Blood product code; no Python/`compat/`/`gd-tools/` runtime dependency
- [x] `NFR-2` — deterministic ordering/bytes and atomic writes via neighbour temp + replace
- [x] `NFR-3` — config, envelope, payload keys, compact failures and JUnit pinned by goldens
- [x] `NFR-4` — children in their own process group; group kill, reap, bounded diagnostics
- [x] `NFR-5` — structured errors, no panics/partial files, character-safe truncation
- [x] `NFR-6` — small fixtures, Godot 4.8 in `/tmp/opencode` (not committed), scoped builds
- [x] `NFR-7` — addon hashes checked against the snapshot; no telemetry/network in the product
- [x] `NFR-8` — `blood check`/`lint`/`test`, oracle and real-Godot suites green with recorded evidence
- [x] `AC-1` … `AC-9` — see `verification/integrated.md`; every criterion verified (AC-5 includes the import/preflight interrupt scenarios)

## Verification

Run on the post-review head (`9e3b992` for product code; later commits touch
`conductor/` and one docs clarification only):

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | pass | `conductor/archive/20261224-native-test-runner-vertical-slice/verification/integrated.md` |
| static | `cd blood && blood lint` | pass (exit 0, zero `warning lint[...]`) | same |
| unit | `cd blood && blood test` | pass (`picked=228 executed=88 passed=228 failed=0`) | same |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass | same |
| contract | `gdtools_oracle manifest --check` / `generate` / `verify` | pass (487 / `written 0` / 481 ok) | same |
| contract | `gdtools_oracle compare-native` / `compare-native-test-runner` | pass (98 / 20, 0 mismatches) | same |
| integration | `GODOT_BIN=… compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (`Ran 110 tests OK`) | same |
| boundary | `git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml` | pass | same |

## Review

- **Verdict:** `PASS`
- **Rounds:** 2
- **Fixed:** 4 findings (F1, F2-import/preflight interrupts and non-ASCII truncation; F3 synthetic `attempts`; F4 dead assertion)
- **Accepted/deferred:** 0 (no overrides; deferred surface is tracked on the roadmap as RM-9/10/11/12/18/26/27)

## Deviations and risks

- `_version.txt` deployed by `gdtools test` holds the Blood package version
  `0.1.0\n`, not the upstream Python `1.0.0\n`; the 9 `.gd` files stay
  byte-identical. Documented in `docs/native-test-runner.md` and `compat/NOTICE`.
- `gdtools test` auto-syncs the addon (upstream deploys it via `init`): identical
  files untouched, differing files backed up to `.backups/<name>.bak`, no stale
  removal.
- The pinned runner `preload`s the coverage addon that no port command deploys, so
  a project that never ran `init` and uses coverage would hit an engine error —
  captured as RM-26.
- Parallel execution, caches, artifact index, coverage, watch/check, changed
  files, sharding/ordering, snapshots, `--compact`/`--durations`/`-x` are not
  claimed and are rejected as usage errors where applicable (RM-9/10/11).
- Windows is not validated in this track (RM-18).

## Follow-ups

- RM-9 (full native test parity), RM-10 (coverage), RM-11 (watch/check), RM-12
  (lifecycle commands), RM-18 (Windows), RM-26 (coverage-addon preload gap),
  RM-27 (add native parity comparators to the CI contract job). No GitHub issues
  were created; all deferred work is on the roadmap.

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migrations, feature flags or data changes: the change is additive (a new
`test` subcommand) and the only on-disk effects are the addon directory,
`.gd-tools/artifacts/<run_id>/` and the JUnit report, all under the target
project root. Reverting leaves `config` behavior untouched.
