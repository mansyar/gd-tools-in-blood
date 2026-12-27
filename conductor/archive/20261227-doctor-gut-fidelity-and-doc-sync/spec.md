# `Doctor legacy-GUT fidelity and live doc sync` — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

Close the final two deferred review findings (F11, F12; roadmap RM-31) from the
native lifecycle track by making the doctor's legacy-GUT check byte-faithful to
the pinned Python oracle, with additive regression vectors proving red before
green. Reconcile stale statements in the live top-level docs. Execute in a
strict touch boundary disjoint from the concurrently running RM-9a track.

## Problem / Motivation

`blood/packages/gdtools/doctor.blood` diverges from `gd-tools/src/gd_tools/doctor.py`
in two legacy-GUT edge cases: F11 recognizes only a single space or tab after
`extends` (oracle regex `^\s*extends\s+GutTest(?:\s|$)`, multiline), so a suite
with `extends   GutTest` is omitted from `Legacy GUT` diagnostics; F12 uses
`doctor_file_exists` (file or directory) instead of `is_dir()` on `addons/gut`,
so a plain file at that path produces a false `addons/gut (GUT addon)` label.
Both are the only unresolved review findings left across the 11 archived tracks;
leaving them lowers diagnostic fidelity and prevents a clean review ledger.
Separately, `conductor/tech-stack.md` still claims formatter/coverage planning
is "later" and style guides are "to be selected", and `README.md` calls the
coverage planner "the remaining product work" while RM-9a/RM-30/RM-10/RM-11/RM-13
remain open.

## Goals & Success Metrics

- **Goal:** Exact oracle parity for the legacy-GUT doctor check, verified by
  additive golden vectors plus zero regressions across all existing vectors.
- **Metric:** `compare-native-lifecycle --binary blood/.blood/bin/gdtools`
  reports zero mismatches on the existing 37 vectors and all new edge vectors;
  no unresolved review findings remain outside accepted/deferred optimization
  debt; live docs contain no contradicting claims.

## Scope

### In Scope

- F11: arbitrary-whitespace `extends ... GutTest` recognition.
- F12: directory-kind check for `addons/gut`.
- Additive lifecycle fixtures/vectors, regenerated goldens, red-before-green
  proof, Blood unit tests, and full comparator/contract verification.
- Targeted live doc reconciliation in `conductor/tech-stack.md`, `README.md`,
  and a legacy-GUT fidelity note in `docs/native-lifecycle.md`.

### Out of Scope

- RM-9a (`20261227-test-runner-execution-parity`) and its `test_*.blood` /
  `compat/goldens/test_runner/` surface; RM-30, RM-10, RM-11, RM-13.
- RM-21 (traversal order), RM-28/RM-29 (lint/format cache + workers),
  RM-14–RM-18 (migrate, completion polish, macOS, installer, Windows CI).
- Any change to `gd-tools/`, `compat/src/gdtools_oracle/*`, archived
  `conductor/archive/*/review.md`, `doctor --fix`, or other doctor checks.

## Bug Details

- **Reproduction steps:**
  1. Build `blood/.blood/bin/gdtools` and run `gdtools doctor --json` via
     `compare-native-lifecycle` on a fixture with a `.gd` suite containing
     `extends   GutTest` (F11).
  2. Run `gdtools doctor --json` on a fixture with a regular file at
     `addons/gut` and no `addons/gut/` directory (F12).
- **Expected behavior:**
  1. The suite appears in the `Legacy GUT` message `GutTest suites:` listing,
     exactly as the pinned oracle's `^\s*extends\s+GutTest(?:\s|$)`
     (multiline) regex produces.
  2. No `addons/gut (GUT addon)` artifact label appears; only `is_dir()`
     triggers that label.
- **Actual behavior:**
  1. F11: `doctor_has_gut_extends` accepts only one whitespace character after
     `extends`, so the suite is omitted.
  2. F12: `doctor_legacy_gut_check` uses `doctor_file_exists`, so a plain file
     yields the false `addons/gut (GUT addon)` label.
- **Root-cause hypothesis:**
  1. `blood/packages/gdtools/doctor.blood:250-262` trims/splits on a single
     whitespace unit instead of matching arbitrary whitespace before `GutTest`.
  2. `blood/packages/gdtools/doctor.blood:315` calls `doctor_file_exists`
     rather than a directory-kind predicate on `std.path.join(root, "addons/gut")`.
- **Regression test:** Additive lifecycle vectors/fixtures for `extends   GutTest`
  (plus tabs, leading whitespace, CRLF, multiline) and a plain file at
  `addons/gut`; they must fail `compare-native-lifecycle` before the fix and
  pass after, with all 37 existing vectors unchanged.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | `doctor_has_gut_extends` matches the oracle's multiline `^\s*extends\s+GutTest(?:\s|$)` semantics: arbitrary whitespace after `extends`, optional leading whitespace, CRLF, and `GutTest` followed by end-of-line or whitespace. | must |
