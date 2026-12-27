## Summary

Brings the native `gdtools test` runner to RM-9a execution and flag parity in pure Blood: the full `--parallel`, `--durations`, `--compact`, `--exitfirst`/`-x`, `--isolate=suite`, `--strict-orphans`/`--no-strict-orphans`, and `--no-cache` surface, concurrent worker dispatch with batching, deterministic plan-order merge, fail-open content-keyed preflight/import caches, and synced documentation. All 20 pinned baseline vectors stay byte-stable, 38 additive vectors pass, and live Godot 4.8 integration is green with zero `gd-tools/` upstream edits.

## Track

- **ID:** `20261227-test-runner-execution-parity`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261227-test-runner-execution-parity/spec.md`](conductor/archive/20261227-test-runner-execution-parity/spec.md)
- **Plan:** [`conductor/archive/20261227-test-runner-execution-parity/plan.md`](conductor/archive/20261227-test-runner-execution-parity/plan.md)
- **Review:** [`conductor/archive/20261227-test-runner-execution-parity/review.md`](conductor/archive/20261227-test-runner-execution-parity/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Additive CLI Oracle Vectors | Add additive specs/goldens and a red comparator proof without changing existing goldens | verified | `b3d333a` | 38 specs/vectors under `compat/fixtures/test_runner/`; 31 red / 84 mismatches before implementation |
| 2: CLI Flags & Declarative Validation | Implement RM-9a flags and stage-aligned declarative validation | verified | `2f76088` | Required reconciliation of 2 contradictory legacy `native_expected` divergences (3 files, no oracle logic changes) |
| 3: Parallel Workers, Batching & Output Modes | Concurrent pure-Blood dispatch, batching, `--durations`, `--compact`, deterministic merge | verified | `aa1db6c` | Real-Godot interrupt test aligned with upstream `GD_TOOLS_SUITE_NAME` handling |
| 4: Preflight/Import Caches & `--no-cache` | Content-keyed fail-open caches under `.gd-tools/native/` | verified | `15b77c4` | `test_command.blood` wired `options.no_cache` and oracle-exact import error code |
| 5: Integrated Verification & Doc Sync | Full verification layers, live Godot 4.8, docs sync | verified | `845404f` | RM-9a divergences retired, RM-9b/RM-10/RM-11 rejections retained |
| R1: Review Fixes | Resolve review findings F1–F7 at root cause | verified | `f620bc6` | Protocol failure for unattributed worker entries, effective-worker slots, real AC-2 tests, non-UTF-8 cache digest fallback, comment cleanup |

## Requirements

- [x] `FR-1` — exact flag contract (`--parallel` 1–32 bare 4, `--durations` >= 0 bare 10, `--compact`, `--exitfirst`/`-x`, `--isolate=suite`, `--strict-orphans`/`--no-strict-orphans`, `--no-cache`; test: `blood/packages/gdtools/test_options_tests.blood`, `compat/fixtures/test_runner/additive_vectors.json`)
- [x] `FR-2` — worker sizing `max(1, min(cpu_count, ceil(suites/12)))` and consecutive <=12 chunks (test: `blood/packages/gdtools/test_orchestrator_tests.blood:533,573,588`)
- [x] `FR-3` — concurrent Godot dispatch, `GD_TOOLS_WORKER_SLOT`, `GD_TOOLS_STRICT_ORPHANS=1`, retries, `--exitfirst`, timeouts (test: `blood/packages/gdtools/test_orchestrator_tests.blood:481,533`, live Godot integration)
- [x] `FR-4` — fail-open content-keyed caches under `.gd-tools/native/{preflight-cache,import-cache}` (test: `blood/packages/gdtools/test_preflight_tests.blood:667`)
- [x] `FR-5` — slowest N tests via `--durations` (test: `blood/packages/gdtools/test_results_tests.blood`, `cli_rm9a_durations*` vectors)
- [x] `FR-6` — `--compact` human output with byte-identical `--json` (test: `blood/packages/gdtools/test_results_tests.blood`, `cli_rm9a_compact*` vectors)
- [x] `FR-7` — deterministic plan-order merge (test: `native_merge_outcomes`, AC-6 equivalence vectors)
- [x] `FR-8` — declarative PRE_CONFIG/POST_CONFIG/PRE_DISPATCH validation (test: `blood/packages/gdtools/test_validation_tests.blood`, 3 deferred unknown-option vectors)
- [x] `FR-9` — 38 additive oracle vectors with all 20 existing baseline vectors byte-stable (test: `compat/tests/test_test_runner_additive_vectors.py`, `compare-native-test-runner`)
- [x] `FR-10` — docs synced in `docs/native-test-runner.md` and `docs/cli-contract.md`
- [x] `NFR-1`..`NFR-5` — pure Blood, deterministic with no surviving children, fail-open caches, touch boundary respected, all verification layers + live Godot 4.8 green
- [x] `AC-1`..`AC-9` — all nine acceptance criteria covered; see `review.md` Requirements table

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | pass | `verification/phase-R1.md`, `verification/integrated.md` |
| lint | `cd blood && blood lint` | pass (advice-only, pre-existing) | `verification/phase-R1.md` |
| unit | `cd blood && blood test` | pass (351 passed, 0 failed) | `verification/phase-R1.md` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | `verification/phase-R1.md` |
| manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass (487 files) | `verification/phase-R1.md` |
| goldens | `compat/.venv/bin/python -m gdtools_oracle verify` | pass (482 checked, 0 mismatches) | `verification/phase-R1.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | pass (98 checked, 0 mismatches) | `verification/phase-R1.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | pass (20 checked, 0 mismatches; opt-in additive 20 + 38 byte-exact) | `verification/phase-R1.md` |
| addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | pass (11 pinned `.gd` unchanged) | `verification/phase-R1.md` |
| integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (152 tests, OK (skipped=1)) | `verification/phase-R1.md` |
| touch boundary | `git diff --exit-code main -- gd-tools` | pass | `verification/phase-R1.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 2 (round 1 `PASS WITH FINDINGS`: 0 Critical, 0 High, 4 Medium, 3 Low; delta re-review `PASS`: 0 findings)
- **Fixed:** 7 findings (F1–F7 in Phase R1, checkpoint `f620bc6`)
- **Accepted/deferred:** 0 (see `review.md`)

