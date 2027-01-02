# Shared CLI Contract

This document is the authoritative reference for the shared native `gdtools`
CLI contract implemented by `blood/packages/gdtools`. It covers the command
surface, project-root resolution, `gd-tools.toml` config model, JSON envelope
v1, exit codes, `.gd` discovery/exclusions, the hidden `--smoke` path, and the
documented intentional divergences from the pinned Python `gd-tools` snapshot.

The contract goldens under `compat/goldens/contract/` are the compatibility
oracle. Everything described as exact (JSON envelopes, config JSON/TOML,
schema bytes, error payloads, and exit codes) is byte-verified against those
goldens by `compare-native`.

## Scope and command surface

Implemented commands:

| Command | Purpose |
| --- | --- |
| `check` | Run format check, lint, and tests in sequence with aggregate text/JSON/SARIF/GitHub Actions reporting (see [`native-watch-and-check.md`](native-watch-and-check.md)). |
| `config show` | Show the resolved configuration (human table, `--format toml`, or `--json`). |
| `config validate` | Load and validate `gd-tools.toml`, reporting schema errors and advisory path warnings. |
| `config schema` | Print the deterministic JSON Schema for `gd-tools.toml`, or write it with `--output/-o PATH`. |
| `lint` | Lint GDScript files with the native linter (see [`native-linter.md`](native-linter.md)). |
| `format` | Format GDScript files with the native formatter (see [`native-formatter.md`](native-formatter.md)). |
| `migrate` | Inspect and migrate legacy GUT suites and `.gutconfig.json` to the native runtime (see [`native-migrate.md`](native-migrate.md)). |
| `test` | Run the native GdToolsTest suites (see [`native-test-runner.md`](native-test-runner.md)). |
| `coverage` | Generate, report, merge, diff, and playtest GDScript coverage (see [`native-coverage.md`](native-coverage.md)). |
| `version` | Display release identity and component version information. |
| `doctor` | Check the environment and optionally fix managed project files (`--fix`). |
| `init` | Install or update managed addons and `_GDTCoverage` autoload. |
| `addons` | Manage managed addon status (`status`) and backups/updates (`update`). |
| `clean` | Inventory or remove `.gd-tools/` artifacts (inventory, `--coverage`, `--artifacts`, `--baselines`, `--cache`, `--snapshots`, `--all`, `--dry-run`). |
| `install-hooks` | Write `.pre-commit-hooks.yaml` and merge `.pre-commit-config.yaml` idempotently (`--all`, `--hooks`, `--non-interactive`). |
| `completion` | Emit a Click-compatible shell completion script for `bash`, `zsh`, `fish`, or `powershell`. |