| FR-2 | `doctor_legacy_gut_check` uses a directory-kind check for `addons/gut`; a regular file or absent path produces no `addons/gut (GUT addon)` label. | must |
| FR-3 | All other legacy-GUT behavior stays byte-identical to the oracle: `.gutconfig.json` is_file check, sorted suite listing capped at 5 with `(+N more)`, `always passed` result, message and `fix_hint` wording. | must |
| FR-4 | Additive lifecycle fixtures/vectors cover F11 and F12 edge cases; the existing 37 lifecycle vectors and their goldens remain byte-stable. | must |
| FR-5 | Comparator red proof is recorded before applying the fix, and green proof after; Blood unit tests cover both functions directly. | must |
| FR-6 | Live docs reconciled: `conductor/tech-stack.md` corrected for formatter/coverage status, style guides, and status notes; `README.md` corrected for remaining scope; `docs/native-lifecycle.md` gains a legacy-GUT fidelity note. | must |
| FR-7 | Full contract/CI gate green: `blood check/lint/test/build`, all six comparators (`parser`, `linter`, `formatter`, `contract`, `test_runner`, `lifecycle`), `addon-assets --check`, `manifest --check`, `verify`, and real Godot 4.8 integration tests. | must |
| FR-8 | Completion retires RM-31 via the Conductor workflow with verification evidence linked; no new review findings introduced. | should |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Strict disjoint touch boundary: only `blood/packages/gdtools/doctor*.blood`, `compat/fixtures/lifecycle/`, `compat/goldens/lifecycle/`, `docs/native-lifecycle.md`, `README.md`, `conductor/tech-stack.md`, and Conductor state are modified; zero overlap with RM-9a. |
| NFR-2 | `gd-tools/` and `compat/src/gdtools_oracle/*` are read-only; pinned Python oracle is authoritative wherever semantics differ. |
| NFR-3 | Archived `conductor/archive/*/review.md` files remain immutable historical records; roadmap cleanup occurs only through `conductor-roadmap`. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | New lifecycle vector with `extends   GutTest` produces the same `Legacy GUT` message as the pinned oracle (red before fix, green after). | FR-1, FR-4, FR-5 |
| AC-2 | New lifecycle vector with a plain file at `addons/gut` produces no `(GUT addon)` label, matching the oracle (red before fix, green after). | FR-2, FR-4, FR-5 |
| AC-3 | Extra whitespace/tabs, leading whitespace, CRLF, and multiline suites match oracle output; missing `addons/gut` and `.gutconfig.json` behavior unchanged. | FR-1, FR-3 |
| AC-4 | All 37 pre-existing lifecycle vectors and goldens remain byte-identical; `compare-native-lifecycle` reports zero mismatches. | FR-4, FR-7 |
| AC-5 | Blood static (`blood check`, `blood lint`) and unit (`blood test`) checks pass; direct unit cases for `doctor_has_gut_extends` and `doctor_legacy_gut_check` pass. | FR-5, FR-7 |
| AC-6 | Full CI contract command set passes: all six comparators, `addon-assets --check`, `manifest --check`, `verify`, and real Godot 4.8 `unittest discover -s compat/tests`. | FR-7 |
| AC-7 | `conductor/tech-stack.md`, `README.md`, and `docs/native-lifecycle.md` contain no contradicted claims and document the legacy-GUT fidelity rule. | FR-6 |
| AC-8 | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` is clean; RM-31 is retired via `conductor-roadmap` and linked verification evidence is committed. | NFR-1, NFR-2, NFR-3, FR-8 |

## Edge Cases

- `extends    GutTest` (multiple spaces/tabs), `\textends\tGutTest`, `extends GutTest # comment`, CRLF line endings, and a script with several `extends` lines where only one matches.
- Plain file at `addons/gut` (with or without `.gutconfig.json`), directory at `addons/gut` with no `plugin.cfg`, and missing `addons/gut`.
- Suites beyond the 5-item listing cap combined with an F11 whitespace variant, to ensure sorted listing and `(+N more)` truncation stay exact.
- Running while RM-9a modifies `test_*.blood` and `compat/goldens/test_runner/`; this track must not read or write those paths.

## Dependencies

- **Tracks:** `20261227-native-lifecycle-version-doctor` (completed, merged in PR #11; source of review findings F11/F12).
- **External:** none.

## Open Questions & Assumptions

- **Assumption:** Archived review findings and completed roadmap rows are historical records; only live docs and the roadmap are reconciled here.
- **Assumption:** RM-21, RM-28, RM-29, and RM-14–RM-18 remain deferred; no product-level open questions require resolution for this fix.

## References

- `conductor/archive/20261227-native-lifecycle-version-doctor/review.md` (F11, F12)
- `conductor/roadmap.md` (RM-31)
- `gd-tools/src/gd_tools/doctor.py` (`check_legacy_gut`, lines 240–305)
- `blood/packages/gdtools/doctor.blood` (`doctor_has_gut_extends`, `doctor_legacy_gut_check`)
- `compat/fixtures/lifecycle/doctor_gut_suites.json`, `compat/goldens/lifecycle/`
