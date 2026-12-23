# Review: Implement lossless GDScript parser with spans, trivia, diagnostics, and recovery

- **Track:** `20261223-lossless-gdscript-parser`
- **Type:** `feature`
- **Branch:** `feat/20261223-lossless-gdscript-parser`
- **Range:** `ef802ab10cc1ba75def821b2ee7562d2fec1856d..ab458635572dacdefaaa1e8135d75359177aef14`
- **Date:** `2026-12-23`
- **Verdict:** `PASS WITH FINDINGS`

## Summary

Round 1 found one High and four Medium correctness/parity issues plus two Low
style nits; Phase R1 fixed all seven and all configured checks and 499 baseline
checks pass. Delta re-review round 2 confirmed F1–F2, F4, and F6–F7 fixed, found
four remaining Medium oracle-parity gaps (F8–F11), and Phase R2 fixed them
(122 Blood tests, 499 comparator checks, 72 harness tests). Round 3 confirmed
F9 fully fixed and F8/F10/F11 largely corrected, with four residual Medium
oracle-diagnostic context gaps (F12–F15) after the two-round review-fix cap;
they are deferred as tracked follow-ups. No Critical or High findings remain.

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
  - **Round 2 note:** F5 fixed for branch-start context; context-sensitive residual covered by F11.

- **F8 — Keyword atoms over-accepted after `return` (F3 regression)**
  - **File:** `blood/packages/gdscript/parser.blood:2484-2487`
  - **What:** `is_contextual_name_kind` accepts every keyword as a `NameExpr` atom, so native accepts oracle-invalid `return if`, `return and`, `return or`, `return in`, `return is`, `return as`, `return else`, and `return if = 1` (oracle lexes `and/as/else/if/in/is/or` as keywords in this position).
  - **Why:** Regression introduced by the F3 fix, breaking full-grammar acceptance parity beyond the baseline.
  - **Fix:** Make contextual keyword atom acceptance context-sensitive; reject AND/AS/ELSE/IF/IN/IS/OR keyword kinds at return-expression start with the oracle `_DEDENT`/`_NL` diagnostic while preserving accepted contexts like `var x = if` and `if if:`.
  - **Requirement:** FR-2
  - **Test gap:** Add strict rejection tests for `return if/and/or/in/is/as/else` and `return if = 1`, plus acceptance guards for `var x = if` and `if if:`.

- **F9 — `get`/`set` generic type hints rejected at class level (F3 incomplete)**
  - **File:** `blood/packages/gdscript/parser.blood:1690`
  - **What:** Inline-property guard exempts `get`/`set` only when followed by `.`, so class-level `var z: get[match] = []` is routed to property parsing and rejected; oracle accepts it as a generic type hint.
  - **Why:** F3 left oracle-accepted `get`/`set` generic type hints rejected.
  - **Fix:** Extend guard to treat `.LBracket` (as well as `.Dot`) as a type-ref continuation, or centralize property-vs-type-hint decision.
  - **Requirement:** FR-2
  - **Test gap:** Add class-level acceptance tests for `var z: get[match] = []` and `get.Sub[match]`.

- **F10 — Assignment-target expected set hardcoded (F1 residual)**
  - **File:** `blood/packages/gdscript/parser.blood:2249-2252`
  - **What:** Call-expression assignment-target rejection hardcodes expected `["_DEDENT", "_NL"]`; oracle expects `COLON` for `if g() = 1:` and `RPAR` for `var x = (g() = 1)`.
  - **Why:** F1 rejection is fixed, but structured diagnostics diverge whenever a call-target assignment is nested or a condition.
  - **Fix:** Pass caller terminating delimiter into `parse_expr` (or fail at caller) so expected set reflects actual grammar context.
  - **Requirement:** FR-2
  - **Test gap:** Add exact diagnostic tests for call-target assignment in an if condition and inside parentheses.

- **F11 — Pattern expected set hardcoded per context (F5 residual)**
  - **File:** `blood/packages/gdscript/parser.blood:2890-2893`
  - **What:** `parse_pattern_atom` fallback always emits the same 20-name expected set; oracle omits `BANG` after a binary operator (`match x:\n\t1 + :`) and includes `RSQB` inside a list pattern (`[1, :]`).
  - **Why:** F5 removed the invalid lowercase rule name only for branch-start context; other invalid pattern contexts still diverge.
  - **Fix:** Compute pattern-atom expected set from actual context (operator continuation, list/dict pattern delimiter set) instead of a fixed array.
  - **Requirement:** FR-4
  - **Test gap:** Add exact diagnostic tests for pattern-atom failure after binary operator and inside list/dict patterns.
  - **Round 3 note:** R2 fixed list/dict/unary/ternary/boolean operator contexts; residual comparison/dot contexts tracked as F15.

