# Review: Implement lossless GDScript parser with spans, trivia, diagnostics, and recovery

- **Track:** `20261223-lossless-gdscript-parser`
- **Type:** `feature`
- **Branch:** `feat/20261223-lossless-gdscript-parser`
- **Range:** `ef802ab10cc1ba75def821b2ee7562d2fec1856d..544a819d15d2c2e6c604f66305a18ea5e81a7451`
- **Date:** `2026-12-23`
- **Verdict:** `BLOCK`

## Summary

Track is well documented and passes all configured checks and committed-baseline
parity, but the parser still diverges from the pinned grammar on assignment
targets, annotation casts, keyword-as-name contexts, trailing trivia order, and
pattern diagnostic naming. One High and four Medium findings require a review
fix round; two Low line-length nits are included in the fix phase.

## Verification

Checks were reused from `verification/integrated.md` on the same non-conductor
code tree (phase-5 checkpoint `3b0c7ad`; no non-conductor changes since).

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `cd blood && blood test` | pass (111/111) | `verification/integrated.md` |
| coverage | disabled (`coverage.gate: 0`) | n/a | `workflow.md` |
| lint | `cd blood && blood lint` | pass (exit 0; no gdscript/gdscriptprobe findings) | `verification/integrated.md` |
| typecheck | `cd blood && blood check` | pass | `verification/integrated.md` |
| build | `blood build gdscriptprobe.main`, `blood build gdtools.main`, `--smoke` | pass | `verification/integrated.md` |
| parser contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | pass (499 checked, 0 mismatches) | `verification/integrated.md` |
| CLI contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | pass (98 checked) | `verification/integrated.md` |
| compat tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (72 tests) | `verification/integrated.md` |
| scope | `git diff --check`, `git diff --exit-code main -- gd-tools`, `compat/goldens` | pass | `verification/integrated.md` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1, P1.T2, P1.T3 | `lexer_tests.blood`, `parser_tests.blood` | covered |
| FR-2 | P2.T1, P2.T2, P2.T3 | `parser_tests.blood`, `parser_compare.py` | partial (F1–F4) |
| FR-3 | P1.T1–T3, P2.T2 | `parser_tests.blood`, `recovery_tests.blood` | covered |
| FR-4 | P2.T1, P2.T3 | `parser_tests.blood`, `recovery_tests.blood` | partial (F5) |
| FR-5 | P3.T3 | `compare-native-parser`, `parser_tests.blood` | covered |
| FR-6 | P4.T1 | `recovery_tests.blood` | covered |
| FR-7 | P4.T2, P4.T3 | `recovery_tests.blood` | covered |
| FR-8 | P3.T1, P3.T2 | probe, comparator tests | covered |
| FR-9 | P5.T1 | `docs/parser-contract.md`, READMEs | covered |
| FR-10 | P5.T2, P5.T3 | CI, scope audit | covered |
| NFR-1 | P5.T3 | package manifests/audit | covered |
| NFR-2 | P1.T3, P2.T3, P3.T3 | determinism tests | covered |
| NFR-3 | P2.T2 | `cst.blood`, `parser_tests.blood` | covered |
| NFR-4 | P1.T2, P4.T3 | edge/recovery tests | covered |
| NFR-5 | P5.T3 | docs/scope audit | covered |
| NFR-6 | P5.T1 | docs | covered |
| AC-1 | P3.T3 | comparator | covered |
| AC-2 | P3.T3 | comparator | covered |
| AC-3 | P3.T3 | comparator, parser tests | covered |
| AC-4 | P4.T1, P4.T3 | recovery tests | covered |
| AC-5 | P4.T2, P4.T3 | limit tests | covered |
| AC-6 | P3.T2 | comparator tests | covered |
| AC-7 | P5.T1 | docs/tests | covered |
| AC-8 | P5.T2, P5.T3 | CI/Blood checks | covered |
| AC-9 | P5.T3 | scope audit | covered |

## Findings

### Critical

- none

### High

- **F1 — Assignment target accepts top-level call expression**
  - **File:** `blood/packages/gdscript/parser.blood:2161-2173`
  - **What:** The assignment branch calls `parse_postfix` for the left-hand side without rejecting a top-level `CallExpr`. Inputs such as `func f():\n\tg() = 1\n` and `func f():\n\tx.y() = 1\n` parse as accepted `AssignmentExpr` with `ok = true`. The pinned grammar defines `assnmnt_expr: attr_expr _assnmnt_op type_cast`, and `attr_expr` cannot be a bare `call_expr`; it only permits attribute chains (`getattr`) or subscript/atom forms (gdscript.lark:173, 236-244).
  - **Why:** Native accepts oracle-invalid GDScript as valid source, breaking full-grammar/oracle compatibility beyond the fixed corpus.
  - **Fix:** After `parse_postfix`, inspect the resulting left-hand node kind and reject top-level `CallExpr` (and call-ending chains that resolve to `CallExpr`) before consuming the assignment operator; allow `AttrExpr`, `SubscriptExpr`, `NameExpr`, and grammar-valid atom forms. Emit the structured `UnexpectedToken` failure through the normal failure path.
  - **Requirement:** FR-2
  - **Test gap:** Add strict rejection tests for `g() = 1`, `x.y() = 1`, and `g()[0] = 1` (plus `g().x = 1` acceptance), including exact oracle diagnostic coverage where applicable.