## Deviations and risks

- **Legacy oracle divergence retirement (Phase 2):** `cli_test_flag_parallel_unknown` (`--parallel 33`) and `cli_test_flag_compact_unknown` (`--compact`) asserted `No such option`, contradicting FR-1/AC-1 and the additive vectors. Their `native_expected` overrides were retired in `compat/src/gdtools_oracle/test_runner_baselines.py`, `compat/goldens/test_runner/baseline.json`, `compat/tests/test_test_runner_baseline.py`, plus the stale deferred-count assertion in `compat/tests/test_test_runner_additive_vectors.py`. No oracle comparison logic changed and all 20 baseline vector IDs remain.
- **Additive vectors location (Phase 1):** stored under `compat/fixtures/test_runner/` because `verify` prunes unexpected files under `GOLDEN_ROOTS`; the opt-in comparator `GDTOOLS_NATIVE_COMPARE=1` runs them alongside the 20 baseline vectors.
- **Click `--durations -1` quirk:** Click rejects `-1` as `No such option '-1'.` before `_validate_durations` runs; native matches the pinned Python oracle byte-for-byte.
- **Out-of-`Touches` wiring:** `blood/packages/gdtools/test_command.blood` (Phase 4) and `compat/tests/test_native_test_runner_integration.py` (Phase 3) were updated as required for `--no-cache` wiring, oracle-exact import error code, and test alignment. All are documented in the phase evidence files.
- **Config fields vs execution:** documented in `docs/cli-contract.md` (divergence 13) — config `test.parallel`/`test.durations` do not feed native execution, matching the pinned oracle.

## Follow-ups

- None for this track. Deferred RM-9b, RM-10 (coverage), RM-11 (watch/changed) remain tracked in `conductor/roadmap.md` with their existing unknown-option rejection preserved.

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migrations, data changes, or feature flags. Caches live under `.gd-tools/native/` and are fail-open; removing those directories simply forces a clean re-import.
