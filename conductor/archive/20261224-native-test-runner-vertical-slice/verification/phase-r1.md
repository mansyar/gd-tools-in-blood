# Phase R1 verification — Review Fixes (F1, F2, F3)

- Track: `20261224-native-test-runner-vertical-slice`
- Phase: R1 (`Review Fixes`)
- Date: 2026-12-24
- Branch: `feat/20261224-native-test-runner-vertical-slice`
- Base: `c4d6290` (phase base, `conductor(review): Add review fixes phase …`)
- Head: `bb29d33`
- Commits: `4fef1eb` (R1.T1), `70c2948` (R1.T2), `bb29d33` (R1.T3); R1.T4 is this file (left uncommitted by design)
- Result: **verified** — all three review findings fixed, every layer of the phase command exited 0, no regression in the untouched public surfaces.

Tasks covered: R1.T1 (F1 interrupt during import/preflight), R1.T2 (F2 non-ASCII
truncation), R1.T3 (F3 synthetic `<process>` attempts), R1.T4 (this evidence).

## Fixes

| Finding | Requirement | Change |
|---------|-------------|--------|
| F1 | FR-17, AC-8 | `native_import_project` and `native_run_preflight` now declare `fails { PreflightError, NativeInterruptError }` and fail `native_interrupt_error()` as soon as the captured outcome reports `interrupted`, immediately after the supervisor returns and before any timeout or result handling. `test_execute` catches `NativeInterruptError` around both calls and routes to the existing `test_interrupt_failure` path *before* the run directory/manifest exists: exit 130, pinned interrupt message on stderr, `interrupted` JSON envelope, no `results.xml`, no further Godot dispatch. `timed_out` handling and every existing non-interrupt message and exit code are byte-identical. |
| F2 | NFR-3, NFR-5, FR-19 | `test_results.blood` gained `native_char_byte_index(text, count)` (UTF-8 scan that skips continuation bytes) and `native_char_prefix(text, limit)`; `native_truncate` (120/200 compact limits) and `native_truncate_output` (5000 captured-stream limit) now compare and cut by character, so they match the oracle's character semantics and never split a code point. The JUnit writers `native_xml_text`/`native_xml_attribute`, which copied one byte at a time, now copy whole characters. ASCII output is unchanged. |
| F3 | NFR-3 | `native_process_error` now sets `attempts: 1`, matching the native protocol's `attempts: int = Field(default=1, ge=1)`. |

## Commands

The phase verification command was run once, synchronously in the foreground, on
head `bb29d33` (the eleven layers in one shell invocation; overall exit code 0):

| # | Command | Exit | Outcome |
|---|---------|------|---------|
| 1 | `cd blood && blood check` | 0 | `ok: check` |
| 2 | `cd blood && blood lint` | 0 | advice-only output; zero `warning lint[...]` lines |
| 3 | `cd blood && blood test` | 0 | `ok listed=0 picked=228 executed=88 passed=228 failed=0 skipped=0 refused=0 cached=140` |
| 4 | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| 5 | `cd blood && .blood/bin/gdtools --smoke` | 0 | `gdtools-dev-smoke-ok` |
| 6 | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `status ok`, `total 481`, `written 0` |
| 7 | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked 481`, `mismatches []` |
| 8 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 110 tests in 409.655s — OK` (includes the 3 interrupt scenarios) |
| 9 | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked 98`, `mismatches []` |
| 10 | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked 20`, `mismatches []` |
| 11 | `git diff --exit-code -- compat/goldens` | 0 | no output (regenerated goldens identical to the committed ones) |

Focused runs used while working, same revisions as their fix except where noted:

| Command | Exit | Outcome |
|---------|------|---------|
| `cd blood && blood test` (before the F2 XML fix) | 1 | 1 failed case, `gdtools.non-ascii results survive the junit serializer` — `requires_violation` in `std.text.Builder.push_str_range`, blamed at `gdtools.native_xml_attribute` (`native_junit_case` → `native_junit_xml`) |
| `cd blood && blood lint` (before the clone fix) | 1 | six `warning lint[clone_in_loop]` lines, all in the new `test_results.blood` code |
| `GODOT_BIN=… compat/.venv/bin/python -m unittest discover -s compat/tests -k interrupt -v` | 0 | `Ran 3 tests in 15.054s — OK` (existing execution interrupt plus the new import and preflight interrupt scenarios) |

