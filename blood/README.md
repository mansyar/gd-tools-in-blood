# Blood workspace

This directory is the Blood workspace for the native `gd-tools` replacement.
It currently contains a minimal, verified foundation: three packages, a
temporary development binary, and a pinned Linux CI workflow. Feature work
(parser, linter, formatter, test runner) is tracked by later tracks.

## Layout and package boundaries

`workspace.blood` declares three members:

| Package | Path | Responsibility | Depends on |
| --- | --- | --- | --- |
| `gdscript` | `packages/gdscript` | Lossless GDScript lexer/parser and diagnostics | none |
| `gdtoolkit` | `packages/gdtoolkit` | Formatter, linter, coverage planning | `gdscript` |
| `gdtools` | `packages/gdtools` | CLI, config/discovery, filesystem, process, JSON, watch | `gdscript`, `gdtoolkit` |

Dependency direction is one-way and acyclic: `gdscript` ← `gdtoolkit` ←
`gdtools`. `gdtools` is the only package with an entry point
(`entry: "gdtools.main"`). Each package currently exposes a minimal public
marker and at least one runnable test so workspace test discovery covers all
three members, including the cross-package edges.

Capabilities are declared explicitly and kept minimal for the code present.
Only the temporary `gdtools.main` entry point needs capabilities, and it uses
just `std.sys.Env` (for `std.os.args()`) and `std.sys.Stdio`. The library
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
