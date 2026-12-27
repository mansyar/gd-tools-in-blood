# Blood workspace

This directory is the Blood workspace for the native `gd-tools` replacement.
It contains three product packages (`gdscript`, the implemented lossless
GDScript parser; `gdtoolkit`, which implements the linter and formatter engines;
and `gdtools`, which implements the shared config/CLI contract, `gdtools lint`,
`gdtools format`, and the native test runner), four dev-only members
(`gdscriptprobe`, `lintprobe`, `formatprobe`, and `runtimeprobes`), and pinned
Linux CI. Remaining feature work (coverage) is tracked by later tracks;
persistent lint/format caches and parallel worker execution are deferred
optimization debt. Authoritative contracts:
[`../docs/parser-contract.md`](../docs/parser-contract.md) for the parser
API/CST/diagnostics/probe/comparator,
[`../docs/native-linter.md`](../docs/native-linter.md) for the linter engine,
config, rules/directives, CLI formats, probe/comparator, and divergences,
[`../docs/native-formatter.md`](../docs/native-formatter.md) for the formatter
engine API, safety gates, CLI/config contract, probe/comparator, and divergences,
[`../docs/cli-contract.md`](../docs/cli-contract.md) for the shared CLI, and
[`../docs/native-test-runner.md`](../docs/native-test-runner.md) for the
native `gdtools test` runner.

## Layout and package boundaries

`workspace.blood` declares three product members plus the dev-only
`gdscriptprobe`, `lintprobe`, `formatprobe`, and `runtimeprobes` members:

| Package | Path | Responsibility | Depends on |
| --- | --- | --- | --- |
| `gdscript` | `packages/gdscript` | Lossless GDScript lexer/parser, CST/trivia, diagnostics, recovery | none |
| `gdtoolkit` | `packages/gdtoolkit` | Native linter engine/config/directives, formatter engine and safety checks; coverage planning | `gdscript`, `yaml` |
| `gdtools` | `packages/gdtools` | Shared config/CLI contract, config/discovery, filesystem, JSON, `lint` and `format` commands/reports, native test runner | `gdscript`, `gdtoolkit`, `toml` |
| `gdscriptprobe` | `packages/gdscriptprobe` | Dev-only parser observation probe for `compare-native-parser` | `gdscript` |
| `lintprobe` | `packages/lintprobe` | Dev-only linter observation probe for `compare-native-linter` | `gdscript`, `gdtoolkit` |
| `formatprobe` | `packages/formatprobe` | Dev-only formatter observation probe for `compare-native-formatter` | `gdscript`, `gdtoolkit` |
| `runtimeprobes` | `packages/runtimeprobes` | Dev-only Linux capability probes and self-child fixtures | `toml`, `yaml`, `watch` (`pkg/*`, with transitive `walk`) |

Dependency direction is one-way and acyclic: `gdscript` ← `gdtoolkit` ←
`gdtools`. `gdtools` is the only product package with an entry point
(`entry: "gdtools.main"`); `gdscriptprobe` (`entry: "gdscriptprobe.main"`),
`lintprobe` (`entry: "lintprobe.main"`), `formatprobe`
(`entry: "formatprobe.main"`), and `runtimeprobes`
(`entry: "runtimeprobes.main"`) have dev-only entry points. No product package
depends on `gdscriptprobe`, `lintprobe`, `formatprobe`, or `runtimeprobes`. Each
package exposes tested public surface (including the shared config/CLI contract
in `gdtools`) so workspace test discovery covers all seven members, including
the cross-package edges.

