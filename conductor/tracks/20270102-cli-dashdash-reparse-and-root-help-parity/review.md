# Review: Fix Click `--` group-reparse and root `--help` framing parity (RM-20 + F8)

- **Track:** `20270102-cli-dashdash-reparse-and-root-help-parity`
- **Type:** `bug`
- **Branch:** `fix/20270102-cli-dashdash-reparse-and-root-help-parity`
- **Range:** `ebd2c10e06c4121128fe42e34675f72b40f547fc..66ef9d5`
- **Date:** 2027-01-02
- **Verdict:** `BLOCK`

## Summary

Exact 1556-byte upstream root `--help`, core Click after-`--` reparse at root and
`config`, and 26 additive parity vectors are delivered and verified with all six
comparators and live Godot 4.8 green. However, the new reparse path does not
validate `--project`/`-p` path existence and mis-scans `--` consumed as a
`--project` value, breaking exact root `--json` envelope parity on in-scope
edge cases. One High (F1) and one Medium (F2) finding require a Review Fixes
phase; two Low findings are recorded as style nit (F4) and out-of-scope docs
debt (F3).

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| Phase 1 (check, lint, test, build, `compare-native`) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | pass | `verification/phase-1.md` (508 Blood tests, 98/98 frozen vectors) |
| Phase 2 (Blood chain, additive unittest, `manifest --check`, `verify`, `compare-native`, frozen baseline diff) | exact Phase 2 command in `plan.md` | pass | `verification/phase-2.md` (28 additive tests, 482 goldens, 98 vectors) |
| Phase 3 integrated chain | exact Phase 3 command in `plan.md` | pass | `verification/phase-3.md`, `verification/integrated.md`; primary re-run exit 0 (6 comparators 0 mismatches, `addon-assets --check` ok, 429 compat tests default and live Godot 4.8, frozen boundary clean) |
| Frozen boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` | pass | clean |
| Oracle-vs-native edge probes | `_capture_cli_vector` / `_run_vector` on `--project` paths and `--project --` | fail | reproduced F1 and F2 |
| Root help byte check | `docs/cli-contract.md` vs `root_help.blood` vs `root_help_exact_stdout.json` | pass | all 1556 bytes identical |

Freshness reuse applied per `conductor-review` §3.1: `git diff --name-only e5ff90d..HEAD -- . ':!conductor'` is empty.

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1, P2.T1 | `cli_tests.blood`, `test_contract_additive_dashdash.py`, `compat/fixtures/contract_additive/vectors.json` | covered |
| FR-2 | P1.T2, P2.T1 | `cli_tests.blood`, `test_contract_additive_dashdash.py` | covered |
| FR-3 | P1.T1.4, P1.T4, P2.T1, P2.T2 | `cli_tests.blood`, `compat/goldens/contract_additive/root_json_*.json`, oracle probes | partial (F1, F2) |
| FR-4 | P1.T3, P2.T1.3 | `root_help_tests.blood`, `root_help_exact_stdout.json`, `docs/cli-contract.md` | covered |
| FR-5 | P2.T1..T3 | `test_contract_additive_dashdash.py`, `verification/phase-2.md` | covered |
| FR-6 | P3.T1, P3.T2 | `docs/cli-contract.md`, `conductor/roadmap.md` | covered |
| NFR-1 | P1, P2, P3.T3 | `verification/phase-1.md`, `phase-2.md`, `phase-3.md`, `integrated.md` | covered |
| NFR-2 | P2.T3, P3.T3 | frozen-boundary diff, `verification/integrated.md` | covered |
| NFR-3 | P1, P2, P3.T3 | `verification/integrated.md` (6 comparators 0 mismatches) | covered |
| NFR-4 | P1.T1, P1.T3 | `cli_tests.blood`, `root_help_tests.blood`, additive tests | covered |
| NFR-5 | P3.T1 | `docs/cli-contract.md`, `root_help.blood`, byte check | partial (F3 out of touch boundary) |
| AC-1 | P1.T1 | `cli_tests.blood`, `root_dashdash_json_equals.json` | covered |
| AC-2 | P1.T1 | `cli_tests.blood`, `root_dashdash_project_{long,short}.json` | covered |
| AC-3 | P1.T1 | `cli_tests.blood`, `root_dashdash_{verbose,help,bogus,lint}.json` | covered |
| AC-4 | P1.T2 | `cli_tests.blood`, `config_dashdash_*.json` | covered |
| AC-5 | P1.T1.4, P2.T1 | `compat/goldens/contract_additive/root_json_*.json`, oracle probes | partial (F1, F2) |
| AC-6 | P1.T3 | `root_help_tests.blood`, `root_help_exact_stdout.json` | covered |
| AC-7 | P2.T1..T3 | `test_contract_additive_dashdash.py`, `verification/phase-2.md` | covered |
| AC-8 | P3.T1 | `docs/cli-contract.md` | covered |
| AC-9 | P3.T2 | `conductor/roadmap.md` RM-20 Dropped row | covered |
| AC-10 | P3.T3 | `verification/integrated.md` | covered |
| AC-11 | P2.T3, P3.T3 | frozen-boundary diff | covered |

## Findings

### Critical

- <none>

### High

- **F1 — Reparse pass does not validate `--project`/`-p` path existence**
  - **File:** `blood/packages/gdtools/cli.blood:329-393`
  - **What:** The reparse pass parses `--project`/`--project=DIR`/`-p` values but
    never validates path existence; when reparse otherwise succeeds, the parsed
    project is discarded and `NoSuchCommand` is emitted with the original token.
    `--json -- --project=missing config show` gives oracle
    `BadParameter: Directory 'missing' does not exist.` (exit 2) vs native
    `NoSuchCommand: No such command '--project=missing'.`; also fails for
    `--json -- --project missing config show`, `--json -- -p missing config show`,
    and the human (non-`--json`) equivalents.
  - **Why:** Breaks exact root `--json` envelope parity (FR-3 / AC-5) on the
    spec's explicit `-- --project=DIR` edge case; Click validates `--project`
    via its `click.Path` type during the reparse pass before `NoSuchCommand`.
  - **Fix:** Validate `--project`/`-p` during the reparse pass using the existing
    `validate_project_option` / `bad_parameter_entry`, emitting `BadParameter`
    with `command: "cli"` in root `--json` mode before falling through to
    `no_such_command_entry`. Add exact-comparison additive vectors for the
    nonexistent-path cases in JSON and human modes.
  - **Requirement:** FR-3, AC-5
  - **Test gap:** `compat/fixtures/contract_additive/vectors.json` and goldens
    for nonexistent `--project`/`-p` path after root `--`.

### Medium

- **F2 — `--` consumed as `--project`/`-p` value is mistaken for option terminator**
  - **File:** `blood/packages/gdtools/cli.blood:235-248,472-493`
  - **What:** `eager_after_dashdash` and `reparse_triggered` scan for the first
    `--` without skipping the value of `--project`/`-p`. `--json --project -- --help`
    gives oracle exit 0 with root help on stdout, but native emits a `cli` JSON
    envelope on stdout and root help on stderr; `--json --project -- -- --help`
    gives oracle exit 2 (`BadParameter: Directory '--' does not exist.`) vs
    native exit 0 with help envelope.
  - **Why:** Direct regression from the newly added eager/JSON stream routing
    helpers: root `--json` stream placement and exit code diverge for argv where
    `--project` takes `--` as its value.
  - **Fix:** Add `skip_next` handling for `--project`/`-p` in
    `eager_after_dashdash` and `reparse_triggered` (mirroring `has_root_json_flag`)
    so only an unconsumed `--` enables after-dashdash routing; combine with F1
    path validation so `--` as a nonexistent project path reports `BadParameter`.
    Add additive vectors for both cases.
  - **Requirement:** FR-3, NFR-4
  - **Test gap:** additive cases with `--` as the `--project`/`-p` value before
    root `--`.

### Low

- **F3 — Stale `(debt F8)` prose in out-of-scope docs**
  - **File:** `docs/native-coverage.md:218-220`, `docs/native-lifecycle.md:138-140`
  - **What:** Both still state that root `--help` omits five lifecycle commands,
    contradicting the shipped binary and `docs/cli-contract.md:39-71`.
  - **Why:** Informational docs inaccuracy across project docs.
  - **Fix:** Replace both stale bullets in a separate docs sync outside this
    track's strict touch boundary.
  - **Requirement:** NFR-5
  - **Test gap:** none

- **F4 — Five lines exceed the 80-character Python style limit**
  - **File:** `compat/tests/test_contract_additive_dashdash.py:95,143,159,163,169`
  - **What:** Five changed lines exceed `conductor/code_styleguides/python.md:25`.
  - **Why:** Minor style deviation on changed lines; no functional impact.
  - **Fix:** Wrap those signatures, docstrings, and the `help_spec` comprehension.
  - **Requirement:** NFR-2
  - **Test gap:** none

## Overrides

- <none>

## Plan compliance

All three phases are `verified` with checkpoints (`1b5e4bb`, `0e60bab`,
`e5ff90d`) and evidence files; P1.T1..T4, P2.T1..T3, and P3.T1..T3 are `[x]`
and implemented. `git diff --name-only e5ff90d..HEAD -- . ':!conductor'` is
empty. `conductor/roadmap.md` and `verification/integrated.md` are authorized
Phase 3 deliverables listed in `plan.md` `Touches`. Review findings F1, F2, and
F4 are routed to Phase R1; F3 is out of scope under NFR-2.

## Out of scope

- `--json lint` with zero GDScript files: oracle emits
  `warnings: ["No GDScript files found."]` while native emits `[]`; reproduced
  at base commit (`blood/packages/gdtools/lint_report.blood:74`), so not caused
  by this diff (F3-related docs debt noted above).

## Debt

- F3 — stale `(debt F8)` prose in `docs/native-coverage.md` and
  `docs/native-lifecycle.md`; outside NFR-2 touch boundary, deferred to a
  separate docs sync. No issue link (Low documentation nit).

## Doc sync

`updated` — `docs/cli-contract.md` and `conductor/roadmap.md` synced in Phase 3.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 1 | 1 | 2 | 0 (Phase R1 queued) |
