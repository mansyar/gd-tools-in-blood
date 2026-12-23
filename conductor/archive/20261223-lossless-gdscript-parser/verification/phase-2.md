# Phase 2 Verification — Typed Lossless CST and Full GDScript Grammar Parser

- **Track:** 20261223-lossless-gdscript-parser
- **Phase:** 2 — Typed Lossless CST and Full GDScript Grammar Parser
- **Date:** 2026-12-23
- **Branch:** feat/20261223-lossless-gdscript-parser
- **Base commit:** cfd1a1cf32c7c6dec11a4d3671c32de1ab161869 (`cfd1a1c`)
- **Head commit:** 4c78151 (`test(gdscript): cover strict parser grammar diagnostics and lossless CST`)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (exact) | `cd blood && blood check && blood lint && blood test` | 0 | `blood check` ok; `blood lint` exit 0 with pre-existing advice only in `gdtools`/`runtimeprobes` (no `gdscript` findings); `blood test` passed 99/99 (`87` lexer + `12` parser tests), `failed=0 skipped=0 refused=0`. |
| Static check | `blood check` (in `blood/`) | 0 | `ok: check` |
| Lint | `blood lint` (in `blood/`) | 0 | Exit 0; only pre-existing advice outside `packages/gdscript` (`needless_clone`, `swappable_str_params`, `manual_for_else`, `unmarked_copy` in `runtimeprobes`). |
| Unit tests | `blood test` (in `blood/`) | 0 | `ok listed=0 picked=99 executed=60 passed=99 failed=0 skipped=0 refused=0 cached=39` |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| P2.T1 / FR-2, FR-4, NFR-6 | Typed lossless CST node model, node storage, child/leaf accessors, preorder/all traversal and `find_nodes`/`first_node`/`has_kind` queries, token/trivia accessors (`node_trivia`, `node_tokens`, `subtree_trivia`, `leading_trivia`, `trailing_trivia`, `node_has_trivia`), source reconstruction (`reconstruct`, `node_text`), and public `lex`/`parse_strict`/`parse_strict_with_options` API with `ParseOptions` and structured `ParseResult`. | `blood/packages/gdscript/cst.blood`, `blood/packages/gdscript/parser.blood`, `blood/packages/gdscript/diagnostic.blood`, `blood/packages/gdscript/lexer.blood`; test `cst traversal trivia reconstruction and determinism` plus reconstruction/span assertions in every acceptance/rejection helper. | verified |
| P2.T2 / FR-2, FR-3, NFR-3 | Full pinned gdtoolkit 4.8.0 grammar parsing: annotations, classes/inner classes, functions/abstract/static functions, lambdas (including multiline/bracket-nested indentation), properties and inline/custom/delegate accessors, signals, enums, constants/variables, extends/class_name/docstrings, statements (`if`/`elif`/`else`, `while`, `for`, typed `for`, `match`, `return`, `break`, `breakpoint`, `continue`, `pass`, expression statements), expressions with precedence/casts/type tests/ternary/assignments/calls/attributes/subscripts/containers/node paths/string names, match patterns and guards, type hints, semicolon-separated statements, continuation lines, and indentation/dedent rules. Byte spans and node spans cover source losslessly and reconstruct exactly. | `blood/packages/gdscript/parser.blood`, `blood/packages/gdscript/cst.blood`; tests `parses declarations annotations enums signals and constants`, `parses functions arguments annotations and lambdas`, `parses property inline delegate and custom accessors`, `parses statements control flow and match patterns`, `parses expressions precedence casts and node literals`, `accepts edge inputs and multiline string corner cases losslessly`. Development-time corpus scan matched the 487-file baseline accept/reject split (`461` accepted, `26` rejected) without traps. | verified |
| P2.T3 / FR-2, FR-3, FR-4, NFR-2 | Strict diagnostics constructed as structured records with oracle error-kind strings, token metadata, expected/allowed lists, char, previous tokens, span/location, and deterministic output; grammar-family and rejection-path unit tests cover accepted inputs with zero diagnostics, malformed inputs never trap, exact byte round-trip, and lossless span/node coverage. | `blood/packages/gdscript/diagnostic.blood`, `blood/packages/gdscript/parser.blood`, `blood/packages/gdscript/parser_tests.blood`; tests `malformed inputs produce structured diagnostics without traps`, `rejects grammar-specific invalid constructs`, `rejects inline declaration cast corners`, `options enforce nesting limits and strict success helper`. | verified |
| NFR-3 | Compact storage: one `CstNode` per syntax node with a flat `Vec<CstChild>` and a flat lossless leaf stream (`Vec<LexItem>`), preserving trivia/tokens without duplicating source text; parser recursion is depth-tracked. | `Cst` in `blood/packages/gdscript/cst.blood`; node/span/leaf coverage and depth-limit tests in `parser_tests.blood`. | verified |
| NFR-2 | Deterministic parser/CST results for identical input. | Test `cst traversal trivia reconstruction and determinism` repeats parses and compares reconstruction, node kinds, spans, and diagnostics. | verified |

## Evidence Paths

- `blood/packages/gdscript/cst.blood`
- `blood/packages/gdscript/diagnostic.blood`
- `blood/packages/gdscript/parser.blood`
- `blood/packages/gdscript/parser_tests.blood`
- `blood/packages/gdscript/lexer.blood` (minimal deviation)
- `conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-2.md`

## Deviations

- `blood/packages/gdscript/lexer.blood` (`c090d7a`): minimal Phase 1 lexer change to let regular single/double-quoted strings span raw newlines, matching gdtoolkit 4.8.0 `REGULAR_STRING` grammar required by valid multiline-string corpus/formatter files (EOF still reports `UnterminatedString`), and to add `@derive(Copy)` to `LexState` so `blood lint` reports no `gdscript` advice. No other Phase 1 files were changed.

## Notes

- Commits: `c090d7a` (lexer multiline-string/lint fix), `2e9ef67` (CST model, diagnostics, strict parser), `4c78151` (parser unit tests). The evidence file is left uncommitted for the primary state commit, as allowed by the brief.
- Public API remains in namespace `gdscript`: `lex(source)`, `parse_strict(source)`, `parse_strict_with_options(source, options)`, `parse_strict_parses_cleanly(source)`, `Cst`/`CstNode`/`CstNodeKind`/`CstChild`/`ParseOptions`/`ParseResult`, and `ParseDiagnostic`/`ParseErrorKind`/`DiagnosticToken`/`token_kind_name` are public. `gdscript.blood` was left unchanged because it is only the package marker; public declarations live in the package's namespace files.
- Diagnostics are structured and oracle-shaped (`UnexpectedToken`, `UnexpectedCharacters`, `UnexpectedEOF`, `DedentError`, `LimitExceeded`) with token/expected/allowed/char/previous-token metadata ready for Phase 3 exact baseline tuning.
- Parser derives its syntactic indentation/newline stream from real Phase 1 tokens and trivia (filtering Phase 1 synthetics) using the gdtoolkit indenter rules, including bracket-nested lambda indentation, while keeping all original real tokens and trivia as lossless CST leaves.

## Primary verification

- **Command:** `cd blood && blood check && blood lint && blood test`
- **Exit code:** `0`
- **Result:** `blood check` ok; `blood lint` exit 0 with pre-existing advice only outside `gdscript`; `blood test` passed 99/99.
- **Accepted deviation:** minimal `lexer.blood` multiline-regular-string and `@derive(Copy)` fix (`c090d7a`), within the phase goal and recorded above.
- **Checkpoint:** `a417c3a` (task commits squashed from `c090d7a`, `2e9ef67`, `4c78151`).
