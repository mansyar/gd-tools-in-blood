# Blood workspace

This directory is the Blood workspace for the native `gd-tools` replacement.
It currently contains a minimal, verified foundation: three product packages,
a dev-only runtime probe member, a temporary development binary, and a pinned
Linux CI workflow. Feature work (parser, linter, formatter, test runner) is
tracked by later tracks.

## Layout and package boundaries

`workspace.blood` declares three product members plus the dev-only
`runtimeprobes` member:

| Package | Path | Responsibility | Depends on |
| --- | --- | --- | --- |
| `gdscript` | `packages/gdscript` | Lossless GDScript lexer/parser and diagnostics | none |
| `gdtoolkit` | `packages/gdtoolkit` | Formatter, linter, coverage planning | `gdscript` |
| `gdtools` | `packages/gdtools` | CLI, config/discovery, filesystem, process, JSON, watch | `gdscript`, `gdtoolkit` |
| `runtimeprobes` | `packages/runtimeprobes` | Dev-only Linux capability probes and self-child fixtures | `toml`, `yaml`, `watch` (`pkg/*`, with transitive `walk`) |

Dependency direction is one-way and acyclic: `gdscript` ← `gdtoolkit` ←
`gdtools`. `gdtools` is the only product package with an entry point
(`entry: "gdtools.main"`); `runtimeprobes` has a dev-only entry point
(`entry: "runtimeprobes.main"`). No product package depends on `runtimeprobes`.
Each package currently exposes a minimal public marker and at least one
runnable test so workspace test discovery covers all four members, including
the cross-package edges.

Capabilities are declared explicitly and kept minimal for the code present.
The temporary `gdtools.main` entry point uses just `std.sys.Env` (for
`std.os.args()`) and `std.sys.Stdio`. The dev-only `runtimeprobes.main` harness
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
blood build gdtools.main -o .blood/bin/gdtools         # standalone development binary
.blood/bin/gdtools --smoke                             # prints gdtools-dev-smoke-ok, exits 0
```

The build output path is `blood/.blood/bin/gdtools`. Build caches and binaries
under `blood/.blood/` are disposable and gitignored.

## Temporary development binary

The `gdtools` executable is a temporary internal development artifact, not a
release artifact. Its only behaviour is the internal `--smoke` path, which
proves startup and workspace linkage and prints the marker
`gdtools-dev-smoke-ok` with exit status 0. It exposes no gd-tools compatibility
command or CLI contract and will be replaced by the real CLI in later tracks.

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
It is not part of the product CLI contract, and `gdtools --smoke` remains the
only development binary contract.

## Toolchain pin

- **Blood:** 0.0.19 (pre-alpha), pinned in `.github/workflows/ci.yml` via
  `BLOOD_VERSION: "0.0.19"`.
- **Clang/LLD:** 18 (18.1.8 on the Linux development machine).

Blood 0.0.19 is pre-alpha; syntax, APIs, and cache formats may change between
releases.

## Linux CI status

`.github/workflows/ci.yml` defines a single `ubuntu-latest` job pinned to Blood
0.0.19 and Clang/LLD 18. It runs `blood check`, `blood test`, the build command
above, and the `--smoke` step, without invoking Python.

- The repository currently has no git remote, so live GitHub Actions execution
  is pending. Local Linux verification provides the current evidence.
- CI is Linux-only. Windows validation is deferred until Blood publishes a
  Windows release archive (roadmap item RM-18); there is no Windows job in the
  workflow yet.

## Build scope and runtime constraints

- Builds stay scoped to this workspace. On the memory-constrained development
  machine, prefer `blood check` and `blood test`; do not clone or build the full
  Blood compiler.
- Shipped code and tests are pure Blood; Python appears only in the future
  development/CI compatibility oracle and is never invoked by the Blood build,
  tests, CI smoke steps, or development binary.

## Limitations and repository hygiene

Out of scope for this foundation track:

- Parser, linter, formatter, test-runner, coverage, and watch behaviour, and any
  gd-tools command behaviour.
- The compatibility oracle harness and fixtures.
- `version`/`doctor` contracts and lifecycle commands.
- Release packaging and signing, and Windows/macOS validation.

Repository hygiene:

- Generated artifacts stay ignored: `blood/.blood/` (root and `blood/.gitignore`)
  and Conductor runtime state `.conductor/` (root `.gitignore`).
- `gd-tools/` is a read-only upstream Python reference snapshot and must remain
  unchanged. Verify with `git diff --exit-code main -- gd-tools` from the
  repository root.
