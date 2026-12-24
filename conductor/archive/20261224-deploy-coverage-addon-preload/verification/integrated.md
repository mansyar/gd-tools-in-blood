# Integrated Verification: 20261224-deploy-coverage-addon-preload

- **Track:** `20261224-deploy-coverage-addon-preload`
- **Date:** 2026-12-24
- **Branch:** `fix/20261224-deploy-coverage-addon-preload`
- **Base:** `604e80651e8930e7525e732daab62ea79f8c249e` (`main`)
- **Final phase checkpoint:** `8e27196` (Phase 2 product checkpoint)
- **State head:** `83bedbb`
- **Result:** pass

## Freshness check

`git diff --name-only 8e27196..83bedbb -- . ':!conductor'` is empty. Only
Conductor state/evidence files changed after the product checkpoint, so the
configured verification layers proven independently by the primary in
`conductor/tracks/20261224-deploy-coverage-addon-preload/verification/phase-2.md`
(`## Primary verification`, checkpoint `8e27196`) are reused for this
integrated verification. No additional non-Conductor files require a fresh
full-suite run.

## Verification layers

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `(cd blood && blood check && blood lint)` | 0 | reused from Phase 2 primary verification: `blood check` ok, `blood lint` zero warnings |
| unit | `(cd blood && blood test)` | 0 | review fix rerun: `picked=235 passed=235 failed=0 skipped=0` (`phase-R1.md`) |
| build/smoke | `(cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke)` | 0 | reused: built `gdtools.main`, smoke printed `gdtools-dev-smoke-ok` |
| contract | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | reused: status ok, total 487 |
| contract | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | reused: status ok, total 481, `written: 0` |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | reused: checked 481, `mismatches: []` |
| integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | reused: `Ran 113 tests in 485.632s`, `OK` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | reused: checked 98, `mismatches: []` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | reused: checked 20, `mismatches: []` |
| goldens | `git diff --exit-code -- compat/goldens` | 0 | reused: empty diff |

The exact Phase 2 chain completed with `CHAIN_EXIT=0`; log:
`/tmp/opencode/phase2-primary.log`.

## Review-fix update

Phase R1 (commit `f3b961a`) added only the unit test
`blood/packages/gdtools/test_addon_tests.blood`; no production Blood code,
compat/oracle code, docs, or goldens changed. Static, unit, and build/smoke
layers were rerun on that tree and exited 0 (`blood test` 235/235, see
`verification/phase-R1.md`, log `/tmp/opencode/review-fix-checks.log`). The
contract, real-Godot integration, and golden layers are reused from Phase 2
because the built product behavior and binary inputs are unchanged.

## Acceptance criteria coverage

| ID | Evidence across verified phases | Status |
| --- | --- | --- |
| AC-1 | Fresh-project real-Godot scenario (no pre-staged addons) exit 0, status passed, 2/2 passed, no compile errors; full-fixture run pins 12/8/2/2 totals | pass |
| AC-2 | Integration assertions and oracle comparator check `coverage.gd` / `coverage_core.gd` hashes and sizes against pinned snapshot | pass |
| AC-3 | Phase 1 unit matrix for sync paths, backups, marker idempotence, `AddonError`/exit 2; Phase R1 write-failure mapping test | pass |
| AC-4 | Pre-fix compile error/exit 2 recorded in Phase 2 evidence; post-fix scenario passes with harness pre-staging removed | pass |
| AC-5 | Docs/provenance updated; full verification chain passes with evidence in phase-1.md and phase-2.md | pass |

## Evidence

- `conductor/tracks/20261224-deploy-coverage-addon-preload/verification/phase-1.md`
- `conductor/tracks/20261224-deploy-coverage-addon-preload/verification/phase-2.md`
- `conductor/tracks/20261224-deploy-coverage-addon-preload/verification/phase-R1.md`
- `/tmp/opencode/phase2-primary.log`
- `/tmp/opencode/review-fix-checks.log`