- **F12 — Semicolon statements in indented suites lose `_DEDENT` expected set (F10 residual)**
  - **File:** `blood/packages/gdscript/parser.blood:387-396`
  - **What:** `expected_expr_tail_after_stmt` infers indentation from the previous token; after `;` it emits `["_NL"]`, so `func f():\n\tpass; g() = 1` and `pass; return g() = 1` diverge from oracle `_DEDENT, _NL`.
  - **Why:** Delta regression from the F10 change for semicolon-separated statements in indented suites.
  - **Fix:** Pass/derive current suite kind (indented non-lambda vs inline/lambda) instead of previous-token heuristic; return `_DEDENT, _NL` for semicolon statements in indented suites.
  - **Requirement:** FR-2
  - **Test gap:** Add exact diagnostic tests for `pass; g() = 1`, `pass; return g() = 1`, plus inline/lambda `_NL` guards.

- **F13 — Semicolon return keyword context loses `_DEDENT` (F8 residual)**
  - **File:** `blood/packages/gdscript/parser.blood:2124-2133`
  - **What:** `expected_return_keyword_error` uses the same previous-token heuristic; `func f():\n\tpass; return and` yields `_NL` instead of oracle `_DEDENT, _NL`.
  - **Why:** F8 fix does not model indented-suite context correctly in semicolon statements.
  - **Fix:** Use explicit indented-suite context helper shared with expression-statement path.
  - **Requirement:** FR-2
  - **Test gap:** Add exact rejection test for `pass; return and` asserting `_DEDENT, _NL` and token `AND`.

- **F14 — Inline lambda return-keyword failure point differs from oracle (F8 residual)**
  - **File:** `blood/packages/gdscript/parser.blood:2142-2144`
  - **What:** In inline lambda `var f = func(): return if\n`, early rejection fires at `IF` with expected `_NL`, while oracle rejects at following `_NL` (line 1 col 26) with a 24-name expression-start expected set; `return if = 1` diverges similarly.
  - **Why:** Inline lambda context not distinguished from inline/indented suites, producing different token/location/expected fields.
  - **Fix:** Distinguish inline lambda suites and reproduce oracle failure point/expected set or avoid premature keyword rejection there while keeping indented lambda behavior.
  - **Requirement:** FR-2
  - **Test gap:** Add exact oracle-diagnostic tests for `var f = func(): return if` and `var f = func(): return if = 1`.

- **F15 — Pattern expected set missing comparison/dot dimensions (F11 residual)**
  - **File:** `blood/packages/gdscript/parser.blood:2791-2821`
  - **What:** `PatternAtomContext`/`expected_pattern_atom` lacks comparison-operator and attribute-dot dimensions: `match x:\n\t1 < :` oracle expects 20 names incl. `PLUS, MINUS` (Blood emits 19 without `PLUS`), and `match x:\n\ta. :` oracle expects 17 names without `TILDE` (Blood includes it).
  - **Why:** Exact strict diagnostics still diverge in valid match contexts.
  - **Fix:** Add allow_plus/allow_tilde (or equivalent) context fields and propagate through postfix/operator calls.
  - **Requirement:** FR-4
  - **Test gap:** Add exact pattern diagnostic tests for `1 < :` and `a. :`.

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

- F12 (Medium) — semicolon statements in indented suites lose `_DEDENT` expected
  set: [issue #1](https://github.com/mansyar/gd-tools-in-blood/issues/1), roadmap
  `RM-22`. Deferred: review-fix round cap (2 rounds reached) and residual outside
  the committed parity baseline.
- F13 (Medium) — semicolon return-keyword context loses `_DEDENT` expected set:
  [issue #2](https://github.com/mansyar/gd-tools-in-blood/issues/2), roadmap
  `RM-23`. Deferred: review-fix round cap and residual outside baseline.
- F14 (Medium) — inline lambda return-keyword failure point differs from oracle:
  [issue #3](https://github.com/mansyar/gd-tools-in-blood/issues/3), roadmap
  `RM-24`. Deferred: review-fix round cap and residual outside baseline.
- F15 (Medium) — pattern expected set missing comparison/dot dimensions:
  [issue #4](https://github.com/mansyar/gd-tools-in-blood/issues/4), roadmap
  `RM-25`. Deferred: review-fix round cap and residual outside baseline.
- Configured labels `tech-debt`, `conductor`, and `severity:*` do not exist in
  the repository, so issues were created without labels rather than adding new
  labels silently.
- Other findings F1–F11 resolved in Phases R1–R2.

## Doc sync

`updated` — `conductor/tech-stack.md` updated the package test count after review
fixes; `docs/parser-contract.md` contract unchanged.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 1 | 4 | 2 | 0 |
| 2 | PASS WITH FINDINGS | 0 | 0 | 4 | 0 | F1–F7 |
| 3 | PASS WITH FINDINGS | 0 | 0 | 4 | 0 | F8–F11 (partially; residuals F12–F15) |

Round 2 findings: F8–F11 (Medium, in-scope parity corrections). Fixed this
round: F1 (rejection; context expected-set residual moved to F10), F2, F4, F6,
F7; F3/F5 substantially fixed with residuals moved to F8/F9/F11.

Round 3 findings: F12–F15 (Medium oracle-diagnostic context residuals); F9 fully
fixed, F8/F10/F11 substantially fixed. Review-fix cap reached; deferred as
tracked follow-ups.