Capabilities are declared explicitly and kept minimal for the code present.
The `gdscript` grammar/lexer library declares no capabilities (std-only), and
its public API/diagnostic/CST contract is documented in
[`../docs/parser-contract.md`](../docs/parser-contract.md). The dev-only
`gdscriptprobe.main` entry point uses `std.sys.Env`, `std.sys.Stdio`, and
`std.sys.Fs` to read UTF-8 files and emit deterministic JSON; its manifest
declares `ffi: Ffi {}` and it depends only on `gdscript` (no Python/`compat`).
The dev-only `lintprobe.main` entry point uses `std.sys.Env`, `std.sys.Stdio`,
and `std.sys.Fs` to read a materialized gdlint YAML config and UTF-8 inputs and
emit deterministic JSON lint observations; its manifest declares
`ffi: Ffi {}` and it depends only on `gdscript` and `gdtoolkit` (no
Python/`compat`).
The dev-only `formatprobe.main` entry point uses `std.sys.Env`,
`std.sys.Stdio`, and `std.sys.Fs` to read UTF-8 inputs and emit deterministic
JSON formatter observations (`formatprobe --batch <path>...`); its manifest
declares `ffi: Ffi {}` and it depends only on `gdscript` and `gdtoolkit` (no
Python/`compat`).
The `gdtools.main` entry point uses `std.sys.Env` (for `std.os.args()`),
`std.sys.Stdio`, and `std.sys.Fs` (for project/config discovery and schema
output), plus `std.sys.Clock`, `std.sys.Process`, and `std.sys.Signals` for the
native test runner (run ids, child Godot processes, and interrupt handling),
and the locked pure-Blood `pkg/toml` dependency. The dev-only
`runtimeprobes.main` harness
declares only the capabilities its probes use (`std.sys.Env`,
`std.sys.Stdio`, `std.sys.Clock`, `std.sys.Process`, `std.sys.Fs`,
`std.sys.Signals`, `std.os.Libc` for watch), and its tests use explicit
`std.sys.SystemFs`/`std.sys.SystemEnv` (and `std.sys.Stdio.Null` for harness
checks). Its manifest declares `ffi: Ffi {}` for `std.os.Libc`. The dev-only
`watch` dependency declares `caps: [.Clock, .Env, .Fs], allow_ffi: true`, and
`workspace.blood` grants `Grant { via: ["watch", "walk"], caps: [.Env, .Fs],
allow_ffi: true }` for the transitive `walk` package. The product library
packages currently declare none.

## Development workflow

Run commands from `blood/`:

```bash
cd blood

blood check                                            # typecheck + ownership
blood lint                                             # lint findings
blood test                                             # package tests
blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe  # dev-only parser probe
blood build lintprobe.main -o .blood/bin/lintprobe     # dev-only linter probe
blood build formatprobe.main -o .blood/bin/formatprobe # dev-only formatter probe
blood build gdtools.main -o .blood/bin/gdtools         # standalone native binary
.blood/bin/gdtools --smoke                             # prints gdtools-dev-smoke-ok, exits 0
```

The build output paths are `blood/.blood/bin/gdtools`,
`blood/.blood/bin/gdscriptprobe`, `blood/.blood/bin/lintprobe`, and
`blood/.blood/bin/formatprobe` for the dev-only probes. Build caches and binaries under `blood/.blood/` are disposable
and gitignored.

## Native parser (`gdscript`) and probe (`gdscriptprobe`)

`packages/gdscript` implements the pure-Blood lossless GDScript lexer/parser
with structured diagnostics, recovery/error nodes, configurable safety limits,
and byte-exact reconstruction. Public entries (in `namespace gdscript`):
`lex`, `parse_strict`, `parse_strict_with_options`,
`parse_strict_parses_cleanly`, `parse_recover`, and
`parse_recover_with_options`, with `ParseOptions` (`max_nesting_depth = 1024`,
`max_diagnostics = 100`), `ParseResult`, `Cst`, and `ParseDiagnostic`.

`gdscriptprobe` is dev-only (not a product artifact; no product package depends
on it). It reads UTF-8 files and reports strict parse status, round-trip and
lossless flags, and the first strict diagnostic as deterministic JSON:

```bash
cd blood
.blood/bin/gdscriptprobe --batch path/to/file.gd
```

From the repository root, the pinned Python oracle compares the probe against
the committed parser baseline (487 corpus files plus 12 declared edge inputs,
499 checks total):

```bash
compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe
```

The full contract — public API, grammar/trivia/CST model, spans/locations,
diagnostic schema, recovery/limits, probe JSON schema/exit codes, comparator
behavior, intentional divergences, and Linux/RM-18 limits — is in
[`../docs/parser-contract.md`](../docs/parser-contract.md).

## Native linter (`gdtoolkit` and `lintprobe`)

