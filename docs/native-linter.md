# Native Linter (`gdtoolkit` and `gdtools lint`)

This document is the authoritative reference for the native pure-Blood GDScript
linter implemented by `blood/packages/gdtoolkit` and exposed by the
`blood/packages/gdtools` `lint` command. It covers the engine API, `gdlintrc`
configuration, rules and directives, CLI options, report formats, envelopes,
exit codes, errors, the compatibility comparator, and the intentional
divergences from the pinned Python `gd-tools` snapshot and `gdtoolkit==4.8.0`
oracle.

The shared CLI contract (root flags, project-root resolution, `gd-tools.toml`
config model, JSON envelope v1, exit-code table, and `.gd` discovery rules) is
in [`cli-contract.md`](cli-contract.md). The compatibility oracle harness and
baseline provenance are described in [`../compat/README.md`](../compat/README.md).
The product ships no Python runtime, `compat/` dependency, or standalone
`gdlint` executable; `compat/` and `lintprobe` are development/CI-only.

## Engine API (`gdtoolkit`)

The linter is a pure-Blood package (`namespace gdtoolkit`) built on the native
lossless parser (`gdscript`) and the locked pure-Blood `yaml` package. It makes
no network, process, or filesystem calls; callers pass source text and a
configuration value.

Primary entries:

| Entry | Signature | Behavior |
| --- | --- | --- |
| `lint_code` | `(source: str, config: LintConfig) -> LintResult` | Parse `source` strictly, evaluate active rule families in pinned order, apply inline directives, and return ordered issues or a structured syntax error. |
| `lint_code_default` | `(source: str) -> LintResult` | `lint_code` with `default_config()`. |
| `lint_code_with_config_text` | `(source: str, config_text: Option<str>) -> LintResult` | Load YAML config text (or defaults for `.None`) and lint; configuration failures return `LintResult.ConfigError`. |
| `lint_source` | `(source: str, config: LintConfig) -> LintResult` | Alias of `lint_code`. |
| `default_config` | `() -> LintConfig` | Return the pinned `gdtoolkit` default configuration. |
| `load_config_text` | `(text: str) -> ConfigResult` | Safely parse a gdlint YAML mapping into `LintConfig`, or return a structured `ConfigError`. |
| `config_is_disabled` | `(config: LintConfig, rule: str) -> bool` | True when `rule` is listed in `config.disable`. |

Result types:

- `LintResult`: `Ok { issues: Vec<Issue> }`, `SyntaxError { error: SyntaxErrorInfo }`,
  or `ConfigError { error: ConfigError }`.
- `Issue`: `rule`, `severity`, `message`, `line`, `column`. Rule findings always
  have severity `"error"` (gdlint has no warning severity).
- `SyntaxErrorInfo`: `error_kind`, `message`, `line`/`column`/`offset`
  (`Option<u64>`), `token` (`Option<SyntaxTokenInfo>` with `token_type` and
  `value`), `expected`, `allowed`, `char` (`Option<str>`), and
  `previous_tokens` (`Vec<SyntaxTokenInfo>`). Fields absent from the pinned
  parser diagnostic are `None`.
- `ConfigError { kind, message }` with `ConfigErrorKind` values `YamlSyntax`,
  `NonMapping`, `InvalidType`, `InvalidValue`, and `InvalidRegex`.
- `ConfigResult`: `Ok { config }` or `Err { error }`.

The parser runs in strict mode: the first strict diagnostic becomes the
`LintResult.SyntaxError`; no lint rules run for an unparseable input.

## Rules and ordering

Active rule families are evaluated in this exact order, and findings within a
family keep the pinned traversal order. All findings have severity `"error"`.

1. **Design** — `max-public-methods` (default 20 public methods per class/global
   scope; names starting with `_` are private), `max-returns` (default 6 return
   statements per function), `function-arguments-number` (default 10
   arguments).
