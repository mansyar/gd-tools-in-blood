# Native `migrate` Command

This document is the authoritative contract for the pure-Blood `gdtools migrate`
command implemented in `blood/packages/gdtools/migrate_*.blood`. It ports the
pinned Python `gd-tools` `migrate` command and `migration/` package so a legacy
GUT project can be inspected, reviewed, and migrated to the native `GdToolsTest`
runtime with byte-compatible reports, JSON envelopes, exit codes, and on-disk
effects. It supersedes the deferred-command notes previously in
[`cli-contract.md`](cli-contract.md) and
[`native-test-runner.md`](native-test-runner.md).

Exact CLI bytes, exit codes, and `after_files` are pinned by the 31 opt-in
additive vectors in `compat/fixtures/migrate/vectors.json` and their oracle
goldens in `compat/goldens/migrate_additive/`, checked by
`compat/.venv/bin/python -m unittest compat/tests/test_migrate_additive.py`
and `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools`.
Upstream migration guidance lives in `gd-tools/docs/gut-migration.md`.

## Usage

```text
gdtools [OPTIONS] migrate [OPTIONS] [PATH]
```

```text
Usage: cli migrate [OPTIONS] [PATH]

  Migrate GUT suites to the native runtime.

  Without flags, prints a read-only migration report with proposed rewrites
  (exit 1 when items are found, nothing is written). See docs/gut-migration.md.

Options:
  --apply        Apply the proposed rewrites and config translation.
  --config-only  Only translate .gutconfig.json into gd-tools.toml; never
                 rewrite suites.
  --help         Show this message and exit.
```

| Argument / option | Meaning |
| --- | --- |
| `[PATH]` | Optional existing directory used directly as the project root (Click `Path(exists=True, file_okay=False)`). A nonexistent path exits 2 with `Invalid value for '[PATH]': Directory '<path>' does not exist.`; a file exits 2 with `Directory '<path>' is a file.` Extra positional arguments exit 2 (`UsageError`). |
| `--apply` | Apply the proposed rewrites and `.gutconfig.json` translation after printing the report; exit 0 on success. |
| `--config-only` | Only translate `.gutconfig.json` into `gd-tools.toml`; never rewrite suite files. Prints `No .gutconfig.json found; nothing to translate.` when no config exists, and still exits 0. |
| `--help` | Print the exact help text above and exit 0. |
| Root `-p/--project DIRECTORY` | Alternative project-root discovery when no positional `PATH` is given. Without either, root discovery walks up from the current working directory for `project.godot`. |
| Root `--json` | Emit one JSON envelope on stdout and route human-readable report/status/error text to stderr. |

Unknown options (`No such option '<name>'.`), option values on flags
(`Option '--apply' does not take a value.`), and short options all exit 2 with
the Click-compatible `Usage: cli migrate [OPTIONS] [PATH]` header in human mode
and a structured `NoSuchOption`/`BadOptionUsage` error entry under root `--json`.
`--` ends option parsing as in the root CLI contract.

With no positional `PATH`, discovery uses `test.test_dirs` from `gd-tools.toml`
and `allow_legacy=True`, so both native `GdToolsTest` and legacy `GutTest`
suites are discovered; only legacy GUT suites appear in the migration report.
Suite paths are reported as `res://` paths alongside their discovered test
counts. The presence of `res://.gutconfig.json` at the project root is recorded
even when there are no GUT suites.

## Read-only default and exit codes

Without `--apply` or `--config-only`, `migrate` is strictly read-only: it prints
the ANSI migration report (with proposed unified diffs for clean suites) and
writes nothing to disk.

| Exit | Condition | Output |
| --- | --- | --- |
| `0` | `--help`, or no GUT suites and no `.gutconfig.json` | `[OK] Nothing to migrate: no GUT suites and no .gutconfig.json found.` |
| `1` | Findings exist and neither `--apply` nor `--config-only` was passed | Full migration report; `CommandError` in `--json` `errors` |
| `2` | Usage/parameter error, invalid `gd-tools.toml` / config, missing `project.godot`, unreadable `.gutconfig.json` or suite, invalid TOML during apply | `Error: ...` on stderr; structured envelope error under `--json` |