`packages/gdtoolkit` implements the pure-Blood linter engine: pinned
`LintConfig`/`DEFAULT_CONFIG`, safe YAML config loading with structured
`ConfigError` results, the rule families in pinned order (design, format,
naming, `class-definitions-order`, basic, if/return), inline
`# gdlint: ignore/disable/enable` directives, and syntax-error mapping through
strict parsing. Public entries include `lint_code`, `lint_code_default`,
`lint_code_with_config_text`, `lint_source`, `default_config`,
`load_config_text`, and `config_is_disabled`.

`lintprobe` is dev-only (not a product artifact; no product package depends on
it). It reads a materialized gdlint YAML config and UTF-8 inputs and emits
deterministic JSON observations for `compare-native-linter`:

```bash
cd blood
blood build lintprobe.main -o .blood/bin/lintprobe
blood build gdtools.main -o .blood/bin/gdtools
cd ..
compat/.venv/bin/python -m gdtools_oracle compare-native-linter \
  --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools
```

The comparator checks 986 direct config/input observations (487 corpus + 6 edge
inputs under default and configured gdlint configs) plus 8 CLI runner
comparisons (`checked: 994`) against `compat/goldens/linter/baseline.json`.
The engine API, config/gdlintrc resolution, rules/directives, CLI options,
report formats, envelopes, errors, comparator details, intentional divergences
(structured config errors with exit 2, non-byte-matched interactive ANSI
styling, deterministic serial execution without persistent cache or parallel
workers), and format examples are in
[`../docs/native-linter.md`](../docs/native-linter.md).

## Native formatter (`gdtoolkit` and `formatprobe`)

`packages/gdtoolkit` also implements the pure-Blood GDScript formatter:
`format_code` / `format_code_default` (100-column wrap, tab indent by default,
`spaces_for_indent` API-only option) and `check_formatting_safety` /
`check_formatting_safety_default` with three safety gates in pinned order
(comment persistence, tree invariant, formatting stability), plus
`# gdformat: off/on` region restoration. `FormatResult` is `.Ok { code }` or
`.SyntaxError { error }`; `FormatSafetyResult` adds
`.CommentPersistenceViolation`, `.TreeInvariantViolation`, and
`.FormattingStabilityViolation`.

`formatprobe` is dev-only (not a product artifact; no product package depends on
it). It reads UTF-8 files and emits compact JSON observations
(`{"schema_version":1,"inputs":[{"path","status","code","error"}]}`) for
`compare-native-formatter`:

```bash
cd blood
blood build formatprobe.main -o .blood/bin/formatprobe
blood build gdtools.main -o .blood/bin/gdtools
cd ..
compat/.venv/bin/python -m gdtools_oracle compare-native-formatter \
  --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools
```

The comparator checks 460/460 exact UTF-8 formatted outputs and 27/27 canonical
structured errors (487 corpus observations), plus 3/3 runner goldens (`format`,
`check`, `diff`), reporting `checked: 490, mismatches: []`. The engine API,
safety gates, config/CLI options, mode/warning/diff/JSON-envelope/exit-code
behavior, comparator details, intentional divergences (serial no-cache/no-worker
execution while validating options, structured config errors, no standalone
`gdformat`, non-byte-matched ANSI styling and human-mode differences), and
deferred cache/parallel debt are in
[`../docs/native-formatter.md`](../docs/native-formatter.md).

## Native CLI (`gdtools`)

The `gdtools` executable implements the shared config/CLI contract documented
in [docs/cli-contract.md](../docs/cli-contract.md):

```bash
.blood/bin/gdtools config show                    # resolved config (table)
.blood/bin/gdtools config show --format toml      # exact normalized TOML
.blood/bin/gdtools config show --json             # pretty config JSON
.blood/bin/gdtools config validate                # schema + advisory path checks
.blood/bin/gdtools config schema -o schema.json   # exact JSON Schema output
.blood/bin/gdtools --json config validate         # one JSON envelope on stdout
.blood/bin/gdtools test                           # run the native GdToolsTest suites
.blood/bin/gdtools test --junit-xml results.xml   # write a JUnit report
.blood/bin/gdtools --json test                    # one JSON envelope with the payload
.blood/bin/gdtools lint path/to/file.gd           # lint GDScript files (text report)
.blood/bin/gdtools lint --report-format sarif .   # machine-readable lint report
.blood/bin/gdtools lint --lint-config gdlintrc .  # explicit gdlint config
.blood/bin/gdtools --json lint .                  # one JSON envelope with lint counts/issues
.blood/bin/gdtools format path/to/file.gd         # format GDScript files in place
.blood/bin/gdtools format --check .               # check without writing
.blood/bin/gdtools format --diff .                # print unified diffs without writing
.blood/bin/gdtools --json format .                # one JSON envelope with format counts/diffs
```

