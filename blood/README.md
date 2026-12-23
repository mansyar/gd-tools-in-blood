# Blood workspace

This directory is the Blood workspace for the native `gd-tools` replacement.
It contains three product packages (including `gdtools`, which implements the
shared config/CLI contract), a dev-only runtime probe member, and pinned Linux
CI. Remaining feature work (parser, linter, formatter, test runner, coverage)
is tracked by later tracks. The authoritative shared CLI contract reference is
[`../docs/cli-contract.md`](../docs/cli-contract.md).

## Layout and package boundaries

`workspace.blood` declares three product members plus the dev-only
`runtimeprobes` member:

| Package | Path | Responsibility | Depends on |
| --- | --- | --- | --- |
| `gdscript` | `packages/gdscript` | Lossless GDScript lexer/parser and diagnostics | none |
| `gdtoolkit` | `packages/gdtoolkit` | Formatter, linter, coverage planning | `gdscript` |
| `gdtools` | `packages/gdtools` | Shared config/CLI contract, config/discovery, filesystem, JSON | `gdscript`, `gdtoolkit`, `toml` |
| `runtimeprobes` | `packages/runtimeprobes` | Dev-only Linux capability probes and self-child fixtures | `toml`, `yaml`, `watch` (`pkg/*`, with transitive `walk`) |

Dependency direction is one-way and acyclic: `gdscript` ← `gdtoolkit` ←
`gdtools`. `gdtools` is the only product package with an entry point
(`entry: "gdtools.main"`); `runtimeprobes` has a dev-only entry point
(`entry: "runtimeprobes.main"`). No product package depends on `runtimeprobes`.
Each package exposes tested public surface (including the shared config/CLI
contract in `gdtools`) so workspace test discovery covers all four members,
including the cross-package edges.

Capabilities are declared explicitly and kept minimal for the code present.
The `gdtools.main` entry point uses only `std.sys.Env` (for `std.os.args()`),
`std.sys.Stdio`, and `std.sys.Fs` (for project/config discovery and schema
output), plus the locked pure-Blood `pkg/toml` dependency. The dev-only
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
blood build gdtools.main -o .blood/bin/gdtools         # standalone native binary
.blood/bin/gdtools --smoke                             # prints gdtools-dev-smoke-ok, exits 0
```

The build output path is `blood/.blood/bin/gdtools`. Build caches and binaries
under `blood/.blood/` are disposable and gitignored.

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
```

Run it from any directory inside a Godot project (a directory tree containing
`project.godot`), or pass `--project/-p DIRECTORY`. Root flags include
`--verbose/-v`, `--quiet/-q`, `--json`, and `--help`; `config show` also
accepts `--format toml` or `--json` (mutually exclusive; `--format` only
accepts `toml`).
Exit codes are 0 for success/warnings-only, 1 for schema/validation failures,
and 2 for config/usage/root contract exits (see the contract doc for the full
table, envelope shape, config defaults, and discovery rules).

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

- `linux` (unchanged): pinned to Blood 0.0.19 and Clang/LLD 18, it runs
  `blood check`, `blood test`, the build command above, and the `--smoke` step,
  without invoking Python.
- `contract`: provisions Python 3.11, runs `bash compat/bootstrap.sh`, then
  checks the oracle manifest, verifies committed goldens, and runs the oracle
  unit tests. It never feeds Python or `compat/` into the `linux` job or the
  shipped binary.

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

Out of scope for the current native config/CLI implementation:

- Parser, linter, formatter, test-runner, coverage, and watch behaviour, and
  their gd-tools commands.
- `version`/`doctor` contracts, release identity, and lifecycle/packaging
  commands (deferred under RM-12).
- Network update/addon checks (intentionally never performed; equivalent to
  `GD_TOOLS_NO_UPDATE_CHECK=1`).
- Release packaging and signing, and Windows/macOS validation. Linux is the
  authoritative platform; Windows validation is deferred under RM-18.

Repository hygiene:

- Generated artifacts stay ignored: `blood/.blood/` (root and `blood/.gitignore`)
  and Conductor runtime state `.conductor/` (root `.gitignore`).
- `gd-tools/` is a read-only upstream Python reference snapshot and must remain
  unchanged. Verify with `git diff --exit-code main -- gd-tools` from the
  repository root.
