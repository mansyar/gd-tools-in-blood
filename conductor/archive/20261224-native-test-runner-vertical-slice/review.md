# Review: Implement native test-runner vertical slice

- **Track:** `20261224-native-test-runner-vertical-slice`
- **Type:** `feature`
- **Branch:** `feat/20261224-native-test-runner-vertical-slice`
- **Range:** `33909c9ce1d87aa1eff863524b35f92773673888..9e3b992` (round 1 reviewed `…51ddeab`)
- **Date:** `2026-12-24`
- **Verdict:** `PASS`

## Summary

The vertical slice is a faithful, well-evidenced port. Parsing/validation,
discovery scanners, Godot resolution/version gating, protocol-v4 models, addon
sync semantics, JUnit bytes, payload key order, compact-failure shaping and the
exit map mirror the pinned oracle, with 20 byte-exact runner vectors, 98
`compare-native` vectors, 20 `compare-native-test-runner` vectors, 108
real-Godot tests, and clean `blood check`/`lint`/`test` and boundary checks.

Two High defects survive because every fixture is ASCII and no vector interrupts
during import/preflight: an interrupt in those phases is swallowed (the run
continues after Ctrl-C during import, or reports infrastructure exit 2 instead
of 130 during preflight), and byte-based truncation of non-ASCII failure
messages/captured streams violates `push_str_range`'s char-boundary contract and
traps. Both contradict spec requirements (FR-17/AC-8, the spec's unicode
truncation edge case, NFR-3/NFR-5) and are untested.

**Round 1 fix.** All three findings were fixed in one checkpoint,
`4b2d89e` (see `verification/phase-r1.md`): interrupt checks now precede
timeout/result handling in `native_import_project`/`native_run_preflight` and
`test_command.blood` routes them to the shared interrupt path before the run
directory exists; truncation is character-based through
`native_char_prefix`/`native_char_byte_index` and the JUnit writers copy whole
characters; the synthetic `<process>` result carries `attempts: 1`.

**Round 2 delta re-review.** Verdict `PASS WITH FINDINGS`: F1/F2/F3 confirmed
fixed at the root cause with tests that fail on the old code, no regressions and
no opportunistic changes, and one new Low finding — F4, a dead assertion in the
gated real-engine import smoke whose condition had moved to the failure path.
F4 was resolved in the round-2 trivial-fix fast path (`9e3b992`; the adjacent
`timed_out` assertion was dead for the same reason and was removed with it),
leaving **no open findings** and verdict `PASS`.

## Verification

Checks were run by the primary on this tree (integrated verification, commit
`e096c66`, `conductor/tracks/20261224-native-test-runner-vertical-slice/verification/integrated.md`);
no product/compat file changed after `e096c66`, so results were reused per the
freshness rule.

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| typecheck/static | `cd blood && blood check` | pass | `verification/integrated.md` |
| lint | `cd blood && blood lint` | pass (0 warnings) | `verification/integrated.md` |
| unit | `cd blood && blood test` | pass (224 passed / 0 failed) | `verification/integrated.md` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass | `verification/integrated.md` |
| contract | `gdtools_oracle manifest --check` / `generate` / `verify` | pass (487 / 0 written / 481 ok) | `verification/integrated.md` |
| contract | `gdtools_oracle compare-native` / `compare-native-test-runner` | pass (98 / 20, 0 mismatches) | `verification/integrated.md` |
| integration | `GODOT_BIN=… python -m unittest discover -s compat/tests` | pass (108 tests OK) | `verification/integrated.md` |
| boundary | `git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml` | pass | `verification/integrated.md` |
| coverage | not configured (disabled in workflow config) | n/a | — |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1, FR-2 | `cli.blood`, `test_options.blood`, `test_validation.blood` | `test_options_tests.blood`, `test_validation_tests.blood`, baseline gut/flag vectors | covered |
| FR-3, FR-4, FR-5 | `test_discovery.blood` | `test_discovery_tests.blood`, `test_command_tests.blood`, discovery baseline cases | covered |
| FR-6 | `godot.blood` | `godot_tests.blood`, godot baseline cases, real Godot 4.8 | covered |
| FR-7, FR-8 | `test_preflight.blood`, `test_protocol.blood` | `test_preflight_tests.blood`, baseline preflight vectors | covered |
| FR-9, FR-10 | `test_process.blood`, `test_orchestrator.blood` | `test_process_tests.blood`, `test_orchestrator_tests.blood` | covered |
| FR-11 | `test_protocol.blood`, `test_results.blood` | `test_protocol_tests.blood`, `test_results_tests.blood`, real-Godot retry/flaky | covered |
| FR-12, FR-13 | `test_addon.blood`, `test_addon_assets.blood` | `test_addon_tests.blood`, `compat/tests/test_addon_assets.py` | covered |
| FR-14, FR-15, FR-16 | `test_results.blood`, `test_command.blood`, `cli.blood`, `envelope.blood` | `test_results_tests.blood`, JUnit/JSON goldens, `compare-native-test-runner` | covered |
| FR-17 | `test_process.blood`, `test_orchestrator.blood`, `test_command.blood`, `test_preflight.blood` | suite/import/preflight interrupt unit tests + real-signal E2E | covered (fixed in round 1) |
| FR-18 | `test_options.blood`, `test_validation.blood` | deferred-flag rejection vectors | covered |
| FR-19 | `docs/cli-contract.md`, `docs/native-test-runner.md`, oracle fixtures/goldens, real-Godot tests | Phase 6 evidence, `compat/README.md`, `compat/NOTICE` | **partial** — truncation divergence undocumented (F2) |
| NFR-1 | native-only product code | Phase 6 grep audit + boundary check | covered |
| NFR-2, NFR-3 | `test_io.blood`, deterministic ordering, goldens | goldens, `compare-native*` | **partial** — byte-vs-character truncation divergence (F2) |
| NFR-4 | `test_process.blood`, `test_preflight.blood` | `test_process_tests.blood`, real-signal interrupt E2E | covered |
| NFR-5 | command failure helpers, `test_protocol.blood` | `test_protocol_tests.blood`, `test_preflight_tests.blood` | **partial** — non-ASCII truncation can trap (F2) |
| NFR-6, NFR-7, NFR-8 | fixture project, asset hash checks, workflow commands | Phase 1 evidence, `test_addon_assets.py`, `verification/integrated.md` | covered |
| AC-1 … AC-7, AC-9 | per spec | phase evidence + integrated verification | covered |
| AC-8 | `test_command.blood` exit map | `test_command_tests.blood`, real-signal interrupt E2E | **partial** — import/preflight interrupt exits (F1) |