Run it from any directory inside a Godot project (a directory tree containing
`project.godot`), or pass `--project/-p DIRECTORY`. Root flags include
`--verbose/-v`, `--quiet/-q`, `--json`, and `--help`; `config show` also
accepts `--format toml` or `--json` (mutually exclusive; `--format` only
accepts `toml`), `test` accepts `PATHS...`, `--runtime`, `--suite`, `--test`,
`--tag`, `--test-timeout`, `--timeout`, `--junit-xml`, and `--no-exit-code`,
and `lint` accepts `PATHS...`, `--report-format [text|json|github-actions|sarif]`,
`--fix` (accepted read-only warning), `--lint-config PATH`, `-j/--jobs INTEGER`,
and `--no-cache`, and `format` accepts `PATHS...`, `--check`, `--diff`,
`-j/--jobs INTEGER RANGE [x>=1]`, and `--no-cache`.

`gdtools format` discovers `.gd` files with `format.exclude` (default
`["addons", ".godot", ".gd-tools", ".git"]`), formats with
`format.max_line_length` (default 100) using `gdtoolkit.format_code`, runs the
three `check_formatting_safety` gates before writing, and skips files with
pinned `Warning: Skipping <path>: <message>` warnings on syntax errors or safety
violations. `--check` checks without writing and reports files needing
formatting; `--diff` emits unified diffs without writing (human diff rendering
shows tabs as three spaces, while `data.diffs` keeps raw tabs). `--check` and
`--diff` conflict (exit 2). It exits 1 on skipped files or `--check` files
needing formatting, otherwise 0; root `--json` emits a `CommandOk` envelope
with `data` key order `files_checked, files_formatted, files_needing_format,
files_needing_format_paths, files_skipped, diffs, check, diff`. `--jobs`,
`--no-cache`, `format.jobs`, and `format.cache` are accepted and validated, but
execution is deterministic serial with no persistent cache or worker side
effects. See [`../docs/native-formatter.md`](../docs/native-formatter.md) and
[`../docs/cli-contract.md`](../docs/cli-contract.md).

`gdtools lint` resolves gdlint config from `--lint-config`, then project-root
`gdlintrc`/`.gdlintrc` (or walks upward from cwd outside a project), then
defaults; discovers `.gd` files with `lint.exclude` (default
`["addons", ".godot", ".gd-tools", ".git"]`), runs the deterministic serial
runner, emits strict non-TTY `text`/`json`/`sarif`/`github-actions` reports or
a single root v1 JSON envelope, and exits 0 (no issues), 1 (lint errors), or 2
(usage/config/discovery failures). See
[`../docs/native-linter.md`](../docs/native-linter.md) and
[`../docs/cli-contract.md`](../docs/cli-contract.md).

`gdtools test` runs the native runner: it resolves Godot (4.5+), auto-syncs the
bundled test and coverage addons into `addons/gd-tools-test/` and
`addons/gd-tools-coverage/`, discovers `GdToolsTest` suites, runs a protocol
preflight and then one Godot process per suite, and writes a JUnit report plus a
human or JSON result. The coverage addon is deployed because the engine addon
preloads `res://addons/gd-tools-coverage/coverage_core.gd`; a fresh project
without pre-staged addons compiles and runs suites after the CLI's own sync.
Setting `GODOT_BIN` points it at a real Godot binary. The coverage collector is
inert unless a plan is supplied: no `_GDTCoverage` autoload is registered and
`--coverage` is still rejected (RM-10/RM-12). The full contract — options,
discovery/filtering, the pipeline, both addons' sync semantics, JSON/JUnit
outputs, and the intentional divergences — is in
[docs/native-test-runner.md](../docs/native-test-runner.md).