Live native root usage (byte-identical to the pinned Python `gd-tools`
snapshot's `gdtools --help` stdout; 14 commands including `migrate`):

```text
Usage: cli [OPTIONS] COMMAND [ARGS]...

  gd-tools: A modern development workflow CLI for GDScript.

Options:
  --version                Show the version and exit.
  -v, --verbose            Show verbose output including underlying commands and
                           timing.
  -q, --quiet              Suppress non-essential output (update checks,
                           progress info).
  -p, --project DIRECTORY  Path to the Godot project root. Defaults to discovery
                           from the current working directory.
  --json                   Emit one JSON envelope on stdout; send human output
                           to stderr.
  --help                   Show this message and exit.

Commands:
  addons         Inspect and update gd-tools' managed Godot addons.
  check          Run format check, lint, and tests in sequence.
  clean          Remove generated artifacts under .gd-tools (inventory only...
  completion     Generate shell completion scripts for gd-tools.
  config         Configuration management commands.
  coverage       Coverage reporting commands.
  doctor         Check the environment for required tools.
  format         Format GDScript files.
  init           Initialize a new gd-tools configuration.
  install-hooks  Install pre-commit hooks for gd-tools in the current project.
  lint           Lint GDScript files.
  migrate        Migrate GUT suites to the native runtime.
  test           Run GDScript tests with the native runtime.
  version        Display version information for all components.
```

Root `--help` matches the full upstream 14-command surface byte-for-byte,
including `migrate`, which is now implemented natively (see
[`native-migrate.md`](native-migrate.md)). The frozen Phase 1 Python-snapshot
root help vector in `compat/goldens/contract/` lists 15 commands and compares
stdout `exit_only`; exact byte parity is pinned by the additive
`root_help_exact_stdout` vector in `compat/goldens/contract_additive/` and by
the Blood unit test in `root_help_tests.blood`. Compare `check` and `coverage`
behavior with `compare-native` and `compare-native-test-runner`, and lifecycle
behavior with `compare-native-lifecycle`.

Command-local options:

- `check`: `PATHS...`, `--skip-format`, `--skip-lint`, `--skip-test`,
  `--coverage`, `--changed`, `--fail-fast`, `--no-cache`,
  `-j/--jobs INTEGER RANGE [x>=1]`,
  `--report-format [text|json|sarif|github-actions]` (default `text`), `--help`.
  See [`native-watch-and-check.md`](native-watch-and-check.md) for the full
  `check` contract (stage order, skip/fail-fast reasons, aggregate reports, and
  root `--json` envelope).
- `config show`: `--format toml`, `--json`, `--help`. `--format` and `--json`
  are mutually exclusive; combining them exits 2.
- `config validate`: `--help`.
- `config schema`: `-o/--output PATH`, `--help`.
- `lint`: `PATHS...`, `--report-format [text|json|github-actions|sarif]`,
  `--fix` (accepted read-only warning), `--lint-config PATH`,
  `-j/--jobs INTEGER` (integer >= 1, validated; overrides `lint.jobs`, whose
  default is capped at 8), `--no-cache`, `--help`. See
  [`native-linter.md`](native-linter.md) for the full `lint` contract
  (config/gdlintrc resolution, rules/directives, cache, parallel workers,
  report formats, envelopes, errors).
- `format`: `PATHS...`, `--check`, `--diff`, `-j/--jobs INTEGER RANGE [x>=1]`
  (integer >= 1, validated; overrides `format.jobs`, whose default is capped
  at 8), `--no-cache`, `--help`.
  `--check` and `--diff` are mutually exclusive (exit 2). See
  [`native-formatter.md`](native-formatter.md) for the full `format` contract
  (`format.exclude`, `format.max_line_length`, safety checks, warnings, diffs,
  envelopes, errors).
- `migrate`: `[PATH]` (existing directory), `--apply`, `--config-only`,
  `--help`. Read-only by default (exit 1 on findings); `--apply` rewrites clean
  GUT suites and translates `.gutconfig.json` into `gd-tools.toml` with
  merge-never-clobber semantics, while `--config-only` translates config only.
  See [`native-migrate.md`](native-migrate.md) for the full migration contract
  (scan catalog, report/ANSI bytes, JSON envelope, exit codes, and limits).
- `test`: `PATHS...`, `--runtime [native|gut]`, `--parallel [INTEGER]`,
  `--durations [INTEGER]`, `--suite TEXT`, `--test TEXT`, `--tag TEXT`,
  `--test-timeout FLOAT`, `--timeout INTEGER`, `--junit-xml PATH`,
  `--no-exit-code`, `--no-cache`, `-x/--exitfirst`,
  `--strict-orphans/--no-strict-orphans`, `--isolate [suite]`, `--compact`,
  `--snapshot-check`, `--snapshot-update`, `--shard TEXT`,
  `--random-order/--no-random-order`, `--seed INTEGER RANGE [x>=0]`,
  `--watch`, `--changed`, `--base TEXT`, `--help`. Watch/changed selection is
  documented in [`native-watch-and-check.md`](native-watch-and-check.md); the
  remaining `test` contract is in [`native-test-runner.md`](native-test-runner.md).
- `clean`: `--coverage`, `--artifacts`, `--baselines`, `--cache`, `--snapshots`,
  `--all`, `--dry-run`, `-v/--verbose`, `--help`. With no target flag it prints
  an inventory of `.gd-tools/` and deletes nothing; `--cache` removes both
  `.gd-tools/native` (`cache`) and `.gd-tools/cache` (`tool_cache`), and
  `--baselines` is subsumed by
  `--coverage`/`--all`. `--coverage` also backs up and removes the legacy
  `pre_run_hook.gd`/`post_run_hook.gd` coverage files (FR-8). Removal is
  strictly scoped to `.gd-tools/`; inventory and `--dry-run` never mutate the
  project.
- `install-hooks`: `--all`, `--hooks TEXT` (comma-separated names from
  `format, lint, test`; trimmed and deduplicated in order), `--non-interactive`,
  `--help`. With no selection in non-interactive mode, `format` and `lint` are
  installed. An empty selection exits 1 (`nothing-to-do`) without writing
  files; an unknown hook name exits 2 (`BadParameter`). Re-running updates
  managed hook definitions in place and preserves foreign repos/hooks.
- `completion`: `SHELL` in `bash`, `zsh`, `fish`, `powershell`, or `--help`.
  An invalid shell exits 2 (`BadParameter`
  `'<shell>' is not one of 'bash', 'zsh', 'fish', 'powershell'.`).
- `coverage`: `report`, `merge`, `show`, `save-baseline`, `diff`, and `run`.
  Full option and artifact contract in [`native-coverage.md`](native-coverage.md).

Root flags conflict/parse behavior:

- `--verbose`/`-v` and `--quiet`/`-q` are mutually exclusive; using both exits 2
  with `Error: --verbose and --quiet are mutually exclusive.`
- A value-taking option without a value exits 2 with
  `Option '<option>' requires an argument.` (`BadOptionUsage`), e.g.
  `Option '--project' requires an argument.` or
  `Option '-p' requires an argument.`; the same applies to `--format`,
  `--output`, and `-o`.
- Long options accept `=` (`--project=DIR`, `--format=toml`,
  `--output=PATH`); short value options accept attached values (`-pDIR`,
  `-oPATH`) and combined short clusters (`-vpDIR`). A value on a flag
  (`--json=x`) exits 2 with `Option '--json' does not take a value.`
- `--` ends option parsing at the root, `config`, and leaf subcommand levels.
  Leaf extra positionals exit 2 with `Got unexpected extra argument (<arg>)`
  (or plural `Got unexpected extra arguments (<args>)`). At the root and
  `config` group levels, Click's `Group.resolve_command` reparse applies: when
  the first remaining token after `--` starts with `-`, the remaining tokens
  are reparsed as group options, so parser errors (`BadOptionUsage`,
  `NoSuchOption`) and eager options (`--help`, `--version`) take precedence
  over command dispatch. For example, `-- --json=x` exits 2 with
  `Option '--json' does not take a value.`, `-- --project` and `-- -p` exit 2
  with `Option '<option>' requires an argument.`, `-- --help` prints root help
  (exit 0), and `-- -v` / `-- --version` are handled as root flags; root
  `--json` envelopes reflect these outcomes. If the reparse succeeds without
  an eager exit, or the first token after `--` is not option-like, dispatch
  raises `NoSuchCommand` with the original token (for example `config -- --`
  yields `No such command '--'.`). For `lint`, `PATHS...` accepts multiple
  positional paths and `--` makes subsequent tokens (including `--fix`) paths.
  For `format`, `PATHS...` also accepts multiple positional paths and `--`
  makes subsequent tokens paths.
- Only `--help` is accepted; `-h` is an unknown option (`NoSuchOption`
  `No such option '-h'.`) at the root, `config`, and every config subcommand.
- An unknown root option exits 2 (`NoSuchOption`), an unknown root command exits
  2 (`NoSuchCommand`), and a missing command when args are non-empty/only global
  flags exits 2 (`UsageError`). No arguments (or `--help`) prints root help and
  exits 0.
- `--project` is validated before the command runs: a file path yields
  `BadParameter` `Directory '<arg>' is a file.`; a missing path yields
  `BadParameter` `Directory '<arg>' does not exist.`; a directory without
  `project.godot` yields `ConfigError` from root resolution.
- `config` without a subcommand prints config help to stderr and exits 2. An
  unknown config subcommand exits 2 (`NoSuchCommand`), and a config-level
  unknown option exits 2 (`NoSuchOption`).
- Root `--json` is recognized only in root position (before the first
  positional subcommand). The raw token scan skips option tokens including
  `--project`/`-p` values, attached/`=` forms (`-pDIR`, `--project=DIR`), and
  `--`, matching Click's group reparse behavior. It enables the root envelope.
  `config show --json` is command-local and never emits a root envelope; on
  other config subcommands `--json` is an unknown option (exit 2).

### Exit-code table

| Exit | Meaning |
| --- | --- |
| `0` | Success, including warnings-only outcomes (`config validate` with path warnings or missing config), `lint` runs with no error issues (including when no `.gd` files are found), `format` runs with no skipped files (including when no `.gd` files are found, and `--check` with no files needing formatting), a `test` run with no failing tests (including an all-skipped run), a `test --changed` run with no affected suites, and a `check` run where all executed stages pass. |
| `1` | Runtime/domain failure not classified as config/usage: e.g. `config validate` invalid TOML or Pydantic schema errors, generic command failures, `lint` runs with error issues, `format` runs with skipped files or `--check` files needing formatting, `test` runs with failing tests (`--no-exit-code` suppresses this to 0), `check` runs with at least one failed stage and no error stages, and `install-hooks` with no hooks selected (`nothing-to-do`, no files written). |
| `2` | Config/usage/root contract exits: `ConfigError`, `NoSuchCommand`, `NoSuchOption`, `BadOptionUsage`, `BadParameter`, `UsageError`, `test.runtime="gut"`/`--runtime` validation, missing project root, option conflicts, `config schema --output` write failures, `lint` usage/config/discovery/gdlintrc failures, `format` `--check`/`--diff` conflict and `--jobs`/config failures, `test` infrastructure failures (Godot resolution/version gate, addon deployment, import, preflight, JUnit write, no suites found), `check` all-skips/config/usage errors or any error stage, `--changed` git errors, `--watch` pre-dispatch conflicts, `completion` invalid shell, `install-hooks` unknown hook, and `clean` removal failures. |
| `130` | Interrupt: a `test` run cancelled by SIGINT/SIGTERM (`NativeInterruptError`); no other current command raises it. |

Error codes map to exits in the envelope layer: `NativeInterruptError` → 130;
`ConfigError`, `NoSuchCommand`, `NoSuchOption`, `BadOptionUsage`,
`BadParameter`, `UsageError` → 2; everything else → 1. `lint` errors (config,
explicit `--lint-config` resolution, report-format/jobs validation) map to
exit 2; lint errors in files map to exit 1 with `CommandError` in root
envelopes. `format` config/usage errors map to exit 2 (`ConfigError` envelope in
root `--json` mode); `--check`/`--diff` conflict yields `CommandError`
`Command 'format' exited with status 2.`. Skipped files or `--check` files
needing formatting map to exit 1 with `CommandOk` in root `--json` mode.
`test` infrastructure failures use `GdToolsError` (or
`NativePreflightError` for preflight) with exit 2.

## Project-root resolution

`gd-tools.toml` is read from the resolved project root (not from cwd).

1. If explicit `--project` is supplied, the path is resolved and must be a
   directory. A file or missing path fails during root option validation with
   `BadParameter`/exit 2. A valid directory must contain `project.godot` at its
   top level, otherwise `ConfigError` exit 2 with
   `--project directory does not contain project.godot: <resolved>`.
2. Otherwise the search starts at cwd and walks upward, returning the first
   directory containing a `project.godot` file. If none is found, `ConfigError`
   exit 2 with `project.godot not found in any parent directory starting from
   <start>`.

`config show` and `config validate` apply this resolution. `config schema` does
not require a project root.

## Config model (`gd-tools.toml`)

Sections and defaults:

| Section | Key | Default | Constraints / notes |
| --- | --- | --- | --- |
| `godot` | `binary` | `None` | Optional string. |
| `test` | `test_dirs` | `["test", "tests"]` | String list. |
| `test` | `prefix` | `"test_"` | String. |
| `test` | `suffix` | `".gd"` | String. |
| `test` | `runtime` | `"native"` | Only `"native"` is valid; `"gut"` is a special migration error (exit 2 in validate / load failure in show); any other value (string or non-string) is a `literal_error` at `test.runtime` with `Input should be 'native'`. |
| `test` | `timeout_seconds` | `5.0` | Number > 0. |
| `test` | `retries` | `0` | Integer >= 0. |
| `test` | `tags` | `[]` | String list. |
| `test` | `parallel` | `None` | Optional integer 1–32; effective worker cap uses CLI `--parallel` > config > default (see [`native-test-runner.md`](native-test-runner.md)). |
| `test` | `durations` | `None` | Optional integer >= 0; slowest-N table uses CLI `--durations` > config > default (disabled by default). |
| `test` | `random_order` | `false` | Boolean; ordering is enabled by `--random-order`, this field, or an effective seed; `--no-random-order` overrides. |
| `test` | `seed` | `None` | Optional integer >= 0 (`is not None` so `0` is legal); effective seed uses CLI `--seed` > config > generated 31-bit seed, recorded in `artifacts.json` and replayable. |
| `test` | `strict_orphans` | `false` | Boolean; effective orphan handling uses CLI `--strict-orphans`/`--no-strict-orphans` > config > warning-only. |
| `test` | `snapshot_check` | `false` | Boolean; effective check mode is `snapshot_check or CI=true`, forced `false` under `--snapshot-update`; propagated to worker env. |
| `lint` | `exclude` | `["addons", ".godot", ".gd-tools", ".git"]` | String list; applied by native lint discovery. |
| `lint` | `jobs` | `None` | Optional integer >= 1; sets the worker count when `-j/--jobs` is omitted (default capped at 8). |
| `lint` | `cache` | `true` | Boolean; enables the persistent lint cache in `.gd-tools/cache/lint`. |
| `format` | `exclude` | `["addons", ".godot", ".gd-tools", ".git"]` | String list; applied by native format discovery. |
| `format` | `max_line_length` | `100` | Integer; line wrap column passed to `gdtoolkit.format_code`. |
| `format` | `jobs` | `None` | Optional integer >= 1; sets the worker count when `-j/--jobs` is omitted (default capped at 8). |
| `format` | `cache` | `true` | Boolean; enables the persistent format cache in `.gd-tools/cache/format`. |
| `coverage` | `enabled` | `false` | Boolean. |
| `coverage` | `min_percent` | `0` | Integer 0–100. |
| `coverage` | `format` | `"html"` | One of `html`, `lcov`, `cobertura`, `text`, `json`, `github-actions`. |
| `coverage` | `output_dir` | `".gd-tools/coverage"` | String. |
| `coverage` | `exclude` | `["addons", ".godot", ".gd-tools", ".git"]` | String list. |
| `coverage` | `test_dirs` | `["test", "tests"]` | String list. |

Load and validation rules (matching the pinned Pydantic behavior):

- A missing `gd-tools.toml` yields the defaults. Empty/partial TOML fills the
  remaining fields from defaults.
- Invalid TOML is distinguished from invalid config. TOML parse errors are
  reported as `Invalid TOML in <file>: <detail>` (e.g.
  `Invalid value (at end of document)` for an unterminated array).
- Unknown keys are rejected with `extra_forbidden`/`Extra inputs are not
  permitted`, including nested section keys. Top-level `"$schema"` is the one
  allowed extra key and is ignored. A section that is not a table is rejected
  with `model_type` at the lowercase section key (`godot`, `test`, `lint`,
  `format`, `coverage`) and message
  `Input should be a valid dictionary or instance of <ModelClass>`.
- Validation issues follow Pydantic model field order (`godot`, `test`,
  `lint`, `format`, `coverage`), independent of TOML declaration order;
  unknown keys are appended after section/field issues. `input_value` uses
  pinned CPython `repr()` escaping over Unicode codepoints (`.chars()`):
  - Quote selection is `'` unless the value contains `'` and does not contain
    `"`, in which case `"`. `\\` and the chosen quote are escaped with a
    backslash; `\t`, `\n`, and `\r` use their short forms.
  - All other C0/C1 controls (`Cc`) and non-printable codepoints in U+00A0..U+00FF
    use lowercase `\xNN`; other non-printable BMP codepoints use lowercase
    `\uNNNN`; non-printable astral codepoints use lowercase `\UNNNNNNNN`.
  - Printable Unicode (letters, marks, numbers, punctuation, symbols, and
    U+0020 space) is emitted raw as UTF-8. Printability follows CPython
    `str.isprintable()`, so U+00A0 NBSP is non-printable and escaped as
    `\xa0`, while non-ASCII spaces such as U+2000 and U+3000 are likewise
    escaped (`\u2000`, `\u3000`).
  - The generated non-printable range table in `config_unicode.blood` covers
    `Cc`, `Cf`, `Cs`, `Co`, `Cn`, `Zl`, and `Zp` without runtime Python or FFI.
- Coercions: integers accept integral floats, booleans (true→1/false→0), and
  whitespace-trimmed integer strings; fractional floats and unparseable strings
  fail. Numbers accept integers, booleans, and numeric strings. Booleans accept
  case-insensitive trimmed `true|1|yes|on|t|y` and `false|0|no|off|f|n`.
  Strings must be strings, and string lists must be arrays of strings.
- `test.runtime = "gut"` is a special `value_error` carrying the GUT migration
  message. `config validate` reports it as exit 2 with the migration message;
  `config show` treats it as a load failure (exit 2).
- Coverage validates `format` against the allowed set, then `min_percent`
  against 0–100; violations are `value_error` issues attached to `coverage`.
- Coercion edges, type errors, fractional integers, unknown nested/top-level
  keys, `$schema`, and `tags` string rejection are covered by oracle vectors.

`config show` options: default human table; `--format toml` emits exact
normalized TOML including section ordering and 4-space array indentation,
omitting `None` optional values (`godot.binary`, `test.parallel`,
`test.durations`, `test.seed`, `lint.jobs`, `format.jobs`); `--json` emits
pretty 2-space config JSON on stdout. Load/root failures print `Error: ...` to
stderr and exit 2; in root `--json` mode they also emit an error envelope.

`config schema` emits deterministic Pydantic-compatible JSON Schema (draft
2020-12, title/description/defaults/constraints, `$id`, `$defs`). Stdout text is
the schema plus a trailing newline; `--output/-o PATH` writes the exact schema
text bytes (8621 bytes, matching `compat/goldens/contract/schema.json`),
creating missing parent directories. Write failures (e.g. a parent path that is
a file, or an unwritable destination) exit 2 with an
`Error: cannot write schema file: ...` message.

`config validate` reports:

- missing config: exit 0, `using_defaults: true`, status on stdout (or stderr
  with root `--json`);
- valid config with or without advisory path warnings: exit 0;
- invalid TOML or schema errors other than `gut`: exit 1, `schema_errors`
  populated;
- `test.runtime = "gut"`: exit 2 with the migration `schema_errors` entry;
- missing/invalid root: exit 2, `config_file: null`, root message in
  `schema_errors`.

Path warnings are advisory and never fail validation. They cover missing
`test.test_dirs` directories, missing `godot.binary` files, a missing parent
directory for `coverage.output_dir`, and missing `lint.exclude`,
`format.exclude`, and `coverage.exclude` directories (relative paths resolve
against the project root). `config_validate` data key order is
`config_file, valid, schema_errors, path_warnings, using_defaults`.

## JSON envelope v1

`--json` in root position makes the CLI emit exactly one JSON envelope on
stdout; human output (tables, status lines, errors) is routed to stderr.

Exact serialization (`envelope.blood`):

- One compact line, UTF-8 with non-ASCII characters unescaped, Python
  `json.dumps`-style separators `", "` and `": "`, fixed key order
  `schema_version, command, ok, exit_code, data, warnings, errors`, terminated
  by a single `\n`.
- `schema_version` is `1`. `ok` is `exit_code == 0`. `warnings` is an array of
  strings (empty for most root envelopes; `format` populates it with
  `No .gd files found.` when no files are discovered and root `-q` is not set;
  validate path warnings live in `data.path_warnings`). `errors` is an array of
  `{"code": ..., "message": ..., "hint": ...}` (`hint` is `null` when absent).
- `data` is `{}` when there is no payload.

Error entries use these codes: `ConfigError`, `CommandError`,
`NoSuchCommand`, `NoSuchOption`, `BadOptionUsage`, `BadParameter`, and
`UsageError`. `CommandError` is the generic wrapper for nonzero command exits
(`Command '<command>' exited with status <code>.`), except where a more
specific error is constructed.

Root parse-error envelopes are best-effort: `command` is `config` when the
first positional argument is `config` (even if a later option is invalid), and
`cli` otherwise or when no command is present. Root `--project` validation
errors and `-v`/`-q` conflicts also emit envelopes when root `--json` is set.

`config show` root-`--json` data payload is
`{"format": "table"|"toml"|"json", "config": <compact config or null>, "error": <message>}`
(`error` is present only on load/root failure; `config` is `null` then; the
`--format`/`--json` conflict payload is `{}`). With root `--json` plus
command-local `--json`, the pretty JSON config is routed to stderr and the
envelope carries the config object in `data.config`.

Command-local `config show --json` emits pretty 2-space config JSON on stdout
(not an envelope) and still prints load/root errors to stderr only.

`config validate` root-`--json` data uses the key order above.

`config schema` root-`--json` data is
`{"output": <path or null>, "schema": <compact schema object>}`; `output` is
the supplied `--output` value (or `null` when printing), and the schema object
preserves key order compactly.

`lint` root-`--json` data `{}` on failure envelopes; on a completed lint run
the data key order is `files_checked, error_count, warning_count, errors,
warnings`, with each issue object keyed `file, line, column, rule, message,
severity`. `warning_count` is always the length of the (currently empty)
warnings array; all lint issues are errors. Exit 1 envelopes carry one
`CommandError` (`Command 'lint' exited with status 1.`). The selected report
format rendering and human diagnostics are routed to stderr when root `--json`
is active.

`format` root-`--json` data key order on a completed run is `files_checked,
files_formatted, files_needing_format, files_needing_format_paths,
files_skipped, diffs, check, diff`. When no files are discovered,
`No .gd files found.` is written to stdout in human mode, and under root
`--json` to stderr plus envelope `warnings`; root `-q` suppresses both the
message and the envelope warning. Other human diagnostics and exceptions go
to stderr when root `--json` is active; skip warnings always go to stderr.

`clean` root-`--json` data key order on a completed run is `targets, freed_bytes,
failed, inventory, dry_run`; each target entry is keyed `name, path, status,
freed_bytes, error`. Targets are ordered `coverage, artifacts, baselines, cache,
tool_cache, snapshots`; statuses are `present`, `absent`, `nothing`,
`subsumed`, `would-remove`, `removed`, or `failed`. Inventory header/hint and
would-remove lines are captured in `warnings`; removal failures set `failed:
true` and exit 2.

`install-hooks` root-`--json` data key order is `status, hooks,
deselected_present, hooks_file, config_file`; each hook entry is keyed `id,
name, status` with status `added` or `updated`. `Updated <id> (<name>).` and
`Present but not selected: ...` lines are captured in `warnings`. Empty
selection emits `status: "nothing-to-do"` with a `CommandError` envelope and
exits 1.

`completion` writes the chosen Click-compatible script to stdout with empty
stderr; in root-`--json` mode it emits the shared envelope with `data: {}`.

## Discovery and exclusion contract

The native discovery module (`discovery.blood`) mirrors the Python oracle
algorithm:

- Recursively walks directories top-down. Directories matching a bare exclude
  name are pruned at any depth. Default excludes are `["addons", ".godot",
  ".gd-tools", ".git"]`.
- Excludes containing `/` or `\` are path prefixes: normalized to `/` and
  matched relative to the search root at path boundaries (`prefix` or
  `prefix/...`). Mixed separators are accepted. On a single-file path, prefix
  excludes are anchored to cwd (relative-path segments must start with the
  prefix; absolute paths outside cwd match a contiguous directory segment
  sequence).
- Bare-name excludes also exclude a single file when any parent directory
  segment matches the bare name.
- The `.gd` suffix match is ASCII case-insensitive. Hidden files/directories
  are included unless explicitly excluded. `.gitignore` is not honored.
- Missing paths and directories without `.gd` files yield an empty list. A
  non-`.gd` single file yields an empty list.
- Multiple roots/files deduplicate by exact path string, preserving first-seen
  order.
- Symlinked directories are not followed for recursion (classification of the
  entry follows symlinks only to avoid treating links as files).

Note on traversal order (RM-21, accepted intentional divergence): production
discovery uses `std.sys.Fs.list`, which on Linux returns entries name-sorted, so
the public `discover_gd_files` API produces deterministic per-directory
sorted-order traversal: files in name order within each directory, then
subdirectories depth-first in name order. The oracle baseline capture applies
the same deterministic per-directory sort to `os.walk` directory and file
entries, so all 20 committed discovery cases and goldens match on contents,
exclusions, and dedup without depending on host filesystem enumeration order.
Raw `os.walk`/`os.scandir` enumeration order in the unmodified Python source at
runtime is deliberately **not** reproduced; sorted-order traversal is the
intended pure-Blood behavior on Linux, retiring RM-21 rather than tracking it
as open debt. The additive discovery-order vector under
`compat/fixtures/discovery_order/` and the Blood unit tests in
`blood/packages/gdtools/discovery_order_tests.blood` pin this deterministic
order and its hidden/ignored exclusion and dedup rules.

## Hidden `--smoke`

`gdtools --smoke` is a temporary internal development/CI marker. It prints
`gdtools-dev-smoke-ok\n` and exits 0 (or 1 on stdout I/O failure). It is
absent from root/config help and is not a gd-tools compatibility command. It
remains solely for startup/linkage/smoke checks.

`version` and `doctor` are implemented and byte-verified by the lifecycle
oracle suite (see divergences below for the remaining deferred surface).

## Implementation boundary and platform status

- **Pure-Blood product.** Product code uses only Blood with
  `std.sys.Env`, `std.sys.Stdio`, `std.sys.Fs`, `std.sys.Process` (Godot version
  probes and `git` for `--changed`), `std.sys.Clock`, `std.sys.Poll`,
  `std.sys.Tty`, `std.sys.Signals`, and `std.os.Libc` capabilities (plus the std
  library and the locked `pkg/toml`, `pkg/yaml`, and `pkg/watch` dependencies).
  Interactive watch uses the Blood `pkg/watch` capability with an empty `ffi:
  Ffi {}` declaration in `blood/packages/gdtools/package.blood`. There is no
  Python, arbitrary subprocess fallback, network, telemetry, or custom FFI in
  shipped code. `compat/` and Python are development/CI-only.
- **Platform status.** Linux is the authoritative verified platform; Windows
  release binaries are built natively on Windows (no Linux cross-compilation).
  Permanent Windows CI/MSI validation remains tracked under RM-18, and the
  current Windows validation status is recorded in `README.md` and
  [`runtime-capabilities.md`](runtime-capabilities.md). Platform support is not
  an intentional divergence from the upstream CLI contract.

## Intentional divergences and limits

- **No network update/addon checks.** The native binary never performs network
  update checks or addon-version notices. This is equivalent to running the
  Python snapshot with `GD_TOOLS_NO_UPDATE_CHECK=1` and is intentional; no
  network capability is declared or used.
- **Full root command surface implemented.** All 14 root commands are
  implemented natively: the parser, linter (`lint`), formatter (`format`), test
  runner (`test`, including RM-9a/RM-9b/RM-10/RM-11 flags, config fallback,
  ordering, snapshot env, coverage collection, and artifact index; see
  [`native-test-runner.md`](native-test-runner.md)), combined `check` command,
  interactive `test --watch` mode, `--changed`/`--base` selection, coverage
  planner/reporters (`coverage`, plus `test --coverage` / `check --coverage`,
  see [`native-coverage.md`](native-coverage.md)), `version`, `doctor`, `init`,
  `addons`, `clean`, `install-hooks`, `completion`, and legacy `migrate` (see
  [`native-migrate.md`](native-migrate.md) and
  [`native-watch-and-check.md`](native-watch-and-check.md) for the RM-11
  workflow contract). No CLI command remains deferred. Root `--help` matches
  the pinned upstream text verbatim. The former root-help omission (F8) and
  Click `--` group-reparse gap (F6 / RM-20) are retired: exact root help bytes
  are pinned by the additive `root_help_exact_stdout` vector, and after-`--`
  reparse parity is pinned by the `contract_additive` vectors.
- **Linter divergences.** Structured gdlint config/YAML/path errors exit 2
  instead of bare Python tracebacks; interactive ANSI styling is not
  byte-matched while non-TTY `text`/`json`/`sarif`/`github-actions` bytes are
  strict; persistent caching and bounded parallel dispatch follow the upstream
  contract using schema-1 JSON cache entries under `.gd-tools/cache/lint`
  rather than the upstream SQLite store, with deterministic bounded-fiber
  ordering in place of completion-ordered process-pool results; `--fix` only
  emits the pinned read-only warning (matching upstream) and bypasses the cache
  (native-only). There is no standalone `gdlint` executable.
- **Formatter divergences.** `format` uses a pure-Blood engine
  (`gdtoolkit.format_code` plus the three `check_formatting_safety` gates) with
  `# gdformat: off/on` restoration. Persistent caching and bounded parallel
  dispatch use schema-1 JSON entries under `.gd-tools/cache/format` rather than
  the upstream SQLite store, with deterministic bounded-fiber ordering in place
  of completion-ordered process-pool results. There is no standalone `gdformat`
  binary and no indent CLI/config surface (`spaces_for_indent` is API-only).
  ANSI styling, human-mode usage/help blocks, root `--json` help command lists,
  Python startup addon warnings (upstream prints `WARNING: ... version file not
  found ...` lines that native omits), and cache-file creation may differ, while
  JSON envelopes, error codes/messages, `data` payloads, and runner observations
  match. See [`native-formatter.md`](native-formatter.md).
- **Discovery traversal order (RM-21, accepted intentional divergence).** As
  described above, native lists entries in sorted name order on Linux, matching
  the deterministic sorted-order oracle baseline; raw `os.walk`/`os.scandir`
  order in the unmodified Python source at runtime is intentionally not
  reproduced. All 20 discovery cases' contents, exclusions, and dedup match, and
  the additive sorted-order vector pins the accepted behavior.
- **Simplified human output.** Command-local help text and human tables may be
  simpler where contract vectors use `exit_only`/`ignore`; interactive ANSI
  styling is not byte-matched. Root `--help` is byte-exact against the pinned
  upstream snapshot. All exact JSON, TOML, schema, envelope, error, and data
  payload surfaces are byte-compatible.

## Development and verification workflow

From `blood/`:

```bash
blood check
blood lint
blood test
blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe
blood build lintprobe.main -o .blood/bin/lintprobe
blood build formatprobe.main -o .blood/bin/formatprobe
blood build gdtools.main -o .blood/bin/gdtools
.blood/bin/gdtools --smoke
```

From the repository root:

```bash
compat/.venv/bin/python -m gdtools_oracle manifest --check
compat/.venv/bin/python -m gdtools_oracle generate
compat/.venv/bin/python -m gdtools_oracle verify
GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 \
  compat/.venv/bin/python -m unittest discover -s compat/tests
compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe
compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite version,doctor,init,addons,clean,install-hooks,completion
```

- `manifest` regenerates `compat/corpus/manifest.json`; `manifest --check`
  verifies it offline.
- `generate` writes deterministic goldens (repeat-clean); `verify` checks
  committed bytes offline and fails on missing/altered/unexpected goldens.
- `compare-native --binary PATH` runs the 98 committed CLI contract vectors
  against a supplied executable in isolated temporary fixtures. `PATH` may be
  relative or absolute; the oracle resolves it before changing into each
  vector's temporary working directory. It prints deterministic
  `{command, status, binary, checked, mismatches}` JSON and exits nonzero on
  any mismatch, or on a missing/non-executable binary. Strict surfaces
  (exit code, `exact` stdout/stderr, expected files) are compared byte-exact
  after documented temp-path normalization; `exit_only` human surfaces compare
  exit code only.
- `compare-native-test-runner --binary PATH` runs the 19 committed deterministic
  pinned test-runner vectors (CLI/JSON payloads, JUnit bytes, and addon file
  hashes) against a supplied executable using a stdlib-only fake Godot. It
  prints the same `{command, status, binary, checked, mismatches}` JSON shape
  and exits nonzero on mismatch or a missing/non-executable binary. The 72
  additive vectors (38 RM-9a + 38 RM-9b) are opt-in and run via
  `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_test_runner_additive_vectors.py' -k test_compare_native_runner_all_vectors`
  (which also checks the 19 pinned baselines). Real-Godot behavior is
  exercised separately by the integration tests under `compat/tests/` against
  `compat/fixtures/native_test_project/` and the pinned Godot 4.8 binary
  (`GODOT_BIN`). See [`native-test-runner.md`](native-test-runner.md).
- `compare-native-linter --probe PATH --binary PATH` runs the dev-only
  `lintprobe` and `gdtools lint` over 986 direct config/input observations plus
  8 runner comparisons (`checked: 994`) using committed goldens; see
  [`native-linter.md`](native-linter.md) and
  [`../compat/README.md`](../compat/README.md).
- `compare-native-formatter --probe PATH --binary PATH` runs the dev-only
  `formatprobe` and `gdtools format` over 487 corpus observations (460 exact
  UTF-8 formatted outputs and 27 canonical structured errors) plus 3 runner
  modes (`format`, `check`, `diff`, each in human and `--json` modes), for
  `checked: 490`; see [`native-formatter.md`](native-formatter.md) and
  [`../compat/README.md`](../compat/README.md).
- `compare-native-lifecycle --binary PATH --suite ...` runs the committed
  lifecycle oracle vectors (`version`, `doctor`, `init`, `addons`, `clean`,
  `install-hooks`, `completion`) in isolated temporary fixtures, comparing exit
  codes, exact stdout/stderr, and expected file bytes after temp-path
  normalization; it prints deterministic
  `{command, status, binary, profile, suites, checked, mismatches}` JSON and
  exits nonzero on any mismatch.
- `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest compat.tests.test_watch_check_contract`
  replays the 27 consolidated additive `check`/`--watch`/`--changed` CLI vectors
  byte-for-byte against the Python oracle and checks the SHA-256 digests of all
  seven pinned baselines. Additional additive suites cover dependency-graph
  selection, watch-loop coalescing, and watch-session banners/payloads; see
  [`native-watch-and-check.md`](native-watch-and-check.md).
- `compare-native-lifecycle --binary PATH` and `addon-assets --check` enforce
  the lifecycle oracle vectors and the eleven bundled `.gd` addon files;
  lifecycle command contracts and native-only divergences are in
  [`native-lifecycle.md`](native-lifecycle.md).
- CI `.github/workflows/ci.yml` has two Linux jobs: `linux` (unchanged: Blood
  0.0.23, Clang/LLD 18, Python-free `blood check`, `blood test`, build, and
  `--smoke` assertion) and `contract` (Python 3.11, bootstrap pinned oracle,
  pinned Blood `blood pkg fetch`, builds `gdscriptprobe.main`,
  `lintprobe.main`, `formatprobe.main`, and `gdtools.main`, `manifest --check`,
  `verify`, all six comparators — `compare-native`, `compare-native-parser`,
  `compare-native-test-runner`, `compare-native-linter`,
  `compare-native-formatter`, `compare-native-lifecycle` — `addon-assets
  --check`, and oracle unit tests). Remote `origin`
  (`https://github.com/mansyar/gd-tools-in-blood.git`) exists, so live CI/PR
  execution is exercised through the remote; local Linux verification with
  pinned Godot 4.8 is the authoritative evidence recorded, and native Windows
  x86_64 release validation with pinned Blood `0.0.23` and `doctor 8/8 checks
  passed` is recorded in
  [`../verification/windows.md`](../verification/windows.md) (RM-18 now covers
  permanent Windows CI/MSI only).
  `compat/` never feeds Python or dependencies into the `linux` job or the
  shipped binary.
