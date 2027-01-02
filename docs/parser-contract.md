# Native GDScript Parser Contract

This document is the authoritative contract for the pure-Blood lossless GDScript
parser implemented by `blood/packages/gdscript`. It covers the public `gdscript`
API, grammar/trivia/CST model, spans and locations, structured diagnostics,
recovery and safety limits, the dev-only `gdscriptprobe` observation contract,
the Python `compare-native-parser` workflow, and the documented divergences from
the pinned Python/gdtoolkit oracle.

The parser goldens under `compat/goldens/parser/baseline.json` (generated from
`gdtoolkit==4.8.0`) are the compatibility oracle for acceptance and strict
diagnostic records. The parser is lossless: every parse result, strict or
recovering, reconstructs the input bytes exactly. No product package depends on
Python or `compat/`.

## Public API (`namespace gdscript`)

Entry points:

```blood
pub fn lex(source: str) -> LexResult
pub fn parse_strict(source: str) -> ParseResult
pub fn parse_strict_with_options(source: str, options: ParseOptions) -> ParseResult
pub fn parse_strict_parses_cleanly(source: str) -> bool
pub fn parse_recover(source: str) -> ParseResult
pub fn parse_recover_with_options(source: str, options: ParseOptions) -> ParseResult
```

- `lex` tokenizes source into the lossless ordered token/trivia stream, plus
  lexical diagnostics and the end location. It never traps on arbitrary valid
  UTF-8 input.
- `parse_strict` and `parse_strict_with_options` parse strictly with default or
  explicit limits. Accepted input yields `ok = true` and zero diagnostics.
  Invalid input records the first strict-compatible diagnostic, sets
  `ok = false`, and still returns a reconstructible lossless tree.
- `parse_strict_parses_cleanly(source)` is a convenience predicate equivalent
  to `parse_strict(source).is_ok()`.
- `parse_recover` and `parse_recover_with_options` always return a lossless
  tree. Invalid input adds `Error` nodes, emits ordered diagnostics, and
  synchronizes at recovery boundaries so independent errors are reported
  together.

Options and result types:

```blood
pub struct ParseOptions {
    pub max_nesting_depth: u64,
    pub max_diagnostics: u64,
}

ParseOptions.default() // max_nesting_depth = 1024, max_diagnostics = 100

pub struct ParseResult {
    pub cst: Cst,
    pub diagnostics: Vec<ParseDiagnostic>,
    pub ok: bool,
    pub source_len: u64,
    pub end_location: Location,
}
```

`ParseResult` helpers: `is_ok`, `diagnostic_count`, `has_errors`,
`reconstruct`, `is_lossless`, `node_count`, `node_kind`, `find_nodes`,
`first_node`. Recovery helpers: `error_nodes`, `error_node_count`,
`has_error_nodes`.

## Lexer, trivia, and token model

`LexResult` holds `items: Vec<LexItem>`, `diagnostics: Vec<Diagnostic>`,
`source_len`, and `end_location`. It exposes `reconstruct(source)`,
`spans_are_valid(source_len)`, and `is_lossless(source)`; the invariants require
spans to be in bounds, ordered, contiguous, and to cover every source byte
exactly once (zero-width synthetic spans may sit on a boundary).

`LexItem` is `.Token(Token)` or `.Trivia(Trivia)` with `LexItem.span` and
`LexItem.is_token`.

- `Token` fields: `kind: TokenKind`, `span: Span`, `location: Location`,
  `synthetic: bool`.
- `Trivia` fields: `kind: TriviaKind`, `span: Span`, `location: Location`.
- `TriviaKind` = `Whitespace`, `Newline`, `Comment`, `LineContinuation`.
  `Newline` covers LF, CR, and CRLF; `LineContinuation` covers a trailing
  backslash, inline whitespace, and its line break.
- `TokenKind` covers synthetic structure (`Newline`, `Indent`, `Dedent`),
  identifiers/literals (`Name`, `Number`, `Hex`, `Bin`, `RegularString`,
  `LongString`, `RegularRString`, `LongRString`), all pinned gdtoolkit 4.8.0
  keyword terminals (`KeywordAnd` … `KeywordWhile`), all operator/punctuation
  tokens (`At`, `Dollar`, `EqualEqual`, `StarStar`, `ShiftLeft`, …), and
  `Invalid` for source units carrying a diagnostic. `TokenKind.is_synthetic`
  reports the zero-width structure tokens.
