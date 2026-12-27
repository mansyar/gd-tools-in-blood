# Review: Implement native formatter with byte parity and safety gates

- **Track:** `20261226-native-formatter`
- **Type:** `feature`
- **Branch:** `feat/20261226-native-formatter`
- **Range:** `2b36678a244bb0a667c7ce24bf7876f457358a11..626796e`
- **Date:** `2026-12-27T13:10:00+07:00`
- **Verdict:** `PASS`

## Summary

All five phases and 55 tasks are implemented and verified with byte-exact
corpus and runner parity (460/460 outputs, 27/27 errors, 3/3 runner goldens,
490 checked with zero mismatches). Round 1 found two local correctness defects
(Unicode visual-width accounting in wrapping and `-q` suppression of
`No .gd files found.`) plus two documentation inaccuracies. All four findings
were resolved in Phase R1 (`a8062be`) with behavioral tests; delta re-review
round 2 confirmed every finding fixed and returned `PASS` with zero findings.

## Verification

Freshness reuse from `conductor/tracks/20261226-native-formatter/verification/integrated.md`
at `626796e`; no non-Conductor files changed after checkpoint `a8062be`.

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | pass | `verification/integrated.md` |
| lint | `blood lint` | pass (advisory only) | `verification/integrated.md` |
| test | `blood test` | pass (313 passed) | `verification/integrated.md` |
| build | `blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools` | pass | `verification/integrated.md` |
| contract | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (129 tests, 16 skipped) | `verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass (481 / 487) | `verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | pass (490 checked, mismatches: []) | `verification/integrated.md` |
| contract | `compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))" && git diff --exit-code origin/main -- gd-tools compat/goldens` | pass (empty golden diff) | `verification/integrated.md` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T2, P1.T3 | `formatter_tests.blood`, `formatter_compare.py` | covered (F1 non-ASCII width edge) |
| FR-2 | P2.T1, P2.T2 | `formatter_phase2_tests.blood`, `formatter_compare.py` | covered (F1 non-ASCII width edge) |
| FR-3 | P1.T1, P1.T4 | `formatter_tests.blood`, `formatter_compare.py` | covered |
| FR-4 | P2.T3, P2.T4 | `formatter_phase2_tests.blood`, `format_tests.blood` | covered |
| FR-5 | P3.T2 | `format_tests.blood`, `cli.blood` | covered |
| FR-6 | P3.T1 | `format_tests.blood` | covered |
| FR-7 | P3.T1 | `format_tests.blood`, `formatter_compare.py` | covered |
| FR-8 | P3.T3, R1.T2 | `format_tests.blood` | covered |
| FR-9 | P3.T3, R1.T2 | `format_tests.blood` | covered |
| FR-10 | P4.T1–P4.T4 | `formatprobe/main.blood`, `test_formatter_compare.py` | covered |
| FR-11 | P5.T1 | `.github/workflows/ci.yml` | covered |
| FR-12 | P5.T2, R1.T3 | `docs/native-formatter.md`, `docs/cli-contract.md`, READMEs | covered |
| NFR-1 | P1–P5 | `integration.md`, build checks | covered |
| NFR-2 | P1.T2, P2.T1, P4.T4 | `formatter_compare.py` | covered (F1 non-ASCII width edge) |
| NFR-3 | P2.T4, P3.T1 | `formatter_phase2_tests.blood`, `format_tests.blood` | covered |
| NFR-4 | P1.T1, P2.T3, P3.T1 | `format_tests.blood`, `test_formatter_compare.py` | covered |
| NFR-5 | P3.T1, P4.T1, P4.T2 | `formatprobe/main.blood`, `formatter_compare.py` | covered |
| NFR-6 | P5.T3 | `verification/integrated.md` | covered |
| AC-1 | P1–P4 | `verification/integrated.md` | covered |
| AC-2 | P1.T4, P2.T4 | `formatter_tests.blood`, `formatter_phase2_tests.blood` | covered |
| AC-3 | P2.T3, P2.T4 | `formatter_phase2_tests.blood`, `format_tests.blood` | covered |
| AC-4 | P3.T1–P3.T4, R1.T2 | `format_tests.blood`, `verification/integrated.md` | covered |
| AC-5 | P4.T2, P4.T3 | `test_formatter_compare.py`, `verification/integrated.md` | covered |
| AC-6 | P5.T1 | `.github/workflows/ci.yml` | covered |
| AC-7 | P5.T2, P5.T3, R1.T3 | `verification/integrated.md`, docs | covered |

## Findings

### Critical

- <none>

### High

