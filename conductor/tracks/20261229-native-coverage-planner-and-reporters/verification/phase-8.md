# Phase 8 Verification — Integrated Verification & Doc Sync

- **Track**: `20261229-native-coverage-planner-and-reporters`
- **Phase**: 8
- **Base commit**: `f107389`
- **Head commit**: `257a4d5`
- **Result**: verified

## Summary

Full end-to-end verification matrix executed across Blood check/lint/test/4 builds, corpus manifest & verify, 7 native comparators, addon assets check, both full 205-test compat unittest discoveries (native-comparison and real Godot 4.8), and pinned upstream/oracle/golden/addon diffs. All stages exited `0` with `mismatches: []`. Documentation synced: new `docs/native-coverage.md`; coverage-deferred notices retired in `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`.

See `conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/integrated.md` for the verbatim exact command, full commands table, acceptance-criteria table, evidence paths, deviations, and notes.

## Primary verification

Primary independently reran a representative exact-stage subset on final HEAD `257a4d5`:

| Command | Result |
| --- | --- |
| `(cd blood && blood check && blood test) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/coverage compat/addons` | exit 0: `blood check` ok; `blood test` 446 passed / 0 failed / 241 cached; manifest 487 entries ok; verify 482/482; compare-native 98/98; compare-native-test-runner 19/19; compare-native-lifecycle 37/37; addon-assets ok (11 .gd files); pinned upstream/oracle/goldens/addons diffs clean |

`phase_guard.py --track 20261229-native-coverage-planner-and-reporters --phase 8 --phase-base f107389 --reported-commits 257a4d5` reported `outside_touches: []`, `secret_violations: []`, `working_tree.clean: true`, `can_squash: true`; its two `ok: false` blockers are known guard limitations for Phase 8: (1) `integrated.md` is an explicitly planned `Touches` file in Phase 8 but the guard's generic `conductor/**` ownership rule only whitelists `phase-<n>.md`; (2) `phase-8.md` did not exist before the primary created this file. No unplanned Conductor state was modified by the subagent.
