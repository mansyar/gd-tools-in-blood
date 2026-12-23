# Implement Lossless GDScript Parser with Spans, Trivia, Diagnostics, and Recovery — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

Deliver a pure-Blood lossless GDScript parser in `blood/packages/gdscript`
covering the full pinned gdtoolkit 4.8.0 grammar. It provides tokenization, a
lossless typed concrete syntax tree (CST) with full trivia and spans, strict
oracle-compatible diagnostics, recovering parses with error nodes, configurable
safety limits, and a dev-only native parser parity comparator under `compat/`.
It is the syntax foundation for RM-7 linter, RM-8 formatter, and RM-10 coverage.

## Problem / Motivation

`blood/packages/gdscript` is currently only a marker package. The linter,
formatter, and coverage work all require a native parser that is both lossless
(for formatter safety and comment preservation) and compatible with the pinned
gdtoolkit 4.8.0 oracle, which exists only in Python for development/CI. Without
this track, downstream tracks would either duplicate parsing or diverge from the
compatibility contract.

## Goals & Success Metrics

- **Goal:** A native parser whose acceptance and strict diagnostic records match
  the committed parser oracle for the entire corpus.
- **Metric:** All 487 manifest `.gd` files (461 accepted / 26 rejected) and 12
  declared edge inputs (5 accepted / 7 rejected) match
  `compat/goldens/parser/baseline.json`; every accepted input round-trips
  byte-for-byte; recovery and limit tests complete without traps or hangs.

## Scope

### In Scope

- Pure-Blood lexer/tokenizer and full gdtoolkit 4.8.0 GDScript grammar parser
  in `blood/packages/gdscript`.
- Lossless typed CST and token stream with full trivia (whitespace, newlines,
  comments, continuations, synthetic indentation/newline structure) and exact
  byte round-trip.
- Half-open byte spans plus oracle-compatible 1-based line/column and offset
  metadata for diagnostics.
- Public `lex`, `parse_strict`, and `parse_recover` APIs, CST/token accessors,
  source reconstruction, and parser options (`max_nesting_depth`,
  `max_diagnostics`).
- Strict diagnostics exactly matching committed oracle records for all invalid
  corpus and edge inputs.
- Recovery parse always returning a lossless tree with error nodes and multiple
  ordered diagnostics, synchronizing at statement/declaration/indentation
  boundaries, with guaranteed progress.
- Blood unit tests for lexer, trivia, spans, grammar, CST/traversal, round-trip,
  diagnostics, recovery, limits, and API.
- Dev-only native parser probe plus Python `compat` comparator command that
  verifies all corpus/edge inputs against the parser baseline; comparator tests
  and CI integration.
- Parser contract documentation and environment/workflow docs updates.

### Out of Scope

- Linter, formatter, coverage planner, semantic AST/binding/type analysis, or
  any new public `gdtools` CLI command.
- Lark node-name/tree-shape parity; cross-toolkit syntax extensions.
- Modifying `gd-tools/`, the vendored corpus, or committed goldens.
- Windows runtime validation (deferred to RM-18); Godot execution; network or
  telemetry.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Provide a pure-Blood lexer producing all source tokens and trivia with kinds and spans; concatenating tokens/trivia reproduces input bytes exactly. | must |
