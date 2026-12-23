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
`manifest_invalid`. `generate` writes deterministic formatter and parser
goldens; `verify` rebuilds expected goldens in memory and checks committed
bytes, reporting `golden_missing`, `golden_altered`, and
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

## Formatter and parser goldens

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

`generate` is deterministic and idempotent: it writes only changed golden
files, prunes stale files under the formatter/parser golden roots, and is
safe to rerun. `verify` works offline against the committed golden bytes
and fails on missing, altered, or unexpected golden files.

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
preserved exactly.

## Tests

```sh
compat/.venv/bin/python -m unittest discover -s compat/tests
```

Unit tests use the standard library `unittest` module and run offline.
