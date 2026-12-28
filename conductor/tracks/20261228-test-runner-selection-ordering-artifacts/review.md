# Review: Complete native test-runner selection, ordering, snapshot, and artifact parity (RM-9b)

- **Track:** `20261228-test-runner-selection-ordering-artifacts`
- **Type:** `feature`
- **Branch:** `feat/20261228-test-runner-selection-ordering-artifacts`
- **Range:** `e632654125644bfff3e25a81fc7005b45b6388d1..5028390`
- **Date:** `2026-12-28T10:30:00Z`
- **Verdict:** `BLOCK`

## Summary

RM-9b core behavior (flags, sharding, seeded ordering, snapshot env propagation, run identity/artifact index, JSON/JUnit/human publication) is implemented and all 19 pinned baseline vectors pass byte-exact, but the spec-required opt-in additive comparator (`GDTOOLS_NATIVE_COMPARE=1 ... test_compare_native_runner_all_vectors`) fails on head with 11 mismatches across 10 `cli_rm9b_*` vectors, and the integrated evidence never executed that comparator (it incorrectly claimed `GDTOOLS_NATIVE_COMPARE=1 compare-native-test-runner` ran all 72 additive vectors). Four High defects account for the mismatches; all are objective, local fixes for Phase R1.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `cd blood && blood test` | pass (371 passed, 0 failed) | `verification/integrated.md` |
| lint | `cd blood && blood lint` | pass (advice-only) | `verification/integrated.md` |
| static | `cd blood && blood check` | pass | `verification/integrated.md` |
| typecheck | `cd blood && blood check` | pass | `verification/integrated.md` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | `verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle {manifest --check,verify,compare-native,compare-native-test-runner,compare-native-linter,compare-native-formatter,compare-native-lifecycle,addon-assets --check}` | pass | `verification/integrated.md` |
| additive comparator | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_test_runner_additive_vectors.py' -k test_compare_native_runner_all_vectors` | **fail** (11 mismatches) | primary independent run on `5028390` |
| live Godot | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (159 OK, skipped=1) | `verification/integrated.md` |
| touch boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle ':!compat/src/gdtools_oracle/test_runner_baselines.py'` | pass (empty) | `verification/integrated.md` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P2.T1, P2.T4 | `test_options_tests.blood`; 28 green `cli_rm9b_*` vectors; `cli_rm9b_shard_and_watch` red | partial |
| FR-2 | P2.T2, P2.T4 | `test_validation_tests.blood:340-360`; `cli_rm9b_snapshot_check_and_update`, `cli_rm9b_shard_and_watch` red | partial |
| FR-3 | P2.T3, P2.T4 | `test_validation_tests.blood:230-260`; 3 config-fallback additive vectors red | partial |
| FR-4 | P3.T1 | `test_discovery_tests.blood`; additive `cli_rm9b_shard_*` green | covered |
| FR-5 | P3.T2, P4.T2 | `test_discovery_tests.blood`; additive `cli_rm9b_random_order_*`/`seed_*` green | covered |
| FR-6 | P3.T3 | `test_orchestrator_tests.blood:664-676`; phase-3 live Godot env probes | covered |
| FR-7 | P4.T1 | `test_io_tests.blood`; pinned 19/0 and additive artifact-index vectors | covered |
| FR-8 | P4.T2 | `test_orchestrator_tests.blood`, `test_io_tests.blood`; additive flaky/index vectors | covered |
| FR-9 | P4.T3 | `test_results_tests.blood`; pinned `compare-native-test-runner` 19/0 | covered |
| FR-10 | P2.T3, P2.T4 | `test_validation_tests.blood`; 3 of 6 fields never reach execution (`test_command.blood:596,598,630`) | partial |
| FR-11 | P1.T1-P1.T3, P4, P5.T2 | pinned 19/0; docs divergences retired; 10 additive vectors red under `GDTOOLS_NATIVE_COMPARE=1` | partial |
| NFR-1 | P3.T2, P4.T2 | additive `cli_rm9b_random_order_seeded`, `cli_rm9b_config_seed_zero` | covered |
| NFR-2 | P1.T1, P5.T1 | oracle commands pass; 20→19 frozen pinned inputs and 2 approved oracle-generator edits; `addon-assets --check` 11 `.gd` | partial |
| NFR-3 | P5.T1 | static/unit/build/contract/live Godot pass; additive comparator skipped/failing | partial |
| NFR-4 | P5.T3 | touch-boundary diff empty modulo approved oracle edit | covered |
| NFR-5 | P5.T1 | 371 unit tests pass; `compare-native` 98/0, linter 994/0, formatter 490/0, lifecycle 37/0 | covered |
| NFR-6 | P2.T1, P2.T2, P4.T3 | `cli_rm9b_snapshot_check_and_update` JSON envelope `data` mismatch | partial |
| AC-1 | P2.T1, P2.T4 | `test_options_tests.blood`; additive `--shard`/`--seed` error vectors | covered |
| AC-2 | P2.T2 | `test_validation_tests.blood`; 2 red additive vectors | partial |
| AC-3 | P2.T3 | `test_validation_tests.blood`; 3 red config-fallback vectors | partial |
| AC-4 | P3.T1 | additive `cli_rm9b_shard_2_of_4`, `cli_rm9b_shard_empty` | covered |
| AC-5 | P3.T2, P4.T2 | additive `cli_rm9b_random_order_seeded`, `cli_rm9b_no_random_order` | covered |
| AC-6 | P3.T3 | phase-3 live probes, `test_orchestrator_tests.blood:664-676` | covered |
| AC-7 | P4.T1, P4.T2 | `test_io_tests.blood`, `test_orchestrator_tests.blood` | covered |
| AC-8 | P4.T2 | `test_command_tests.blood`, `test_orchestrator_tests.blood` | covered |
| AC-9 | P4.T3 | `test_results_tests.blood`, pinned 19/0 | covered |
| AC-10 | P1.T1-P1.T3, P5.T1 | pinned 19/0; opt-in additive mode fails 11/72 | partial |
| AC-11 | P5.T1 | all other oracle commands, live Godot 159 OK (skipped=1), touch boundary clean | covered |
| AC-12 | P5.T2 | `docs/native-test-runner.md:513-596`, `docs/cli-contract.md:73-80,187-194` | covered |

## Findings

### Critical

- <none>

### High

- **F1 — Config-only `parallel`, `strict_orphans`, and `durations` do not reach execution**
  - **File:** `blood/packages/gdtools/test_command.blood:595-630`
  - **What:** `test_execute` passes `options.clone().parallel`, `options.clone().strict_orphans ?? false`, and `options.clone().durations` to `native_execution_options` / `test_human_lines`, ignoring the resolved `settings.parallel`, `settings.strict_orphans`, and `settings.durations` from `resolve_effective_settings` (`test_validation.blood:377-388`).
  - **Why:** FR-3, FR-10, AC-3 require all six `[test]` config fields to feed execution; additive vectors `cli_rm9b_config_fallback_all`, `cli_rm9b_config_fallback_all_human`, and `cli_rm9b_config_cli_overrides` fail against the native binary.
  - **Fix:** Use `settings.clone().parallel`, `settings.clone().strict_orphans`, and `settings.clone().durations`; add a CLI-level config-only test covering worker cap, `GD_TOOLS_STRICT_ORPHANS`, and durations output.
  - **Requirement:** FR-3 / FR-10 / AC-3
  - **Test gap:** `GDTOOLS_NATIVE_COMPARE=1` additive comparator `cli_rm9b_config_fallback_all`, `cli_rm9b_config_fallback_all_human`, `cli_rm9b_config_cli_overrides`
- **F2 — Usage `CommandError` in root `--json` mode emits `data: {"status":"error"}` instead of `{}`**
  - **File:** `blood/packages/gdtools/test_command.blood:88-115`
  - **What:** `test_validation_failure` routes every `CommandError` to `test_gut_runtime_failure`, which writes `data: {"status":"error"}`; upstream PRE_CONFIG/Click exit-2 errors write empty `data: {}`.
  - **Why:** Breaks NFR-6/FR-2 JSON envelope parity and fails additive vector `cli_rm9b_snapshot_check_and_update`.
  - **Fix:** Keep `test_gut_runtime_failure` for `--runtime gut` migration errors only; route declarative flag-validation `CommandError` through `test_usage_failure(root_json, command_error_entry("test", 2), 2)`.
  - **Requirement:** FR-2 / NFR-6 / AC-2 / AC-10
  - **Test gap:** `GDTOOLS_NATIVE_COMPARE=1` additive comparator `cli_rm9b_snapshot_check_and_update`
- **F3 — `--watch` rejected as `NoSuchOption` before `--shard` PRE_CONFIG exclusive rule**
  - **File:** `blood/packages/gdtools/test_options.blood:382-424`
  - **What:** `--watch` is absent from accepted option lists, so `--shard 2/4 --watch` fails with `No such option '--watch'.` before `test_command.blood:396` can emit `--shard and --watch cannot be combined; --shard is a CI concern and --watch is a dev-loop concern.` (`test_validation.blood:106-115`).
  - **Why:** FR-2 requires that exact first-violation message; additive vector `cli_rm9b_shard_and_watch` fails in both stdout and stderr.
  - **Fix:** Recognize `--watch` during parsing so `TestFlagState.watch` is set for PRE_CONFIG evaluation, then emit the exact `No such option '--watch'.` usage failure when `--watch` is used without `--shard` (or evaluate PRE_CONFIG rules before rejecting deferred RM-11 flags).
  - **Requirement:** FR-2 / AC-2 / AC-10
  - **Test gap:** `GDTOOLS_NATIVE_COMPARE=1` additive comparator `cli_rm9b_shard_and_watch`
- **F4 — Human reporter omits snapshot summary and obsolete-snapshots lines**
  - **File:** `blood/packages/gdtools/test_results.blood:1086-1121`
  - **What:** `native_human_result_lines` never emits upstream's `Snapshots: <written> written, <updated> updated, <matched> matched, <failed> failed` line or `Obsolete snapshots (not touched by this run):` block (cf. `gd-tools/src/gd_tools/test_results.py:203-225`).
  - **Why:** Six RM-9b additive vectors require exact stderr parity and fail: `cli_rm9b_snapshot_check`, `cli_rm9b_snapshot_check_human`, `cli_rm9b_snapshot_update`, `cli_rm9b_snapshot_update_over_config_check`, `cli_rm9b_config_snapshot_check`, and the snapshot portion of `cli_rm9b_config_fallback_all`.
  - **Fix:** Aggregate `snapshots_written`, `snapshots_updated`, `snapshots_matched`, `snapshots_failed` diagnostics plus obsolete snapshot paths and render those two lines in `native_human_result_lines` at the upstream position after `Run artifacts:`.
  - **Requirement:** FR-11 / AC-10
  - **Test gap:** `GDTOOLS_NATIVE_COMPARE=1` additive snapshot vectors

### Medium

- **F5 — Integrated evidence claims additive comparator ran when it was skipped**
  - **File:** `compat/tests/test_test_runner_additive_vectors.py:1127-1151`
  - **What:** `AdditiveNativeComparatorTests` is skipped unless `GDTOOLS_NATIVE_COMPARE=1`, which is read nowhere in `compat/src/gdtools_oracle/cli.py`; `integrated.md:23,40,61` incorrectly claims `GDTOOLS_NATIVE_COMPARE=1 compare-native-test-runner` executed all 72 additive vectors.
  - **Why:** AC-10 additive parity was reported verified without comparing the 72 additive vectors on head; the actual opt-in run fails 11/72.
  - **Fix:** Include `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_test_runner_additive_vectors.py' -k test_compare_native_runner_all_vectors` in the integrated chain and correct the evidence claim.
  - **Requirement:** AC-10 / NFR-3
  - **Test gap:** Integrated verification chain additive comparator step