## Findings

### Critical

- none

### High

- **F1 — An interrupt during import or preflight is swallowed**
  - **File:** `blood/packages/gdtools/test_preflight.blood:398,544`, `blood/packages/gdtools/test_command.blood:387-392,409-419`
  - **What:** The import and preflight phases check only `outcome.timed_out` and never `outcome.interrupted`, and `test_command.blood` discards the returned `ProcessOutcome` from `native_import_project` through the `try { … .None }` form. Because `process_run_captured` consumes the pending signal and returns normally with `interrupted == true`, a SIGINT during the Godot import kills that one process and the run proceeds through preflight and every suite to a normal exit; during preflight the interrupt SIGKILLs the preflight and surfaces as "did not produce a structured result … (process exit code -1)" mapped to exit 2.
  - **Why:** Spec FR-17 and AC-8 require SIGINT/SIGTERM during preflight/execution to kill in-flight process trees, stop dispatching suites and exit 130; upstream treats both phases as interrupts. Users currently get an ignored interrupt or a misleading exit 2.
  - **Fix:** Propagate an interrupted outcome from `native_import_project` and check `outcome.interrupted` in `native_run_preflight` right after `process_run_captured` (before timeout/result handling); in `test_command.blood` route the interrupted case to the interrupt failure path (exit 130, pinned message, no JUnit) before any further Godot dispatch.
  - **Requirement:** FR-17, AC-8
  - **Status:** fixed in round 1 (`4b2d89e`); delta re-review round 2 confirmed fixed
  - **Test gap:** compat integration scenarios sending SIGINT during fake-Godot `--import` and during the preflight script (assert exit 130, `interrupted` envelope, no `results.xml`), plus Blood unit tests that the interrupted outcome is surfaced rather than swallowed.

- **F2 — Byte-based truncation traps on non-ASCII**
  - **File:** `blood/packages/gdtools/test_results.blood:193,760`
  - **What:** `native_truncate` and `native_truncate_output` slice with `push_str_range(text, 0, limit - 1)` / `push_str_range(text, 0, 5000)` while guarding with the byte length `text.len()`. `std.text.Builder.push_str_range` requires `s.is_char_boundary(from + count)` (byte count), so any non-ASCII message or captured stream beyond the 120/200/5000 limits usually cuts inside a character and traps with `RequiresViolation`. The oracle truncates by characters (`first_line[:limit-1]`, `text[:5000]`), so limits also diverge for non-ASCII.
  - **Why:** A trap (or, with contracts relaxed, invalid output) from ordinary non-ASCII test output violates NFR-5 (no panics/partial output) and the spec's required unicode truncation edge case, and silently diverges from the oracle limits required by NFR-3/NFR-1 documentation.
  - **Fix:** Count and cut by characters on a boundary — compute the byte offset of the (limit-1)-th character start via a byte scan (skipping UTF-8 continuation bytes) or the std boundary helpers, compare against a character count, then `push_str_range(text, 0, cutoff)`; share one helper for both call sites (mirroring the existing `std.text.is_char_boundary` guard in `test_preflight.blood:131`).
  - **Requirement:** NFR-3, NFR-5, FR-19 (documented divergences)
  - **Status:** fixed in round 1 (`4b2d89e`); delta re-review round 2 confirmed fixed
  - **Test gap:** `test_results_tests.blood` cases with a non-ASCII message longer than the compact limit and a captured stream with non-ASCII bytes at the 5000-byte edge, asserting no trap and character-based, oracle-equal truncation.

