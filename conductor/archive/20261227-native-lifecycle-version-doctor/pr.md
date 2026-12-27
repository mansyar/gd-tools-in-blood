## Summary

Implements all seven lifecycle commands natively in pure Blood under
`blood/packages/gdtools/` — `version`/`--version`, `doctor` (with idempotent
`--fix`), `init --non-interactive`, `addons`/`status`/`update`, `clean`,
`install-hooks`, and `completion` — with a deterministic lifecycle oracle,
fixtures, goldens, normalization, and `compare-native-lifecycle` comparator in
`compat/`. CI now enforces all six comparators plus `addon-assets --check`, and
stale no-remote/no-CI claims across the docs are reconciled with `origin` and
live CI/PR execution. Native-only divergences (version `0.1.0`, `data.versions`
keys `gd-tools`/`godot`, 8 in-project doctor checks without `GD Toolkit`,
`_GDTCoverage` autoload registration, structured exit-2 outside git) are
documented in `docs/native-lifecycle.md` and `docs/cli-contract.md`.

## Track

- **ID:** `20261227-native-lifecycle-version-doctor`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261227-native-lifecycle-version-doctor/spec.md`](conductor/archive/20261227-native-lifecycle-version-doctor/spec.md)
- **Plan:** [`conductor/archive/20261227-native-lifecycle-version-doctor/plan.md`](conductor/archive/20261227-native-lifecycle-version-doctor/plan.md)
- **Review:** [`conductor/archive/20261227-native-lifecycle-version-doctor/review.md`](conductor/archive/20261227-native-lifecycle-version-doctor/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Lifecycle oracle goldens and comparator | Deterministic lifecycle goldens, fixtures, normalization, comparator | verified | `c00ce89` | 487 corpus entries, 482 goldens, 34 initial vectors; primary rework fixed one assertion |
| 2: Version and native doctor | Native `version`/`--version`, `doctor`, `--fix`, `_GDTCoverage` autoload helper | verified | `182fe8f` | 11/11 version+doctor vectors, 320 Blood tests |
| 3: Init and addons | Deterministic `init --non-interactive` and backup-safe `addons` family | verified | `e0c3df7..26a422f` | 7/7 init+addons vectors; no-squash fallback due to primary evidence commit `1e87230` |
| 4: Clean, install-hooks, and completion | Scoped `clean`, idempotent `install-hooks`, four-shell `completion` | verified | `ca73cd8` | 16/16 vectors, 321 Blood tests |
| 5: CI enforcement, integration, and documentation reconciliation | Wire all comparators in CI, integrated verification, doc reconciliation | verified | `4c9ebc8` | Full chain pass, RM-27 closed; primary restored `conductor/tech-stack.md` ownership |
| R1: Review Fixes | Resolve F1–F10 and re-run full verification | verified | `65d77c9` | Removed fake `GD Toolkit` check, completed autoload registration, added outside-git/malformed-config exit-2 guards, comparator extra-file detection, deterministic GUT diagnostics |

## Requirements

- [x] `FR-1` — native `version` `0.1.0`, native-only `data.versions`, human table (`version_tests.blood`, lifecycle version suite)
- [x] `FR-2` — native-only `doctor` checks and idempotent `--fix` with backup preservation (`doctor_tests.blood`, lifecycle doctor suite)
- [x] `FR-3` — deterministic `init --non-interactive` without TTY (`lifecycle init suite`)
- [x] `FR-4` — `addons`, `status --check`, `update --dry-run` with `.backups/` (`lifecycle addons suite`)
- [x] `FR-5` — `clean` inventory and strictly scoped `.gd-tools/` targets (`lifecycle clean suite`)
- [x] `FR-6` — idempotent `install-hooks`, structured exit-2 outside git and on malformed config (`install_hooks_tests.blood`, `hooks_outside_git`, `hooks_malformed_config`)
- [x] `FR-7` — `completion` for bash/zsh/fish/powershell, exit 2 on invalid shell (`lifecycle completion suite`)
- [x] `FR-8` — `_GDTCoverage` autoload registration and `REMOVED_COVERAGE_FILES` cleanup (`init_tests.blood`, `clean --coverage` vector)
- [x] `FR-9` — deterministic lifecycle goldens, fixtures, normalization, comparator with extra-file detection (`test_lifecycle_compare.py`, `test_lifecycle_baselines.py`)
- [x] `FR-10` — all six comparators plus `addon-assets --check` in CI, stale docs reconciled, RM-27 closed (`.github/workflows/ci.yml`, `conductor/tech-stack.md`)
- [x] `NFR-1`..`NFR-5` — pure Blood, deterministic/idempotent, no data loss, shared CLI envelope, Linux authoritative with divergences documented
- [x] `AC-1`..`AC-11` — covered by the 37-vector lifecycle comparator, 328 Blood unit tests, and the full integrated chain

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| unit / lint / typecheck / build | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | pass | `conductor/archive/20261227-native-lifecycle-version-doctor/verification/integrated.md` (328 tests, 0 warnings) |
| corpus + goldens | `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` | pass | 487 entries, 482 goldens, 0 mismatches |
| contract / test-runner / lifecycle comparators | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools`, `compare-native-test-runner`, `compare-native-lifecycle` | pass | `98`, `20`, `37` vectors, 0 mismatches |
| lifecycle python self-verification | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary .conductor/evidence/oracle_gdtools_wrapper --profile python` | pass | `37` vectors, 0 mismatches |
| addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | pass | managed addons byte-identical |
| compat suite + Godot 4.8 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass | `Ran 141 tests — OK` |
| snapshot integrity | `git diff --exit-code main -- gd-tools` | pass | reference snapshot unchanged |

## Review

- **Verdict:** `PASS WITH FINDINGS`
- **Rounds:** 2
- **Fixed:** 10 findings (F1–F10 in Phase R1)
- **Accepted/deferred:** 2 Low findings (F11, F12 — legacy-GUT whitespace and `addons/gut` file-vs-dir edge cases; see `review.md` and RM-28)

## Deviations and risks

- `init` autoload registration is opt-in via `--register-autoload` so pinned
  golden init vectors keep upstream `project.godot` bytes; `doctor --fix`
  registers `_GDTCoverage` natively.
- Native `version` and `doctor` intentionally omit Python/gdtoolkit entries;
  `data.versions` contains only `gd-tools` (`0.1.0`) and `godot`.
- Completion scripts emit Click-style `_GD_TOOLS_COMPLETE` protocol stubs;
  protocol polish is deferred under RM-15.
- Windows parity remains unverified under RM-18.

## Follow-ups

- New roadmap item proposed for F11/F12 legacy-GUT edge cases; RM-15 for
  completion protocol polish; RM-18 for Windows parity.

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migrations, feature flags, or data changes are required; the read-only
`gd-tools/` snapshot is untouched.