### Low

- **F6 — Stale header comments**
  - **File:** `blood/packages/gdtools/test_command.blood:10-11`, `blood/packages/gdtools/test_orchestrator.blood:268-270`
  - **What:** Comments still state `artifact_index_path` is always null and `GD_TOOLS_STRICT_ORPHANS` is set only when `--strict-orphans` was requested.
  - **Why:** Contradicts RM-9b publication and config fallback implemented in this diff.
  - **Fix:** Update to state the artifact index is published and `GD_TOOLS_STRICT_ORPHANS` follows CLI > `[test]` config.
  - **Requirement:** FR-7 / FR-10
  - **Test gap:** <none>
- **F7 — Docs cite a verification command that does not run additive vectors**
  - **File:** `docs/cli-contract.md:503-506`, `docs/native-test-runner.md:622-632`
  - **What:** Docs claim `GDTOOLS_NATIVE_COMPARE=1 ... compare-native-test-runner` runs 72 additive vectors; the env var is only consumed by the unittest harness, so that command runs the 19 pinned vectors only.
  - **Why:** Operators following documented verification commands will not execute the additive comparator.
  - **Fix:** Document the actual opt-in unittest command from F5.
  - **Requirement:** FR-11 / AC-10
  - **Test gap:** <none>

## Overrides

- <none>

## Plan compliance

All 5 planned phases (31/31 tasks) are marked verified with checkpoints and evidence, and all phase artifacts exist. However, the claimed AC-10 verification is incomplete until the opt-in additive comparator passes; Phase R1 is appended to resolve F1–F7 and extend integrated verification to include that comparator.

## Out of scope

<none>

## Debt

- <none>

## Doc sync

`pending` — post-review doc corrections for F7 are included in Phase R1 / post-review sync.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 4 | 1 | 2 | 0 |