The terminal report is rendered with the upstream fixed-width Rich console
(`force_terminal=True`, width 100, `NullHighlighter`), so ANSI styling and
100-column wrapping are reproduced when a color-capable terminal is declared
(`TERM=xterm` for the Python oracle; the native binary emits the same inner
wrapping and strips ANSI when `NO_COLOR=1`). In human mode through the shared
console, non-TTY output drops ANSI codes while keeping line wrapping. The
report contains:

- Cyan `Migration Report` header, then `[OK] <res://path> (<N> tests, no
  unsupported constructs)` in green for clean suites or `[FAIL] <res://path>
  (<N> tests)` in red plus unsupported construct lines for dirty suites;
  legacy alias lines appear under both.
- `No GUT suites found` when no legacy suites exist, or a pluralized
  `Summary: <N> suite(s) need(s) migration, <M> suite(s) is/are ready`.
- `Proposed rewrites (--apply):` followed by `difflib.unified_diff` blocks for
  clean suites whose base class would change.
- The `.gutconfig.json (res://.gutconfig.json):` classification section.
- The closing pointer: `GUT runtime support was removed in v0.6.0. The native
  runtime is the default. Run \`gd-tools migrate\` or see docs/gut-migration.md.`

## Static scan catalog

The scanner reuses the bridge preflight catalog so the migration report and
preflight gate always agree on what has no native equivalent. Call names are
matched longest-first with a word/dot lookbehind (`(?<![\w.])`) and a following
`\s*\(`, so `assert_property_with_backing_variable` is reported in full rather
than truncated to `assert_property`, and dotted/member calls are ignored.
Line numbers are 1-based counts of `\n` before each match.

| Construct family | Call names detected |
| --- | --- |
| Property and interactive assertions | `assert_setget`, `assert_accessors`, `assert_exports`, `assert_property`, `assert_freed`, `pause_before_teardown` |
| Engine error and push diagnostics | `assert_engine_error`, `assert_push_` plus any suffix (e.g. `assert_push_error`, `assert_push_warning`) |

Legacy bridge-only aliases `assert_in(...)` and `pending_test(...)` are detected
by a separate regex (`(?<![\w.])(assert_in|pending_test)\s*\(`) and listed with
1-based line numbers in source order. These calls already work on the native
base class and are reported as rename candidates only; they never mark a suite
dirty. Mocking (`double`, `partial_double`, `stub`, `assert_called*`),
parameterization (`parameterize`, `use_parameters`), and orphan/leak assertions
(`assert_no_new_orphans`) are native now and do not appear in the catalog.

## Conservative rewrite

Only a top-level declaration matching `(?m)^(extends\s+)GutTest\b(.*)$` is
rewritten to `GdToolsTest`. Trailing content (such as comments) and line endings
(LF/CRLF, with or without a final newline) are preserved. Indented text, quoted
strings, and non-boundary words such as `GutTestHelper` are never rewritten.
Suites with any unsupported construct are considered dirty and are excluded
from `plan_rewrites`, diffs, and `--apply` rewrites even if they also declare
`extends GutTest`; they remain on disk untouched and are counted in the
manual-migration warning.

## `.gutconfig.json` translation inventory

A `.gutconfig.json` at the project root is read and classified against the
ordered eight-entry inventory below. Keys not listed are reported as `unknown`
in their original JSON key order. The source `.gutconfig.json` file itself is
**never** written or deleted.

