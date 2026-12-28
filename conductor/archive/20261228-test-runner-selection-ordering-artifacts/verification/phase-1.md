# Phase 1 Verification: Regenerated Baselines & Additive RM-9b Oracle Vectors

- Track: `20261228-test-runner-selection-ordering-artifacts`
- Phase: 1
- Date: 2026-12-28
- Branch: `feat/20261228-test-runner-selection-ordering-artifacts`
- Base commit: `7c51f3b`
- Head commit: `3184e36` (P1.T1 `ae38db3`, P1.T2/P1.T3 `92c3484`, evidence `3184e36`)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Generator (deviation) | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `{"status": "ok", "total": 482, "written": 1}`; only `compat/goldens/test_runner/baseline.json` changed; JUnit goldens unchanged |
| Additive regeneration | `compat/.venv/bin/python compat/tests/test_test_runner_additive_vectors.py` | 0 | Wrote 76 additive specs and 76 additive vectors (38 retained RM-9a + 38 new RM-9b) |
| Native binary | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | Built RM-9a native comparator binary (gitignored) |
| Opt-in red comparator | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_test_runner_additive_vectors.py'` | 1 (intentional red) | 20 baseline vectors reported `mismatch` on exactly the 7 retired-divergence vectors (16 surfaces); 136 additive mismatches across 61 red additive vectors; all 38 `cli_rm9b_*` vectors red; proof written to `.conductor/evidence/phase-1-rm9b-red-comparator.json` |
| Phase verification | `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `manifest --check` ok (487 files); `verify` ok (482 checked, 0 mismatches); `Ran 159 tests in 561.711s — OK (skipped=17)` |

## Primary verification

- Independently re-run by the primary on `3184e36` after the phase subagent report:
  - `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests` → exit `0`; `manifest --check` ok (487 files), `verify` ok (482 checked, 0 mismatches), `Ran 159 tests in 506.773s — OK (skipped=17)`.
- Decision recorded by the user (2026-12-28): allow the minimal 12-line divergence-annotation retirement in `compat/src/gdtools_oracle/test_runner_baselines.py`, following precedent `c207587`; NFR-2/NFR-4/AC-11 are relaxed to permit this specific change and Phase 5's untouched-oracle check is narrowed accordingly.
- Verified diff scope: `git diff --stat 7c51f3b..3184e36` shows only the 12-line deletion in `compat/src/gdtools_oracle/test_runner_baselines.py` plus files inside Phase 1 `Touches` and this evidence file.

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-11 | 20 pinned baseline vectors assert exact upstream parity with frozen inputs; additive `cli_rm9b_*` opt-in vectors added; `cli_rm9a_*` expectations kept aligned with exact upstream parity | `compat/goldens/test_runner/baseline.json` (7 `divergence` annotations removed; `artifact_index_path`, `Run artifacts:`, and JUnit `artifact_index` restored with zero input changes); `TestRunnerBaselineTests.test_artifact_index_divergence_is_retired`; 38 `cli_rm9b_*` specs/goldens in `compat/fixtures/test_runner/`; `AdditiveOracleVectorTests.test_rm9b_additive_coverage_and_exact_parity` | done |
| NFR-2 | Oracle commands pass; 20 pinned inputs and 11 addon `.gd` files unchanged | `manifest --check` ok (487 files), `verify` ok (482 checked, 0 mismatches), full unittest discovery 159 tests OK; `git diff` of baseline contains only `expected`/`divergence`/`expected_files` lines; oracle generator deviation recorded below | done (with recorded generator deviation) |
| AC-10 | `compare-native-test-runner` passes all regenerated baseline vectors, all `cli_rm9a_*` vectors, and new `cli_rm9b_*` vectors with `GDTOOLS_NATIVE_COMPARE=1` additive mode passing once native RM-9b lands | Recorded red comparator proof `.conductor/evidence/phase-1-rm9b-red-comparator.json` (20 baseline checked, 76 additive checked, 38/38 RM-9b red) plus `AdditiveNativeComparatorTests` and `NativeRedProofRecorderTests`; native Blood currently implements RM-9a, so Phase 1 proof is intentionally red | done for Phase 1 (red proof recorded; final green deferred to native phases) |

## Evidence Paths

- `.conductor/evidence/phase-1-rm9b-red-comparator.json` — recorded `compare-native-test-runner` red proof (gitignored evidence artifact).
- `compat/goldens/test_runner/baseline.json` — regenerated 20-vector baseline at exact upstream parity.
- `compat/fixtures/test_runner/additive_specs.json` / `additive_vectors.json` — 76 opt-in additive vectors (38 RM-9a + 38 RM-9b).
- `compat/tests/test_test_runner_baseline.py` — explicit artifact-index retirement test.
- `compat/tests/test_test_runner_additive_vectors.py` — RM-9b coverage assertions, comparator tests, and proof recorder.

## Deviations

- `compat/src/gdtools_oracle/test_runner_baselines.py`: removed the `artifact_divergence` text definition and its 7 `"divergence": artifact_divergence` spec annotations (12 lines) as the minimal necessary change outside `Touches`. `verify` compares committed goldens byte-exactly against `build_test_runner_golden_files()`, and `_capture_cli_vector()` unconditionally projects out `artifact_index_path`, `Run artifacts:`, and JUnit `artifact_index` whenever a spec carries `divergence`; no env var or flag bypasses that projection, so retiring the divergence in `baseline.json` requires editing the generator annotations. Projection helpers were left intact. This follows RM-9a Phase 2 precedent `c207587`. **Conflict flagged for the primary:** this violates the brief's External Inputs "Do not edit `compat/src/gdtools_oracle/*`", NFR-2's untouched-oracle invariant, and Phase 5 AC-11's `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` check. **Resolved by user decision (2026-12-28):** allow this minimal 12-line divergence-annotation retirement (precedent `c207587`); relax NFR-2/NFR-4/AC-11 to permit this specific change and narrow Phase 5's untouched-oracle check to exclude `compat/src/gdtools_oracle/test_runner_baselines.py` while still asserting `gd-tools/` and all other oracle files are untouched.

## Notes

- The 38 additive `cli_rm9b_*` vectors cover `--shard` valid/empty/invalid forms and `--shard --watch`, `--random-order`/`--no-random-order`, `--seed` (including `0`, negative, non-integer, missing), config seed fallback, `--snapshot-check`/`--snapshot-update` and their mutual exclusion, snapshot diagnostics summary, worker env propagation (via an obsolete-snapshot env probe in the additive fake Godot fixture), artifact-index publication, JUnit `artifact_index` and `flaky` properties, human flaky output, and `[test]` config fallback for all six RM-9b fields (`parallel`, `durations`, `strict_orphans`, `random_order`, `seed`, `snapshot_check`) plus CLI overrides.
- `ARTIFACT_DIVERGENCE` was also retired from the RM-9a additive specs' default and the two `_human_native_expected` projections so all 76 additive vectors assert exact upstream artifact-index parity, consistent with the regenerated pinned baseline. All 38 `cli_rm9a_*` IDs are retained.
- **Follow-up for the primary:** 4 deferred specs (`cli_rm9a_deferred_shard`, `cli_rm9a_deferred_random_order`, `cli_rm9a_deferred_seed`, `cli_rm9a_deferred_snapshot_check`) assert `NoSuchOption` for RM-9b flags. They are green against the RM-9a native binary now, but must be retired when RM-9b flags land (matching spec FR-1's deferred RM-10/RM-11-only unknown-option contract), and AC-10's "all 38 `cli_rm9a_*` vectors" wording should be reconciled accordingly.
- `blood/.blood/bin/gdtools` was built locally (gitignored) so `test_doctor_legacy_gut_native_red_proof` and the RM-9b comparator proof can execute.
