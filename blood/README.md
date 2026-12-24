# Blood workspace

This directory is the Blood workspace for the native `gd-tools` replacement.
It contains three product packages (including `gdscript`, the implemented
lossless GDScript parser, and `gdtools`, which implements the shared config/CLI
contract and the native test runner), two dev-only members (`gdscriptprobe`
and `runtimeprobes`), and pinned Linux CI. Remaining feature work (linter,
formatter, coverage) is tracked by later tracks. Authoritative contracts:
[`../docs/parser-contract.md`](../docs/parser-contract.md) for the parser
API/CST/diagnostics/probe/comparator,
[`../docs/cli-contract.md`](../docs/cli-contract.md) for the shared CLI, and
[`../docs/native-test-runner.md`](../docs/native-test-runner.md) for the
native `gdtools test` runner.

## Layout and package boundaries

`workspace.blood` declares three product members plus the dev-only
`gdscriptprobe` and `runtimeprobes` members:

| Package | Path | Responsibility | Depends on |
| --- | --- | --- | --- |
| `gdscript` | `packages/gdscript` | Lossless GDScript lexer/parser, CST/trivia, diagnostics, recovery | none |
| `gdtoolkit` | `packages/gdtoolkit` | Formatter, linter, coverage planning | `gdscript` |
| `gdtools` | `packages/gdtools` | Shared config/CLI contract, config/discovery, filesystem, JSON, native test runner | `gdscript`, `gdtoolkit`, `toml` |
| `gdscriptprobe` | `packages/gdscriptprobe` | Dev-only parser observation probe for `compare-native-parser` | `gdscript` |
| `runtimeprobes` | `packages/runtimeprobes` | Dev-only Linux capability probes and self-child fixtures | `toml`, `yaml`, `watch` (`pkg/*`, with transitive `walk`) |

Dependency direction is one-way and acyclic: `gdscript` ← `gdtoolkit` ←
`gdtools`. `gdtools` is the only product package with an entry point
(`entry: "gdtools.main"`); `gdscriptprobe` (`entry: "gdscriptprobe.main"`) and
`runtimeprobes` (`entry: "runtimeprobes.main"`) have dev-only entry points. No
product package depends on `gdscriptprobe` or `runtimeprobes`. Each package
exposes tested public surface (including the shared config/CLI contract in
`gdtools`) so workspace test discovery covers all five members, including the
cross-package edges.

Capabilities are declared explicitly and kept minimal for the code present.
The `gdscript` grammar/lexer library declares no capabilities (std-only), and
its public API/diagnostic/CST contract is documented in
[`../docs/parser-contract.md`](../docs/parser-contract.md). The dev-only
`gdscriptprobe.main` entry point uses `std.sys.Env`, `std.sys.Stdio`, and
`std.sys.Fs` to read UTF-8 files and emit deterministic JSON; its manifest
declares `ffi: Ffi {}` and it depends only on `gdscript` (no Python/`compat`).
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
blood build gdtools.main -o .blood/bin/gdtools         # standalone native binary
.blood/bin/gdtools --smoke                             # prints gdtools-dev-smoke-ok, exits 0
```

The build output path is `blood/.blood/bin/gdtools` (and
`blood/.blood/bin/gdscriptprobe` for the dev-only probe). Build caches and
binaries under `blood/.blood/` are disposable and gitignored.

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
```

Run it from any directory inside a Godot project (a directory tree containing
`project.godot`), or pass `--project/-p DIRECTORY`. Root flags include
`--verbose/-v`, `--quiet/-q`, `--json`, and `--help`; `config show` also
accepts `--format toml` or `--json` (mutually exclusive; `--format` only
accepts `toml`), and `test` accepts `PATHS...`, `--runtime`, `--suite`, `--test`,
`--tag`, `--test-timeout`, `--timeout`, `--junit-xml`, and `--no-exit-code`.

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

Exit codes are 0 for success/warnings-only (including an all-skipped run), 1 for
schema/validation failures and failing tests, 2 for config/usage/root and
runner-infrastructure exits, and 130 for an interrupted run (see the contract
docs for the full tables, envelope shape, config defaults, and discovery rules).

The binary still accepts the hidden internal `--smoke` flag, which prints
`gdtools-dev-smoke-ok` with exit 0 for startup/linkage/CI smoke checks. It is
absent from help and is not a user-facing command. `version`, `doctor`, and
release packaging are deferred (RM-12).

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
  `blood pkg fetch`) to build `gdscriptprobe.main` and run
  `compare-native-parser --binary blood/.blood/bin/gdscriptprobe`, so parser
  parity is enforced with pinned tooling while the `linux` job remains
  Python-free. It never feeds Python or `compat/` into the `linux` job or the
  shipped binary; `compat/` is not present in either Blood package manifest.

- The repository currently has no git remote, so live GitHub Actions execution
  is pending. Local Linux verification provides the current evidence.
- CI is Linux-only. Windows validation is deferred until Blood publishes a
  Windows release archive (roadmap item RM-18); there is no Windows job in the
  workflow yet.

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

Out of scope for the current native implementation (the parser, shared
config/CLI, and the native test-runner vertical slice are implemented):

- Linter, formatter, coverage, and watch behaviour, and their gd-tools
  commands. The native test runner's deferred flags and surface (parallel,
  durations, coverage runs/thresholds/reports, watch/changed, snapshots,
  sharding, random order, isolation, compact mode, artifact-index publication,
  and coverage lifecycle extras such as `_GDTCoverage` autoload registration and
  lifecycle commands) are listed in
  [`../docs/native-test-runner.md`](../docs/native-test-runner.md). Deploying
  both the test and coverage addon files is implemented; the parser is
  syntax-only (no semantic AST/binding/type checking) and its intentional
  divergences are listed in
  [`../docs/parser-contract.md`](../docs/parser-contract.md).
- `version`/`doctor` contracts, release identity, and lifecycle/packaging
  commands (deferred under RM-12).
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