Raw logs: `.conductor/evidence/phase-r1-verification.txt`, which references the
opencode shell output store
(`…/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2a578c16c001AbJOZB31h2LFDM.out`,
the 2226-line full chain).

## Acceptance coverage

| Finding / requirement | New or extended test | Observed result |
|-----------------------|----------------------|-----------------|
| F1 — interrupt during import stops the run (FR-17, AC-8) | `test_preflight_tests.blood`: `native import interrupt stops the run on the shared interrupt path` (stub engine kills the test process with `SIGINT`; `native_import_project` must fail `NativeInterruptError` carrying `native_interrupt_message()`) | passes in `blood test` |
| F1 — interrupt during preflight stops the run (FR-17, AC-8) | `test_preflight_tests.blood`: `native preflight interrupt stops the run on the shared interrupt path` (both `interrupted == true`, the pinned message, and `exit_code == 130` asserted) | passes in `blood test` |
| F1 — end-to-end exit contract for interrupts (FR-17, AC-8) | `compat/tests/test_native_test_runner_integration.py`: `test_interrupt_during_import_exits_130_and_skips_the_rest_of_the_run`, `test_interrupt_during_preflight_exits_130_and_skips_the_suites` (stub engine that answers `--version` and blocks in the requested phase; the run is `SIGINT`ed once the phase is live, then engine order, exit 130, pinned stderr message, `schema_version 1`/`command "test"`/`ok false`/`exit_code 130`/`errors[0].code "CommandError"`/`data.status "interrupted"`, absence of `.gd-tools/results.xml`, no further Godot dispatch, and no surviving stub process are asserted) | passes in the compat suite (3 interrupt tests `OK` standalone) |
| F1 — no further suites dispatched | the preflight scenario asserts the trace has exactly the `--import` and preflight invocations and no suite invocation | passes |
| F2 — compact message limit 120 truncates by character (NFR-3, NFR-5, FR-19) | `test_results_tests.blood`: `non-ascii content is truncated by character and never splits a code point` (`results_repeat("é", 130)` → `119 × "é" + "…"`, `char_count == 120`) | passes in `blood test` (trapped before the fix) |
| F2 — compact snippet limit 200 | same test (`" | "`-joined three-line snippet → `200` characters, oracle-equal) | passes |
| F2 — captured stream limit 5000 | same test (`native_truncate_output` on `6000 × "é"` → `5000 × "é" + "\n... (truncated)"`; a `5000`-character input is returned verbatim) | passes |
| F2 — non-ASCII survives the JUnit serializer | `test_results_tests.blood`: `non-ascii results survive the junit serializer` (non-ASCII class name, test name and failure text must appear unchanged in `native_junit_xml`) | passes (trapped before the XML copy fix) |
| F3 — synthetic `<process>` reports `attempts: 1` (NFR-3) | `test_orchestrator_tests.blood`: `native suite timeout reports a synthetic process error` extended with `assert_eq("synthetic attempts", failure.attempts, 1)` | passes in `blood test` |
| NFR-3 compatibility seams unchanged | layers 6–11 (oracle generate/verify, `compare-native`, `compare-native-test-runner`, `git diff --exit-code -- compat/goldens`) | 481 verified, 98 + 20 vectors compared, zero mismatches, goldens unchanged |
| FR-19 — docs/oracle fixtures/real-Godot tests | `docs/native-test-runner.md` already documents "the run is cancelled … exits 130 … no JUnit report is written" (Process and interrupt behavior) and its divergence list has no truncation entry, so no docs edit was needed or made; no oracle fixture new or changed | n/a |

## Deviations