### Medium

- **F2 — Annotation argument accepts bare `as` cast**
  - **File:** `blood/packages/gdscript/parser.blood:1320-1335`
  - **What:** Annotation arguments parse with `parse_type_cast`, so `@tool(1 as int)\n` is accepted, while the oracle `annotation_args` uses `test_expr` and rejects it.
  - **Why:** Strict acceptance divergence outside the committed baseline.
  - **Fix:** Parse annotation arguments through a `test_expr`-equivalent entry point, or explicitly reject a top-level `as` cast in this context while retaining casts inside parentheses or valid operator/ternary forms.
  - **Requirement:** FR-2
  - **Test gap:** Add tests for `@tool(1 as int)` rejection and `@tool(1 as int == 2)` / `@tool((1 as int))` acceptance.

- **F3 — Keyword-as-name handling is ad hoc**
  - **File:** `blood/packages/gdscript/parser.blood:1215-1221` (and attribute handling at `2338-2343`)
  - **What:** `p_expect_name` accepts only `TokenKind.Name`, and the attribute branch accepts only Name/Get/Set/Match. Native rejects `var match = 1\n`, `$match`, and `x.static`, although the oracle contextual lexer treats keyword text as NAME in NAME positions.
  - **Why:** Common oracle-accepted NAME contexts remain rejected beyond the fixed corpus.
  - **Fix:** Introduce a contextual-name helper/predicate used by NAME positions (declarations, attributes, node paths, type refs) accepting keyword token kinds where the oracle contextual lexer chooses NAME, while preserving special control-keyword contexts and invalid `func f(var u := 9)` diagnostics.
  - **Requirement:** FR-2
  - **Test gap:** Add acceptance tests for keyword identifiers such as `var match = 1`, `$match`, `x.static`, and function/class names, plus lossless recovery tests.

- **F4 — `Cst.trailing_trivia` returns trivia in reverse source order**
  - **File:** `blood/packages/gdscript/cst.blood:366-389`
  - **What:** `trailing_trivia` walks children backward and pushes each trivia item into `out`, returning trailing trivia reversed (`[comment2, whitespace, comment1]` instead of source order).
  - **Why:** Public CST accessor returns incorrect ordering to consumers relying on source-order trivia.
  - **Fix:** Collect trailing trivia candidates while walking backward, then reverse the collected result before returning (or collect forward from the first trailing-trivia index). Add a unit test asserting source order for leading and trailing trivia.
  - **Requirement:** FR-2
  - **Test gap:** Add a CST test with multiple adjacent trivia leaves asserting `leading_trivia` and `trailing_trivia` source order.

- **F5 — Pattern error expected list uses lowercase rule name**
  - **File:** `blood/packages/gdscript/parser.blood:2802-2805`
  - **What:** The pattern-atom failure path emits `expected = ["pattern"]` instead of sorted Lark terminal names.
  - **Why:** Invalid match patterns outside committed baseline produce diagnostics violating the documented schema and oracle parity.
  - **Fix:** Replace fallback with actual sorted Lark terminal-name set for pattern-atom starts matching the oracle's expected/allowed list for the failing context; add strict and recovery tests.
  - **Requirement:** FR-4
  - **Test gap:** Add invalid match pattern diagnostic test asserting exact expected terminal names and location.

### Low

- **F6 — Long Python line in parser comparator**
  - **File:** `compat/src/gdtools_oracle/parser_compare.py:241`
  - **What:** Line exceeds 80-character Python style-guide limit.
  - **Why:** Style violation in changed Python code.
  - **Fix:** Wrap condition across lines using parentheses.
  - **Requirement:** none
  - **Test gap:** none

- **F7 — Long Python line in comparator tests**
  - **File:** `compat/tests/test_parser_compare.py:110`
  - **What:** Embedded dummy-probe line exceeds 80-character limit in source.
  - **Why:** Style violation in changed Python test code.
  - **Fix:** Wrap generated statement while preserving generated script content.
  - **Requirement:** none
  - **Test gap:** none

## Overrides

- none

## Plan compliance

All planned phases P1–P5 are verified with checkpoints/evidence; every task is
implemented. Phase 5 `conductor/tech-stack.md` was correctly moved to primary doc
sync. Findings F1–F7 require a Phase R1 review-fix round.

## Out of scope

- Semantic AST/binding/type analysis; linter/formatter/coverage consumers;
  Windows validation (RM-18).

## Debt

- None deferred; all findings are fixable in Phase R1.

## Doc sync

`pending`

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 1 | 4 | 2 | 0 |
