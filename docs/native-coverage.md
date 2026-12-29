# Native Coverage Contract

This document is the authoritative reference for the pure-Blood GDScript
coverage capability in `blood/packages/gdtools`. It covers the static plan
generator and its versioned caches, `[coverage]` configuration, the `test` /
`check` runtime collection path, the six report formats, the full
`gdtools coverage` command group, artifact layout, and verification.

The implementation mirrors the pinned Python `gd-tools` snapshot under
`gd-tools/src/gd_tools/coverage/` and `gd-tools/src/gd_tools/commands/coverage.py`.
The 13 frozen plans under `compat/goldens/coverage/plans/*.json`,
`compat/goldens/coverage/baseline.json`, and the additive coverage goldens under
`compat/goldens/coverage_additive/` are the byte-level compatibility oracle.

## Implementation modules

| Module | Responsibility |
| --- | --- |
| `config_schema.blood`, `config_handlers.blood` | `[coverage]` config model and validation |
| `test_options.blood`, `test_validation.blood` | `--coverage` / `--min` / `--min-branch` / `--show-uncovered` / `--no-coverage-cache` option parsing, config fallback, and flag exclusivity |
| `coverage_plan.blood` | `PLAN_VERSION = 10` plan generation, AST statement/branch anchors, annotations, versioned plan/instrument caches, threshold-gated workers |
| `coverage_data.blood` | `COVERAGE_DATA_VERSION = 1` coverage JSON parse/write/merge, summaries, uncovered ranges |
| `coverage_report.blood` | Six report renderers, format selection, threshold footer/gating |
| `test_orchestrator.blood`, `test_process.blood`, `test_command.blood` | Coverage plan generation before dispatch, worker env propagation, per-suite collection/merge, `coverage_data_path`, `check --coverage` |
| `coverage_command.blood`, `coverage_diff.blood`, `coverage_playtest.blood` | `gdtools coverage` CLI group, baseline/diff/patch, windowed playtest runner |

## `[coverage]` configuration

`gd-tools.toml` accepts the upstream `[coverage]` table with `extra="forbid"`:

| Key | Default | Meaning |
| --- | --- | --- |
| `enabled` | `false` | Enable coverage on `test` / `check` |
| `min_percent` | `0` | Integer 0–100; fallback for `--min` |
| `format` | `"html"` | One of `html`, `lcov`, `cobertura`, `text`, `json`, `github-actions` |
| `output_dir` | `".gd-tools/coverage"` | Coverage artifact directory |
| `exclude` | `["addons", ".godot", ".gd-tools", ".git"]` | Excluded bare names or path prefixes |
| `test_dirs` | `["test", "tests"]` | Test discovery roots used by planning |

Invalid `format` or out-of-range `min_percent` produce structured config errors
with exit 2. CLI flags take precedence over `[coverage]` config values, which in
turn take precedence over defaults.

## Static planner

`coverage_plan.blood::generate_plan` uses the native GDScript CST parser to emit
`PLAN_VERSION = 10` plans with compact upstream key order
(`write_plan_json` emits compact JSON with `separators=(',', ':')` and no
trailing newline; the committed goldens are pretty-printed snapshots judged by
semantic JSON equality in `compat/goldens/coverage/baseline.json`).

- **Anchors:** each `LinePlan` records `line`, monotonically assigned `id`,
  `type`, and optional `branch_type` / `operand_span` for ternary and
  boolean-operator branches. `FilePlan` records `file_id`, `path`
  (`res://...`), `source_hash`, `lines`, `excluded_lines`, and `warning_ignores`.
- **Annotations:** `# gd-tools: no cover` on a line, plus `start` / `end`
  ranges; continuation lines and illegal annotations are handled upstream-faithfully.
- **File states:** `tracked`, `syntax_skip`, `empty_skip`, and `skipped`. Excludes
  and `test_dirs` are respected, and `files` are emitted in deterministic order
  with stable `file_id`s.
- **Version validation:** `parse_plan_payload` / `read_plan_json` reject
  mismatched `version` with
  `Unsupported plan version: <version> (expected 10). Delete this plan file or re-run gd-tools to regenerate it.`
- **Bounded workers:** process workers are used only at `>= 4` files and
  `>= 32768` total source bytes, capped at `min(8, cpu_count or 1)` workers
  (`DEFAULT_JOBS = 8`, `PROCESS_POOL_MIN_FILES = 4`,
  `PROCESS_POOL_MIN_TOTAL_BYTES = 32768`), keeping memory-constrained CI viable.
- **Instrumentation:** `GdToolsNativeCoverage` is the test-stage tracker;
  `GdToolsCoverage` is the playtest tracker. `# gd-tools: no cover` exclusions,
  `@warning_ignore` requirements, and `operand_span` offsets are preserved in
  the instrumented source written by the pinned coverage addon.

### `plan.json` layout