| FR-2 | Parse the full pinned gdtoolkit 4.8.0 GDScript grammar into a lossless typed CST and token stream with named node kinds, children, trivia accessors, and traversal/query helpers. | must |
| FR-3 | Expose half-open byte spans for every token/node and oracle-compatible 1-based line/column/offset metadata for diagnostics, including CRLF and non-ASCII inputs. | must |
| FR-4 | Expose a public Blood API in `gdscript` for `lex`, `parse_strict`, `parse_recover`, options, diagnostic records, CST access, and source reconstruction; no semantic analysis. | must |
| FR-5 | `parse_strict` must match oracle acceptance/rejection and emit structured diagnostics matching `compat/goldens/parser/baseline.json` exactly for all invalid corpus and edge inputs: `error_kind`, `message`, `line`, `column`, `offset`, and present `token`/`expected`/`allowed`/`char`/`previous_tokens` fields (sorted sets, preserved token history); accepted inputs emit no diagnostics. | must |
| FR-6 | `parse_recover` must always return a lossless tree for arbitrary input, attach error nodes, emit multiple ordered diagnostics, preserve a strict-compatible first diagnostic for invalid oracle inputs, synchronize at statement/declaration/indentation boundaries, and guarantee progress without panics or hangs. | must |
| FR-7 | Support configurable `max_nesting_depth` and `max_diagnostics` options with generous defaults; exceeding either emits a structured limit diagnostic, truncates further diagnostics, and still returns a reconstructible lossless tree; no fixed file-size cap. | must |
| FR-8 | Extend `compat` with a dev-only native parser comparator and probe contract (deterministic JSON observations) comparing all 487 corpus entries and 12 edge inputs against the parser baseline, including acceptance, exact diagnostic records, and accepted-input round-trip; nonzero exit on mismatch; existing goldens remain untouched. | must |
| FR-9 | Add comprehensive Blood tests and document the parser contract (public API, grammar/trivia model, spans/locations, diagnostic schema, recovery/limits, divergence policy, oracle workflow). | must |
| FR-10 | Ensure product packages have no Python/`compat` dependency, `gd-tools/` remains read-only, and CI verifies Blood tests plus native parser parity with pinned tooling. | must |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Product parser code is pure Blood using existing std/capabilities only; no Python, `compat/`, FFI, or sidecar at build or runtime; `gd-tools/` untouched. |
| NFR-2 | Parsing and diagnostics are deterministic across runs (stable node/diagnostic order, no hash-order dependence). |
| NFR-3 | Lexing is linear in input size; CST/trivia storage is proportional to source size and practical on the constrained machine. |
| NFR-4 | No traps/panics/unbounded loops on arbitrary valid UTF-8 input including NUL, unterminated constructs, CRLF, and deep nesting. |
| NFR-5 | Linux is authoritative; code avoids Unix-only assumptions; Windows validation deferred to RM-18. |
| NFR-6 | Diagnostic and CST API types are documented and stable enough for downstream RM-7/RM-8/RM-10 consumers. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | Lexer/CST round-trip tests over all accepted corpus and edge inputs reproduce bytes exactly; spans are in bounds, ordered, and cover all source bytes with full trivia. | FR-1, FR-2, FR-3 |
| AC-2 | Native parser matches oracle acceptance for all 487 corpus inputs (461 ok / 26 error) and 12 edge inputs (5 ok / 7 error). | FR-2 |
| AC-3 | Strict diagnostic records match the committed parser baseline exactly for all 26 corpus errors and 7 edge errors, including kind, message, line, column, offset, and token/expected/previous-token fields. | FR-5 |
| AC-4 | Recovery returns reconstructible trees and error nodes on malformed and multi-error fixtures, first diagnostics match strict results, and malformed/limit fixtures complete without trap or hang. | FR-6 |
| AC-5 | Configurable depth and diagnostic limits emit limit diagnostics, truncate diagnostics, and preserve lossless reconstruction. | FR-7 |
| AC-6 | Comparator command reports zero mismatches against the baseline across corpus and edges, and tests prove it fails on injected diagnostic/acceptance/round-trip mismatches or missing probe. | FR-8 |
| AC-7 | Blood tests cover public API, tokens/trivia/spans, traversal, strict/recover, limits, and docs describe the contract and workflow. | FR-4, FR-9 |
| AC-8 | `cd blood && blood check && blood lint && blood test`, probe build, parser comparator, and existing contract `compare-native` pass; CI validates parser parity with pinned Blood/Python tooling. | FR-10, NFR-2 |
| AC-9 | No product package imports/depends on `compat/` or Python; `git diff main -- gd-tools` is empty; existing contract goldens and verification remain valid. | NFR-1, NFR-5 |

## Edge Cases

- Empty and whitespace-only files; missing final newline; CRLF line endings.
- UTF-8/non-ASCII text; NUL bytes; invalid characters and bad node paths.
- Unterminated strings/parentheses; invalid indentation; keyword-as-identifier
  errors; malformed declarations in declarations/functions/expressions.
- Deeply nested input; multiple separated syntax errors; diagnostic floods;
  truncated limits; recovery preserving comments and trivia.
- Comments/blank lines at file start/end and between statements; continuation
  lines and multiline strings; indentation/dedent boundaries.

## Dependencies

- **Tracks:** `20261223-foundation-workspace-smoke` (RM-1, complete),
  `20261223-gdtoolkit-compatibility-oracle-harness` (RM-3, complete).
- **External:** Existing pinned gdtoolkit 4.8.0 oracle in `compat/.venv`; no new
  external services or network requirements.

## Open Questions & Assumptions

- **Assumption:** `gdtoolkit 4.8.0` parser and `compat/goldens/parser/baseline.json`
  are the sole grammar and strict-diagnostic oracle; recovery-only diagnostics
  and limit diagnostics are native-defined extensions.
- **Assumption:** CST node kinds are native-defined and need not match Lark node
  names.
- **Assumption:** Diagnostics use the canonical formatting in
  `compat/src/gdtools_oracle/diagnostics.py`; offsets/columns follow
  Lark/Python code-point conventions while lossless spans are byte-based.
- **Assumption:** The dev-only probe lives in a non-product workspace package
  (`blood/packages/gdscriptprobe`) invoked by the compat comparator; CI adds
  parser parity verification without introducing Python/`compat` dependencies
  into product code or the `gdtools` binary.

## References

- `conductor/roadmap.md` (RM-6), `conductor/product.md`,
  `conductor/workflow.md`, `conductor/tech-stack.md`
- `compat/README.md`, `compat/goldens/parser/baseline.json`,
  `compat/src/gdtools_oracle/parser_baselines.py`,
  `compat/src/gdtools_oracle/diagnostics.py`
- `gd-tools/` reference snapshot and gdtoolkit 4.8.0 grammar
- `docs/runtime-capabilities.md`, `docs/cli-contract.md`
