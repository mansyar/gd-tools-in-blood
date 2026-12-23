# Compatibility Oracle Harness

`compat/` is a development/CI-only harness that pins the upstream
`gdtoolkit==4.8.0` oracle in an isolated Python 3.11 virtual environment and
compares it against the read-only `gd-tools/` snapshot and a pinned fixture
corpus.

## Requirements and isolation

- Python 3.11 must be available as `python3.11` (for example
  `/usr/bin/python3.11`). The host's default `python3` (3.10) is never
  modified, and no system packages are installed.
- The only network-dependent step is bootstrap, which installs the exact
  hash-pinned distributions from `compat/requirements.lock` into the
  gitignored `compat/.venv`.
- After bootstrap, `manifest --check`, `generate`, `verify`, and the unit
  tests are fully offline.

## Bootstrap

```sh
bash compat/bootstrap.sh
```

The script verifies `python3.11`, creates `compat/.venv`, installs the locked
dependencies with `--require-hashes`, adds explicit `.pth` entries for
`compat/src` and the read-only `gd-tools/src` snapshot (no editable install
writes into `gd-tools/`), and runs the environment checks.

The venv is verified against every exact pin in `compat/requirements.lock`,
including `gdtoolkit==4.8.0`, and must import `gd_tools` from
`gd-tools/src`. Failures exit nonzero with structured JSON.

## CLI

Run all commands with `compat/.venv/bin/python -m gdtools_oracle <command>`.

| Command | Purpose | Exit codes |
| --- | --- | --- |
| `env --check` | Verify Python version, exact pins, and imports | 0 ok, 1 error |
| `manifest` | Regenerate `compat/corpus/manifest.json` | 0 ok, 1 error |
| `manifest --check` | Verify manifest files, hashes, and provenance | 0 ok, 1 drift/corruption/missing |
| `generate` | Generate deterministic golden baselines | 0 ok, 1 error |
| `verify` | Verify committed golden baselines offline | 0 ok, 1 mismatch/error |

Output is deterministic JSON. The `manifest --check` command reports
`error` records with stable codes such as `hash_mismatch`, `missing_file`,
`unlisted_file`, `manifest_missing_entry`, `manifest_drift`, and
`manifest_invalid`. `generate` writes deterministic formatter, parser,
linter, and coverage goldens; `verify` rebuilds expected goldens in memory and
checks committed bytes, reporting `golden_missing`, `golden_altered`, and
`golden_unexpected` mismatches with a nonzero exit.

`GDTOOLS_ORACLE_ROOT` may override the repository root used for corpus and
manifest resolution during tests; environment checks still validate the
installed repository environment.

## Corpus and manifest

`compat/corpus/manifest.json` records:

- all 107 `*.gd` files from the read-only `gd-tools/` snapshot, referenced
  in place by repo-relative path, SHA-256, and byte size;
- all 380 `*.gd` fixtures vendored under
  `compat/corpus/upstream-gdtoolkit-4.8.0/`, also by repo-relative path,
  SHA-256, and byte size;
- provenance for both sources: gd-tools commit
  `1d8cbac3a9b11d8de90f8b698a460575f3c0800d`; gdtoolkit tag `4.8.0`,
  commit `79bd258d3c048e842403088708f82365e8fefd8f`, and tarball SHA-256
  `576937381e2b08113717321541678f72820fee0d4bc2d82a66d6eae09c71ac7e`;
- the vendored upstream MIT `LICENSE` hash and `PROVENANCE.md` notice hash.

The upstream fixtures are never edited; `gd-tools/` remains an untouched
read-only snapshot.

## Formatter, parser, linter, and coverage goldens

Generated goldens live under `compat/goldens/`:

- `compat/goldens/formatter/baseline.json` records every corpus manifest
  entry in manifest source and file order. Parseable inputs record an exact
  UTF-8 output file under `compat/goldens/formatter/outputs/<source>/...`
  with its SHA-256 and size; unparseable or formatter-failing inputs record
  structured failure observations (`error_kind`, canonical `message`,
  `line`, `column`, `offset`, token/expected details where present).
- `compat/goldens/parser/baseline.json` records structured parser failures
  for invalid corpus inputs in the same manifest order, plus declared edge
  inputs (`PARSER_EDGE_INPUTS`) covering empty, whitespace, missing final
  newline, CRLF, UTF-8, unterminated string, invalid characters,
  indentation, keyword tokens, and NUL bytes. Set-valued Lark fields
  (`expected`, `allowed`) and messages are sorted for stable repeat
  generation; token history order is preserved.
- The formatter baseline also embeds gd-tools snapshot runner observations
  from `gd_tools.format_runner.run_format` in `format`, `check`, and `diff`
  modes over synthetic temp fixtures. These paths and stderr warnings are
  normalized to `<TEMP_DIR>`; corpus output bytes are never normalized.
  Runner observations explicitly pass explicit paths, set `jobs=1`, disable
  the format cache, and use an isolated temp `cache_dir`. Godot-dependent
  execution is recorded as an unavailable surface; default project-root
  discovery, persistent cache behavior, and CLI terminal/JSON rendering are
  documented runner limitations rather than captured output.
