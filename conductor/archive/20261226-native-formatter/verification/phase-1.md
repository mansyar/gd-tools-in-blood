# Phase 1 Verification: Native Formatter Engine, AST View, and Core Rendering

- Track: `20261226-native-formatter`
- Phase: `phase-1` (P1.T1–P1.T4)
- Date: 2026-12-27
- Branch: `feat/20261226-native-formatter`
- Base commit: `4046d5d`
- Head commit: `ec3f32e`
- Result: PASS

## Commands

| Command | Exit code | Notes |
| --- | --- | --- |
| `cd blood && blood check` | 0 | `ok: check` |
| `cd blood && blood lint` | 0 | 0 warning/error lints (advisory lints only, unchanged from baseline) |
| `cd blood && blood test` | 0 | `listed=0 picked=287 executed=113 passed=287 failed=0 skipped=0 refused=0 cached=174` |

Exact verification sequence run synchronously: `cd blood && blood check && blood lint && blood test` (combined exit code 0).

## Acceptance Criteria and Requirements

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-1: native pure-Blood formatter engine over lossless CST | PASS | `blood/packages/gdtoolkit/formatter_view.blood`, `formatter.blood`, `formatter_context.blood`, `formatter_expr.blood`; no Python/compat/gd-tools/process/network/filesystem imports at runtime |
| FR-3: public `format_code(gdscript_code, max_line_length=100, spaces_for_indent=None, parse_tree=None, comment_parse_tree=None)` returning pinned UTF-8 text or structured error | PASS | `format_code` and `format_code_default` in `blood/packages/gdtoolkit/formatter.blood`; `FormatResult::{Ok,SyntaxError}` and `SyntaxErrorInfo` reuse in `formatter_view.blood` and `gdtoolkit.blood` |
| NFR-1: native-only implementation | PASS | All changes confined to `blood/packages/gdtoolkit/**`; only `gdscript` and existing `gdtoolkit` APIs used |
| NFR-2: deterministic rendering | PASS | Single-pass CST traversal with deterministic blank-line/indent rules; `blood test` deterministic across 287 cases |
| NFR-3: no panics on syntax failures, structured error translation | PASS | `fmt_error_from_diagnostic`, `fmt_tree_invariant_error`; `formatter syntax failures carry structured diagnostics` test asserts `UnexpectedToken`, message, line, column, offset |
| NFR-4: pure-Blood, no runtime escape to Python/process/FS | PASS | `blood check`/`blood lint` clean; no `needs`/FFI/external process calls in formatter files |
| AC-2: construct matrix and syntax-failure unit tests | PASS | `blood/packages/gdtoolkit/formatter_tests.blood` covers empty/whitespace inputs, declarations, semicolon statements, var/const variants, enum/signal, class/func nesting, blank-line tables, control flow, expressions/literals, annotations, `spaces_for_indent`/`parse_tree`, structured syntax errors, and corpus stable fixtures |

## Task Commits

| Task | Commit | Description |
| --- | --- | --- |
| P1.T1 | `778d96b` | `feat(gdtoolkit): add formatter CST view and structured error adapter` (includes exposing `syntax_error_from_diagnostic` in `gdtoolkit.blood`) |
| P1.T3 | `978b3f3` | `feat(gdtoolkit): add expression, type and pattern renderers` |
| P1.T2 | `0e38fb3` | `feat(gdtoolkit): add formatting context and statement renderers` |
| P1.T2/T3 | `543a1ea` | `fix(gdtoolkit): align core formatter rendering with pinned oracle` |
| P1.T4 | `ec3f32e` | `test(gdtoolkit): add formatter engine unit tests` |

## Evidence Paths

- `blood/packages/gdtoolkit/formatter_view.blood` — `FmtView`, `FormatResult`, source-line/span helpers, error adapter
- `blood/packages/gdtoolkit/formatter_context.blood` — `FmtContext`, `FmtExpressionContext`, `FmtLine`, blank-line table, annotation classification
- `blood/packages/gdtoolkit/formatter_expr.blood` — canonical expression, type, pattern, argument, enum, lambda, inline-statement renderers
- `blood/packages/gdtoolkit/formatter.blood` — `format_code`, `format_code_default`, block orchestration, statement/declaration renderers, extension hooks
- `blood/packages/gdtoolkit/gdtoolkit.blood` — made `syntax_error_from_diagnostic` public for formatter reuse
- `blood/packages/gdtoolkit/formatter_tests.blood` — 13 unit tests covering the AC-2 matrix
- Oracle parity check against pinned Python `gdtoolkit.formatter.format_code` on 44 comment-free stable golden outputs: 42/44 exact byte matches; the 2 remaining differences are long-call wrapping, owned by Phase 2.

## Deviations

- Long-line wrapping, standalone/inline comment persistence, `# gdformat: off/on` restoration, and `safety_checks.py` are intentionally deferred to Phase 2 per the phase brief; `FmtContext.standalone_comments` and `inline_comments` are empty extension hooks in Phase 1.
- `fmt_lambda_str` compacts multi-statement lambdas to a single line in Phase 1; Phase 2 wrapping/comment handling will extend this.
- `blood/packages/gdtoolkit/gdtoolkit.blood` was changed minimally to expose the existing error adapter (`syntax_error_from_diagnostic`) publicly; no other files outside `blood/packages/gdtoolkit/**` were modified.

## Notes

- Implementation renders directly from the lossless typed `gdscript.Cst` rather than the linter-focused `LTree`, preserving expression/pattern nodes needed for canonical formatting.
- `FmtContext` and `format_code` preserve the pinned signature and blank-line/indentation semantics (`spaces_for_indent=None` -> tabs, `2` global / `1` nested blanks before `class_def`, `func_def`, `static_func_def`; trailing newline).
- Advisory lints (`needless_clone`, `unmarked_copy`) are pre-existing across the workspace and do not fail `blood lint`.

## Primary verification

- Command: `cd blood && blood check && blood lint && blood test`
- Exit code: `0`
- Result: `ok: check`; `blood lint` exit 0 (advisory lints only); `blood test` `ok listed=0 picked=287 executed=113 passed=287 failed=0 skipped=0 refused=0 cached=174`.
- Deterministic guard: `ok: true`, clean tree, no state/secret/outside-`Touches` violations, `squash_guard.can_squash: true`.
- Squashed checkpoint: `a6d5fe6`.
