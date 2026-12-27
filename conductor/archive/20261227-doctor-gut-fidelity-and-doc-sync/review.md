# Review: Doctor legacy-GUT fidelity and live doc sync

- **Track:** `20261227-doctor-gut-fidelity-and-doc-sync`
- **Type:** `bug`
- **Branch:** `fix/20261227-doctor-gut-fidelity-and-doc-sync`
- **Range:** `33a9695bcaf1956ef5be408426a0b6124295ec30..6ef1afd`
- **Date:** `2026-12-27`
- **Verdict:** `PASS`

## Summary

All 3 phases, 22 base tasks, and 4 R1 review-fix tasks are verified; FR-1..FR-8,
NFR-1..NFR-3, and AC-1..AC-8 are covered by the additive red/green proof and
the full CI-equivalent gate (`verification/integrated.md`, independently re-run
exit 0: 337 Blood tests, 482 goldens, six comparators 499/994/490/98/20/37 with
0 mismatches, 151 real Godot 4.8 compat tests, read-only boundaries clean).
Round 1 found 0 Critical / 0 High / 2 Medium / 1 Low; Phase R1 resolved all
three findings (`verification/phase-R1.md`, independently re-run exit 0:
339 Blood tests, 482 goldens, six comparators 499/994/490/98/20/37 with 0
mismatches, 151 real Godot 4.8 compat tests, read-only boundaries clean). Delta
re-review `ec89c5e..8511be0` returned `PASS` with 0 new findings.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `cd blood && blood test` | pass | `verification/integrated.md` (337 passed, 0 failed) |
| lint | `cd blood && blood lint` | pass | `verification/integrated.md` (advice-only notes, 0 warnings/errors) |
| typecheck | `cd blood && blood check` | pass | `verification/integrated.md` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` (+3 probes) | pass | `verification/integrated.md` |
| compat contract | Exact Phase 3 gate (manifest, verify, 6 comparators, addon-assets, real Godot 4.8 unittest, read-only diff) | pass | `verification/integrated.md` (`## Primary verification (independent re-run)`) |
| R1 full gate | Exact Phase R1 gate (same layers after F1/F2/F3 fixes) | pass | `verification/phase-R1.md` (`## Primary verification`, 339 passed, 151 compat tests OK) |
| R1 delta review | `ec89c5e..8511be0` + F1/F2/F3 closure | pass | delta reviewer result (PASS, 0 findings) |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P2.T1 + R1.T2 | `doctor_tests.blood`, additive `doctor_legacy_gut_whitespace`, `phase-2.md`, `phase-R1.md` | covered |
| FR-2 | P2.T2 + R1.T1 | `doctor_tests.blood`, additive `doctor_legacy_gut_plain_file*`, `phase-2.md`, `phase-R1.md` | covered |
| FR-3 | P2.T2 | 37-vector green comparator, `integrated.md` | covered |
| FR-4 | P1.T1/T2 | `compat/fixtures/lifecycle/additive/*`, baseline sha256 `d7d23e29...`, `verify` 482/0 | covered |
| FR-5 | P1.T3 + P2.T3 | `phase-1.md` red proof (4 mismatches), `phase-2.md` green proof | covered |
| FR-6 | P3.T1 | `conductor/tech-stack.md`, `README.md`, `docs/native-lifecycle.md`, `integrated.md` AC-7 | covered |
| FR-7 | P3.T2 | `integrated.md` AC-6 + Primary verification | covered |
| FR-8 | primary `c6857ff` + P3.T3 | `conductor/roadmap.md` Dropped row, `integrated.md` | covered |
| NFR-1 | all phases | `integrated.md` Checkout boundary proof; Phase 1 accepted `additive/` + `compat/tests/` deviation | covered |
| NFR-2 | all phases | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` exit 0 | covered |
| NFR-3 | primary `c6857ff` | no `conductor/archive/**` diff; roadmap drop via `conductor-roadmap` | covered |
| AC-1 | P2.T1 + R1.T2 | `phase-1.md` red, `phase-2.md` green, `phase-R1.md`, `doctor_tests.blood` | covered |
| AC-2 | P2.T2 + R1.T1 | `phase-1.md` red, `phase-2.md` green, `phase-R1.md`, additive plain-file vectors | covered |
| AC-3 | P1.T2 + P2.T1/T2 | additive whitespace/many/missing-dir/config-no-suites vectors | covered |
| AC-4 | P1.T1 | `phase-1.md`, `integrated.md` (37 vectors, 0 mismatches, baseline byte-stable) | covered |
| AC-5 | P1.T3 + P2.T3 | 337 Blood tests incl. direct unit cases for both functions | covered |
| AC-6 | P3.T2 | `integrated.md` AC-6 (all comparators, addon-assets, manifest, verify, 151 Godot tests) | covered |
| AC-7 | P3.T1 | `README.md`, `conductor/tech-stack.md`, `docs/native-lifecycle.md` | covered |
| AC-8 | primary + P3.T2 | read-only diff clean, RM-31 dropped at `c6857ff`, `integrated.md` committed | covered |

## Findings

All Round 1 findings were resolved in Phase R1 (`8511be0`) and confirmed by
delta re-review (`PASS`, 0 new findings).

### Critical

- <none>

### High

- <none>

### Medium

- **F1 (resolved in R1) — `doctor_is_dir` uses `Fs.list` instead of stat-based file kind**
  - **File:** `blood/packages/gdtools/doctor.blood:62-69`
  - **What:** Treats any `IoError` from `Fs.list` as non-directory, duplicating `path_is_dir` (`blood/packages/gdtools/config.blood:15-23`) with weaker semantics.
  - **Why:** Python `Path.is_dir()` uses `stat()` and returns true for a directory whose read permission is denied (EACCES on `opendir`), so native doctor would drop `addons/gut (GUT addon)` and diverge from the oracle (FR-2, AC-2/3).
  - **Fix:** Use `std.sys.Fs.stat_follow_os(std.path.OsPath.from_str(path))` with `stat.kind == std.sys.FileKind.Dir` inside the existing IoError try/catch, following symlinks like Python `Path.is_dir()`.
  - **Requirement:** FR-2, AC-2, AC-3
  - **Test gap:** Add a Blood unit case for a directory where `Fs.list` fails but stat kind is `Dir` (or explicit stat-kind helper assertions), asserting `addons/gut (GUT addon)` is still reported.

- **F2 (resolved in R1) — `\s` ASCII fast path misses U+001C–U+001F**
  - **File:** `blood/packages/gdtools/doctor.blood:265-271`
  - **What:** `doctor_gut_space_len` accepts only 0x09–0x0D and 0x20 before Unicode decoding; Python 3 `re` `\s` also treats U+001C–U+001F as whitespace (`str.isspace()`).
  - **Why:** A `.gd` file with `\x1cextends GutTest` or `extends\x1cGutTest` matches the oracle regex but is missed natively, contradicting FR-1 and `README.md:24-27`.
  - **Fix:** Include `b == 28u8 || b == 29u8 || b == 30u8 || b == 31u8` in the ASCII whitespace branch.
  - **Requirement:** FR-1, AC-1, AC-3
  - **Test gap:** Add Blood unit assertions and/or an additive vector containing U+001C–U+001F around `extends` and `GutTest`.

### Low

- **F3 (resolved in R1) — Python style-guide deviations in `test_doctor_legacy_gut_vectors.py`**
  - **File:** `compat/tests/test_doctor_legacy_gut_vectors.py:8,104,177`
  - **What:** Three lines exceed the 80-character limit; public functions with parameters lack `Args:`/`Returns:` sections required by `conductor/code_styleguides/python.md`.
  - **Why:** Changed lines deviate from the binding Python style guide; no functional impact.
  - **Fix:** Wrap those lines to <=80 characters and add `Args:`/`Returns:` docstring sections to `capture_vector`, `compare_vectors`, `compare_doctor_legacy_gut_vectors`, and `load_fixture`.
  - **Requirement:** none
  - **Test gap:** none

## Overrides

- <none>

## Plan compliance

All 3 phases and 22 base sub-tasks plus Phase R1's 4 review-fix tasks are `[x]`
with Result/Checkpoint/Evidence comments (`bab3463`, `fec031c`, `f41c2e9`,
`8511be0`); no task dropped. Final diff is within the union of phase Touches
plus primary Conductor state (`c6857ff`), except the documented Phase 1
accepted deviation (additive fixtures/vectors under
`compat/fixtures/lifecycle/additive/` and comparator in
`compat/tests/test_doctor_legacy_gut_vectors.py`, following parser-track
precedent to keep the 37-vector golden byte-stable).

## Out of scope

- <none>

## Debt

- <none — F1, F2, F3 resolved in Phase R1 and confirmed by delta re-review>

## Doc sync

`none` — post-review doc sync found no behavior or contract change relative to
`spec.md`, `conductor/tech-stack.md`, `product.md`, or
`product-guidelines.md`; R1 restated existing oracle parity and fixed style on
changed lines only. Existing live doc claims (`README.md`,
`conductor/tech-stack.md`, `docs/native-lifecycle.md`) remain accurate.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 2 | 1 | 0 (R1 planned) |
| R1 delta | PASS | 0 | 0 | 0 | 0 | 3 (F1, F2, F3 resolved) |