2. **Format** — `max-line-length` (default 100 characters after tab expansion
   using `tab-characters`), `max-file-lines` (default 1000),
   `trailing-whitespace`, `mixed-tabs-and-spaces` (ignored inside multiline
   strings).
3. **Naming** — `function-name`, `sub-class-name`, `class-name`,
   `signal-name`, `enum-name`, `enum-element-name`, `loop-variable-name`,
   `function-argument-name`, `function-variable-name`,
   `function-preload-variable-name`, `constant-name`, `load-constant-name`,
   `class-variable-name`, `class-load-variable-name`.
4. **Class definition order** — `class-definitions-order` using
   `class-definitions-order`'s section sequence.
5. **Basic** — `unnecessary-pass`, `expression-not-assigned`,
   `duplicated-load`, `unused-argument`, `unused-variable`,
   `comparison-with-itself`. Names beginning with `_` are treated as hidden by
   the unused-argument and unused-variable checks.
6. **If/return** — `no-elif-return`, `no-else-return`.

Any rule can be disabled by adding its rule id to `disable` in gdlint config.
Boolean-style config toggles (`duplicated-load`, `unnecessary-pass`, etc.) are
accepted and validated as `bool` or `null` for configuration parity; upstream
and native rule disabling is controlled by the `disable` list.

Naming rules use a pure-Blood regular-expression engine that matches over
Unicode code points (UTF-8 input is decoded by code point, not by byte) and
evaluates full-string matches, mirroring Python `re.fullmatch` for the supported
surface. Supported syntax:

- Literals, escaped punctuation, `.` (excludes `\n` unless dotall), and
  character classes including ranges, negation, and non-ASCII code points.
- `\w`/`\W`, `\d`/`\D`, `\s`/`\S`: Unicode word characters (alphanumeric or
  `_`), Unicode decimal digits (the Unicode 14 `str.isdecimal()` ranges), and
  Unicode whitespace, respectively; `(?a)` narrows these classes to ASCII.
- Boundaries and anchors: `\b`/`\B`, `\A`, `\Z`, `^`, `$` (multiline-aware where
  applicable), and escapes `\n`, `\r`, `\t`, `\f`, `\v`, `\a`, `\xHH`,
  `\uHHHH`, `\UHHHHHHHH`.
- Capturing `(...)` and non-capturing `(?:...)` groups, alternation, greedy or
  lazy repetition (`*`, `+`, `?`, `{n}`, `{n,}`, `{n,m}` with optional `?`), and
  inline flags: global `(?imsau)` at the start of the pattern and scoped
  `(?imsau-ims:...)`. `a` (ASCII) and `u` (Unicode) cannot be combined, `a`/`u`
  cannot be turned off, and repeated same flags are allowed; scoped flags
  restore after `)`. Ignore-case uses simple case folding via
  `lower_char`/`upper_char`.

Unsupported Python constructs are rejected as invalid regex configuration rather
than treated as literals: lookarounds, named groups/backreferences, digit/octal
escapes, comments/verbose (`x`), locale (`L`), conditionals, atomic/possessive
forms, and malformed classes, ranges, groups, repetitions, or escapes. Invalid
patterns (including unsupported constructs) fail config loading with
`ConfigErrorKind.InvalidRegex`. Python's full Unicode simple/full case-folding
special cases and locale-specific behavior are not reproduced.

## Configuration (`gdlintrc`)

`gdtoolkit.load_config_text` parses a single YAML mapping and merges it over
`default_config()`. Unknown keys are ignored. Malformed YAML, a non-mapping
root, wrong types for known keys, an empty `class-definitions-order`, or an
invalid naming regular expression return a structured `ConfigError` rather than
a traceback.

Supported keys and defaults:

| Key | Default | Notes |
| --- | --- | --- |
| `disable` | `[]` | List of rule ids to suppress. |
| `function-name`, `sub-class-name`, `class-name`, `signal-name`, `class-variable-name`, `class-load-variable-name`, `function-variable-name`, `function-preload-variable-name`, `function-argument-name`, `loop-variable-name`, `enum-name`, `enum-element-name`, `constant-name`, `load-constant-name` | Pinned gdtoolkit regexes | String regex, validated on load. |
| `duplicated-load`, `expression-not-assigned`, `unnecessary-pass`, `unused-argument`, `unused-variable`, `comparison-with-itself`, `trailing-whitespace`, `mixed-tabs-and-spaces`, `no-elif-return`, `no-else-return` | `null` | Boolean or `null`. |
| `class-definitions-order` | `["tools", "classnames", "extends", "docstrings", "signals", "enums", "consts", "staticvars", "exports", "pubvars", "prvvars", "onreadypubvars", "onreadyprvvars", "others"]` | Non-empty list of section names. |
| `max-returns` | `6` | Non-negative integer. |
| `max-public-methods` | `20` | Non-negative integer. |
| `function-arguments-number` | `10` | Non-negative integer. |
| `max-file-lines` | `1000` | Non-negative integer. |
| `max-line-length` | `100` | Non-negative integer. |
| `tab-characters` | `1` | Non-negative integer; expansion width for line length. |
| `excluded_directories` | `[".git"]` | List of strings, or a YAML set/mapping whose keys are strings with null values (the format `gd-tools init` generates). |

### `gdlintrc` resolution

`gdtools lint` resolves gdlint configuration in this precedence order:

1. **Explicit `--lint-config PATH`** — relative to the current working
   directory. A missing path, directory, unreadable file, invalid UTF-8, or
   invalid YAML/config is a structured CLI error (exit 2).
2. **Project-root rc** — when a project root is known (`project.godot` found
   from cwd or supplied by `--project`, with a valid `gd-tools.toml`), look for
   `gdlintrc` and then `.gdlintrc` directly in the project root. Discovery is
   bounded at the project root and does not search parent directories. An
   unreadable or invalid rc is a structured config error (exit 2).
3. **CWD walk-up** — outside a project (no project root found), walk upward
   from the resolved current directory, checking `gdlintrc` then `.gdlintrc` in
   each directory, stopping at the first match or filesystem root. An
   unreadable or invalid found rc is a structured config error (exit 2).
4. **Defaults** — `gdtoolkit.default_config()` when no rc is found.

`gd-tools.toml` is loaded separately through the shared project/config
contract. Invalid TOML or invalid configuration fails the command with exit 2
before linting.

## Directives

Inline comments can suppress findings. Directives are recognized in comments
using `# gdlint: <keyword>=<rule[,rule...]>`; surrounding whitespace around
`#`, `gdlint:` and `=` is ignored, and comma-separated rule ids are trimmed.

- `ignore=<rules>` suppresses the named rules on the directive's line and the
  following line.
- `disable=<rules>` starts suppression on the directive's line when the `#`
  begins the line (a comment-only line), or on the next line when the directive
  follows code on the same line (an inline comment). Suppression continues
  through the end of the file.
- `enable=<rules>` ends a matching `disable` range at the directive's line (the
  first matching `enable` at or after the `disable` start). Without a matching
  `enable`, the range extends to EOF.

Directive filtering runs after all rule families have produced ordered issues.

## CLI (`gdtools lint`)

```text
Usage: cli lint [OPTIONS] [PATHS]...

  Lint GDScript files.

Options:
  --report-format [text|json|github-actions|sarif]
                                  Output format for lint results.
  --fix                           Accepted for compatibility; gdlint is
                                  read-only.
  --lint-config PATH              Path to a gdlint configuration file.
  -j, --jobs INTEGER              Worker count (at least 1; default capped at 8;
                                  overrides lint.jobs).
  --no-cache                      Disable the lint result cache.
  --help                          Show this message and exit.
```

Root flags (`-v/--verbose`, `-q/--quiet`, `-p/--project DIRECTORY`, `--json`,
`--help`) apply before the `lint` subcommand exactly as documented in
[`cli-contract.md`](cli-contract.md). `--` ends option parsing at the leaf
level; after it, tokens (including `--fix`) are treated as paths. Long options
accept `=`; `-j` accepts attached values (`-j2`). `-h` is not accepted.

