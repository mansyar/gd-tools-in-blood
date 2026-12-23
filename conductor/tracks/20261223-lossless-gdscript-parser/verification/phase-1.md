# Phase 1 Verification — Lossless Lexer, Trivia, and Source Spans

- **Track:** 20261223-lossless-gdscript-parser
- **Phase:** 1 — Lossless Lexer, Trivia, and Source Spans
- **Date:** 2026-12-23
- **Branch:** feat/20261223-lossless-gdscript-parser
- **Base commit:** 6d51c2e96829279498b7b5c964dee7345a221a8d
- **Head commit:** a6542fe (`test(gdscript): cover lossless reconstruction, span invariants, and lexer edge inputs`)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (exact) | `cd blood && blood check && blood lint && blood test` | 0 | `blood check` ok; `blood lint` exit 0 with pre-existing advice only in `gdtools`/`runtimeprobes` (no findings in `gdscript`); `blood test` passed 87/87 across 13 new lexer tests. |
| Check | `blood check` (in `blood/`) | 0 | `ok: check` |
| Lint | `blood lint` (in `blood/`) | 0 | Exit 0; existing `needless_clone`/`swappable_str_params`/`manual_for_else`/`unmarked_copy` advice in other packages. No `packages/gdscript/*` findings. |
| Test | `blood test` (in `blood/`) | 0 | `ok listed=0 picked=87 executed=35 passed=87 failed=0 skipped=0 refused=0 cached=52` |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| P1.T1 / FR-1, FR-3 | Span, location, token, trivia, and diagnostic record types defined with byte spans and oracle-compatible line/column/offset metadata. | `blood/packages/gdscript/span.blood`, `blood/packages/gdscript/token.blood`; tests `span and location primitives handle crlf and unicode`, `tracks crlf and unicode token locations`. | verified |
| P1.T2 / FR-1, FR-3, NFR-4 | Lossless GDScript lexer covers keywords/identifiers (including Unicode), numbers (int/float/hex/bin/underscores), strings (single/double/triple/raw/string-name via `&` + string), node paths (`$`/`%`/`^` and bad paths), annotations, all operators/punctuation, comments, whitespace/newlines, indentation/dedent synthetics, continuation lines, and CRLF/NUL/edge inputs without traps. | `blood/packages/gdscript/lexer.blood`; tests `lexes keywords and unicode identifiers`, `lexes numeric forms`, `lexes string and raw string forms`, `lexes every operator and punctuation token`, `lexes annotations and node paths`, `preserves comments and continuation trivia`, `emits indentation and dedent synthetics`, `reports lexical diagnostics with oracle locations`, `reports invalid indentation without traps`. | verified |
| P1.T3 / FR-1, FR-3 | Exact reconstruction concatenates the lossless stream to the input, ordered non-overlapping span invariants are enforced, and edge/corpus tests cover declared cases. | `LexResult.reconstruct`, `LexResult.spans_are_valid`, `LexResult.is_lossless` in `blood/packages/gdscript/token.blood`; `blood/packages/gdscript/lexer_tests.blood` tests `lexer round-trips declared edge inputs`, `lexes representative corpus snippets losslessly`. | verified |
| NFR-2 | Deterministic lexer output for identical input. | Test `lexer output is deterministic` compares all items and diagnostics across repeated lexes. | verified |
| NFR-4 | NUL, invalid characters, unterminated strings, unclosed parentheses, CRLF, non-ASCII, and invalid indentation never trap and always leave lossless spans. | `lexer round-trips declared edge inputs` exercises all 12 declared edge inputs; diagnostics tests cover invalid char, NUL, unterminated string, bad node path, and dedent mismatch. | verified |

## Evidence Paths

- `blood/packages/gdscript/span.blood`
- `blood/packages/gdscript/token.blood`
- `blood/packages/gdscript/lexer.blood`
- `blood/packages/gdscript/lexer_tests.blood`
- `conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-1.md`

## Deviations

- None. `blood/packages/gdscript/package.blood` and `blood/packages/gdscript/gdscript.blood` were left unchanged because no dependency or marker API change was needed.

## Notes

- Commits: `750effe` (records), `8a2e9b2` (lexer), `a6542fe` (tests). The evidence file is left uncommitted for the primary state commit, as allowed by the brief.
- Public API lives in namespace `gdscript`: `lex(source)` returns `LexResult { items, diagnostics, source_len, end_location }`; `items` is the ordered lossless token/trivia stream. Synthetic zero-width `Newline`/`Indent`/`Dedent` tokens are inserted at top-level statement boundaries; bracket depth suppresses indentation synthetics on nested lines. Bracket-nested newlines and whitespace remain in the stream as trivia for Phase 2 to handle grammar-specific multiline lambda indentation.
- Collection helpers are prefixed `assert_` to satisfy the assertless-test lint rule; all private helpers are `priv fn`.

## Primary verification

- **Command:** `cd blood && blood check && blood lint && blood test`
- **Exit code:** `0`
- **Result:** `blood check` ok; `blood lint` exit 0 with pre-existing advice only outside `gdscript`; `blood test` passed 87/87.
- **Scope audit:** changed files are within Phase 1 Touches (`span.blood`, `token.blood`, `lexer.blood`, `lexer_tests.blood`); no state or secret violations.
- **Checkpoint:** `e3a460d` (task commits squashed from `750effe`, `8a2e9b2`, `a6542fe`).
