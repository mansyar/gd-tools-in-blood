# Review: Complete native test-runner selection, ordering, snapshot, and artifact parity (RM-9b)

- **Track:** `20261228-test-runner-selection-ordering-artifacts`
- **Type:** `feature`
- **Branch:** `feat/20261228-test-runner-selection-ordering-artifacts`
- **Range:** `e632654125644bfff3e25a81fc7005b45b6388d1..ad4e7dc`
- **Date:** `2026-12-28T11:45:00Z`
- **Verdict:** `PASS`

## Summary

RM-9b delivers exact native parity for `--shard`, `--random-order`/`--seed`, `--snapshot-check`/`--snapshot-update`, run identity (`artifacts.json`), artifact index publication, and JSON/JUnit/human output, with 19 pinned baseline vectors and 72 opt-in additive `cli_rm9b_*` vectors passing byte-exact. Round 1 (`BLOCK`: 4 High, 1 Medium, 2 Low) found that config-only settings did not reach execution, declarative `CommandError` emitted the wrong JSON envelope, `--watch` blocked PRE_CONFIG validation, and snapshot summary lines were missing; Phase R1 resolved all seven findings (F1–F7) with root-cause fixes and four new Blood unit tests. Round 2 delta review (`5028390..40268d9`) found no new defects and returned `PASS`.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `cd blood && blood test` | pass (375 passed, 0 failed) | `verification/phase-R1.md` |
| lint | `cd blood && blood lint` | pass (advice-only, 0 errors) | `verification/phase-R1.md` |
| static | `cd blood && blood check` | pass | `verification/phase-R1.md` |
| typecheck | `cd blood && blood check` | pass | `verification/phase-R1.md` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | `verification/phase-R1.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle {manifest --check,verify,compare-native,compare-native-test-runner,compare-native-linter --probe blood/.blood/bin/lintprobe,compare-native-formatter --probe blood/.blood/bin/formatprobe,compare-native-lifecycle,addon-assets --check}` | pass (487 / 482 / 98 / 19 / 994 / 490 / 37 / 11 `.gd`, 0 mismatches) | `verification/phase-R1.md` |
| additive comparator | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_test_runner_additive_vectors.py' -k test_compare_native_runner_all_vectors` | pass (19 pinned + 72 additive, 0 mismatches) | `verification/phase-R1.md` |
| live Godot | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (159 OK, skipped=1) | `verification/phase-R1.md` |
| touch boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle ':!compat/src/gdtools_oracle/test_runner_baselines.py'` | pass (empty) | `verification/phase-R1.md` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P2.T1, P2.T4, R1.T1 | `test_options_tests.blood`; additive `cli_rm9b_shard_and_watch` | covered |
| FR-2 | P2.T2, P2.T4, R1.T1 | `test_validation_tests.blood:443-457`; `cli_rm9b_snapshot_check_and_update`, `cli_rm9b_shard_and_watch` | covered |
| FR-3 | P2.T3, P2.T4, R1.T1 | `test_command_tests.blood:215-259`; config-fallback additive vectors | covered |
| FR-4 | P3.T1 | `test_discovery_tests.blood`; additive `cli_rm9b_shard_*` | covered |
| FR-5 | P3.T2, P4.T2 | `test_discovery_tests.blood`; additive `cli_rm9b_random_order_*`/`cli_rm9b_seed_*` | covered |
| FR-6 | P3.T3 | `test_orchestrator_tests.blood:664-676`; phase-3 live env probes | covered |
| FR-7 | P4.T1 | `test_io_tests.blood`; pinned/additive artifact-index vectors | covered |
| FR-8 | P4.T2 | `test_orchestrator_tests.blood`, `test_io_tests.blood`; flaky/index vectors | covered |
| FR-9 | P4.T3 | `test_results_tests.blood`; pinned `compare-native-test-runner` 19/0 | covered |
| FR-10 | P2.T3, P2.T4, R1.T1 | `test_validation_tests.blood`, `test_command_tests.blood:215-259`; additive config-fallback vectors | covered |
| FR-11 | P1.T1-P1.T3, P4, P5.T2, R1.T1, R1.T2 | pinned 19/0; opt-in additive 72/72; retitled docs | covered |
| NFR-1 | P3.T2, P4.T2 | additive `cli_rm9b_random_order_seeded`, `cli_rm9b_config_seed_zero` | covered |
| NFR-2 | P1.T1, P5.T1, R1.T2 | all oracle commands + opt-in additive unittest; approved `test_runner_baselines.py` edits only | covered |
| NFR-3 | P5.T1, R1.T1, R1.T2 | `verification/phase-R1.md` full chain exit 0 | covered |
| NFR-4 | P5.T3, R1.T2 | touch-boundary diff empty modulo approved oracle generator edit | covered |
| NFR-5 | P5.T1, R1.T1 | 375 unit tests; all comparators 0 mismatches; additive 72/72 | covered |
| NFR-6 | P2.T1, P2.T2, P4.T3, R1.T1 | `cli_rm9b_snapshot_check_and_update` JSON envelope parity | covered |
| AC-1 | P2.T1, P2.T4, R1.T1 | `test_options_tests.blood`; additive `--shard`/`--seed` vectors | covered |
| AC-2 | P2.T2, R1.T1 | `test_validation_tests.blood:443-457`; `cli_rm9b_shard_and_watch`, `cli_rm9b_snapshot_check_and_update` | covered |
| AC-3 | P2.T3, R1.T1 | `test_command_tests.blood:215-259`; additive config-fallback vectors | covered |
| AC-4 | P3.T1 | additive `cli_rm9b_shard_2_of_4`, `cli_rm9b_shard_empty` | covered |
| AC-5 | P3.T2, P4.T2 | additive `cli_rm9b_random_order_seeded`, `cli_rm9b_no_random_order` | covered |
| AC-6 | P3.T3 | phase-3 live probes, `test_orchestrator_tests.blood:664-676` | covered |
| AC-7 | P4.T1, P4.T2 | `test_io_tests.blood`, `test_orchestrator_tests.blood` | covered |
| AC-8 | P4.T2 | `test_command_tests.blood`, `test_orchestrator_tests.blood` | covered |
| AC-9 | P4.T3 | `test_results_tests.blood`; pinned 19/0 | covered |
| AC-10 | P1.T1-P1.T3, P5.T1, R1.T1, R1.T2 | pinned 19/0 + opt-in additive `test_compare_native_runner_all_vectors` 72/72 | covered |
| AC-11 | P5.T1, R1.T2 | all other oracle commands, live Godot 159 OK (skipped=1), touch boundary clean | covered |
| AC-12 | P5.T2, R1.T2 | `docs/native-test-runner.md:620-639`, `docs/cli-contract.md:502-512` | covered |

## Findings

### Critical

- <none>

### High

- <none> — Round 1 F1–F4 resolved in Phase R1 (`40268d9`), confirmed in Round 2 delta review.

### Medium

- <none> — Round 1 F5 resolved in Phase R1 (`40268d9`), confirmed in Round 2 delta review.

### Low

- <none> — Round 1 F6–F7 resolved in Phase R1 (`40268d9`), confirmed in Round 2 delta review.

## Overrides

- <none>

## Plan compliance

All 5 planned phases (31/31 tasks) and Phase R1 (2/2 tasks) are marked verified with checkpoints and evidence. The post-review delta re-review returned `PASS` with no new findings.

## Out of scope

- RM-10/RM-11 deferred flags and the `cli_rm9a_deferred_*` specs intentionally retired in Phase 4 remain outside RM-9b.

## Debt

- <none>

## Doc sync

`none` — `docs/native-test-runner.md` and `docs/cli-contract.md` were already synchronized during Phase 5 and Phase R1 (F7), and `conductor/product.md`, `tech-stack.md`, and `product-guidelines.md` require no changes.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 4 | 1 | 2 | 0 |
| 2 | PASS | 0 | 0 | 0 | 0 | 7 |