- `compat/goldens/linter/baseline.json` records exact ordered
  `gdtoolkit.linter.lint_code` observations for every corpus manifest entry
  under two declared configurations: pinned `DEFAULT_CONFIG` and a
  representative configured mapping using only real `DEFAULT_CONFIG` keys
  (`disable` of `function-name`, `unused-variable`, and
  `trailing-whitespace`; `max-line-length: 80`; `max-file-lines: 200`;
  `function-arguments-number: 5`; `max-returns: 3`). Each observation
  records `line`, `column`, `rule`, `message`, and `severity` (all gdtoolkit
  problems are recorded as `error`; gdlint has no warning severity) in exact
  `lint_code` return order. Syntax errors are recorded as
  `status: "syntax_error"` with structured canonical
  `diagnostics.describe_error` fields and sorted expected/allowed sets.
  Declared edge fixtures (`LINTER_EDGE_INPUTS`) cover clean input, naming,
  unused variables, line length, configured thresholds, and an indentation
  syntax error.
- The linter baseline also embeds gd-tools snapshot runner observations from
  `gd_tools.lint_runner.run_lint` plus all available renderers
  (`format_lint_json`, `format_lint_sarif`,
  `format_lint_github_actions`, and `format_lint_text`) over three synthetic
  temp fixtures. Runner JSON preserves discovery order; SARIF, GitHub
  Actions, and text sort issues by file/line/column. Fixture paths, config
  paths, cache dir, stdout/stderr, and renderer outputs are normalized to
  `<TEMP_DIR>`; issue messages and non-path fields are preserved exactly.
  Runner observations pass explicit fixture file paths in declared order,
  explicit default lint config, `jobs=1`, `use_cache=False`, and an isolated
  temp `cache_dir`; they use a deterministic `DedentError` fixture because
  raw Lark `str(exc)` can emit expected-token sets in hash-seed-dependent
  order. `format_lint_text` prints directly to the shared
  `gd_tools.output.console` and returns `None`; capture pins a 10000-column
  non-TTY Rich console. Godot dependency is not required for any captured
  pure-Python surface. Project-root/gdlintrc discovery, persistent cache
  hits, parallel worker scheduling, CLI exit codes, and external terminal
  styling are documented limitations rather than captured output.
- `compat/goldens/coverage/baseline.json` and
  `compat/goldens/coverage/plans/*.json` capture the gd-tools coverage planner
  (`gd_tools.coverage.plan_generator.generate_plan`, `read_plan_json`, and
  `write_plan_json`) under the pinned oracle. The eight declared snapshot plan
  fixtures (`simple`, `branches`, `loops`, `match_stmt`, `nested`,
  `edge_cases`, `edge_cases_advanced`, `ternary_anchors`) are copied one at a
  time into an isolated temporary project directory, matching
  `gd-tools/tools/generate_expected_plans.py`; plan files store the exact
  compact `write_plan_json` bytes (`separators=(',', ':')`, no trailing
  newline) with file and point order preserved. Each fixture record includes
  source and committed-expected hashes plus a cross-check against
  `gd-tools/tests/fixtures/plans/<name>.expected.json`: JSON semantic equality
  is recorded in `semantic_equal` and formatting equality in `bytes_equal`
  (the snapshot expected JSON is pretty-printed). Missing snapshot sources or
  expected plans are recorded explicitly with structured statuses rather than
  silently skipped. The baseline also records eight ordered failure-mode
  observations: malformed GDScript (skipped with a warning and empty plan),
  no trackable points (skipped with a warning and empty plan), empty project
  directory (empty plan), missing project directory (empty plan because
  discovery returns no files), `jobs < 1` (`ValueError`), and `read_plan_json`
  failures for a missing file, malformed JSON, and an outdated plan version
  (`CoveragePlanError` with exit code 2). Warning and error stdout/stderr are
  captured with `COLUMNS=10000` pinned so Rich terminal-width wrapping cannot
  vary by environment; only temporary paths are normalized to `<TEMP_DIR>`.
  This phase covers plan generation/serialization only: runtime instrumentation,
  playtest coverage, cache behavior, project exclusion/autoload discovery outside
  the isolated fixture projects, and CLI coverage subcommands are not captured.

`generate` is deterministic and idempotent: it writes only changed golden
files, prunes stale files under the formatter/parser/linter/coverage golden
roots, and is safe to rerun. `verify` works offline against the committed
golden bytes and fails on missing, altered, or unexpected golden files.

## Output normalization

Golden comparisons normalize only documented volatile fields, implemented in
`gdtools_oracle.normalization` and listed in `NORMALIZATION_RULES`:

| Rule | Placeholder | Scope |
| --- | --- | --- |
| `checkout-root` | `<CHECKOUT_ROOT>` | Caller-supplied repository/checkout root path |
| `temp-paths` | `<TEMP_DIR>` | Caller-supplied temporary directory prefixes |
| `timestamps` | `<TIMESTAMP>` | ISO-8601 date-times with `T` and timezone |
| `python-version-banner` | `<PYTHON_VERSION>` | Standalone `Python X.Y.Z` banner lines |

All other bytes, including line endings, whitespace, and ordering, are
preserved exactly. Linter baseline normalization applies only to documented
runner temp-path fields and structured Lark expected/allowed sorting; corpus
issue order, messages, and contents are unchanged. Coverage baseline
normalization applies only to temporary paths in captured planner warnings and
error messages; plan JSON bytes, fixture ordering, and non-path message text
are unchanged.

## Tests

```sh
compat/.venv/bin/python -m unittest discover -s compat/tests
```

Unit tests use the standard library `unittest` module and run offline.