```json
{"version":10,"generated_by":"gd-tools","files":[{"file_id":0,"path":"res://simple.gd","source_hash":"sha256:<hex>","excluded_lines":[],"lines":[{"line":7,"id":0,"type":"statement","branch_type":null,"operand_span":null}],"warning_ignores":[]}]}
```

`plan.json` lives in `coverage.output_dir` (default `.gd-tools/coverage/plan.json`).
A version-1 `plan.instrumented.json` cache and a `plan.meta.json` sidecar live
beside it.

## Runtime coverage collection

`gdtools test --coverage` accepts:

- `--coverage` — generate a coverage plan before dispatch and collect runtime data
- `--min INTEGER`, `--min-branch INTEGER` — line / branch thresholds (0–100)
- `--show-uncovered` — print uncovered lines and branches when below 100%
- `--no-coverage-cache` — alias for `--no-cache`, bypassing cached plans and preflight results

`gdtools check --coverage` forwards `--coverage` and `--no-cache` to the test
stage (thresholds and uncovered reporting come from `[coverage]` config there).

Both isolated and batched Godot workers receive:

| Environment variable | Value |
| --- | --- |
| `GD_TOOLS_COVERAGE_PLAN` | Absolute path to `plan.json` |
| `GD_TOOLS_COVERAGE_OUTPUT` | Absolute path to `coverage.json` |
| `GD_TOOLS_NATIVE_COVERAGE` | `1` |

When the coverage addon is absent or misconfigured, `check_coverage_addon_gate`
refuses the run with the upstream diagnostic instead of producing empty data.
Per-suite `<run_dir>/suite-XXXX.coverage.json` files are merged deterministically
into the run's `coverage.json`; merged results are published through
`coverage_data_path` on the `test` JSON envelope payload and included in the
artifact index. Below-threshold runs print the upstream threshold footer
(`Line coverage ... is below minimum ...%` / branch equivalent) and exit 1.

### `coverage.json` layout

`COVERAGE_DATA_VERSION = 1`. `FileCoverage` holds `file_id` and `hits`
(stringified point `id` → hit count); `OmittedTarget` holds `file_id`, `path`,
`reason`, and `fix` for files the runtime could not instrument:

```json
{"version":1,"generated_at":null,"files":[{"file_id":0,"hits":{"0":1,"1":0}}],"omitted":[]}
```

`merge_coverage_data` sums hits across files/suites, `compute_summary` and
`compute_file_summaries` produce line and branch rates (0 denominators handled
upstream-faithfully), and `build_uncovered_summaries` / `_format_line_ranges`
produce compact uncovered panels.

## Report formats

`generate_report` renders all six formats with atomic writes into
`coverage.output_dir` (or `--output-dir`):

| Format | Output file |
| --- | --- |
| `text` | `coverage_report.txt` |
| `lcov` | `coverage.info` |
| `cobertura` | `cobertura.xml` |
| `json` | `coverage_report.json` |
| `github-actions` | `coverage.github-actions.txt` (annotations; empty when no minimum applies) |
| `html` | `index.html` plus per-file `file_<N>.html` |

`--report-format` is repeatable and comma-separated; deprecated `--format` is
accepted as an alias, and combining `--format` with `--report-format` exits 2.
`--html-open` opens the HTML report when `html` is among the generated formats;
Blood 0.0.19 has no `isatty` capability in `std.sys.Stdio`, so native approximates
upstream's `sys.stdout.isatty()` gate using the `CI` environment variable
(suppressed when `CI` is set and non-empty). GitHub Actions annotations are
emitted for below-threshold files when a minimum percent is set.

## `gdtools coverage` command group

Root `--help` advertises `coverage` (see [`cli-contract.md`](cli-contract.md)
for the documented root-help omissions). `gdtools coverage --help` lists:

| Subcommand | Options |
| --- | --- |
| `report` | `--report-format TEXT` (repeatable/comma-separated), `--format TEXT` (deprecated alias), `--html-open`, `--output-dir TEXT`, `--help` |
| `merge` | `[FILES]...`, `--output TEXT`, `--help` |
| `show` | `--min INTEGER`, `--min-branch INTEGER`, `--compact`, `--help` |
| `save-baseline` | `--help` — writes `baseline.json` from the current `plan.json` / `coverage.json` pair |
| `diff` | `--base TEXT`, `--show-lines`, `--report-format [text\|json]`, `--fail-on-regression`, `--patch`, `--patch-fail-under FLOAT`, `--patch-annotations [true\|false]`, `--help` |
| `run` | `--scene TEXT`, `--timeout INTEGER`, `--min INTEGER`, `--min-branch INTEGER`, `--report-format [text\|html\|lcov\|cobertura\|json\|github-actions]`, `--help` |

