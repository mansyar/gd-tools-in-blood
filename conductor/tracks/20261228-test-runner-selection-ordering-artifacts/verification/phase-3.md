# Phase 3 Verification: RM-9b Shard Selection, Random Ordering & Snapshot Env

- Track: `20261228-test-runner-selection-ordering-artifacts`
- Phase: 3
- Date: 2026-12-28
- Branch: `feat/20261228-test-runner-selection-ordering-artifacts`
- Base commit: `68c578c`
- Head commit: `0572fa7` (P3.T1/P3.T2 `ff6cf93`, P3.T2.1/P3.T2.2/P3.T3 `0572fa7`; evidence recorded here)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `ok: check`; advice-only lint (no warnings); `ok listed=0 picked=367 executed=152 passed=367 failed=0 skipped=0 refused=0 cached=215`; `ok: built gdtools.main -> .blood/bin/gdtools`; `manifest --check` `status: ok` (`gd-tools: 107`, `total: 487`); `verify` `checked: 482`, `mismatches: []`, `status: ok` |
| Lint log capture | `cd blood && blood check && blood lint > .conductor/evidence/phase-3-lint.log 2>&1` | 0 | `ok: check`, `lint_exit=0`; full advice-only lint output saved for inspection |
| Live Godot shard (2/4) | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 blood/.blood/bin/gdtools --json -p .conductor/evidence/live-godot-probe/project test --shard 2/4` | 0 | stderr `Running shard 2/4 (1 of 5 suites).`; `warnings: ["Running shard 2/4 (1 of 5 suites)."]`; `passed: 3` of 3; stdout single JSON envelope |
| Live Godot empty shard (6/6) | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 blood/.blood/bin/gdtools --json -p .conductor/evidence/live-godot-probe/project test --shard 6/6` | 0 | stderr `--shard 6/6: no suites assigned to this shard; nothing to run.`; `warnings` matches; `status: passed`, `total/passed/failed/skipped: 0`, `duration: 0.0`, `artifact_index_path: null` |
| Live Godot seeded order replay | `GODOT_BIN=... blood/.blood/bin/gdtools --json -p .conductor/evidence/live-godot-probe/project test --random-order --seed 42 --junit-xml .conductor/evidence/phase-3-junit-a.xml` vs `... test --seed 42 --junit-xml .conductor/evidence/phase-3-junit-b.xml` | 0 | Both stderr report `Random order: seed 42 (replay with --seed 42)`, `warnings: []`; `diff -u` on both JUnit XML files exit `0` (identical suite/method order); order matches CPython `random.Random(42)` permutation `s3:[t1,t2,t0], s1:[t1,t2,t0], s2:[t1,t0,t2], s4:[t0,t1,t2], s0:[t1,t2,t0]` |
| Live Godot snapshot env probes (8 cases) | `GODOT_BIN=... [CI=true] PROBE_EXPECT_UPDATE=... PROBE_EXPECT_CHECK=... blood/.blood/bin/gdtools --json -p .conductor/evidence/live-godot-probe/snapshot-project test [--snapshot-check\|--snapshot-update] [--isolate=suite]` | 0 | All 8 cases passed 2/2 GDScript assertions reading `OS.get_environment()` inside Godot workers: `--snapshot-check`, `--snapshot-update`, `CI=true` check, `CI=true --snapshot-update` (inherited CI check cleared), each in batched and `--isolate=suite` paths |

## Primary verification

- Independently re-run by the primary on `0572fa7`:
  - `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` → exit `0`; `ok: check`; advice-only lint (no warnings); `ok listed=0 picked=367 executed=152 passed=367 failed=0 skipped=0 refused=0 cached=215`; `ok: built gdtools.main -> .blood/bin/gdtools`; `manifest --check` ok (487 files); `verify` ok (482 checked, 0 mismatches).