- Lexical `DiagnosticKind` = `UnexpectedCharacter`, `NulByte`,
  `UnterminatedString`, `InvalidIndentation`; `Diagnostic` carries `kind`,
  `message`, `span`, `location`, and `char: Option<std.text.Char>`.

The lexer emits zero-width synthetic `Newline`, `Indent`, and `Dedent` tokens
for indentation structure (including a synthetic final newline boundary at end
of input). Trivia and real tokens retain their exact source bytes; synthetic
tokens contribute no bytes. Lossless reconstruction skips zero-width spans and
copies every non-empty span range; `spans_are_valid` requires exact adjacency.

## Grammar and CST model

The parser implements the full pinned gdtoolkit 4.8.0 GDScript grammar:
declarations, annotations, classes/inner classes/class_name/extends, functions,
lambdas, properties and accessors, signals, enums, constants/variables,
statements (including `if`/`elif`/`else`, `while`, `for`, `match`, `return`,
`break`, `breakpoint`, `continue`, `pass`, docstrings, expression/assignment
statements), expressions with precedence, type hints/casts/tests, node paths,
string names, multiline/raw strings, indentation/dedent rules, and
continuation lines.

CST types:

```blood
pub enum CstChild { Node(u64), Leaf(u64) }

pub struct CstNode {
    pub kind: CstNodeKind,
    pub span: Span,
    pub children: Vec<CstChild>,
}

pub struct Cst {
    pub nodes: Vec<CstNode>,
    pub leaves: Vec<LexItem>,
    pub root: u64,
    pub source_len: u64,
}
```

- `CstNodeKind` is native-defined and covers the grammar families plus
  `SourceFile` and `Error`:
  `SourceFile`, `SimpleStmt`, `Annotation`, `AnnotationArgs`, `ClassDef`,
  `EnumDecl`, `EnumBody`, `EnumElement`, `SignalDecl`, `SignalArg`,
  `ExtendsDecl`, `ExtendsTarget`, `ClassNameDecl`, `VarDecl`, `ConstDecl`,
  `PropertyBody`, `PropertyDelegate`, `PropertyAccessor`, `FuncDef`,
  `FuncHeader`, `FuncArgs`, `FuncArg`, `TypeHint`, `Lambda`, `Suite`,
  `PassStmt`, `ReturnStmt`, `BreakStmt`, `BreakpointStmt`, `ContinueStmt`,
  `ExprStmt`, `DocstringStmt`, `IfStmt`, `IfBranch`, `ElifBranch`,
  `ElseBranch`, `WhileStmt`, `ForStmt`, `MatchStmt`, `MatchBranch`, `Pattern`,
  `PatternList`, `ArrayPattern`, `DictPattern`, `PatternElement`,
  `AssignmentExpr`, `TernaryExpr`, `BinaryExpr`, `UnaryExpr`, `AwaitExpr`,
  `TypeCastExpr`, `TypeTestExpr`, `CallExpr`, `AttrExpr`, `SubscriptExpr`,
  `ParenExpr`, `ArrayExpr`, `DictExpr`, `DictEntry`, `NameExpr`, `LiteralExpr`,
  `NodePathExpr`, `StringNameExpr`, `Error`.
- Leaves are the ordered lossless stream of real tokens, trivia, and zero-width
  parser synthetic `Newline`/`Indent`/`Dedent` tokens. Node children preserve
  source order and refer either to nested nodes or leaf indices.
- Root node is `SourceFile` with span `[0, source_len)`. Every node span
  encloses its children; `leaves_cover_source` and `node_spans_are_valid` verify
  the invariants and `is_lossless(source)` combines them with exact
  reconstruction.

CST accessors and traversal:

- Nodes: `Cst.node_kind(id)`, `node_span(id)`, `node_child_count(id)`,
  `child_at(id, index)`, `child_span(child)`, `node_count()`,
  `node_text(source, id)`, `walk_preorder(start)`, `walk_all()`,
  `find_nodes_in(start, kind)`, `find_nodes(kind)`, `first_node(kind)`,
  `has_kind(kind)`.
