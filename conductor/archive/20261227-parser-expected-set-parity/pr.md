## Summary

Fixes the four residual Medium strict-diagnostic divergences (review findings F12–F15 / issues #1–#4) in the pure-Blood GDScript parser by replacing previous-token suite heuristics with explicit suite-kind context and adding comparison/dot dimensions to pattern-atom expected sets. Seven exact pinned-oracle (`gdtoolkit 4.8.0`) diagnostic vectors were added additively, proving 0 mismatches across the 499-check parser baseline and all new vectors with zero regressions.

## Track

- **ID:** `20261227-parser-expected-set-parity`
- **Type:** `bug`
- **Spec:** [`conductor/archive/20261227-parser-expected-set-parity/spec.md`](conductor/archive/20261227-parser-expected-set-parity/spec.md)
- **Plan:** [`conductor/archive/20261227-parser-expected-set-parity/plan.md`](conductor/archive/20261227-parser-expected-set-parity/plan.md)
- **Review:** [`conductor/archive/20261227-parser-expected-set-parity/review.md`](conductor/archive/20261227-parser-expected-set-parity/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Additive oracle diagnostic vectors | Pin exact oracle diagnostics for all four reproductions; prove 7/7 red proof | verified | `4ba6349` | 499-check baseline byte-stable; vectors live in `compat/fixtures/parser/` because `verify` rejects unexpected golden files |
| 2: Suite-kind context for semicolon statements and returns | Fix issues #1 and #2 with shared `StmtSuiteKind` | verified | `c5966e6` | `recovery.blood` needed one-field `suite_kind` init; plan verification command corrected to parenthesized `cd blood` + `gdscriptprobe.main` |
| 3: Inline lambda return-keyword failure point | Fix issue #3 token/location/expected set | verified | `e55f01f` | Deferred inline lambda empty-return diagnostics to the oracle failure token |
| 4: Pattern context dimensions, integrated verification, and issue closure | Fix issue #4, verify full parity, sync docs, close issues | verified | `772a1ca` | `allow_plus`/`allow_tilde` on `PatternAtomContext`; issues #1–#4 closed |
| R1: Review fixes | Resolve F1 (Windows-portability in compat drift test) | verified | `9a9c444` | `Path(path).stem` + command-list probe invocation; all layers re-run |

## Requirements

- [x] `FR-1` / `AC-1` — semicolon expression statements in indented non-lambda suites expect `_DEDENT, _NL` (test: `blood/packages/gdscript/parser_tests.blood`, `compat/tests/test_parser_diagnostic_vectors.py`)
- [x] `FR-2` / `AC-2` — semicolon `return and` expects `_DEDENT, _NL` and token `AND` (test: `blood/packages/gdscript/parser_tests.blood`)
- [x] `FR-3` / `AC-3` — inline lambda `return if` / `return if = 1` exact oracle failure token, location, expected set (test: `blood/packages/gdscript/parser_tests.blood`)
- [x] `FR-4` / `AC-4` — `PatternAtomContext.allow_plus`/`allow_tilde` for `1 < :` and `a. :` (test: `blood/packages/gdscript/parser_tests.blood`)
- [x] `FR-5` / `AC-5` — additive exact vectors, 499/0 `compare-native-parser`, all verification layers green, issues #1–#4 closed with evidence
- [x] `NFR-1` — shared explicit `StmtSuiteKind` helper replacing previous-token inference
- [x] `NFR-2` — strict touch boundary; `gd-tools/` and `compat/src/gdtools_oracle/*` untouched
- [x] `NFR-3` — full verification passes with no parser corpus regressions

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | pass | `conductor/archive/20261227-parser-expected-set-parity/verification/integrated.md` |
| lint | `cd blood && blood lint` | pass (pre-existing advice warnings only) | `verification/integrated.md` |
| unit | `cd blood && blood test` | pass (319 passed, 0 failed) | `verification/integrated.md` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` | pass | `verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` | pass (487 manifest, 481/0 goldens) | `verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | pass (499 checked, 0 mismatches) | `verification/integrated.md` |
| exact vectors | `compat/.venv/bin/python .conductor/evidence/phase1_red_proof.py` | pass (7 vectors, 0 mismatches) | `verification/phase-R1.md` |
| integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (135 tests OK) | `verification/integrated.md` |
| upstream | `git diff --exit-code main -- gd-tools` | pass (byte-identical) | `verification/integrated.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 1
- **Fixed:** 1 finding (F1, Low; resolved in Phase R1)
- **Accepted/deferred:** 0 (see `review.md`)

## Deviations and risks

- Plan's `blood/packages/gdscript/tests/*` glob does not match the workspace layout; parser tests live alongside `parser.blood` as `parser_tests.blood`.
- Adding `Parser.suite_kind` required a one-field initialization in `recovery.blood` (`.InlineOrLambda`).
- Original plan verification commands had an unparenthesized `cd blood` scope leak and used `gdtools.main` where `--batch` requires `gdscriptprobe.main`; `plan.md` was corrected when accepting Phase 2.
- Exact pinned oracle rejects `var f = func(): return if = 1` at `EQUAL` L1:C27 with a 20-name set (previous `IF`), not `_NL` L1:C26/24 names as the spec prose stated; implementation follows the authoritative oracle (documented in `phase-1.md`).
- Three pre-existing out-of-corpus pattern divergences (`1 < ! :`, `1 < + :`, `1 < 2 < :`) noted in `integrated.md` are unchanged by this track.

## Follow-ups

- Closes #1, #2, #3, #4.

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migrations, feature flags, or data changes.