Option behavior:

- `--report-format` defaults to `text`; any other value than the four listed
  above is a `BadParameter` usage error (exit 2).
- `--fix` is accepted for compatibility. It emits
  `Warning: gdlint is read-only; --fix has no effect.` to stderr, modifies no
  files, and still lints normally.
- `--lint-config PATH` selects the explicit config described above. Missing
  values are `BadOptionUsage` (exit 2).
- `-j/--jobs INTEGER` must be an integer `>= 1`; otherwise `BadParameter`
  (exit 2). It overrides `lint.jobs` from `gd-tools.toml` (whose default is
  capped at 8; an explicit `-j/--jobs` value may dispatch up to the uncached
  file count). Bounded parallel dispatch activates only when `jobs > 1` and the
  uncached set has at least 4 files and at least 32768 bytes; otherwise files
  are processed serially. Dispatch uses deterministic bounded fibers with
  serialized parser calls, so result ordering is deterministic discovery order
  rather than the upstream process pool's completion order.
- `--no-cache` disables reading and writing the persistent lint cache for this
  invocation; `lint.cache = false` in `gd-tools.toml` disables it by default.
  `--fix` also bypasses the cache because gdlint is read-only.
- The persistent lint cache lives under `.gd-tools/cache/lint/` with schema-1
  JSON entries named `<sha256(canonical_key)>.json` plus `.lock` sidecars. Each
  entry binds the canonical resolved path, a config/tool-version identity
  (schema version, tool version, `gdtoolkit` version, lint mode, config hash
  including `max_line_length` and the enabled/disabled rule set), `mtime_ns`,
  `size`, `sha256`, and the cached issues. A matching `(mtime_ns, size)` is a
  fast hit that avoids reading source; a mismatch falls back to comparing the
  file's SHA-256 digest, refreshing the stored stat/digest/payload when the
  content still matches. Corrupt, locked, or read-only cache stores fail open
  by linting normally. `clean --cache` / `clean --all` remove
  `.gd-tools/cache` along with `.gd-tools/native`.
- Unknown options fail as `NoSuchOption` (exit 2). `--help` prints the block
  above and exits 0.

No lint-specific environment variables are read. `GD_TOOLS_NO_UPDATE_CHECK=1`
is effectively always true because the native CLI performs no network update
checks; `COLUMNS`, `NO_COLOR`, and `PYTHONDONTWRITEBYTECODE` are used only by
the development comparator and tests to pin deterministic non-TTY capture.

### Inputs and discovery

- With no `PATHS`, the effective root is the resolved project root, or `.` when
  outside a project.
- Explicit `PATHS` override that default. Files and directories may be mixed;
  directories recurse for `.gd` files (ASCII case-insensitive suffix).
- Discovery applies `lint.exclude` from `gd-tools.toml` (default
  `["addons", ".godot", ".gd-tools", ".git"]`) using the shared discovery
  contract, deduplicates exact path strings, and keeps deterministic
  first-seen/sorted traversal order. Relative paths are resolved against the
  current working directory for reading.
- Each discovered file is linted in deterministic discovery order; cache hits
  reuse stored issues, while uncached or invalidated files are read and linted
  (serially or through bounded deterministic fibers when the worker gate is
  met). Unreadable files and invalid UTF-8 files are skipped with a warning on stderr
  and are not counted in `files_checked`; exit semantics are unchanged. The
  warning line is `Warning: Skipping <display_path>: <detail>\n`, where
  `<display_path>` is the path as discovered and `<detail>` reproduces Python's
  error text:
  - filesystem errors use Python `OSError` form
    `[Errno N] strerror: '<display_path>'`, where `<display_path>` uses Python
    `repr` quoting and escaping (backslash/quote escapes, `\n`/`\r`/`\t`, and
    `\xNN`/`\uNNNN`/`\UNNNNNNNN` for non-printable code points including
    control, separator, format, and private-use ranges; ASCII space stays
    unescaped). For example `[Errno 2] No such file or directory: '...'`,
    `[Errno 21] Is a directory: '...'`, `[Errno 20] Not a directory: '...'`, or
    `[Errno 13] Permission denied: '...'`; mapped Blood I/O kinds use their
    standard OS errno/strerror, with a deterministic fallback for unmapped
    codes;
  - invalid UTF-8 uses strict Python decode-error form:
    `'utf-8' codec can't decode byte 0xNN in position N: invalid start byte`,
    `... bytes in position A-B: invalid continuation byte`, or
    `... bytes in position A-B: unexpected end of data` for truncated
    sequences, matching Python's byte position spans.
