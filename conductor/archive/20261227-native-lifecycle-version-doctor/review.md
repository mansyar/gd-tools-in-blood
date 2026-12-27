# Review: Native lifecycle commands, version, and doctor contract

- **Track:** `20261227-native-lifecycle-version-doctor`
- **Type:** `feature`
- **Branch:** `feat/20261227-native-lifecycle-version-doctor`
- **Range:** `d614932..230dc6d`
- **Date:** `2026-12-27T11:00:00Z`
- **Verdict:** `PASS WITH FINDINGS`

## Summary

All 5 planned phases and review-fix Phase R1 are verified with full configured
verification passing on the final tree (328 Blood tests, 482 goldens, all six
comparators plus `addon-assets --check`, 141 compat tests with pinned Godot
4.8, read-only `gd-tools/` unchanged). Round-1 review blocked on three High
findings (F1–F3); all ten round-1 findings F1–F10 were resolved in Phase R1
and confirmed by round-2 delta review. Two minor Low legacy-GUT oracle-fidelity
nits (F11, F12) remain and are recorded as non-blocking debt; `review.strict:
false` permits deferral.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| check/lint/test/build | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | pass | `verification/integrated.md` (328 tests, zero warnings) |
| corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass | `verification/integrated.md` (487 entries) |
| goldens | `compat/.venv/bin/python -m gdtools_oracle verify` | pass | `verification/integrated.md` (482 goldens, 0 mismatches) |
| CLI contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | pass | `verification/integrated.md` (98 vectors) |
| test-runner | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | pass | `verification/integrated.md` (20 vectors) |
| lifecycle | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | pass | `verification/integrated.md` (37 vectors) |
| lifecycle (python self-verification) | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary .conductor/evidence/oracle_gdtools_wrapper --profile python` | pass | `verification/integrated.md` (37 vectors) |
| addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | pass | `verification/integrated.md` |
| compat suite + Godot 4.8 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass | `verification/integrated.md` (141 tests OK) |
| snapshot integrity | `git diff --exit-code main -- gd-tools` | pass | `verification/integrated.md` |
| freshness | `git diff --name-only 65d77c9..HEAD -- . ':!conductor'` | pass | empty (post-R1 conductor evidence only) |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1, AC-1 | P2.T1, P2.T1.1, P2.T1.2 | `version_tests.blood`, lifecycle version suite | covered |
| FR-2, AC-2, AC-3 | P2.T2, P2.T3, Phase R1 F1/F4/F7 | `doctor_tests.blood`, lifecycle doctor suite (`doctor_missing_project`, `doctor_json_gut_legacy`, `doctor_json_fix_repeat`) | covered |
| FR-3, AC-4 | P3.T1 | lifecycle init suite | covered |
| FR-4, AC-5 | P3.T2 | lifecycle addons suite | covered |
| FR-5, AC-6 | P4.T1 | lifecycle clean suite | covered |
| FR-6, AC-7 | P4.T2, Phase R1 F3/F5 | `install_hooks_tests.blood`, lifecycle install-hooks suite (`hooks_outside_git`, `hooks_malformed_config`, `hooks_repeat`) | covered |
| FR-7, AC-8 | P4.T3 | lifecycle completion suite | covered |
| FR-8, AC-9 | P2.T3, P3.T3, P4.T1, Phase R1 F2 | `init_tests.blood` (3 autoload tests), lifecycle clean --coverage vector | covered |
| FR-9 | P1.T1, P1.T2, P1.T3, Phase R1 F6 | `test_lifecycle_compare.py`, `test_lifecycle_baselines.py`, 37/37 lifecycle vectors | covered |
| FR-10, AC-10 | P5.T1, P5.T3 | `.github/workflows/ci.yml`, `verification/integrated.md`, RM-27 closed | covered |
| NFR-1 | P2, P3, P4 | `blood check`, pure-Blood product sources | covered |
| NFR-2 | P1..P4, Phase R1 F7 | `verify` (482 goldens), `doctor_json_gut_legacy`, `blood test` (328) | covered |
| NFR-3 | P3.T2, P4.T1, P4.T2, Phase R1 F5/F6 | `install_hooks_tests.blood`, `hooks_malformed_config`, `test_extra_file_mismatch_reported` | covered |
| NFR-4 | P2..P4, Phase R1 F3/F5 | `compare-native` (98 vectors), lifecycle exit-2 error vectors | covered |
| NFR-5 | P5.T3, Phase R1 F8/F9/F10 | `docs/native-lifecycle.md`, `docs/cli-contract.md`, `conductor/tech-stack.md` | covered |
| AC-11 | P5.T2, Phase R1 | `verification/integrated.md` full chain | covered |

## Findings

### Critical

- <none>

### High

- <none> (round-1 F1, F2, F3 resolved in Phase R1 and confirmed in round 2)

### Medium

- <none> (round-1 F4, F5, F6, F7 resolved in Phase R1 and confirmed in round 2)

### Low

- **F11 — `doctor_has_gut_extends` accepts only single whitespace after `extends`**
  - **File:** `blood/packages/gdtools/doctor.blood:250-262`
  - **What:** Only one space or tab between `extends` and `GutTest` is
    recognized; the pinned oracle regex
    `^\s*extends\s+GutTest(?:\s|$)` matches arbitrary whitespace.
  - **Why:** A suite with `extends   GutTest` is omitted from `Legacy GUT`
    diagnostics, diverging from the oracle.
  - **Fix:** Trim the line, require the `extends` prefix, trim the remainder,
    and check the next token is `GutTest` followed by end-of-line or whitespace.
  - **Requirement:** FR-2
  - **Test gap:** Add `extends   GutTest` to
    `compat/fixtures/lifecycle/doctor_gut_suites.json` and regenerate goldens.

- **F12 — `doctor_legacy_gut_check` treats a plain file at `addons/gut` as a directory**
  - **File:** `blood/packages/gdtools/doctor.blood:315`
  - **What:** Uses `doctor_file_exists` (file or directory) instead of the
    oracle's `is_dir()` check.
  - **Why:** A regular file named `addons/gut` yields a false
    `addons/gut (GUT addon)` artifact label.
  - **Fix:** Use a directory-kind check on `std.path.join(root, "addons/gut")`.
  - **Requirement:** FR-2
  - **Test gap:** Add a doctor fixture with a plain file at `addons/gut` and
    assert no `(GUT addon)` label.

## Overrides

- <none>

## Plan compliance

All 5 planned phases (19 tasks) and Phase R1 (8 review-fix tasks) are marked
verified with deterministic checks, primary independent verification, and
recorded checkpoints. Every FR, NFR, and AC is covered; AC-2, AC-7, AC-9 gap
vectors flagged in round 1 were added and pass in round 2.

## Out of scope

Windows parity remains RM-18; shell-completion `_GD_TOOLS_COMPLETE` polish
remains RM-15.

## Debt

- F11, F12 — two Low legacy-GUT oracle-fidelity edge cases, deferred to a
  follow-up track (new roadmap item proposed); non-blocking under `review.strict: false`.

## Doc sync

`updated` — `conductor/tech-stack.md` dated status note updated with the
post-review 37-vector lifecycle count and Phase R1 resolution; `review.md` and
`metadata.json` reflect `PASS WITH FINDINGS` and `doc_sync: updated`.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 3 | 4 | 3 | 0 |
| 2 | PASS WITH FINDINGS | 0 | 0 | 0 | 2 | 10 |