- Leaves/items: `leaf_at(index)`, `leaf_span(index)`, `leaf_count()`,
  `token_count()`, `trivia_count()`, `node_trivia(id)`, `node_tokens(id)`,
  `subtree_trivia(id)`, `leading_trivia(id)`, `trailing_trivia(id)`,
  `node_has_trivia(id)`.
- Reconstruction: `Cst.reconstruct(source)` copies every non-empty leaf span
  range in order; `ParseResult.reconstruct(source)` delegates to it.
- `CstChild` helpers: `is_node`, `node_id`, `leaf_id`.

`SourceFile` contains direct token/trivia leaves on `p_flush_remaining_base`,
and parser nodes hold the leaves and trivia for their covered region in source
order. Strict failures salvage the partial node stack and flush remaining base
items so every source byte remains represented. When lexing or indentation
fails before grammar parsing, strict parsing returns a trivial lossless CST
whose `SourceFile` has all base items as direct leaves. Recovery always wraps
failed regions in explicit `Error` nodes (including a trivial
`SourceFile(Error(all leaves))` when lexing/indentation fails).

## Spans and locations

- `Span { start: u64, end: u64 }` is a half-open byte range `[start, end)` into
  the UTF-8 source string. Helpers: `Span.len()`, `is_empty()`,
  `contains(offset)`, `is_valid_for(source_len)`.
- `Location { line, column, offset, byte_offset }` carries oracle-compatible
  coordinates plus the UTF-8 byte offset. `location_at(source, byte_offset)`
  computes them:
  - `line` and `column` are 1-based; `column` counts Unicode code points from 1
    on each line.
  - `offset` counts code points from the start of the file (Python/Lark string
    convention).
  - `byte_offset` is the UTF-8 byte offset used by lossless spans.
  - CRLF is treated as one line break while both code units count toward the
    code-point offset. Lone CR and LF are line breaks. Non-ASCII characters
    advance `column`/`offset` by one code point and `byte_offset` by the UTF-8
    length.
- Diagnostic `span` is byte-based; `location` uses the oracle-compatible
  line/column/offset conventions.

## Strict parsing and diagnostic schema

Accepted corpus/edge input returns `ok = true`, an empty diagnostic list, a
typed CST, and byte-exact reconstruction. Invalid input returns exactly one
strict diagnostic (first failure), `ok = false`, and a lossless tree.

Strict limits: lexical diagnostics are converted and only the first lexical
failure is reported; invalid indentation reports `DedentError` with
`has_location = false`; grammar failures report the first structured failure
and salvage the tree. `parse_strict_with_options` applies the same limit rules
as recovery (see below). A nesting-depth limit failure reports `LimitExceeded`
and aborts the strict parse; a diagnostic cap can append the truncation marker.

### `ParseDiagnostic`

```blood
pub enum ParseErrorKind {
    UnexpectedToken,
    UnexpectedCharacters,
    UnexpectedEof,
    DedentError,
    LimitExceeded,
}

pub struct DiagnosticToken {
    pub token_type: str,
    pub value: str,
}

pub struct ParseDiagnostic {
    pub kind: ParseErrorKind,
    pub message: str,
    pub span: Span,
    pub location: Location,
    pub has_location: bool,
    pub token: Option<DiagnosticToken>,
    pub expected: Vec<str>,
    pub allowed: Vec<str>,
    pub char: Option<str>,
    pub previous_tokens: Vec<DiagnosticToken>,
}
```

Helpers: `ParseErrorKind.name` maps to the oracle strings `UnexpectedToken`,
`UnexpectedCharacters`, `UnexpectedEOF`, `DedentError`, `LimitExceeded`;
`ParseDiagnostic.error_kind`, `is_lexical` (true for `UnexpectedCharacters` and
`DedentError`), `has_token`, `has_expected`, `has_allowed`, `previous_count`.

Diagnostic field/message rules (matching
`compat/src/gdtools_oracle/diagnostics.py` and the committed baseline):