- Skip warnings are always written to stderr (one per line), including when root
  `--json` is active; the envelope's `warnings` array remains the lint result's
  warning list (`[]`, since gdlint findings are always errors).
- A strict parser failure becomes a lint issue with rule `SYNTAX_ERROR`,
  severity `error`, the parser message, and the parser line/column (or `0` when
  the diagnostic has no location).
- The runner result has `files_checked`, `errors` (all lint issues), and
  `warnings` (`[]`; gdlint findings are always errors). Issue ordering preserves
  discovery order and each file's engine issue order.

### Exit codes

| Exit | Meaning |
| --- | --- |
| `0` | Lint completed with no errors, including when no `.gd` files were found. |
| `1` | Lint completed with at least one error issue. |
| `2` | Usage, configuration, project/config load, explicit-path resolution, or discovery failure (including invalid `--report-format`/`--jobs`, missing option values, unknown options, bad project/config, and gdlintrc read/YAML/schema errors). |

### Report formats

Without root `--json`, the selected report is written to stdout and warnings or
diagnostics are written to stderr. Non-TTY bytes are strict and pinned to the
committed baseline; exact differences are:

- **`text`** (default) — if no files were checked, `No GDScript files found.\n`;
  if there are no issues, `[OK] No lint issues found.\n`; otherwise findings
  sorted stably by `(file, line, column)` as
  `<file>:<line>:<column>: <rule>: <message>  [ERROR]\n` (`[WARN]` for warning
  severity), followed by a blank line and
  `<errors> errors, <warnings> warnings, <files_checked> files checked\n`.
- **`json`** — pretty 2-space JSON with key order
  `files_checked, errors, warnings`; each issue has key order
  `file, line, column, rule, message, severity`; `errors` preserves runner order
  (not sorted); issue strings use ASCII escaping (`\uXXXX` for non-ASCII); stdout
  has a trailing newline.
- **`sarif`** — SARIF 2.1.0 pretty 2-space JSON with the pinned schema/version,
  tool driver (`name: "gd-tools"`, `version: "1.0.0"`), sorted unique rule
  descriptors by rule id (alphabetical) with `defaultConfiguration.level:
  "error"`, and results sorted stably by `(file, line, column)`. Each result
  has `level`, `message.text`, optional `ruleId`, and a location when the URI
  is non-empty. URIs normalize `\` to `/`, strip a leading `res://`, and strip
  leading `./` segments; regions include `startLine`/`startColumn` only when
  `>= 1`. stdout has a trailing newline.
