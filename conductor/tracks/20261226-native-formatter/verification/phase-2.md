# Phase 2 Verification: Wrapping, Comments, Untouched Regions, and Safety Gates

- Track: `20261226-native-formatter`
- Phase: `phase-2` (P2.T1–P2.T4)
- Date: 2026-12-27
- Branch: `feat/20261226-native-formatter`
- Base commit: `26ae399`
- Head commit: `4b41822`
- Result: VERIFIED

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| check | `cd blood && blood check` | 0 | `ok: check` |
| lint | `cd blood && blood lint` | 0 | 0 warning/error lints; advisory `needless_clone` / `unmarked_copy` only (pre-existing workspace-wide) |
| test | `cd blood && blood test` | 0 | `ok listed=0 picked=297 executed=123 passed=297 failed=0 skipped=0 refused=0 cached=174` |
| combined | `cd blood && blood check && blood lint && blood test` | 0 | Exact Phase 2 verification sequence, run synchronously after all edits and task commits |
| parity (dev-only) | `blood test 'gdtoolkit.dev corpus parity driver' --engine native --timeout='gdtoolkit.dev corpus parity driver=180'` + `python3 .conductor/evidence/parity.py report` | 0 | 487 corpus observations measured against pinned `gdtoolkit==4.8.0` goldens: `exact=282/460 errors=26/27 mismatches=179` |

## Acceptance Criteria and Requirements

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-2 | Pinned line-length wrapping, comment placement, `# gdformat: off/on` preservation, indent options | `formatter_wrap.blood` (`fmt_format_expression`, `fmt_foldable_to_multiple_lines`, `fmt_wrap_call`, `fmt_wrap_comma_list`, `fmt_wrap_operator_chain`, `fmt_wrap_dot_chain`, `fmt_wrap_parenthesized`, `fmt_wrap_lambda`, `fmt_wrap_pattern`), `formatter.blood` (statement/header wrapping, annotation deferral, surrounding blanks), `formatter_comments.blood` (comment maps, inline/standalone passes, region restoration), `formatter_context.blood` (`max_line_length`, `single_indent_string`, `annotation_lines`) | PASS |
| FR-4 | Three safety checks with typed violations; public safety API without mutating input | `formatter_safety.blood` (`CommentPersistenceViolation`, `TreeInvariantViolation`, `FormattingStabilityViolation`, `FormatSafetyResult`, `check_formatting_safety`, `check_formatting_safety_default`, `fmt_check_comment_persistence`, `fmt_check_tree_invariant`, `fmt_check_formatting_stability`, `fmt_loosen_tree_lines`, `fmt_unified_diff`) | PASS |
| NFR-2 | Deterministic rendering and formatting stability | Pure CST-driven single-pass rendering with 1-based `FmtLine.source_line` attribution; `phase2 idempotence matrix` verifies repeated formatting and `check_formatting_safety` across 8 representative constructs at 40 and 100 columns | PASS |
| NFR-3 | Structured errors, no panics on malformed input | `format_code` reuses `fmt_error_from_diagnostic` / `FormatResult.SyntaxError`; `fmt_marker_kind` bounds short comment lines; `check_formatting_safety` returns `FormatSafetyResult.SyntaxError` for unparseable formatted output; `phase2 formatted output parse failure` test | PASS |
| NFR-4 | Pure Blood, no external runtime dependencies | All formatter/safety/comment/wrap modules in `blood/packages/gdtoolkit/**`; no `needs`, FFI, Python, process, or filesystem calls; `blood check` / `blood lint` clean | PASS |
| AC-2 | Construct matrix with wrapping at default and configured lengths, indent modes, comments, regions, syntax failures | `formatter_tests.blood` (13 Phase 1 tests) + `formatter_phase2_tests.blood` (10 Phase 2 tests): at/below/above limits, unbreakable tokens, multiline strings, inline/standalone comments, comment-only/EOF, `# gdformat: off/on` variants and multiple/unclosed regions, `spaces_for_indent`, annotations, headers, and structured syntax errors | PASS |
| AC-3 | All three safety violations with typed details, clean passes, parse failure, idempotence | `formatter_phase2_tests.blood`: `phase2 safety checks detect all three violation kinds`, `phase2 safety clean pass and equal inputs`, `phase2 formatted output parse failure`, `phase2 idempotence matrix` | PASS |

## Task Commits

| Task | Commit | Description |
| --- | --- | --- |
| P2.T1 | `4aff614` | `feat(formatter): add line-length wrapping and continuation layout (P2.T1)` |
| P2.T2 | `8bb1d74` | `feat(formatter): wire wrapping, comments and untouched regions (P2.T2)` |
| P2.T3 | `66d7aa6` | `feat(formatter): add safety checks and typed violations (P2.T3)` |
| P2.T4 | `4b41822` | `test(formatter): add wrapping, comments, safety and idempotence tests (P2.T4)` |

## Evidence Paths

