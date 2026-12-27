## Summary

Brings the native `gdtools doctor` legacy-GUT check to exact fidelity with the
pinned Python oracle: arbitrary whitespace in `^\s*extends\s+GutTest(?:\s|$)`
multiline matching and a stat-based directory check for `addons/gut`. Adds
additive red/green regression vectors without touching the 37-vector golden
baseline, reconciles stale live-doc claims, and retires roadmap item RM-31.

## Track

- **ID:** `20261227-doctor-gut-fidelity-and-doc-sync`
- **Type:** `bug`
- **Spec:** [`conductor/archive/20261227-doctor-gut-fidelity-and-doc-sync/spec.md`](conductor/archive/20261227-doctor-gut-fidelity-and-doc-sync/spec.md)
- **Plan:** [`conductor/archive/20261227-doctor-gut-fidelity-and-doc-sync/plan.md`](conductor/archive/20261227-doctor-gut-fidelity-and-doc-sync/plan.md)
- **Review:** [`conductor/archive/20261227-doctor-gut-fidelity-and-doc-sync/review.md`](conductor/archive/20261227-doctor-gut-fidelity-and-doc-sync/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Additive regression vectors and red proof | Additive fixtures/vector document and comparator red proof | verified | `bab3463` | 6 fixtures + 6 vectors under `compat/fixtures/lifecycle/additive/`, red on 4 vectors; 37-vector baseline byte-stable (`d7d23e29...`); accepted deviation: `additive/` + `compat/tests/` per parser precedent |
| 2: Doctor legacy-GUT fidelity fixes | Fix F11 whitespace matcher and F12 directory-kind check, Blood unit tests, green comparator | verified | `fec031c` | Byte-level multiline matcher + `doctor_is_dir` (later strengthened to stat-follow in R1); 3 direct Blood unit tests; additive comparator green |
| 3: Doc sync, full contract gate and roadmap retirement | Reconcile live docs, run full CI-equivalent gate, retire RM-31 | verified | `f41c2e9` | `conductor/tech-stack.md`, `README.md`, `docs/native-lifecycle.md`; full gate exit 0 incl. 151 real-Godot tests; RM-31 dropped at `c6857ff` |
| R1: Review Fixes | Resolve F1, F2, F3 | verified | `8511be0` | `stat_follow_os`/`FileKind.Dir` parity, U+001C–U+001F `\s` parity, Python style guide; 2 extra Blood unit tests + `UnreadableDirFs` forwarding layer; delta re-review PASS |

## Requirements

- [x] `FR-1` — multiline arbitrary-whitespace `^\s*extends\s+GutTest(?:\s|$)` parity (`blood/packages/gdtools/doctor.blood`, `doctor_tests.blood`, additive `doctor_legacy_gut_whitespace`)
- [x] `FR-2` — directory-kind check for `addons/gut` (`doctor_is_dir`, additive `doctor_legacy_gut_plain_file*`)
- [x] `FR-3` — other legacy-GUT behavior byte-identical (37-vector comparator, `phase-1.md`)
- [x] `FR-4` — additive fixtures/vectors; 37-vector baseline byte-stable (`compat/fixtures/lifecycle/additive/`, `verify` 482/0)
- [x] `FR-5` — red proof before fix and green proof after; direct Blood unit cases (`phase-1.md`, `phase-2.md`, `phase-R1.md`)
- [x] `FR-6` — live docs reconciled (`conductor/tech-stack.md`, `README.md`, `docs/native-lifecycle.md`)
- [x] `FR-7` — full contract/CI gate green (`verification/integrated.md`, `verification/phase-R1.md`)
- [x] `FR-8` — RM-31 retired via `conductor-roadmap` at `c6857ff` with linked verification evidence
- [x] `NFR-1` — strict disjoint touch boundary, zero overlap with RM-9a (`integrated.md` checkout boundary proof)
- [x] `NFR-2` — `gd-tools/` and `compat/src/gdtools_oracle/*` read-only (`git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`)
- [x] `NFR-3` — archived reviews immutable; roadmap changed only via `conductor-roadmap`
- [x] `AC-1` — `extends   GutTest` red before, green after
- [x] `AC-2` — plain file at `addons/gut` red before, green after
- [x] `AC-3` — extra whitespace/tabs, leading whitespace, CRLF, multiline suites, missing paths match oracle
- [x] `AC-4` — 37 pre-existing vectors and goldens byte-identical; 0 comparator mismatches
- [x] `AC-5` — `blood check/lint/test` pass, including direct unit tests
- [x] `AC-6` — all six comparators, addon-assets, manifest, verify, real Godot 4.8 `unittest discover -s compat/tests`
- [x] `AC-7` — live docs accurate and legacy-GUT fidelity documented
- [x] `AC-8` — read-only diff clean, RM-31 retired, verification evidence committed

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| typecheck / lint / unit / build | `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools` (+3 probes) | pass | `conductor/archive/20261227-doctor-gut-fidelity-and-doc-sync/verification/phase-R1.md` (339 Blood tests passed) |
| compat manifest & goldens | `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` | pass | `verification/phase-R1.md` (487 files, 482 goldens, 0 mismatches) |
| six comparators + addon assets | `compare-native-{parser,linter,formatter,test-runner,lifecycle}` / `compare-native` / `addon-assets --check` | pass | `verification/phase-R1.md` (499/994/490/98/20/37, 0 mismatches) |
| real Godot integration | `GODOT_BIN=... compat/.venv/bin/python -m unittest discover -s compat/tests` | pass | `verification/phase-R1.md` (`Ran 151 tests in 548.841s — OK`) |
| read-only boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` | pass | `verification/phase-R1.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 1 fix round (R1)
- **Fixed:** 3 findings (2 Medium, 1 Low)
- **Accepted/deferred:** 0 (Phase 1 accepted deviation documented in `review.md`)

## Deviations and risks

- **Accepted deviation (Phase 1):** additive fixtures, vector document, and
  comparator live under `compat/fixtures/lifecycle/additive/` and
  `compat/tests/test_doctor_legacy_gut_vectors.py` rather than touching
  read-only oracle code or root-level fixture JSON that is globbed into the
  golden baseline. Follows parser-track precedent to keep the 37-vector baseline
  byte-stable.
- **Runtime note:** full chained verification (~10 min) auto-backgrounded once
  past the 600 s foreground cap; no concurrent copy started, and exit 0 was
  confirmed before evidence was written.

## Follow-ups

- none

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migrations or feature flags; reverting restores the prior single-whitespace
and `Fs.exists` legacy-GUT behavior and leaves archived Conductor state consistent.