- Record fields are `error_kind`, `message`, `line`, `column`, `offset`, then
  present values for `token`, `expected`, `char`, `allowed`, and
  `previous_tokens`. Native `ParseDiagnostic` keeps all fields always; the probe
  omits empty/absent optional fields (emitting `null` for missing
  line/column/offset when `has_location` is false).
- `token` is `{"type": <Lark terminal name>, "value": <source text>}`.
  `previous_tokens` are the same shape in preserved token-history order.
  `expected` and `allowed` are sorted deduplicated terminal-name lists;
  `sort_names` and `names_from_kinds` implement canonical ordering and
  `diagnostic.blood` maps token kinds to Lark-compatible terminal names
  (`NAME`, `NUMBER`, `LPAR`, `_NL`, `__ANON_0`, …), including the gdtoolkit
  anonymous terminals.
- `UnexpectedToken` message:
  `Unexpected token Token('<type>', '<value>') at line <line>, column <column>.`
  followed, when expected is non-empty, by
  ` Expected one of: <sorted names>.` and, when previous tokens are present, by
  ` Previous tokens: Token(...), ....` Python `repr` quoting/escaping is
  reproduced by `py_repr` (single/double quote selection, control escapes, raw
  non-ASCII). Missing location renders as `None`.
- `UnexpectedCharacters` message:
  `No terminal matches '<char>' in the current parser context, at line <line>, column <column>.`
  followed by ` Expected one of: <sorted allowed>.` when allowed is non-empty
  and ` Previous tokens: ...` when history is present.
- `UnexpectedEOF` message: `Unexpected end of input.` followed by
  ` Expected one of: <sorted expected>.` when present.
- `DedentError` uses the indentation failure message with no location fields
  (`has_location = false`, probe emits `line`/`column`/`offset` as `null`).
- Other failure kinds use a non-empty stripped message or the exception class
  name; the native parser emits structured records for the parser families
  above.
- `char` is the offending character when lexically applicable (for NUL bytes
  the native conversion matches the oracle `TYPE_HINT` unexpected-token record).
- Accepted inputs emit no diagnostics. The 487-file corpus expects 461 accepted
  and 26 rejected; the 12 declared edge inputs expect 5 accepted and 7 rejected.