Exit codes are 0 for success/warnings-only (including an all-skipped test run,
lint runs with no issues or no `.gd` files, and format runs with no skipped
files), 1 for schema/validation failures, failing tests, lint runs with errors,
and format runs with skipped files or `--check` files needing formatting, 2 for
config/usage/root, lint usage/config/discovery, format usage/config conflicts,
and runner-infrastructure exits, and 130 for an interrupted test run (see the
contract docs for the full tables, envelope shape, config defaults, and
discovery rules).

The binary still accepts the hidden internal `--smoke` flag, which prints
`gdtools-dev-smoke-ok` with exit 0 for startup/linkage/CI smoke checks. It is
absent from help and is not a user-facing command. `version`, `doctor`, and the
other lifecycle commands (`init`, `addons`, `clean`, `install-hooks`,
`completion`) are implemented as native-only commands; see
[docs/native-lifecycle.md](../docs/native-lifecycle.md). Release packaging and
signing remain deferred.

## Dev-only runtime probes (`runtimeprobes`)

`packages/runtimeprobes` is a Linux-only, dev-only capability spike for the
Blood 0.0.19 APIs needed by `gd-tools`. It is not a release artifact and no
product package depends on it (enforced by the `product packages do not depend
on runtimeprobes` test). The single binary dispatches probe suites and runs
deterministic self-child fixtures in the same binary, without Python or an
external sidecar.

Run from `blood/`:

```bash
cd blood

blood check
blood lint
blood test
blood build runtimeprobes.main -o .blood/bin/runtimeprobes

.blood/bin/runtimeprobes process
.blood/bin/runtimeprobes fs
.blood/bin/runtimeprobes data
.blood/bin/runtimeprobes cli
.blood/bin/runtimeprobes assets
.blood/bin/runtimeprobes watch
```

Probe suites print `PASS`/`GAP`/`FAIL` observations:
`PASS` is an asserted observation, `GAP` is an expected platform/library limit
that does not fail the suite, and `FAIL` is an assertion failure. A suite exits
nonzero when it records any `FAIL` observation (missing fixtures or property
failures also count as `FAIL`); expected GAPs alone still exit 0. The `data`
suite now executes real `pkg/yaml` parse/emit round-trip, Unicode,
empty/partial, invalid-input, and duplicate-key probes (5 PASS). The `watch`
suite now executes a bounded TempDir `pkg/watch` probe covering recursive
create/modify/delete/rename, coalescing/debounce, ignored paths, and clean
shutdown with TempDir cleanup (4 PASS). The measured capability matrix,
Linux-only evidence, workarounds, go/no-go gate, and Windows deferral are in
[docs/runtime-capabilities.md](../docs/runtime-capabilities.md).

`runtimeprobes` is retained as a dev-only revalidation asset, especially for
RM-18's future Windows validation once a Blood Windows release archive exists.
It is not part of the product CLI contract; `gdtools` and its contract doc are
the product surface, while `gdtools --smoke` remains a hidden smoke/CI marker.

## Toolchain pin

- **Blood:** 0.0.19 (pre-alpha), pinned in `.github/workflows/ci.yml` via
  `BLOOD_VERSION: "0.0.19"`.
- **Clang/LLD:** 18 (18.1.8 on the Linux development machine).

Blood 0.0.19 is pre-alpha; syntax, APIs, and cache formats may change between
releases.

## Linux CI status

`.github/workflows/ci.yml` defines two independent `ubuntu-latest` jobs:

- `linux` (unchanged, Python-free): pinned to Blood 0.0.19 and Clang/LLD 18, it
  runs `blood check`, `blood test`, builds `gdtools.main`, and performs the
  `--smoke` assertion.