| File | Reason |
|------|--------|
| `blood/packages/gdtools/test_results.blood` | Beyond the two truncation helpers named in F2, `native_xml_text` and `native_xml_attribute` also copied text one byte at a time and trapped on non-ASCII; the new non-ASCII JUnit regression test failed on exactly that, so they were fixed in the same commit (same defect class, still inside `Touches`). |
| `blood/packages/gdtools/test_command_tests.blood` | In `Touches` but not modified: `test_execute` cannot be unit-tested without a full engine setup, so the interrupt routing it now performs is covered by the `test_preflight_tests.blood` unit tests for the raised `NativeInterruptError` and by the two `compat` integration scenarios that assert the end-to-end 130/envelope/no-`results.xml` contract. |

## Notes

- Full discovery chain: `.conductor/evidence/phase-r1-verification.txt`; raw logs are
  retained in the opencode shell output store (referenced there, not committed).
- `blood lint` exits 0 with zero `warning lint[...]` lines; the remaining
  `advice lint[...]` lines (including pre-existing `needless_clone` findings) are
  informational and were not "fixed" outside the changed code.
- `compat/goldens` is byte-identical after regeneration; no fixture or golden was
  hand-edited, and the fake-Godot vectors were untouched.
- Godot prints the harmless `libfontconfig.so.1` notice and the root/superuser
  warning on stderr in headless mode while exiting 0.
- This evidence file is intentionally left uncommitted.

## Primary verification

Independent verification by the primary on head `bb29d33` (phase base `c4d6290`),
after the subagent reported:

- Phase guard (single read-only call, `--phase-base c4d6290 --reported-commits
  4fef1eb,70c2948,bb29d33`): `ok: true`; working tree clean; `state_violations`,
  `secret_violations` and `outside_touches` all empty; `can_squash: true`
  (fallback range `4fef1eb..bb29d33`); no merge commits and no unreported
  commits; plan progress still `6/6/40/40` (review-fix phase correctly excluded).
- Code inspection of the three fixes: `native_import_project` and
  `native_run_preflight` now declare `fails { PreflightError, NativeInterruptError }`
  and fail `native_interrupt_error()` immediately after the supervisor returns,
  before the timeout and result paths; `test_command.blood` catches
  `NativeInterruptError` around both calls and returns `test_interrupt_failure`
  before the run directory exists; `native_truncate`/`native_truncate_output` now
  compare and cut by character through `native_char_byte_index`/`native_char_prefix`
  (never splitting a code point) and the JUnit writers copy whole characters;
  `native_process_error` reports `attempts: 1`. Diff is 8 files, +392/−14, all
  inside the phase `Touches`.
- Full phase verification command re-run by the primary in one shell invocation
  (log `/tmp/opencode/phase-r1-primary.log`, raw output kept in the opencode shell
  store): `CHAIN_EXIT=0`. Layers: `blood check` → `ok: check`; `blood lint` →
  exit 0 with **0** `warning lint[...]` lines (`grep -c` over the full log);
  `blood test` → `ok picked=228 executed=88 passed=228 failed=0 skipped=0
  refused=0 cached=140`; `blood build gdtools.main …` → `ok: built gdtools.main`;
  `gdtools --smoke` → `gdtools-dev-smoke-ok`; `gdtools_oracle generate` →
  `total 481`, `written 0`; `gdtools_oracle verify` → `checked 481`,
  `mismatches []`; `GODOT_BIN=… unittest discover -s compat/tests` →
  `Ran 110 tests in 402.851s — OK`; `compare-native` → `checked 98`,
  `mismatches []`; `compare-native-test-runner` → `checked 20`, `mismatches []`;
  `git diff --exit-code -- compat/goldens` → clean (goldens byte-identical after
  regeneration).
- Findings closed: F1 (`FR-17`, `AC-8`) — interrupt during import/preflight now
  exits 130 on the shared interrupt path, no `results.xml`, no further Godot
  dispatch; F2 (`NFR-3`, `NFR-5`, `FR-19`) — character-based truncation plus the
  JUnit non-ASCII copy fix, with non-ASCII regression tests; F3 — synthetic
  `<process>` result carries `attempts: 1`.
- Accepted deviations in this phase: the two JUnit writer helpers fixed in the
  same commit as F2 (same defect class, same file), and
  `test_command_tests.blood` left unmodified with its coverage carried by the
  `test_preflight_tests.blood` unit tests plus the two compat integration
  scenarios.