- Deterministic phase guard: clean tree (evidence uncommitted, allowed), zero state/secret/outside-`Touches` files, `can_squash: true`, reported commits `ff6cf93,0572fa7`.
- AC-5 is intentionally partial here (`artifacts.json` seed publication deferred to Phase 4 per `plan.md`); accepted as the staged phase contract and tracked into Phase 4.

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-4 | Shard selection uses plan order `(i % N) + 1` before ordering/batching; empty shard prints exact message and returns zeroed passed result | `test_discovery.blood` `native_select_shard`; `test_command.blood` `test_execute` shard branch before import/preflight; `test_discovery_tests.blood` plan-order shard test; live `--shard 2/4` and `--shard 6/6` probes | done |
| FR-5 | 31-bit seed generated when omitted; CLI else config seed (`is not None`); one `random.Random(seed)` stream over suites then methods after preflight; always-print replay line (stderr under `--json`); effective seed recorded | `test_discovery.blood` `native_generate_seed`, `native_resolve_seed`, MT19937 `native_apply_random_order`; `test_command.blood` `effective_seed` → `native_execution_options.random_seed` and replay line in `report_lines`; `test_discovery_tests.blood` exact CPython permutation tests for 7 seeds; live seed-42 probe | done |
| FR-6 | `GD_TOOLS_SNAPSHOT_UPDATE=1` iff update; `GD_TOOLS_SNAPSHOT_CHECK=1` iff check, else remove check from inherited env; addon default honored | `test_orchestrator.blood` `native_suite_env` + `NativeExecutionOptions` snapshot flags; `test_command.blood` passes `settings.snapshot_check`/`settings.snapshot_update`; `test_orchestrator_tests.blood` isolated/batched env test; 8 live Godot snapshot env probes | done |
| NFR-1 | Deterministic suite/method order and shard assignments for same seed/fixture/Godot; replayable | Blood permutation and seed-range unit tests; live JUnit XML `diff` exit `0` between `--random-order --seed 42` and `--seed 42` | done |
| AC-4 | `--shard 2/4` takes plan indices `1, 5, 9, ...`; empty shard succeeds with exact no-suites message | `test_discovery_tests.blood` shard test; live `--shard 2/4` (1 of 5 suites, 3 tests) and `--shard 6/6` (zeroed passed result) | done |
| AC-5 | `--seed 42 --random-order` and `--seed 42` replay byte-identical order, print exact seed line on stderr under `--json`, and record `seed: 42` in `artifacts.json` | Replay line and byte-identical JUnit order verified live; `random_seed: Option<i64>` recorded on `NativeExecutionOptions` for Phase 4 artifact-index publication (`artifacts.json` / `Run artifacts:` deferred per plan) | partial (artifact index deferred to Phase 4) |
| AC-6 | `--snapshot-check`, `--snapshot-update`, `config.test.snapshot_check`, `CI=true` produce exact worker env in isolated and batched paths; inherited CI check cleared on update | `test_orchestrator_tests.blood` env test; live probes for CLI check/update, `CI=true` check, `CI=true --snapshot-update` in both batched and isolated paths (`config.test.snapshot_check` resolved in Phase 2 `resolve_effective_settings` and consumed via `settings.snapshot_check`) | done |

## Evidence Paths

- `blood/packages/gdtools/test_discovery.blood` — `native_select_shard`, `native_generate_seed`, `native_resolve_seed`, MT19937 shuffle and `native_apply_random_order`.
- `blood/packages/gdtools/test_command.blood` — shard branch, effective seed/ordering, replay line, `native_execution_options` wiring.
- `blood/packages/gdtools/test_orchestrator.blood` — `NativeExecutionOptions` snapshot/seed fields, `native_suite_env` propagation.
- `blood/packages/gdtools/test_discovery_tests.blood`, `blood/packages/gdtools/test_orchestrator_tests.blood` — 3 new Blood unit tests (367 total passing).
- `.conductor/evidence/phase-3-lint.log` — full advice-only lint output (gitignored).
- `.conductor/evidence/live-godot-probe/` — temporary Godot 4.8 shard/ordering/snapshot probe projects (gitignored).
- `.conductor/evidence/phase-3-seed42-a.log`, `phase-3-seed42-b.log`, `phase-3-seed42-a2.log`, `phase-3-seed42-b2.log`, `phase-3-junit-a.xml`, `phase-3-junit-b.xml` — seed replay artifacts.
- `.conductor/evidence/phase-3-snap-*.log` — 8 snapshot env probe logs (`check`, `update`, `ci-check`, `ci-update` × batched/isolated).

## Deviations

- None. All edits stayed within the Phase 3 `Touches` files (`blood/packages/gdtools/test_discovery.blood`, `test_command.blood`, `test_orchestrator.blood`, `test_discovery_tests.blood`, `test_orchestrator_tests.blood`); no golden edits were needed because `gdtools_oracle verify` checks committed goldens against the pinned Python oracle, not the Blood binary.

## Notes

- Blood 0.0.19 has no `SystemRandom` binding, so `native_generate_seed()` mixes monotonic nanosecond clock and inherited env text through splitmix64 into `[0, 2^31)`; it stays within upstream's 31-bit range and varies per invocation, while CPython `random.Random(seed).shuffle` is reproduced exactly via the MT19937 port.
- AC-5's `artifacts.json` `seed` field, `Run artifacts:` line, `Run artifacts:`-dependent additive vectors, full `compare-native-test-runner` (normal and `GDTOOLS_NATIVE_COMPARE=1`), and live Godot `unittest discover -s compat/tests` remain deferred to Phases 4/5 per `plan.md`; this phase does not claim those pass.
- Phase 2's effective settings resolution (`EffectiveTestSettings`) is consumed for `random_order`, `seed`, `snapshot_check`, and `snapshot_update`; `parallel`, `durations`, and `strict_orphans` consumption remain for later phases.
- Phase 1's divergence retirement in `compat/src/gdtools_oracle/test_runner_baselines.py` was left untouched.