`diff` compares the current pair against `baseline.json` (or `--base`) with
regression/addition classification, `--show-lines`, and `--fail-on-regression`.
`diff --patch` computes changed lines from `git merge-base` + `git diff` and
enforces `--patch-fail-under` / `--patch-annotations`, with upstream
incompatibility errors (`--patch-fail-under requires --patch`,
`--patch-annotations requires --patch`, `--show-lines is not compatible with --patch`).

`coverage run` resolves `--scene` or `run/main_scene` from `project.godot`,
emits `[Error] No scene to playtest.` when absent, and launches a windowed Godot
playtest with `GD_TOOLS_COVERAGE_PLAYTEST=1`,
`GD_TOOLS_COVERAGE_PLAYTEST_INTERVAL`, `GD_TOOLS_COVERAGE_PLAN`, and
`GD_TOOLS_COVERAGE_OUTPUT`; `--timeout` closes the game automatically, then
reports are generated and `--min` / `--min-branch` gating is applied.

### `baseline.json` layout

`cov_save_baseline` writes a version-1 snapshot with `baseline_meta`
(`saved_at`, `git_branch`, `git_commit`) plus the captured `plan` and `coverage`
objects so `coverage diff` can reconstruct the prior state:

```json
{
  "version": 1,
  "baseline_meta": {"saved_at": "<iso8601>", "git_branch": "<branch>", "git_commit": "<sha>"},
  "plan": {"version": 10, "generated_by": "gd-tools", "files": []},
  "coverage": {"version": 1, "generated_at": null, "files": [], "omitted": []}
}
```

## Caches and invalidation

| File | Version | Invalidation |
| --- | --- | --- |
| `.gd-tools/coverage/plan.meta.json` | `PLAN_META_VERSION = 1` (`meta_version`, `plan_version`, `gd_tools_version` `0.1.0`, `gdtoolkit_version` `0.0.19`, `exclude_dirs`, `test_dirs`, per-file `mtime_ns` / `size` / `sha256` / `status`) | config/version/mtime+size mismatch, then `sha256` content comparison |
| `.gd-tools/coverage/plan.instrumented.json` | `INSTRUMENT_CACHE_VERSION = 1` (`cache_version`, `plan_version`, `addon_version`, `godot_version`, `tracker`, `plan_digest`, per-file `raw_sha256` = `sha256:<hex>`, `mtime_ns`, `size`, `source_hash`, `instrumented`) | plan digest, cache/tool/addon/Godot/tracker version, source hash, and raw source `sha256` mismatch |

All cache reads, decodes, stats, and writes **fail open** (NFR-1): unwritable,
corrupt, or locked stores cause regeneration from source rather than a user-facing
failure. `--no-cache` on `test` (and `--no-coverage-cache` where accepted)
bypasses cached plans and preflight results. `gdtools clean --cache` removes the
instrument/plan caches, `gdtools clean --baselines` / `--coverage` / `--all`
clean the coverage and baseline artifacts (with legacy pre/post-run hook backup),
and `clean` without a flag only prints an inventory.

## Divergences and limits

- Internal cache formats are pure-Blood JSON sidecars (`plan.meta.json`,
  `plan.instrumented.json`) rather than the upstream SQLite store; all external
  CLI outputs and coverage goldens are byte-compatible.
- Coverage discovery uses a host-independent deterministic listing: entries
  are sorted by name, with files emitted in reverse-name order before
  directories in name order. This matches the pinned planner golden plans on
  both sorted and raw-order `std.sys.Fs.list` hosts. Upstream `os.walk` uses
  raw filesystem directory order, which varies by filesystem and creation
  history; raw readdir parity on arbitrary hosts remains a Host capability gap.
- Root `--help` lists `coverage` but still omits five lifecycle commands added
  after Phase 1 (`init`, `addons`, `clean`, `install-hooks`, `completion`) for
  contract-golden compatibility (debt F8 / RM-28).
- RM-11 (`--watch`, `--changed`, `--base` on `test`) and RM-13+ remain outside
  this capability's scope; `--watch` / `--changed` conflict with `--coverage`
  flags with upstream `Error: ` wording and first-violation-wins ordering.

## Verification

From `blood/`:

```bash
blood check
blood lint
blood test
blood build gdtools.main -o .blood/bin/gdtools
blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe
blood build lintprobe.main -o .blood/bin/lintprobe
blood build formatprobe.main -o .blood/bin/formatprobe
```

From the repository root:

```bash
compat/.venv/bin/python -m gdtools_oracle manifest --check
compat/.venv/bin/python -m gdtools_oracle verify
compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe
compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle addon-assets --check
GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests
GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests
```

The `GDTOOLS_NATIVE_COMPARE=1` discovery enables the additive coverage vectors in
`compat/tests/test_coverage_additive_vectors.py`; live Godot 4.8 discovery
exercises runtime collection with the pinned coverage addon. Full integrated
results are recorded in
[`conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/integrated.md`](../conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/integrated.md).