| Key | Handling | Target | Note |
| --- | --- | --- | --- |
| `dirs` | translate | `test.test_dirs` | `res://` prefix and trailing `/` stripped from each list entry. |
| `prefix` | translate | `test.prefix` | Test file prefix. |
| `suffix` | translate | `test.suffix` | Test file suffix. |
| `junit_xml_file` | translate | `--junit-xml` | Emits `Suggested flag: --junit-xml <value>`; no `gd-tools.toml` key exists. |
| `include_subdirs` | no-op | — | Native discovery always scans test directories recursively. |
| `should_exit` | no-op | — | Native CLI always exits when the run finishes. |
| `pre_run_script` | drop | — | Replaced by the native coverage autoload (`gdtools init --coverage`). |
| `post_run_script` | drop | — | Replaced by the native coverage autoload (`gdtools init --coverage`). |

If `dirs` is present but not a JSON list (for example a string), it is reported
under `untouched_keys` rather than iterated character by character.

### Merge-never-clobber and atomic apply

`--apply` and `--config-only` use a two-phase apply:

1. **Plan (read-only):** `plan_rewrites` reads every clean suite in memory (both
   for reporting diffs and for apply), and `apply_migration` parses/validates
   `gd-tools.toml` and computes the config update. Any read, JSON, config, or
   TOML error exits 2 before a single file is written.
2. **Write:** only after planning succeeds are clean suite files written,
   followed by `gd-tools.toml` when there are translated `[test]` values.

Config translation never overwrites an existing `[test]` key in `gd-tools.toml`.
Collisions are reported as `Kept existing <target>; .gutconfig.json '<key>' was
not applied (merge, never clobber).` and the original value stays intact.
Status lines after apply include `[OK] Renamed base class in <N> suite(s).`,
`<N> suite(s) still need manual migration; see the report above.`,
`[OK] Updated gd-tools.toml with translated settings.`, per-key skip warnings,
and `Suggested flag: --junit-xml <value>` info lines.

## JSON envelope

Under root `--json`, stdout contains a single v1 envelope with
`"command": "migrate"`, `"schema_version": 1`, `"ok"`, `"exit_code"`,
`"warnings"`, `"errors"`, and `data` containing exactly five fields:

```json
{"suites": 0, "gutconfig_present": false, "has_findings": false, "applied": false, "config_only": false}
```

`suites` is the number of legacy GUT suites scanned; `has_findings` is true
when there is at least one GUT suite or a `.gutconfig.json`; `applied` becomes
`true` only after a successful `--apply` or `--config-only`. `warnings` carries
the manual-migration, clobber-skip, and suggested-flag lines. Config/scan/JSON
failures set `"data"` to the zeroed payload (or `{}` for uncaught `.gutconfig.json`
read errors) with structured `ConfigError`, `MigrationScanError`,
`NoSuchOption`/`BadOptionUsage`/`BadParameter`, or `CommandError` entries.

## Parity limits

- GUT runtime support and `test.runtime = "gut"` are **not** restored; the
  native runtime is the only test runtime.
- Migration is intentionally conservative: only the base-class line is
  rewritten, and only in clean suites. Unsupported constructs and legacy alias
  calls require manual edits guided by the report.
- `junit_xml_file` cannot be stored in `gd-tools.toml` and is surfaced as a
  suggested `gd-tools test --junit-xml` flag.
- `.gutconfig.json` is always preserved; unmapped/no-op/dropped keys and
  non-list `dirs` remain in the source file.
- TOML serialization follows the native `gd-tools.toml` schema (all `[test]`,
  `[lint]`, `[format]`, and `[coverage]` defaults are emitted on save), matching
  the pinned oracle's `save_config` bytes.

## Verification

From the repository root after building `blood/.blood/bin/gdtools`:

```bash
compat/.venv/bin/python -m unittest compat/tests/test_migrate_additive.py
compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools
```

The additive comparator sets `TERM=xterm` only while invoking the pinned Python
oracle so Rich honors the report's declared 100-column width; native replay uses
the deterministic `TERM=dumb` environment. All 31 additive vectors and 33
unittest cases pass byte-exact against both binaries while the 482 frozen golden
files and 98 frozen contract vectors remain unchanged. See
[`cli-contract.md`](cli-contract.md) for the shared CLI/envelope contract and
`conductor/tracks/20270103-legacy-migrate-command/verification/` for phase
evidence.
