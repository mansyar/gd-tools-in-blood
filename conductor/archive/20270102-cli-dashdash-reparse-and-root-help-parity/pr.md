## Summary

Restores Click `Group.resolve_command` after-`--` reparse parity at the root and `config` groups in the Blood-built `gdtools`, pins the exact 1556-byte upstream 14-command root `--help`, and validates `--project`/`-p` path values across both root parse passes. Retires F8/F6 in `docs/cli-contract.md` and RM-20 in `conductor/roadmap.md`, with 37 additive parity vectors and goldens captured solely from the frozen Python oracle while all 98 frozen baseline vectors stay untouched.

## Track

- **ID:** `20270102-cli-dashdash-reparse-and-root-help-parity`
- **Type:** `bug`
- **Spec:** [`conductor/archive/20270102-cli-dashdash-reparse-and-root-help-parity/spec.md`](conductor/archive/20270102-cli-dashdash-reparse-and-root-help-parity/spec.md)
- **Plan:** [`conductor/archive/20270102-cli-dashdash-reparse-and-root-help-parity/plan.md`](conductor/archive/20270102-cli-dashdash-reparse-and-root-help-parity/plan.md)
- **Review:** [`conductor/archive/20270102-cli-dashdash-reparse-and-root-help-parity/review.md`](conductor/archive/20270102-cli-dashdash-reparse-and-root-help-parity/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Click group reparse and exact root help in Blood | Root/config after-`--` reparse, exact upstream root `--help`, Blood unit tests | verified | `1b5e4bb` | Machine-level `blood toolchain default 0.0.23` to match `package.lock` (no repo file changed) |
| 2: Additive parity vectors with frozen baselines intact | Additive opt-in vectors/goldens and oracle-vs-native runner | verified | `0e60bab` | 26 additive vectors; 98 frozen baseline vectors unchanged |
| 3: Documentation, roadmap retirement, and integrated verification | Retire F8/F6 and RM-20; full parity chain | verified | `e5ff90d` | Docs/roadmap synced; integrated evidence recorded |
| R1: Review Fixes | Resolve F1 (High), F2 (Medium), F4 (Low) | verified | `b06eef2` | 11 further additive vectors; `--project`/`-p` path validation and `skip_next` option-value handling |

## Requirements

- [x] `FR-1` — Root after-`--` reparse (`cli_tests.blood`, `compat/fixtures/contract_additive/vectors.json`)
- [x] `FR-2` — `config` after-`--` reparse (`cli_tests.blood`, `compat/goldens/contract_additive/config_dashdash_*.json`)
- [x] `FR-3` — Root `--json` envelope parity incl. `--project` path validation (`cli.blood`, `cli_tests.blood`, `root_json_*.json`)
- [x] `FR-4` — Exact upstream root `--help` (`root_help.blood`, `root_help_tests.blood`, `root_help_exact_stdout.json`)
- [x] `FR-5` — Additive opt-in parity vectors (`compat/tests/test_contract_additive_dashdash.py`)
- [x] `FR-6` — Docs/roadmap retirement (`docs/cli-contract.md`, `conductor/roadmap.md`)
- [x] `NFR-1`..`NFR-5` — Verification layers, touch boundary, oracle invariance, determinism, doc sync (`verification/integrated.md`)
- [x] `AC-1`..`AC-11` — All acceptance criteria covered (`review.md`)

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| Blood check / lint / test / build | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | pass | `verification/phase-R1.md` (510 tests, 0 failed) |
| Corpus | `gdtools_oracle manifest --check && gdtools_oracle verify` | pass | 487 files, 482 frozen goldens, 0 mismatches |
| Six comparators | `compare-native-parser`, `compare-native-linter`, `compare-native-formatter`, `compare-native`, `compare-native-test-runner`, `compare-native-lifecycle` | pass | 0 mismatches (499 / 994 / 490 / 98 / 19 / 37) |
| Addon assets | `gdtools_oracle addon-assets --check` | pass | 11 pinned `.gd` assets verified |
| Compat tests | `unittest discover -s compat/tests` (default and `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64`) | pass | 440 tests OK both runs; 39 additive tests |
| Frozen boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` | pass | clean |

## Review

- **Verdict:** `PASS`
- **Rounds:** 2 (round 1 BLOCK; round 2 delta re-review `PASS WITH FINDINGS`, N1 Low fixed by trivial doc-comment fix `73e449d`)
- **Fixed:** F1 (High), F2 (Medium), F4 (Low), N1 (Low)
- **Accepted/deferred:** 1 (F3 — stale `(debt F8)` prose in out-of-scope `docs/native-coverage.md` and `docs/native-lifecycle.md`, documented in `review.md` Debt)

## Deviations and risks

- Local Blood toolchain default was `0.0.19` while `conductor/tech-stack.md` and `blood/package.lock` require `0.0.23`; set `blood toolchain default 0.0.23` on the machine (no repository file changed).
- `verification/integrated.md` and `conductor/roadmap.md` are authorized Phase 3 deliverables; the generic phase guard misclassifies them as state changes (documented in `verification/phase-3.md` and `verification/phase-R1.md`).

## Follow-ups

- F3 — separate docs sync to retire stale `(debt F8)` prose in `docs/native-coverage.md:218-220` and `docs/native-lifecycle.md:138-140` (outside this track's strict touch boundary).

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migration or feature flags; rollback restores the prior root/help parsing and reopens RM-20/F8/F6 documentation.
