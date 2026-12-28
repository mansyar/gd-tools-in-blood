# Native GDScript formatter

`gdtoolkit.formatter` is a pure-Blood formatter for Godot GDScript. It is the
native counterpart of the pinned upstream `gdtoolkit.formatter` Python baseline
and powers `gdtools format`. No Python runtime, sidecar, or external formatter
binary is involved.

## Engine API

`blood/packages/gdtoolkit/formatter.blood` exposes:

| Symbol | Signature / shape |
| --- | --- |
| `format_code` | `(gdscript_code: str, max_line_length: u64, spaces_for_indent: Option<u64>, parse_tree: Option<gdscript.Cst>, comment_parse_tree: Option<gdscript.Cst>) -> FormatResult` |
| `format_code_default` | `(gdscript_code: str) -> FormatResult` — `max_line_length = 100`, `.None` indent (tabs, 4-column width), `.None` CSTs |
| `FormatResult` | `.Ok { code }` or `.SyntaxError { error }`, where `error` is a pinned `SyntaxErrorInfo` |

`spaces_for_indent` is an API-only option: `.None` uses tabs, `.Some(n)` uses
`n` spaces. There is no CLI flag or `gd-tools.toml` key for indentation.

`blood/packages/gdtoolkit/formatter_safety.blood` exposes:

| Symbol | Signature / shape |
| --- | --- |
| `check_formatting_safety` | `(given_code, formatted_code, max_line_length, spaces_for_indent, parse_tree, formatted_parse_tree, comment_parse_tree, formatted_comment_parse_tree) -> FormatSafetyResult` |
| `check_formatting_safety_default` | `(given_code, formatted_code) -> FormatSafetyResult` |
| `FormatSafetyResult` | `.Ok`, `.CommentPersistenceViolation { missing_comment }`, `.TreeInvariantViolation { diff }`, `.FormattingStabilityViolation { diff }`, `.SyntaxError { error }` |

When `given_code == formatted_code`, the safety check returns `.Ok` immediately.
Otherwise the formatted source is parsed strictly (`SyntaxError` on failure),
then the three safety gates run in pinned order:

1. **Comment persistence** — all comments from the source must survive.
2. **Tree invariant** — the CST of the formatted output must match the expected
   structure.
3. **Formatting stability** — formatting the formatted output must be a fixed
   point.

`# gdformat: off` / `# gdformat: on` marker lines (tolerating whitespace around
`gdformat` and the colon) preserve the enclosed lines verbatim while the
surrounding code is formatted. Unclosed `off` regions extend to end of file.

## Configuration and CLI

`gdtools format [PATHS]...` reads `[format]` from `gd-tools.toml`:

| Key | Default | Meaning |
| --- | --- | --- |
| `format.exclude` | `["addons", ".godot", ".gd-tools", ".git"]` | Directory names skipped during discovery |
| `format.max_line_length` | `100` | Line wrap column passed to `format_code` |
| `format.jobs` | `None` | Optional integer `>= 1`; sets the worker count when `-j/--jobs` is omitted (default capped at 8) |
| `format.cache` | `true` | Boolean; enables the persistent format cache in `.gd-tools/cache/format` |

Command-local options:

| Option | Meaning |
| --- | --- |
| `--check` | Check only; never write. Exit 1 when files need formatting or were skipped. Conflicts with `--diff`. |
| `--diff` | Print unified diffs; never write. Exit 1 when files were skipped. Conflicts with `--check`. |
| `-j, --jobs INTEGER RANGE [x>=1]` | Integer `>= 1`; overrides `format.jobs` (default capped at 8; an explicit value may dispatch up to the uncached file count). |
| `--no-cache` | Disable reading and writing the persistent format cache for this invocation. |
| `--help` | Print command-local usage. |

Default mode formats files in place (UTF-8, LF line endings; CRLF and CR in
inputs are normalized to LF). With no `PATHS`, discovery starts at the project
root when it is known, otherwise at the current directory, using
`format.exclude`. Discovery uses the same GDScript file discovery rules as the
linter.

For each file, a syntax error or a safety-check violation produces a warning on
stderr (`Warning: Skipping <path>: <message>`) and increments `files_skipped`.
Unreadable files and invalid UTF-8 are likewise skipped with a pinned warning.
`--check` skips changed files without safety checks or writes and counts them in
`files_needing_format` and `files_needing_format_paths`; `--diff` runs the safety
checks and emits `--- <path>` / `+++ <path>` unified diffs (3 lines of context)
without writing files. Human diff output renders tabs as three spaces; the
`data.diffs` JSON field preserves raw tabs.

If no `.gd` files are found, `No .gd files found.` is written to stdout in
human mode. Under root `--json`, it is written to stderr and included in
envelope `warnings`. The root `-q` / `--quiet` flag suppresses this message
and the envelope warning (skip warnings for individual files are still written
to stderr).

### Data payload and exit codes

Root `--json` produces a `CommandOk` envelope with `data` keys in this exact
order:

```
files_checked, files_formatted, files_needing_format,
files_needing_format_paths, files_skipped, diffs, check, diff
```

`--check` and `--diff` together exit 2 with `Error: --check and --diff are
mutually exclusive` on stderr (and a `CommandError` envelope in JSON mode,
message `Command 'format' exited with status 2.`). Invalid `--jobs` values exit
2 with `BadParameter` validation text. Invalid TOML or invalid configuration
exits 2 with `Error: Invalid TOML in <file>: <detail>` or `Error: Invalid
configuration in <file>: <detail>` (a `ConfigError` envelope in JSON mode).

`gdtools format` exits 1 when any file was skipped, or under `--check` when any
file needs formatting; otherwise it exits 0. See [docs/cli-contract.md](cli-contract.md)
for root flags, envelope fields, and the full exit-code table.

## Dev probe and parity comparison

`formatprobe` is a dev-only batch probe, not a product binary:

```
cd blood && blood build formatprobe.main -o .blood/bin/formatprobe
compat/.venv/bin/python -m gdtools_oracle compare-native-formatter \
  --probe blood/.blood/bin/formatprobe \
  --binary blood/.blood/bin/gdtools
```

`formatprobe --batch <path>...` emits compact JSON
`{"schema_version":1,"inputs":[{"path","status","code","error"}]}` by calling
`gdtoolkit.format_code_default`. It exits 0 on success, 1 on read/UTF-8/write
failure, and 2 on usage error (`usage: formatprobe --batch <path>...`).

`compare-native-formatter` validates
`compat/goldens/formatter/baseline.json` and the manifest corpus, invokes the
probe once over the corpus, compares every observation to the pinned baseline
(exact UTF-8 formatted text or canonical structured error), then runs
`gdtools format`, `gdtools format --check`, and `gdtools format --diff` in both
human and `--json` modes over materialized runner fixtures. It compares exit
codes, normalized stderr, JSON `data` fields, resulting file bytes, and
no-write behavior. See [compat/README.md](../compat/README.md) for normalization
and error codes.

Current parity evidence (Phase 4): 460/460 exact UTF-8 formatted outputs, 27/27
canonical structured errors (26 `UnexpectedToken` plus 1 pinned `IndexError` on
`empty_func.gd`), 487/487 corpus observations, 3/3 runner goldens, and
`compare-native-formatter` `checked: 490, mismatches: []`.

## Intentional divergences and follow-up debt

- **Schema-1 JSON cache store and deterministic workers.** A persistent
  formatter cache lives under `.gd-tools/cache/format/` with schema-1 JSON
  entries named `<sha256(canonical_key)>.json` plus `.lock` sidecars. Each
  entry binds the canonical resolved path, a config/tool-version identity
  (schema version, tool version, `gdtoolkit` version, `"format"` tool tag,
  `max_line_length`), `mtime_ns`, `size`, `sha256`, and a `clean: true` verdict.
  A matching `(mtime_ns, size)` is a fast hit that avoids reading source; a
  mismatch falls back to comparing the file's SHA-256 digest and refreshes the
  stored stat/digest when content matches. Corrupt, locked, or read-only
  cache stores fail open by formatting normally. `--no-cache` and
  `format.cache = false` disable cache reads and writes; `clean --cache` /
  `clean --all` remove `.gd-tools/cache` along with `.gd-tools/native`.
  Bounded parallel dispatch activates only when `jobs > 1` (from `-j/--jobs`
  or `format.jobs`, defaulting to at most 8) and the uncached set has at least 4 files and
  at least 32768 bytes; dispatch uses deterministic bounded fibers with
  serialized parser calls. The upstream SQLite store and completion-ordered
  process-pool results are not byte-identical, while cache semantics and
  deterministic ordering match.
- **Structured config errors.** Invalid TOML/configuration produces clean
  `ConfigError` envelopes and `Error: Invalid TOML in ...` /
  `Error: Invalid configuration in ...` messages without reproducing Python's
  `tomllib` parser detail.
- **No standalone `gdformat` binary.** Only `gdtools format` ships; the
  `formatprobe` binary is dev-only.
- **No indent CLI/config surface.** `spaces_for_indent` exists only in the
  `gdtoolkit.formatter` API.
- **Human presentation differences.** ANSI styling, human-mode usage/help
  blocks, root `--json` help command lists, Python startup addon warnings, and
  cache-file creation may differ from the upstream Python CLI. JSON envelopes,
  error codes, error messages, `data` payloads, and runner observations match.

## Verification

```
cd blood && blood check && blood lint && blood test
cd blood && blood build formatprobe.main -o .blood/bin/formatprobe
cd blood && blood build gdtools.main -o .blood/bin/gdtools
cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests
compat/.venv/bin/python -m gdtools_oracle verify
compat/.venv/bin/python -m gdtools_oracle manifest --check
compat/.venv/bin/python -m gdtools_oracle compare-native-formatter \
  --probe blood/.blood/bin/formatprobe \
  --binary blood/.blood/bin/gdtools
```
