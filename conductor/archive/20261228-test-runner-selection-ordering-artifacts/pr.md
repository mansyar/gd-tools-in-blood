## Summary

Completes RM-9b parity for the native Blood `test` runner: `--shard`, `--random-order`/`--no-random-order`, `--seed`, `--snapshot-check`/`--snapshot-update`, deterministic run identity and `artifacts.json` index publication, and exact JSON/JUnit/human output. All 19 pinned baseline vectors and 72 opt-in additive `cli_rm9b_*` vectors now match the CPython upstream byte-exact.

## Track

- **ID:** `20261228-test-runner-selection-ordering-artifacts`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261228-test-runner-selection-ordering-artifacts/spec.md`](conductor/archive/20261228-test-runner-selection-ordering-artifacts/spec.md)
- **Plan:** [`conductor/archive/20261228-test-runner-selection-ordering-artifacts/plan.md`](conductor/archive/20261228-test-runner-selection-ordering-artifacts/plan.md)
- **Review:** [`conductor/archive/20261228-test-runner-selection-ordering-artifacts/review.md`](conductor/archive/20261228-test-runner-selection-ordering-artifacts/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Regenerated Baselines & Additive RM-9b Oracle Vectors | Exact-upstream pinned baselines + opt-in additive vectors | verified | `ba0f720` | User-approved 12-line retirement of 7 artifact-index divergence annotations in `test_runner_baselines.py` |
| 2: RM-9b CLI Flags, Validation & Config Resolution | Flags, validation, config/CI/CLI precedence | verified | `be2a853` | Full comparator deferred until artifact-index publication in Phase 4 |
| 3: Shard Selection, Random Ordering & Snapshot Env | Sharding, seeded order/replay, snapshot env propagation | verified | `17a9d7e` | MT19937 port reproduces CPython `random.Random(seed)`; 31-bit splitmix64 seed generation |
| 4: Run Identity, Artifact Index & Output Publication | Run dir, `artifacts.json`, JSON/JUnit/human parity | verified | `db15b26` | User-approved retirement of stale `cli_test_flag_shard_unknown` vector (20→19 pinned) and 4 `cli_rm9a_deferred_*` specs |
| 5: Integrated Verification & Doc Sync | All layers + divergence retirement in docs | verified | `f4f4bc9` | Full chain with `--probe` for linter/formatter |
| R1: Review Fixes | Resolve review findings F1–F7 | verified | `40268d9` | Root-cause fixes for config-only settings, usage-error JSON envelope, `--watch` PRE_CONFIG rule, snapshot summary lines, and docs/evidence accuracy |

## Requirements

- [x] `FR-1` — Native RM-9b CLI option surface and exact help (tests: `test_options_tests.blood`, additive `cli_rm9b_*`)
- [x] `FR-2` — Exact upstream validation errors and precedence rules (`test_validation_tests.blood`, `cli_rm9b_shard_and_watch`, `cli_rm9b_snapshot_check_and_update`)
- [x] `FR-3` / `FR-10` — Effective settings from `[test]` config, CI env, CLI (`test_command_tests.blood`, config-fallback additive vectors)
- [x] `FR-4` — Plan-order shard selection (`test_discovery_tests.blood`, `cli_rm9b_shard_*`)
- [x] `FR-5` / `NFR-1` — Seeded random ordering and replay (`test_discovery_tests.blood`, `cli_rm9b_random_order_seeded`)
- [x] `FR-6` — Snapshot env propagation to isolated and batched workers (`test_orchestrator_tests.blood:664-676`)
- [x] `FR-7` / `FR-8` — Run identity, artifact layout, and `artifacts.json` publication (`test_io_tests.blood`, `test_orchestrator_tests.blood`)
- [x] `FR-9` / `NFR-6` — JSON `artifact_index_path`, JUnit `artifact_index`, `Run artifacts:` line, exact JSON envelopes (`test_results_tests.blood`, 19 pinned + 72 additive)
- [x] `FR-11` / `AC-10` — Retired divergences 7, 9, 13 and RM-9b part of 8; pinned 19/0 and opt-in additive 72/72
- [x] `NFR-2`–`NFR-5` / `AC-11`–`AC-12` — All oracle commands, live Godot 159 OK, touch boundary clean, docs synchronized

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static / unit / lint / build | `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools` | pass (375 unit tests, advice-only lint) | `verification/phase-R1.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle {manifest --check,verify,compare-native,compare-native-test-runner,compare-native-linter --probe blood/.blood/bin/lintprobe,compare-native-formatter --probe blood/.blood/bin/formatprobe,compare-native-lifecycle,addon-assets --check}` | pass (0 mismatches) | `verification/phase-R1.md` |
| additive comparator | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_test_runner_additive_vectors.py' -k test_compare_native_runner_all_vectors` | pass (19 pinned + 72 additive, 0 mismatches) | `verification/phase-R1.md` |
| live Godot | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (159 OK, skipped=1) | `verification/phase-R1.md` |
| touch boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle ':!compat/src/gdtools_oracle/test_runner_baselines.py'` | pass (empty) | `verification/phase-R1.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 2
- **Fixed:** 7 findings (F1–F7 in Phase R1)
- **Accepted/deferred:** 0 (see `review.md`)

## Deviations and risks

- **User-approved minimal oracle-generator edits** (2026-12-28): 12-line retirement of 7 artifact-index `divergence` annotations and 10-line retirement of the stale `cli_test_flag_shard_unknown` vector in `compat/src/gdtools_oracle/test_runner_baselines.py`; `compat/goldens/test_runner/baseline.json` regenerated via the pinned generator (20→19 vectors). All other `compat/src/gdtools_oracle/*` files and `gd-tools/` remain untouched.
- **Run ID:** 32 hex chars from `std.hash.blake3` over clock/wall_ns instead of `uuid.uuid4().hex` (`std.Uuid.v4()` requires `std.sys.Random`, unavailable within current root capability ceilings). Satisfies the safe-run-id regex and oracle `<RUN_ID>` normalization.
- **Divergence numbering:** `docs/native-test-runner.md` retains original numbering with retired 7, 9, 13 omitted to preserve divergence 10's documented identifier.

## Follow-ups

- none

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>
```

No migration or feature-flag rollout is required.
