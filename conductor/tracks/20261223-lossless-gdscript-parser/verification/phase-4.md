# Phase 4 Verification — Error Recovery, Error Nodes, and Configurable Safety Limits

- **Track:** 20261223-lossless-gdscript-parser
- **Phase:** 4 — Error Recovery, Error Nodes, and Configurable Safety Limits
- **Date:** 2026-12-23
- **Branch:** feat/20261223-lossless-gdscript-parser
- **Base commit:** 44a749a153ad9ff7213567a9d58b1ffbb5036987 (`44a749a`)
- **Head commit:** 3af3dc5 (`test(gdscript): cover parse recovery and safety limits`)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (exact) | `cd blood && blood check && blood lint && blood test` | 0 | `blood check` ok; `blood lint` exit 0 with pre-existing advice only in `gdtools`/`runtimeprobes` (no `gdscript` advice); `blood test` passed 111/111 (`failed=0 skipped=0 refused=0`, `executed=35`, `cached=76`). |
| Static check | `blood check` (in `blood/`) | 0 | `ok: check` |
| Lint | `blood lint` (in `blood/`) | 0 | Exit 0; no findings in `packages/gdscript`. |
| Unit tests | `blood test` (in `blood/`) | 0 | `ok listed=0 picked=111 executed=35 passed=111 failed=0 skipped=0 refused=0 cached=76` |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| P4.T1 / FR-6, AC-4 | `parse_recover` and `parse_recover_with_options` always return a lossless CST, wrap failed regions in structured `Error` nodes, and report ordered multiple diagnostics while preserving strict-compatible first diagnostics. Recovery synchronizes at newline, indentation, declaration, and statement boundaries and guarantees forward progress. | `blood/packages/gdscript/recovery.blood` (`parse_recover`, `parse_recover_with_options`, `recovery_finish`, `recovery_sync`, `recover_class_stmt`, `recover_func_stmt`, `recover_match_branch`, `recover_property_accessor`); `blood/packages/gdscript/parser.blood` recovery hooks and `Error` wrapping; `parser.blood` strict-compatible diagnostics; `recovery_tests.blood` malformed/lexical first-diagnostic parity, multi-error grammar, multi lexical error, and trivia preservation tests. | verified |
| P4.T2 / FR-7, AC-5 | Configurable `max_nesting_depth` and `max_diagnostics` with generous defaults (`1024` / `100`), structured `LimitExceeded` diagnostics on depth/diagnostic limit hits, truncation of further diagnostics, reconstructible lossless trees, and no fixed file-size cap. | `blood/packages/gdscript/cst.blood` `ParseOptions`; `blood/packages/gdscript/recovery.blood` `push_diagnostic_limited`, `record_diagnostic`, limit diagnostics; `blood/packages/gdscript/parser.blood` `p_enter`/strict limit routing; `recovery_tests.blood` depth limit (`12`, `0`), diagnostic floods (`3`, `5`, `0`, default `100`), and strict diagnostic-cap tests. | verified |
| P4.T3 / FR-6, FR-7, NFR-4, AC-4, AC-5 | Malformed and fuzz-like inputs (NUL, CRLF, invalid UTF-8 source bytes as valid `str`, Unicode identifiers/comments, unterminated strings, invalid indentation, unbalanced brackets, deep nesting, diagnostic floods) complete deterministically with no traps or hangs, preserve trivia, and reconstruct byte-for-byte. | `blood/packages/gdscript/recovery_tests.blood` valid recovery, malformed/fuzz-like fixture matrix, depth/diagnostic limit tests, determinism signature checks, losslessness/tree-span assertions; `blood/packages/gdscript/parser.blood` UTF-8-safe `py_repr` fix; full `blood test` 111/111 pass. | verified |
| Regression | Existing strict parser acceptance and exact oracle diagnostic parity remain unchanged; strict options honor limits without changing default parity. | Existing `parser_tests.blood` strict parity tests pass; `strict options honor diagnostic cap without changing default parity` in `recovery_tests.blood`; full `blood check && blood lint && blood test` green with no `gdscript` lint advice. | verified |

## Evidence Paths

- `blood/packages/gdscript/recovery.blood`
- `blood/packages/gdscript/parser.blood`
- `blood/packages/gdscript/recovery_tests.blood`
- `blood/packages/gdscript/cst.blood`
- `conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-4.md`

## Deviations

- `blood/packages/gdscript/cst.blood`: added the `Error` variant to `CstNodeKind` so recovered parse trees can carry explicit, traversable error nodes while staying within the existing CST shape. This is the minimal change outside phase `Touches` and is required by FR-6/AC-4.
- No changes to `compat/`, `gd-tools/`, goldens, or Conductor state files.

## Notes

- Commits: `5c61471` (`feat(gdscript): add lossless recovering parser with limits`), `3af3dc5` (`test(gdscript): cover parse recovery and safety limits`). The evidence file is left uncommitted for the primary state commit, following the Phase 3 convention.
- `parse_recover` reuses `ParseResult` (`cst`, `diagnostics`, `ok`, `source_len`, `end_location`) and exposes `ParseResult.error_nodes`, `error_node_count`, and `has_error_nodes` helpers in `recovery.blood`.
- Recovery preserves strict-compatible first diagnostics by running the same grammar/diagnostic path until the first failure, then checkpointing parser depth/node state, closing partial nodes, wrapping the failed region in an `Error` node, and synchronizing to the next boundary. Line-aware synchronization plus a recovery-only line-boundary newline check prevents unbalanced brackets from suppressing all later newlines and swallowing independent statements.
- Diagnostic limiting allows up to `max_diagnostics` ordinary diagnostics and appends one `LimitExceeded` marker when further diagnostics are truncated; `max_diagnostics = 0` emits only the limit marker. Depth limits reuse the existing structured `LimitExceeded` message and restored parser depth keeps subsequent statements recoverable.
- The `py_repr` fix decodes non-ASCII UTF-8 characters by byte length, avoiding a trap when converting lexical diagnostics containing non-ASCII text while preserving ASCII oracle formatting.
- The recovery fixture matrix and limit tests exercise NUL bytes, CRLF line endings, unterminated strings, Unicode comments/identifiers, invalid indentation, unbalanced brackets, deep nesting, diagnostic floods, and repeated deterministic runs; every case asserts lossless reconstruction and tree/span validity.

## Primary verification

- **Command:** `cd blood && blood check && blood lint && blood test`
- **Exit code:** `0`
- **Result:** `blood check` ok; `blood lint` exit 0 with no `gdscript` findings; `blood test` passed 111/111.
- **Regression parity:** rebuilt `gdscriptprobe` and reran `compare-native-parser` — checked 499, `mismatches: []`, status ok.
- **Accepted deviation:** `cst.blood` `Error` node variant for recovery, minimal and required by FR-6/AC-4.
- **Checkpoint:** `24a99f1` (task commits squashed from `5c61471`, `3af3dc5`).