### Medium

- none

### Low

- **F3 — Synthetic `<process>` result uses `attempts: 0`**
  - **File:** `blood/packages/gdtools/test_orchestrator.blood:250-267`
  - **What:** `native_process_error` hard-codes `attempts: 0`, outside the protocol's declared `attempts >= 1` bound; upstream builds that result through the model and carries the default `1`.
  - **Why:** Latent only today (no rendering path exposes it), but it would surface as a wrong `attempts` if the synthetic result gained a rendering path or was re-validated.
  - **Fix:** Set `attempts: 1` for the synthetic `<process>` result.
  - **Requirement:** none
  - **Status:** fixed in round 1 (`4b2d89e`); delta re-review round 2 confirmed fixed
  - **Test gap:** assert `attempts == 1` in the orchestrator engine-failure case.

- **F4 — Dead assertion in the gated real-engine import smoke** (round 2)
  - **File:** `blood/packages/gdtools/test_preflight_tests.blood:573`
  - **What:** The smoke asserted `outcome.interrupted == false` (and, adjacent, `outcome.timed_out == false`) on the value returned by `native_import_project`, which the round-1 fix made unobservable: the function now fails `NativeInterruptError` on a consumed interrupt and `PreflightError` on a timeout before returning, so neither condition can be true.
  - **Why:** An assertion that can no longer fail gives false confidence that an interrupted real import is observed rather than surfaced through the failure path.
  - **Fix:** Replaced both dead assertions with the observable fact `process_outcome_succeeded(outcome)` about a completed real import, and pointed the comment at the stub-engine interrupt scenarios that cover the interrupted case end to end.
  - **Requirement:** NFR-4
  - **Status:** resolved by the primary in the round-2 trivial-fix fast path (`9e3b992`, `verification/phase-r2.md`).

## Overrides

- none

## Plan compliance

All six planned phases landed (`345a3e4`, `b812e13`, `460812b`, `8c9d9f6`,
`8cdccc5`, `3a0b1e3`) with checkpoints, evidence and matching tasks; no
out-of-phase files. Two plan statements overstate coverage: P4/P5 list FR-17 as
verified although import/preflight interrupts are unhandled (F1), and P6 claims
a complete divergence list although byte-vs-character truncation is
undocumented (F2).

The review-fix phase (`## Phase R1`, checkpoint `4b2d89e`, evidence
`verification/phase-r1.md`) and the round-2 fast-path fix (`9e3b992`, evidence
`verification/phase-r2.md`) are recorded in the plan with their findings, so the
overstated P4/P5/P6 statements are corrected by the fix commits.

## Out of scope

Deferred surface tracked on the roadmap: RM-9 (nature parity), RM-10 (coverage),
RM-11 (watch/check), RM-12 (lifecycle), RM-18 (Windows), RM-26 (coverage-addon
preload gap), RM-27 (CI parity comparators). The 12 accepted divergences in
`docs/native-test-runner.md` are out of scope for findings. Pre-existing shared
modules (`envelope.blood`, config/root parsing) and the generated
`test_addon_assets.blood` blob were read for consistency only.

## Debt

- none deferred; all three findings are in scope for the review-fix phase.

## Doc sync

`updated` — the post-review sync added one clarification to
`docs/native-test-runner.md` ("Process and interrupt behavior"): the interrupt
contract covers the Godot import and protocol preflight phases as well as suite
execution, which is what the round-1 fix made true. No spec, product,
product-guideline or tech-stack change was needed (the review fixes removed a
divergence rather than adding one, so the divergence list is unchanged and no
new surface exists).

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 2 | 0 | 1 | 0 |
| 2 (delta re-review of `4b2d89e`; new reviewer, new delegate) | PASS WITH FINDINGS | 0 | 0 | 0 | 1 | 3 (F1, F2, F3) |
| 2 (fast-path fix `9e3b992`, F4 resolved) | PASS | 0 | 0 | 0 | 0 | 4 (F1–F4) |