- `blood/packages/gdtoolkit/formatter_wrap.blood` — continuation layout, foldable-expression decisions, call/comma-list/operator-chain/dot-chain/parenthesis/lambda/pattern wrapping, `fmt_format_expr_lines`
- `blood/packages/gdtoolkit/formatter_comments.blood` — `FmtComment`, `FmtRegion`, `fmt_gather_comment_maps`, `fmt_add_inline_comments`, `fmt_add_standalone_comments`, `fmt_find_unformatted_regions`, `fmt_restore_unformatted_regions`
- `blood/packages/gdtoolkit/formatter_safety.blood` — typed violations, loosened CST tree invariant, comment persistence, formatting stability, public `check_formatting_safety`
- `blood/packages/gdtoolkit/formatter.blood` — `format_code` pipeline (parse, comment maps, block/statement wrapping, comment postprocessing, region restoration), pinned annotation semantics and surrounding blank tables
- `blood/packages/gdtoolkit/formatter_context.blood` — `FmtContext` with comment maps and annotation source lines, `FmtExpressionContext`, `FmtLine` with source-line attribution
- `blood/packages/gdtoolkit/formatter_view.blood` — `FmtView`, real-token `fmt_node_line` / `fmt_node_end_line` / `fmt_node_column`, `fmt_statement_name` (`abstract_func_def` mapping)
- `blood/packages/gdtoolkit/formatter_expr.blood` — `fmt_type_hint_str` and `fmt_pattern_str` spacing fixes for wrapping compatibility
- `blood/packages/gdtoolkit/formatter_phase2_tests.blood` — 10 Phase 2 unit tests covering AC-2 and AC-3
- `.conductor/evidence/parity.py`, `.conductor/evidence/corpus_manifest.txt`, `.conductor/evidence/native_results/`, `.conductor/evidence/parity_diffs.txt`, `.conductor/evidence/phase2_samples/`, `.conductor/evidence/phase2_manifest.txt` — dev-only parity measurement artifacts (outside product code; temporary driver removed before final verification)

## Deviations

- Full 487-entry corpus byte parity (AC-1) is a final-track acceptance criterion and is not yet complete in Phase 2. Measured parity is 282/460 exact UTF-8 outputs, 26/27 structured error message matches, with 179 residual output mismatches concentrated in blank-line placement around comment blocks, parentheses removal in subscripts, dot-chain corner cases, and nested wrapping choices. These are recorded as follow-up reconciliation work for later phases; no product/design decision was required.
- One structured error observation (`empty_func.gd`) expects a pinned `IndexError` where the native parser accepts a comment-only function body; parser behavior is owned by `gdscript` and unchanged in Phase 2.
- Comments are gathered from the lossless `gdscript.lex(code).items` stream (or supplied `comment_parse_tree.leaves`) rather than a separate Lark comment parse tree; this preserves exact `#...` text, 1-based line and character column without adding a parser dependency.
- Safety violations are returned as typed public structs in `FormatSafetyResult` (`Ok`, `CommentPersistenceViolation`, `TreeInvariantViolation`, `FormattingStabilityViolation`, `SyntaxError`) rather than thrown exceptions, matching Blood's error-free return style.
- No files outside `blood/packages/gdtoolkit/**`, this evidence report, and `.conductor/evidence/` were modified.

## Notes

- Measured corpus parity across all 487 baseline observations with a dev-only `blood test` driver and `.conductor/evidence/parity.py`: Phase 1 baseline 197/460 exact → 218/460 after comment postprocessing → 299/460 after wrapping/comment/annotation alignment → 282/460 after fixing token-span source-line attribution (needed for correct inline-comment attachment) and dot-chain head handling. Structured errors: 26/27 exact message matches.
- Every generated `FmtLine` carries a 1-based `FmtLine.source_line` (or `.None` for reconstructed blank/comment lines) so inline comments, standalone comments, and `# gdformat: off/on` region restoration operate in the same source-line order as the pinned formatter.
- `fmt_node_line`, `fmt_node_end_line`, and `fmt_node_column` use first/last real token spans instead of CST node spans because CST node spans include leading comment/newline trivia.
- `blood lint` warnings were eliminated in Phase 2 files (`unused_local`, `clone_in_loop`, `conditional_assert`, `unmarked_copy`); remaining advisories are Workspace-wide pre-existing `needless_clone` lints and do not fail lint.

## Primary verification

- Command: `cd blood && blood check && blood lint && blood test`
- Exit code: `0`
- Result: `ok: check`; `blood lint` exit 0 (advisory lints only); `blood test` `ok listed=0 picked=297 executed=119 passed=297 failed=0 skipped=0 refused=0 cached=178`.

## Primary verification (orchestrator)

- Command: `cd blood && blood check && blood lint && blood test`
- Exit code: `0`
- Result: `ok: check`; `blood lint` exit 0 (advisory lints only); `blood test` `ok listed=0 picked=297 executed=119 passed=297 failed=0 skipped=0 refused=0 cached=178`. No state, secret, or out-of-Touches file violations.
