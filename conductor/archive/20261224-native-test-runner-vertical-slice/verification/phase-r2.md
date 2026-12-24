# Phase R2 verification — Review Fixes round 2 (F4)

- Track: `20261224-native-test-runner-vertical-slice`
- Phase: R2 (review-fix round 2, trivial-fix fast path)
- Date: 2026-12-24
- Branch: `feat/20261224-native-test-runner-vertical-slice`
- Base: `99fc5da` (state commit after Phase R1; code delta is against `4b2d89e`)
- Head: recorded in the commit created with this file
- Result: **verified** — the single round-2 finding (F4, Low) is resolved and the
  affected checks pass.

## Finding resolved

| Finding | Severity | Change |
|---------|----------|--------|
| F4 — dead (tautological) assertion in the real-engine import smoke | Low | `blood/packages/gdtools/test_preflight_tests.blood` asserted `outcome.timed_out == false` and `outcome.interrupted == false` after `native_import_project`, which can no longer be true: the function now fails `PreflightError` on a timeout and `NativeInterruptError` on a consumed interrupt *before* returning (`test_preflight.blood:401-410`), so both assertions could never fail. They were replaced by one observable fact about a completed real import, `process_outcome_succeeded(outcome)` ("real Godot import succeeded"), with a comment pointing at the stub-engine interrupt scenarios in `compat/tests/test_native_test_runner_integration.py` that cover the interrupted case end to end. |

The reviewer flagged only the `interrupted` line; the adjacent `timed_out` line
became dead in the same commit for the same reason and was removed with it.
No product code changed in this round — only the test file.

## Commands

| # | Command | Exit | Outcome |
|---|---------|------|---------|
| 1 | `cd blood && blood check` | 0 | `ok: check` |
| 2 | `cd blood && blood lint` | 0 | advice-only output; zero `warning lint[...]` lines |
| 3 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 cd blood && blood test` | 0 | `ok listed=0 picked=228 executed=88 passed=228 failed=0 skipped=0 refused=0 cached=140` |
| 4 | `GODOT_BIN=… blood test -k "native import smoke against a real Godot" --exact --show-output` | 0 | `picked=1 executed=1 passed=1 failed=0` — the rewritten assertion ran against the real Godot 4.8 engine (`gdtools.native import smoke against a real Godot … pass cases=1`) |

Layer 3 was re-run with `GODOT_BIN` exported so the gated smoke test takes its
real-engine branch; the earlier chains ran it without the variable, where the
test asserts the gate instead. Layers 6–11 of the round-1 chain are unaffected
(no product, oracle, fixture or golden file changed in this round), and the
regenerated goldens were byte-identical in Phase R1.

## Primary verification

The primary (not the reviewer) ran the affected configured checks on the fixed
tree: `blood check` → `ok: check`; `blood lint` → exit 0 with zero
`warning lint[...]` lines; `GODOT_BIN=… blood test` → `picked=228 executed=88
passed=228 failed=0 skipped=0 refused=0`; and the focused
`blood test -k "native import smoke against a real Godot" --exact` run →
`passed=1`, proving the rewritten assertion executes against the real Godot 4.8
engine. Phase guard (`--phase r2 --phase-base 99fc5da`, reported commit
`9e3b992`) returned `ok: true` with a clean working tree, no state/secret or
outside-`Touches` violations and `can_squash: true`.

## Notes

- This round used the review-fix trivial fast path: one Low, mechanical,
  single-file test fix in the round-1 review-fix `Touches`, verified by the
  affected configured checks.
- Godot's harmless `libfontconfig.so.1` / root-superuser stderr notices were
  present in the focused run and the engine still exited 0.
- Working tree contained only this evidence file before the commit below.