- **`github-actions`** — findings sorted stably by `(file, line, column)` as
  `::error file=<path>,line=<line>,col=<column>,title=<rule>::<message>\n`
  (`::warning` for warning severity), with `\` normalized to `/` in paths,
  workflow-command property escaping (`%25`, `%0D`, `%0A`, `%2C`, `%3A`), and
  message escaping (`%25`, `%0D`, `%0A`). Clean runs emit empty output.

### Root `--json` envelope

With root `--json` (before `lint`), stdout contains exactly one shared v1
envelope and the selected report rendering is routed to stderr instead (JSON
and SARIF include their newline; GitHub Actions writes only when non-empty;
text writes the full renderer output):

- Without errors: exit `0`, `command: "lint"`, `ok: true`, `errors: []`.
- With errors: exit `1`, `command: "lint"`, `ok: false`, and one `errors` entry
  `{"code": "CommandError", "message": "Command 'lint' exited with status 1.",
  "hint": null}`.
- Usage/config failure: exit `2` with the relevant envelope error (`ConfigError`,
  `BadParameter`, `BadOptionUsage`, `NoSuchOption`, etc.) on stdout when root
  `--json` was recognized; the human `Error: ...` stays on stderr.
- `warnings` is `[]` (skipped-file warnings are stderr lines, not envelope
  entries). `data` is `{}` for failure envelopes; on a lint run its
  key order is `files_checked, error_count, warning_count, errors, warnings`,
  with each issue keyed `file, line, column, rule, message, severity`.
  `error_count = errors.len()`, `warning_count = warnings.len()`.

The envelope serialization (compact separators `", "` / `": "`, one line,
trailing newline, fixed key order) is shared with the rest of the CLI and
described in [`cli-contract.md`](cli-contract.md).

## Native probe and comparator

`lintprobe` (`blood/packages/lintprobe`) is a dev-only pure-Blood workspace
member. It exposes `gdtoolkit.lint_code` over a materialized config and input
files:

```sh
cd blood
blood build lintprobe.main -o .blood/bin/lintprobe
blood build gdtools.main -o .blood/bin/gdtools
cd ..
compat/.venv/bin/python -m gdtools_oracle compare-native-linter \
  --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools
```

`lintprobe --batch <config.yaml> <path>...` loads the YAML config through
`gdtoolkit.load_config_text` and emits compact JSON
`{"schema_version": 1, "inputs": [{"path", "status", "issues", ...}]}` with
`status` `ok`, `syntax_error`, or `config_error`. Syntax-error fields follow
baseline omission rules with canonically sorted `expected`/`allowed` sets. The
probe exits `0` on success, `1` on read/UTF-8/config failure, and `2` on usage
error.

`compare-native-linter` validates the committed
`compat/goldens/linter/baseline.json` and corpus manifest, materializes configs
and edge inputs, and checks:

- **986 direct observations** — 487 corpus files plus 6 declared edge inputs
  (`clean`, `function_name_issue`, `unused_variable_issue`, `long_line_issue`,
  `configured_thresholds`, `syntax_error_dedent`), each evaluated under two
  configurations: pinned defaults and a configured mapping (`disable` of
  `function-name`, `unused-variable`, `trailing-whitespace`;
  `max-line-length: 80`, `max-file-lines: 200`,
  `function-arguments-number: 5`, `max-returns: 3`). Status, exact ordered
  issue fields/messages/locations/severity, and canonicalized structured syntax
  errors are compared strictly.
- **8 runner comparisons** — 3 materialized fixtures (`clean.gd`,
  `lint_issues.gd`, `invalid_indent.gd`) across all four report formats
  (`text`, `json`, `sarif`, `github-actions`) both directly and with root
  `--json`, comparing exit code, normalized
  stdout/stderr bytes, JSON result counts/issues, envelope contents, and key
  order.

It reports deterministic
`{command: "compare-native-linter", status: "ok"|"mismatch", probe, binary,
checked, mismatches}` (`checked: 994` when complete) and exits `0` only with
zero mismatches. Child invocations run with cwd at the binary/working fixture
and sanitized environment `GD_TOOLS_NO_UPDATE_CHECK=1`, `COLUMNS=10000`,
`NO_COLOR=1`, `PYTHONDONTWRITEBYTECODE=1`, with a 120-second per-invocation
timeout. Temporary paths and checkout roots are normalized to `<TEMP_DIR>`;
everything else, including JSON key order, is compared strictly. Structured
failure codes include `native_binary_missing`, `native_binary_not_executable`,
`linter_baseline_missing`, `linter_baseline_invalid`,
`native_linter_probe_failed`, `native_linter_probe_invalid`,
`native_linter_cli_failed`, and `native_linter_cli_invalid`.

Comparator unit tests in `compat/tests/test_linter_compare.py` (8 tests) cover a
passing dummy probe/CLI, injected status/issue/error/missing-observation
mismatches, runner stdout/stderr/exit/envelope/key-order mismatches, structured
child failures, missing/non-executable binaries, missing baseline, CLI help,
and canonical error/normalization behavior. The CI `contract` job builds
`lintprobe.main` and `gdtools.main` and runs `compare-native-linter` alongside
`compare-native-parser`; the Python-free `linux` job builds and tests the
product binary without Python or `compat/`.

The oracle baseline is derived from the MIT-licensed upstream `gdtoolkit`
4.8.0 oracle (`79bd258d3c048e842403088708f82365e8fefd8f`) and the read-only
`gd-tools` snapshot (`1d8cbac3a9b11d8de90f8b698a460575f3c0800d`); see
`compat/README.md` and `compat/NOTICE` for provenance and licensing. This
project is an independent compatibility implementation and is not affiliated
with or endorsed by the upstream projects.

## Intentional divergences and limits

- **Structured config errors (exit 2).** Malformed YAML, a non-mapping root,
  invalid known-field types/values/regexes, and missing/directory/unreadable
  explicit `--lint-config` paths produce structured CLI/config errors and
  exit 2 instead of bare Python exceptions/tracebacks. The pinned oracle's
  error text is not reproduced where it would be a traceback.
- **Interactive ANSI styling is not byte-matched.** Colored/terminal Rich
  rendering depends on terminal detection and styling and is not reproduced;
  the pinned non-TTY bytes for `text`, `json`, `sarif`, and `github-actions`
  are strict, as are root `--json` envelopes.
- **Schema-1 JSON cache store and deterministic workers.** The upstream cache
  is a SQLite WAL database and its process pool emits completion-ordered
  results; native uses schema-1 JSON entries plus `.lock` sidecars under
  `.gd-tools/cache/lint/` and deterministic bounded fibers with serialized
  parser calls. Cache hit/miss semantics, invalidation, `--no-cache`,
  `lint.cache`, fail-open behavior, and the worker threshold gate match the
  upstream contract, while raw cache files and completion order are not
  byte-identical.
- **Read-only `--fix`.** `gdlint` is read-only and `--fix` only emits the pinned
  warning; it never rewrites files and bypasses the cache.
- **No standalone `gdlint` executable.** The user-facing surface is
  `gdtools lint`; `gdtoolkit` is an internal pure-Blood library and
  `lintprobe` is dev-only.
- **Deferred surfaces.** This track implements the linter vertical slice
  (engine/config/directives, `gdtools lint`, four report formats, persistent
  cache, bounded parallel workers, root envelope, probe/comparator, CI/Docs).
  Formatter, test, check, and lifecycle commands remain separate tracks and
  deferred surfaces.
- **Discovery ordering note.** Native discovery uses deterministic
  name-sorted traversal on Linux, matching the committed sorted-order oracle
  baseline; see [`cli-contract.md`](cli-contract.md) for the shared discovery
  divergence (RM-21).

## Verification commands

From the repository root, after `bash compat/bootstrap.sh`:

```sh
cd blood
blood check
blood lint
blood test
blood build lintprobe.main -o .blood/bin/lintprobe
blood build gdtools.main -o .blood/bin/gdtools
cd ..
compat/.venv/bin/python -m unittest discover -s compat/tests
compat/.venv/bin/python -m gdtools_oracle verify
compat/.venv/bin/python -m gdtools_oracle manifest --check
compat/.venv/bin/python -m gdtools_oracle compare-native-linter \
  --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools
```

`git diff --exit-code origin/main -- gd-tools compat/goldens` confirms the
upstream snapshot and committed goldens remain unchanged. The last verified
phase evidence is recorded under
`conductor/tracks/20261224-native-linter/verification/`.
