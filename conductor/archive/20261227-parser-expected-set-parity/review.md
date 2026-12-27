# Review: Parser expected-set parity (issues #1–#4)

- Track: 20261227-parser-expected-set-parity
- Type: track
- Branch: fix/20261227-parser-expected-set-parity
- Range: d614932c11645e116d15dc80d2678878b67e4d07..HEAD
- Date: 2026-12-27
- Verdict: PASS

## Summary

All four residual strict-diagnostic divergences (review findings F12–F15 / GitHub issues #1–#4)
are fixed with exact oracle diagnostic vectors, Blood unit tests, docs sync, and full
verification evidence. Requirements coverage is complete across FR-1..FR-5, NFR-1..NFR-3,
and AC-1..AC-5. One Low Windows-portability finding (F1) in a newly added compat test
helper was resolved in Phase R1 with full re-verification of every layer; no findings remain.

## Verification

Checks reused per workflow §3.1 freshness: `integrated.md` at `f104747` passed all
required layers and `git diff --name-only f104747..HEAD -- . ':!conductor'` is empty.

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | pass | integrated.md (f104747) |
| lint | `cd blood && blood lint` | pass (pre-existing advice warnings only) | integrated.md |
| unit | `cd blood && blood test` | pass (319 passed, 0 failed) | integrated.md |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` | pass | integrated.md |
| contract | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass (487 ok) | integrated.md |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify` | pass (481 checked, 0 mismatches) | integrated.md |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | pass (499 checked, 0 mismatches) | integrated.md |
| integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (135 tests OK) | integrated.md |
| upstream | `git diff --exit-code main -- gd-tools` | pass (byte-identical) | integrated.md |
| freshness | `git diff --name-only f104747..HEAD -- . ':!conductor'` | pass (empty) | review |
| whitespace | `git diff --check d614932..HEAD` | pass | review |

Additional evidence: exact vector comparator drift 0/7 (down from 7/7 red proof),
baseline sha256 `fe979170f4f332a7b8a2afcb9b94fdecbb9e54818d4dff335c9ec5e4138b3815`
unchanged, GitHub issues #1–#4 closed.

## Requirements

| ID | Criterion / requirement | Plan tasks | Evidence | Status |
| --- | --- | --- | --- | --- |
| FR-1 / AC-1 | Semicolon expression statements in indented non-lambda suites expect `_DEDENT, _NL`; inline/lambda guards exact | P2.T1, P2.T2 | parser.blood:40-52,404-434,2120-2149; parser_tests.blood:751-798; issue1_* vectors; phase-2.md | covered |
| FR-2 / AC-2 | `pass; return and` expects `_DEDENT, _NL` and token `AND` | P2.T3 | parser.blood:2207-2211; parser_tests.blood:800-830; issue2_* vectors; phase-2.md | covered |
| FR-3 / AC-3 | Inline lambda `return if` / `return if = 1` exact oracle failure token, location, expected set | P3.T1, P3.T2 | parser.blood:1305-1335,2213-2254,2837-2877; parser_tests.blood:832-870; issue3_* vectors; phase-3.md | covered |
| FR-4 / AC-4 | `PatternAtomContext.allow_plus`/`allow_tilde`; `1 < :` (20 names incl. PLUS, MINUS, no BANG), `a. :` (17 names without TILDE) | P4.T1, P4.T2 | parser.blood:2885-2952,3000-3067; parser_tests.blood:872-905; issue4_* vectors; phase-4.md | covered |
| FR-5 / AC-5 | 7 additive exact vectors, 499 baseline checks unchanged, 0 mismatches, all suites green, issues #1–#4 closed | P1.T1, P1.T2, P4.T3 | diagnostic_vectors.json; red_proof_baseline.json; test_parser_diagnostic_vectors.py; integrated.md; phase-4.md | covered |
| NFR-1 | Shared explicit suite-kind helper replacing previous-token inference | P2.T1 | `StmtSuiteKind` + `expected_stmt_tail` (parser.blood:40-52,404-434,2207-2211); phase-2.md | covered |
| NFR-2 | Strict touch boundary; no `gd-tools/` or `compat/src/gdtools_oracle/*` edits | all phases | `git diff --name-only d614932..HEAD`; `gd-tools` clean | covered |
| NFR-3 | Full verification passes, no parser corpus regressions | P4.T3 | integrated.md (f104747) | covered |

## Findings

### Low

| ID | File | Line | What | Why | Fix | Requirement | Test gap |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F1 (resolved in R1) | `compat/tests/test_parser_diagnostic_vectors.py` | 287 | Dummy probe derives vector IDs via POSIX-only `path.rsplit('/', 1)[-1][:-3]` and is executed through a shebang (`#!{sys.executable}`). | New comparator drift test would fail on Windows (backslash paths and non-executable shebang scripts); Linux CI and shipped product code unaffected (Windows CI deferred, RM-18). | Resolved: `Path(path).stem` in the probe, `_run_vector_probe` command-list support, and `[sys.executable, str(probe)]` invocation; `verification/phase-R1.md`. | NFR-3 | none (the finding is itself a test portability defect) |

## Plan compliance

All four phases are `verified` with Result, Checkpoint (`4ba6349`, `c5966e6`, `e55f01f`,
`772a1ca`), and Evidence; all 12 tasks `[x]`; no dropped tasks. Documented deviations
(`parser_tests.blood` workspace layout, one-field `suite_kind` init in `recovery.blood`,
corrected parenthesized `cd blood` / `gdscriptprobe.main` verification commands) are
recorded in phase evidence and `plan.md`. `git diff --check` clean.

## Out of scope

- Roadmap entries RM-22..RM-25 remain open in `conductor/roadmap.md` (outside the strict touch boundary).
- Three pre-existing out-of-corpus pattern divergences (`1 < ! :`, `1 < + :`, `1 < 2 < :`) noted in `integrated.md`; untouched by this track.
- `spec.md:35` prose for `var f = func(): return if = 1` differs from the authoritative pinned oracle (documented in `phase-1.md:76-80`); implementation follows the oracle.

## Debt

None. F1 was resolved in Phase R1 (`verification/phase-R1.md`).

## History

| Round | Verdict | Counts | Fixed |
| --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 Critical, 0 High, 0 Medium, 1 Low (F1) | F1 resolved in Phase R1 (trivial-fix fast path); final verdict PASS; full verification re-run |

## Doc sync

none — `docs/parser-contract.md` was synced in Phase 4 (`772a1ca`); the Phase R1
fix changed only a compat test helper and required no further product doc updates.
Post-review integrated verification refreshed at `9a9c444`.