- Strict diagnostic parity for the four residual review findings (GitHub issues
  #1–#4, F12–F15) is verified against exact pinned-oracle records in
  `compat/fixtures/parser/diagnostic_vectors.json` and the additive `.gd`
  fixtures under `compat/fixtures/parser/vectors/`, without changing the
  499-check baseline: explicit `StmtSuiteKind` context separates indented
  non-lambda suites from inline/lambda suites for semicolon expression and
  `return` keyword diagnostics; inline lambda empty-return failures defer to
  the oracle's failure token and expected set; `PatternAtomContext` carries
  comparison-operator (`allow_plus`) and attribute-dot (`allow_tilde`)
  dimensions so pattern expected sets match Lark's contextual-lexer states.
  `compat/.venv/bin/python -m unittest discover -s compat/tests -k parser`
  checks all seven exact diagnostic vectors.

## Recovery, error nodes, and synchronization

`parse_recover_with_options` runs the lexer and indentation pre-pass, then the
grammar parser in recovering mode. It always returns a lossless `ParseResult`
with `ok = true` only when no failure and no diagnostics occurred.

- Lexical failures: every lexer diagnostic is converted and emitted in order
  (unlike strict, which reports the first), up to `max_diagnostics`, and the
  tree is a trivial lossless `SourceFile(Error(all leaves))`.
- Indentation pre-pass failures: a `DedentError` is recorded and the same
  trivial `SourceFile(Error(all leaves))` tree is returned.
- Grammar failures: before parsing a recoverable statement/declaration unit, the
  parser saves a recovery point (node-stack depth, parent child mark, depth,
  inline-lambda state, token position). On failure it restores state, closes
  partially built nodes, wraps the failed children in an `Error` node, consumes
  a synchronized region, and guarantees forward progress by advancing at least
  one token when possible.
- Synchronization boundaries are newline, indent/dedent indentation blocks,
  semicolon, declaration starts (`@`, `class`, `class_name`, `const`, `enum`,
  `extends`, `func`, `signal`, `static`, `var`), statement starts (`@`,
  `break`, `breakpoint`, `const`, `continue`, `for`, `if`, `match`, `pass`,
  `return`, `var`, `while`), and source-line boundaries derived from token
  locations (so unbalanced brackets cannot suppress all later recovery). Line
  boundaries plus `can_restart_after` allow a declaration keyword after an
  invalid token, closing bracket, or semicolon to start a new unit.
- Recovery preserves all trivia and leaves, attaches recovered leaves to the
  open `Error` node, keeps good declarations parsed around failed ones, and
  returns ordered diagnostics. The first diagnostic matches strict parsing on
  malformed/lexical fixtures. `ParseResult.error_nodes` returns `Error` node ids
  in traversal order; `error_node_count` and `has_error_nodes` summarize them.
- Malformed/fuzz-like input (NUL, CRLF, invalid indentation, unterminated
  strings, Unicode identifiers/comments, deep nesting, unbalanced brackets,
  diagnostic floods) is deterministic and completes without traps or hangs.

## Safety limits

`ParseOptions` configures both modes:

- `max_nesting_depth` (default `1024`) limits recursive-descent depth. Exceeding
  it records `LimitExceeded` with message `Maximum nesting depth <N> exceeded.`
  at the current token (or end-of-input) location with `has_location = true`,
  then aborts the current parse unit so recovery can continue with later
  statements.
- `max_diagnostics` (default `100`) allows up to `max_diagnostics` ordinary
  diagnostics. When another diagnostic would be added, a single `LimitExceeded`
  marker with message
  `Maximum diagnostics <N> exceeded; further diagnostics truncated.` is appended
  and all further diagnostics are suppressed. With `max_diagnostics = 0` only
  the limit marker is emitted. The tree remains lossless and reconstructible.
- There is no fixed file-size cap; CST/trivia storage is proportional to source
  size and parsing is linear in input size.

## Dev-only probe and comparator workflow

`blood/packages/gdscriptprobe` is a non-product workspace member and dev-only
observation probe. It requires `std.sys.Env`, `std.sys.Stdio`, and
`std.sys.Fs`; it reads UTF-8 files passed on the command line and prints
deterministic JSON. Usage:

```sh
gdscriptprobe --batch <path>...
```

Output (one JSON object plus newline):

```json
{
  "schema_version": 1,
  "inputs": [
    {
      "path": "<input path>",
      "status": "ok",
      "diagnostic_count": 0,
      "roundtrip_ok": true,
      "lossless_ok": true,
      "error": null
    }
  ]
}
```

- For each input, `status` is `"ok"` when `parse_strict` succeeds and `"error"`
  otherwise. `diagnostic_count` is the strict diagnostic count.
  `roundtrip_ok` is `result.reconstruct(source) == source`; `lossless_ok` is
  `result.is_lossless(source)`.
- `error` is `null` when there is no diagnostic; otherwise it is the first
  strict diagnostic serialized with the schema above: `error_kind`, `message`,
  `line`/`column`/`offset` (or `null` when `has_location` is false), `token`,
  `expected` (non-empty only), `char` (when present), `allowed` (non-empty),
  and `previous_tokens` (for `UnexpectedToken`/`UnexpectedCharacters` when
  non-empty).
- Exit codes: `0` success, `1` file read/UTF-8/stdout failure, `2` usage error.

Comparator command (from the repo root, with the pinned oracle venv):

```sh
compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe
```

Behavior:

- Validates the probe path as an existing executable file (missing/non-file/
  non-executable fail with structured `native_binary_missing` /
  `native_binary_not_executable` errors rather than skipping).
- Loads and validates the committed parser baseline (`schema_version = 1`,
  summary counts, corpus paths against manifest, edge content SHA-256/size and
  status). Malformed/missing baseline is an error.
- Materializes the 12 declared edge inputs (preserving exact bytes, including
  NUL and CRLF) in a temporary directory, invokes the probe once with
  `--batch` and all 487 corpus paths plus 12 edge paths, using cwd
  `binary.parent`, environment `GD_TOOLS_NO_UPDATE_CHECK=1`, `NO_COLOR=1`,
  `PYTHONDONTWRITEBYTECODE=1`, and a 120-second timeout.
- Checks 499 observations (`487 corpus + 12 edges`): status; for accepted inputs
  `roundtrip_ok = true`, `lossless_ok = true`, and `error = null`; for rejected
  inputs exact equality of the diagnostic record against the baseline. The
  baseline expects 461 corpus ok / 26 error and 5 edge ok / 7 edge error.
- Prints deterministic JSON
  `{command: "compare-native-parser", status: "ok"|"mismatch", binary,
  checked, mismatches: [{id, surface, expected, actual}]}` and exits `0` only
  when there are zero mismatches; exits `1` on mismatch, probe failure, invalid
  output, missing baseline/manifest, or missing/invalid binary. Surface names
  include `observation`, `status`, `roundtrip_ok`, `lossless_ok`, and `error`.
- Comparator unit tests (`compat/tests/test_parser_compare.py`) cover a passing
  dummy probe (`checked`/zero mismatches), injected status/diagnostic/
  round-trip mismatches, probe crash/invalid output, and missing/non-executable
  binaries.

## Intentional divergences and limits

- **No semantic AST/binding.** The parser is lossless syntax only; it performs
  no semantic analysis, symbol binding, type checking, linter, formatter, or
  coverage planning.
- **Native CST node kinds.** `CstNodeKind` is native-defined and intentionally
  does not mirror Lark node names or tree shape. Diagnostic token/terminal
  names do use Lark-compatible terminal names because the strict oracle record
  schema requires them.
- **Native diagnostic extensions.** Recovery-only behavior (`parse_recover`,
  multiple ordered diagnostics, explicit `Error` nodes) and safety limits
  (`LimitExceeded` depth and diagnostic-cap markers, diagnostic truncation) are
  native-defined extensions. Strict acceptance and strict diagnostic records for
  invalid oracle inputs match the baseline.
- **Strict first-failure scope.** `parse_strict` reports only the first strict
  diagnostic (matching Lark's exception behavior); strict on lex/indent failure
  returns a trivial lossless tree, while grammar failure salvages a partial
  lossless tree. Recovery is the multi-error mode.
- **Probe is dev-only.** `gdscriptprobe` is a non-product workspace package
  used only by the compat comparator/CI; it is not a `gdtools` CLI command and
  is not shipped as product behavior.
- **No Python/`compat` in product.** `blood/packages/gdscript` and the probe
  depend only on Blood std and workspace packages; there is no Python, FFI,
  sidecar, network, or `compat/` dependency in parser product code or the
  `gdtools` binary. `compat/` and Python remain development/CI-only.
- **Linux authoritative; Windows deferred.** Linux is the verified
  authoritative platform. Code uses portable primitives, but Windows runtime
  validation is deferred to roadmap item RM-18.
- **Unchanged upstream.** `gd-tools/` remains a read-only reference snapshot
  and committed corpus/goldens are not modified by parser implementation work.
- **No fixed file-size cap and no trap fallbacks.** Limits are configurable
  nesting/diagnostic bounds only; arbitrary valid UTF-8 input (NUL, CRLF,
  unterminated constructs, deep nesting) must return deterministically without
  traps or hangs.

## Development and verification workflow

From `blood/`:

```bash
blood check
blood lint
blood test
blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe
blood build gdtools.main -o .blood/bin/gdtools
.blood/bin/gdtools --smoke
```

From the repository root:

```bash
compat/.venv/bin/python -m gdtools_oracle verify
compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe
compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m unittest discover -s compat/tests
compat/.venv/bin/python -m unittest discover -s compat/tests -k parser
```

CI `.github/workflows/ci.yml` keeps the `linux` Blood job Python-free (`blood
check`, `blood test`, `gdtools` build, `--smoke`) and runs native parser parity
in the Linux `contract` job with pinned Blood 0.0.23 and Python 3.11: bootstrap
the pinned oracle, fetch pinned Blood packages, build `gdscriptprobe.main`, run
`manifest --check`, `verify`, `compare-native-parser`, and the oracle unit
tests. `gd-tools/` must remain unchanged
(`git diff --exit-code main -- gd-tools`).