- `contract`: provisions Python 3.11, runs `bash compat/bootstrap.sh`, and then
  checks the oracle manifest, verifies committed goldens, and runs the oracle
  unit tests. It also uses pinned Blood 0.0.19 (with Clang/LLD 18 and
  `blood pkg fetch`) to build `gdscriptprobe.main`, `lintprobe.main`,
  `formatprobe.main`, and `gdtools.main`, runs
  `compare-native-parser --binary blood/.blood/bin/gdscriptprobe`,
  `compare-native-linter --probe blood/.blood/bin/lintprobe --binary
  blood/.blood/bin/gdtools`, and
  `compare-native-formatter --probe blood/.blood/bin/formatprobe --binary
  blood/.blood/bin/gdtools`, so parser, linter, and formatter parity are
  enforced with pinned tooling while the `linux` job remains Python-free. It also runs
   `compare-native --binary blood/.blood/bin/gdtools`,
   `compare-native-test-runner --binary blood/.blood/bin/gdtools`,
   `compare-native-lifecycle --binary blood/.blood/bin/gdtools`, and
   `addon-assets --check`, enforcing all six native comparators plus the bundled
   addon asset check with pinned tooling. It never feeds
  Python or `compat/` into the `linux` job or the shipped binary; `compat/` is
  not present in either Blood package manifest.

- Remote `origin` (`https://github.com/mansyar/gd-tools-in-blood.git`) exists,
  and live CI/PR execution is exercised through the remote. Local Linux
  verification with pinned Godot 4.8 for the real-Godot integration suite is
  the authoritative evidence recorded here; no specific live GitHub Actions run
  status is asserted.
- CI is Linux-only. Windows is `Unverified` and deferred until Blood publishes
  a Windows release archive (roadmap item RM-18); there is no Windows job in
  the workflow yet.

## Build scope and runtime constraints

- Builds stay scoped to this workspace. On the memory-constrained development
  machine, prefer `blood check` and `blood test`; do not clone or build the full
  Blood compiler.
- Shipped code and tests are pure Blood using only `std.sys.Env`,
  `std.sys.Stdio`, `std.sys.Fs` (plus the std library and locked `pkg/toml`);
  there is no Python, subprocess fallback, network, or FFI in product code.
  Python appears only in the development/CI compatibility oracle and is never
  invoked by the Blood build, tests, CI smoke steps, or native binary.

## Limitations and repository hygiene

Out of scope for the current native implementation (the parser, linter,
formatter, shared config/CLI, and native test-runner vertical slice are
implemented):

- Coverage and watch behaviour, and their gd-tools commands; there is no
  standalone `gdformat` binary or indent CLI/config surface
  (`spaces_for_indent` is API-only). Linter and formatter cache hits, parallel
  worker scheduling, and interactive ANSI styling are deferred (both commands
  currently run deterministically and serially, and
  `--jobs`/`--no-cache`/`lint.jobs`/`lint.cache`/`format.jobs`/`format.cache` are
  accepted and validated without a persistent cache or parallel workers).
  Formatter config errors are structured `ConfigError` output without Python
  TOML parser detail, and human-mode usage/help and ANSI styling may differ
  while JSON envelopes, error codes/messages, data payloads, and runner
  observations match. The native test runner's
  deferred flags and surface (parallel,
  durations, coverage runs/thresholds/reports, watch/changed, snapshots,
  sharding, random order, isolation, compact mode, artifact-index publication,
  and coverage lifecycle extras such as `_GDTCoverage` autoload registration and
  lifecycle commands) are listed in
  [`../docs/native-test-runner.md`](../docs/native-test-runner.md). Deploying
  both the test and coverage addon files is implemented; the parser is
  syntax-only (no semantic AST/binding/type checking) and its intentional
  divergences are listed in
  [`../docs/parser-contract.md`](../docs/parser-contract.md).
- `version`/`doctor` and the other native lifecycle commands are implemented with
  native-only divergences documented in
  [`../docs/native-lifecycle.md`](../docs/native-lifecycle.md); coverage
  lifecycle extras, `--coverage`, watch, and release packaging remain deferred
  (RM-10/RM-12).
- Network update/addon checks (intentionally never performed; equivalent to
  `GD_TOOLS_NO_UPDATE_CHECK=1`).
- Release packaging and signing, and Windows/macOS validation. Linux is the
  authoritative platform; Windows validation is deferred under RM-18 (the
  parser/probe are portable in principle but Windows runtime validation is
  deferred, matching the parser contract).

Repository hygiene:

- Generated artifacts stay ignored: `blood/.blood/` (root and `blood/.gitignore`)
  and Conductor runtime state `.conductor/` (root `.gitignore`).
- `gd-tools/` is a read-only upstream Python reference snapshot and must remain
  unchanged. Verify with `git diff --exit-code main -- gd-tools` from the
  repository root.