- <none>

### Medium

- **F1 — Visual width counts UTF-8 bytes instead of Unicode code points**
  - **File:** `blood/packages/gdtoolkit/formatter.blood:431-443`
  - **What:** `fmt_visual_length` adds one column per non-tab byte, while pinned
    `gdtoolkit/formatter/expression.py:119` uses
    `len(line.replace('\t', ' ' * TAB_INDENT_SIZE))` in code points. Called by
    `formatter_wrap.blood:89` and 15 other width checks, so multibyte lines near
    `max_line_length` wrap earlier than upstream (the 487-entry corpus has no
    non-ASCII bytes).
  - **Why:** Violates FR-1/FR-2/NFR-2 parity for non-ASCII GDScript near the wrap
    threshold.
  - **Fix:** Iterate Unicode code points, adding 4 for tab and 1 per code point.
  - **Requirement:** FR-1, FR-2, NFR-2
  - **Test gap:** Add an engine wrapping test with non-ASCII string literals or
    identifiers at the exact `max_line_length` boundary, compared to pinned
    gdtoolkit 4.8.0 output.

- **F2 — `-q` does not suppress `No .gd files found.`**
  - **File:** `blood/packages/gdtools/format_command.blood:237-247`
  - **What:** `FormatCommandOptions.quiet` is unused; `format_human_output` emits
    `No .gd files found.` unconditionally and `run_format_pipeline` adds it to
    envelope `warnings`. Upstream `output.print_info` suppresses this message
    (including `capture_warning`) under `Verbosity.QUIET`.
  - **Why:** Diverges from pinned verbosity behavior (FR-8, FR-9).
  - **Fix:** Thread `options.quiet` into `format_human_output` and the envelope
    warning block; skip both when quiet.
  - **Requirement:** FR-8, FR-9
  - **Test gap:** Add human and `--json` tests for `gdtools -q format` in an empty
    directory asserting no no-files message and empty `warnings`.

### Low

- **F3 — Default discovery and stream claims in `docs/native-formatter.md`**
  - **File:** `docs/native-formatter.md:64-79`
  - **What:** Says discovery starts at cwd with no PATHS (actually project root
    when known, else cwd), and says `No .gd files found.` is written to stderr
    (actually stdout in human mode, stderr under root `--json`).
  - **Why:** Inaccurate authoritative docs (FR-12, AC-7).
  - **Fix:** Correct both statements.
  - **Requirement:** FR-12, AC-7
  - **Test gap:** none

- **F4 — Stale envelope warnings claim in `docs/cli-contract.md`**
  - **File:** `docs/cli-contract.md:256-259,299-303`
  - **What:** Claims `warnings` is "currently always `[]`" in root envelopes and
    describes `No .gd files found.` only on stderr; `format` populates `warnings`
    and routes the message to stdout in human mode.
  - **Why:** Stale contract documentation (FR-12, AC-7).
  - **Fix:** Note the `format` no-files warning and human-mode stdout routing.
  - **Requirement:** FR-12, AC-7
  - **Test gap:** none

## Overrides

- <none>

## Round 2 delta re-review

Independent fresh reviewer confirmed F1–F4 fully fixed by `a8062be`, verified
the new F1/F2 behavioral tests uncached and against the pinned 4.8.0 and Click
oracles, re-ran the full verification chain at `626796e`, and found no new
Critical/High/Medium/Low findings (`verdict: PASS`, `needs: []`).

## Plan compliance

All five checkpoints, all 55 planned tasks, and all Phase R1 fix tasks in
`plan.md` are marked done and match their declared requirement coverage. No
scope expansion; `gd-tools/` and `compat/goldens/` are untouched.

## Out of scope

Approved intentional divergences (serial no-cache/no-worker execution tracked
as `RM-29`, clean structured config errors, no standalone `gdformat`, API-only
`spaces_for_indent`, non-byte-matched ANSI styling/help wording/root help list/
Python startup warnings/cache files), pre-existing `lint_command.blood` quiet
handling, Conductor prose, generated files and lockfiles.

## Debt

- `RM-29` — persistent format cache and parallel worker execution (approved
  deferral, already captured in `conductor/roadmap.md`).

## Doc sync

`synced` — F3 and F4 corrections landed in Phase R1; `conductor/product.md`,
`conductor/tech-stack.md`, and `conductor/product-guidelines.md` already cover
format behavior and required no changes.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 2 | 2 | 0 (Phase R1 scheduled) |
| 2 | PASS | 0 | 0 | 0 | 0 | 4 (F1–F4 fixed in Phase R1) |
