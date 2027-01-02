# gd-tools in Blood

Rebuilding [`gd-tools`](https://github.com/mansyar/gd-tools) and the parts of
[`gdtoolkit`](https://github.com/godotengine/gdtoolkit) it depends on in
[Blood](https://github.com/anomalyco/blood) — Anomaly's pre-alpha systems
language.

**Status:** first-release ready (2027-01-02), built with pinned Blood **0.0.23**.
The pure-Blood lossless GDScript lexer/parser (`gdscript`), the native
linter/search and formatter toolkit (`gdtoolkit`), the shared
config/CLI/discovery slice, native test runner, combined `check` workflow, and
lifecycle commands (`gdtools`, including `gdtools check`, `gdtools lint`,
`gdtools format`, `gdtools test` with `--watch`/`--changed`/`--base`,
`gdtools coverage`, `version`, `doctor`, `init`, `addons`, `clean`,
`install-hooks`, and `completion`), the dev-only parser/linter/formatter
observation probes (`gdscriptprobe`, `lintprobe`, `formatprobe`), and runtime
capability probes (`runtimeprobes`) are implemented and tested on Linux, with
the native `--release` binary and checksummed distribution validated on both
Linux x86_64 and native Windows x86_64. The pinned Python/gdtoolkit
compatibility harness under `compat/` verifies goldens and native parity for
all six comparators: `compare-native`, `compare-native-parser`,
`compare-native-test-runner`, `compare-native-linter`,
`compare-native-formatter`, and `compare-native-lifecycle`, plus
`addon-assets --check`. All six comparators and `addon-assets --check` are
enforced in the Linux `contract` CI job while the `linux` Blood job remains
Python-free; remote `origin` exists
(`https://github.com/mansyar/gd-tools-in-blood.git`) and live CI/PR execution
is exercised through the remote. Doctor's `Legacy GUT` check is byte-faithful
to the pinned Python oracle for arbitrary `extends ... GutTest` whitespace and
`addons/gut` directory-kind, verified by six additive lifecycle vectors outside
the unchanged golden baseline. The native coverage planner, runtime collection,
six report formats, and `coverage` command group are implemented and verified
against the pinned coverage goldens. Persistent preflight/import caches,
parallel Godot workers, and the RM-11 combined `check` / `--watch` /
`--changed` workflow are shipped (RM-28, RM-29, RM-11). Permanent Windows CI
and MSI packaging remain deferred (RM-18); native Windows release packaging
and validation on a Windows x86_64 host are complete for this release.
Local Linux verification with pinned Godot 4.8 for the real-Godot integration
suite is the authoritative evidence; no specific live GitHub Actions run
status is asserted here.

Authoritative contracts: [`docs/parser-contract.md`](docs/parser-contract.md)
(parser API, CST/trivia, diagnostics, recovery/limits, probe/comparator),
[`docs/native-linter.md`](docs/native-linter.md) (linter engine API, config,
rules/directives, CLI, formats, probe/comparator, divergences),
[`docs/native-formatter.md`](docs/native-formatter.md) (formatter engine API,
safety gates, config/CLI, probe/comparator, divergences),
[`docs/cli-contract.md`](docs/cli-contract.md) (shared config/CLI contract),
[`docs/native-test-runner.md`](docs/native-test-runner.md) (`test` command and
runtime pipeline),
[`docs/native-watch-and-check.md`](docs/native-watch-and-check.md) (`check`,
`--watch`, `--changed`, and `--base` workflow contract),
[`docs/native-coverage.md`](docs/native-coverage.md) (coverage planner,
`[coverage]` config, runtime collection, six reports, `coverage` CLI group,
caches, and verification),
[`docs/native-lifecycle.md`](docs/native-lifecycle.md) (lifecycle commands,
release identity, doctor, and native-only divergences), and
[`docs/runtime-capabilities.md`](docs/runtime-capabilities.md) (initial Linux
runtime capability spike; superseded for Windows release status by
[`verification/windows.md`](verification/windows.md)).

## Releases, installation, and legal notices

First-release artifacts are produced by
[`.github/workflows/release.yml`](.github/workflows/release.yml) on `v*` tags
(and on `workflow_dispatch` as run-scoped workflow artifacts), with Linux and
Windows jobs both pinning Blood `0.0.23`. Supported release platforms are
**Linux x86_64** (`gdtools-0.1.0-linux-x86_64.tar.gz`) and **native Windows
x86_64** (`gdtools-0.1.0-windows-x86_64.zip`). The Windows binary is built on
Windows, not cross-compiled from Linux.

Each release archive contains the standalone native binary (`gdtools` or
`gdtools.exe`), `LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.md`, and
`SHA256SUMS`. Downloads are published alongside platform-scoped checksum files
(`gdtools-linux-x86_64-SHA256SUMS.txt`,
`gdtools-windows-x86_64-SHA256SUMS.txt`) and `ALL-SHA256SUMS.txt`.

From a directory containing the downloaded release assets (archive and
`SHA256SUMS` files together):

```bash
# Linux x86_64 — verify the archive, extract, then verify bundled files
sha256sum -c ALL-SHA256SUMS.txt                 # or gdtools-linux-x86_64-SHA256SUMS.txt
tar -xzf gdtools-0.1.0-linux-x86_64.tar.gz
(cd gdtools-0.1.0-linux-x86_64 && sha256sum -c SHA256SUMS)
./gdtools-0.1.0-linux-x86_64/gdtools --smoke   # prints gdtools-dev-smoke-ok
```

```powershell
# Windows x86_64 (PowerShell) — verify the archive, extract, then verify bundled files
Get-FileHash gdtools-0.1.0-windows-x86_64.zip -Algorithm SHA256
# Compare against the archive entry in gdtools-windows-x86_64-SHA256SUMS.txt, then:
Expand-Archive gdtools-0.1.0-windows-x86_64.zip -DestinationPath .
Push-Location gdtools-0.1.0-windows-x86_64
try {
  Get-Content SHA256SUMS | ForEach-Object {
    $h, $f = $_ -split '  ', 2
    if ((Get-FileHash $f -Algorithm SHA256).Hash.ToLowerInvariant() -ne $h) { throw "checksum mismatch: $f" }
  }
} finally { Pop-Location }
.\gdtools-0.1.0-windows-x86_64\gdtools.exe --smoke   # prints gdtools-dev-smoke-ok
```

`--smoke` is a hidden release validation flag that prints exactly
`gdtools-dev-smoke-ok` (one line) and does not appear in `--help`. Release
scripts (`scripts/release.sh linux`, `scripts/release-verify.sh linux`, and
on Windows `powershell -NoProfile -ExecutionPolicy Bypass -File
scripts/release.ps1 -Platform windows`) check `--smoke`, `--help` /
`--version` / `version` / `doctor`, and `SHA256SUMS` automatically.

To build from source, install pinned Blood `0.0.23` (Clang/LLD 18 on Linux),
then run `blood pkg fetch`, `blood check`, `blood test`, and
`blood build gdtools.main --release -o <path>` from `blood/`.

Licensing: see [`LICENSE`](LICENSE) (MIT, `Copyright (c) 2026 Anomaly`) and
[`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md) for Blood, upstream
`mansyar`/gd-tools, `gdtoolkit`, Unicode License V3, notcurses Apache 2.0,
pinned addon `.gd` assets, coverage HTML templates, and the no-trademark
statement. Both notice files travel inside every release archive.

## Goal

A full Blood replacement of:

- the `gd-tools` Python CLI (~26.8k LOC across 87 files in `src/gd_tools`)
- the `gdtoolkit` pieces `gd-tools` relies on: GDScript parser, linter and
  formatter (~5.4k LOC + Lark grammar), so the result is a single native binary
  with no Python runtime

What stays as-is:

- The in-Godot GDScript addons (`GdToolsTest`, coverage collector, editor
  plugin) — these live inside the Godot project and keep running on GDScript.
- `gd-tools`'s observable behaviour. The existing Python implementation and
  its ~72k-line test suite are the compatibility oracle.

## Scope (from the prior "Blood language for AI agents" thread)

| Piece | Current size | Blood replacement? |
|---|---:|---|
| `gd-tools` Python CLI | ~26.8k LOC / 87 files | Yes |
| `gdtoolkit` core | ~5.4k LOC + Lark grammar | Yes, for a pure-Blood binary |
| — parser | ~353 Python LOC + ~326-line grammar | Yes — will be much larger once indentation, comments, spans and error recovery are included |
| — formatter | ~3,474 LOC | Yes — highest risk (comment handling and safety checks) |
| — linter | ~1,617 LOC, ~22 check families | Yes |
| GDScript addons (`GdToolsTest`, coverage collector, editor plugin) | ~8k lines | No — stays GDScript |
| Python test suite | ~72k LOC | Compatibility oracle, then ported |

Working verdict from that thread: this is a **6–12 month small-team project**,
with the **parser as the critical path** and the **formatter as the riskiest
part**. The plan is to port incrementally and keep a Python sidecar (or
`gdtoolkit`) until each native piece is proven.

## Layout

```
gd-tools-in-blood/
├── README.md        ← this brief
├── AGENTS.md        ← notes for agents working in this repo
├── blood/           ← Blood workspace (workspace.blood)
│   ├── AGENTS.md
│   ├── workspace.blood
│   ├── packages/    ← gdscript, gdtoolkit, gdtools, gdscriptprobe, lintprobe, formatprobe, runtimeprobes
│   └── README.md    ← package boundaries, commands, CI status
├── compat/          ← dev/CI-only Python/gdtoolkit oracle (venv, corpus, goldens, CLI)
├── docs/            ← parser-contract.md, native-linter.md, native-formatter.md, cli-contract.md, native-test-runner.md, native-watch-and-check.md, native-coverage.md, native-lifecycle.md, runtime-capabilities.md
├── conductor/       ← Conductor tracks, specs, plans, verification evidence
├── scripts/         ← release.sh, release-verify.sh, release.ps1
├── verification/    ← parity-sweep.md, notices.md, linux.md, windows.md, integrated.md
├── LICENSE          ← MIT License (Copyright (c) 2026 Anomaly)
├── THIRD-PARTY-NOTICES.md ← upstream/toolchain licences and notices
├── .github/workflows/ci.yml      ← Linux Blood job + Python contract/parity job
├── .github/workflows/release.yml ← tagged/manual Linux + Windows release jobs
└── gd-tools/        ← upstream Python snapshot, unmodified reference
```

- `gd-tools/` is a **read-only reference snapshot** of
  `mansyar/gd-tools@1d8cbac3a9b11d8de90f8b698a460575f3c0800d`
  (2026-12-22, main). Its `.git` directory was removed so the whole project is
  one repo; fetch upstream separately if you need newer history.
- `blood/` is the Blood workspace. Product/package boundaries and commands are
  documented in [`blood/README.md`](blood/README.md); the parser contract is in
  [`docs/parser-contract.md`](docs/parser-contract.md); the compatibility
  harness commands, comparator workflow, and limitations are in
  [`compat/README.md`](compat/README.md).
- `compat/` is development/CI-only. No product Blood package or shipped binary
  depends on Python or `compat/`.

## Environment on this machine (updated 2027-01-02)

| Tool | State |
|---|---|
| Blood | Pinned **0.0.23** for all checks, builds, CI, and releases: `BLOOD_TOOLCHAIN=0.0.23 blood ...` (or `/tmp/opencode/blood-0.0.23/blood`) on Linux, and the SHA256-verified `blood-0.0.23-windows-x86_64.zip` on Windows. The default `blood` on this Linux PATH is still `0.0.19` (`/root/.blood`), so set `BLOOD_TOOLCHAIN=0.0.23` explicitly; release archive SHA-256 verified. |
| Clang / LLD | **18.1.8** (`/usr/local/bin/clang`, `clang++`, `lld`, `ld.lld`), installed from apt.llvm.org; `.github/workflows/ci.yml` and `.github/workflows/release.yml` pin `clang-18`/`lld-18`. Blood requires Clang 16+. |
| Host | Ubuntu 22.04.5, kernel 5.15, x86-64, AMD EPYC with AVX2 + BMI2 (x86-64-v3), glibc 2.35, 4 cores |
| Memory | 5.9 GB RAM + 4 GB swapfile (`vm.swappiness=10`). ~2.3 GB RAM available in practice — the box also runs 32 Docker/Coolify containers and the T3/opencode stack. |
| Disk | ~66 GB free |

Smoke test already passed on this machine: `blood check` (0.6 s),
`blood run` (`hello from hello`, 0.6 s), `blood test` (1 passed, 1.3 s).

### Blood resources

- Skill and guides shipped with the toolchain:
  - `/root/.blood/default/share/skill/SKILL.md`
  - `/root/.blood/default/share/skill/references/language.md`
  - `/root/.blood/default/share/skill/references/traps.md`
  - `/root/.blood/default/share/skill/references/errors.md`
  - `/root/.blood/default/share/skill/examples/` (hello, tour, idioms, cli, …)
- CLI: `blood guide`, `blood guide std`, `blood guide list`, `blood <verb> -h`
- Upstream repo (for docs/source reference when needed): <https://github.com/anomalyco/blood>
- `llms-full.txt`: <https://blood-lang.org/llms-full.txt>

### Constraints and cautions

- **Memory is the scarce resource.** Prefer `blood check` / small package
  builds. Do **not** clone the full ~3.67M-line Blood repo and build it here;
  if a heavy command is unavoidable, cap it, e.g.
  `systemd-run --scope -p MemoryHigh=2G -p MemoryMax=3G -- blood build …`.
  Stopping a few idle containers frees 0.7–1 GB if needed.
- **Blood is pre-alpha (pinned 0.0.23):**
  - no backward compatibility before 1.0; syntax, APIs and cache formats will
    change; `blood update` pulls newer releases explicitly
  - ownership checker has known gaps; safe Blood can call trusted native code
    via `allow_ffi: true`
  - known release-note bug: in `f(p, g(mut p))`, `f` may see `p` after `g`
    mutates it — copy/clone first
  - cryptography/TLS packages are unaudited (not relevant to this CLI, but note
    it before adding HTTP/auth features)
  - build caches under `.blood/` are disposable; delete untrusted ones
- **CPU:** load is typically 2–3 on 4 cores from the containers, so
  sub-second incremental checks are fine but long release builds contend.
- Only this machine's toolchain is set up: `clang-18`/`lld-18` from apt.llvm.org
  and `/usr/local/bin/blood -> /root/.blood/bin/blood`.

## Working commands

Set `BLOOD_TOOLCHAIN=0.0.23` (or use `/tmp/opencode/blood-0.0.23/blood`) for
all Blood commands on this Linux host; CI and the release workflow pin Blood
`0.0.23` and Clang/LLD 18.

```bash
# Blood workspace (from blood/)
cd blood
blood check                                                   # typecheck + ownership
blood lint                                                    # lint findings
blood test                                                    # parser/tooling/CLI tests
blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe    # dev-only parser probe
blood build lintprobe.main -o .blood/bin/lintprobe            # dev-only linter probe
blood build formatprobe.main -o .blood/bin/formatprobe        # dev-only formatter probe
blood build gdtools.main -o .blood/bin/gdtools                # standalone native CLI
.blood/bin/gdtools --smoke                                    # hidden smoke marker
.blood/bin/gdtools check                                      # format check + lint + test in sequence
.blood/bin/gdtools check --changed --base main                # check only stages affected by a PR diff
.blood/bin/gdtools lint path/to/script.gd                     # lint GDScript files
.blood/bin/gdtools format path/to/script.gd                   # format GDScript files
.blood/bin/gdtools test                                       # native Godot test runner
.blood/bin/gdtools test --changed                             # run suites affected by git changes
.blood/bin/gdtools test --watch                               # watch files and re-run affected suites
.blood/bin/gdtools version                                    # native release identity
.blood/bin/gdtools doctor                                     # native environment checks

# Compatibility/parity harness (from repository root, after bash compat/bootstrap.sh)
compat/.venv/bin/python -m gdtools_oracle manifest --check
compat/.venv/bin/python -m gdtools_oracle verify
compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe
compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle addon-assets --check
GODOT_BIN=/path/to/godot compat/.venv/bin/python -m unittest discover -s compat/tests

# Release packaging (repository root, pinned Blood 0.0.23)
bash scripts/release.sh linux && bash scripts/release-verify.sh linux
# Native Windows: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows
```

Parser parity currently checks all 487 corpus files plus 12 declared edge inputs
(461 corpus ok / 26 corpus errors; 5 edge ok / 7 edge errors). Linter parity
checks 986 direct config/input observations (487 corpus + 6 edge inputs under
default and configured gdlint configs) plus 8 runner comparisons
(`checked: 994`). Formatter parity checks 460/460 exact UTF-8 formatted outputs
and 27/27 canonical structured errors (487 corpus observations) plus 3/3 runner
goldens (`format`, `check`, `diff`), with
`compare-native-formatter` reporting `checked: 490, mismatches: []`. CLI
contract parity checks 98 vectors (`compare-native`), test-runner parity checks
19 vectors (`compare-native-test-runner`), lifecycle parity checks 37 vectors
across 7 suites (`compare-native-lifecycle`) plus 6 additive legacy-GUT vectors
outside the golden baseline, and `addon-assets --check` pins
the eleven bundled `.gd` addon files. The RM-11 additive watch/check contract
suite (`GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest
compat.tests.test_watch_check_contract`) replays 27 consolidated native CLI
vectors byte-for-byte against the Python oracle and verifies SHA-256 digests of
all seven pinned baselines. All of these are enforced in CI's Linux
`contract` job with pinned Blood 0.0.23; `origin` exists and live CI/PR runs
are exercised through the remote. See
[`docs/parser-contract.md`](docs/parser-contract.md) for the public API,
grammar/trivia/CST model, spans/locations, diagnostic schema, recovery and
limits, probe/comparator workflow, and documented divergences,
[`docs/native-linter.md`](docs/native-linter.md) for the linter contract,
[`docs/native-formatter.md`](docs/native-formatter.md) for the formatter
contract, [`docs/native-lifecycle.md`](docs/native-lifecycle.md) for
lifecycle commands and divergences, and
[`docs/native-watch-and-check.md`](docs/native-watch-and-check.md) for the
combined `check`/`--watch`/`--changed` workflow.

## Open questions for the design thread

_Most strategy questions below were resolved during foundation and parser
tracks; kept as historical context. Current status and contracts are in
`docs/parser-contract.md`, `docs/native-linter.md`,
`docs/native-formatter.md`, `docs/cli-contract.md`,
`docs/native-test-runner.md`, `docs/native-watch-and-check.md`,
`blood/README.md`, and `compat/README.md`._

1. **Package layout** in `blood/workspace.blood`: single `gd-tools` package vs
   split (`gdtoolkit`-equivalent parser/linter/formatter packages + `gd-tools`
   CLI + shared config/JSON packages). What depends on what?
2. **Migration order**: which `gd-tools` commands are pure orchestration (easy,
   high value, no parser needed) vs which need the parser/linter/formatter?
   (e.g. `doctor`, `version`, `config`, `clean`, `completion`, `addons` vs
   `lint`, `format`, `coverage`, `check`.)
3. **Parser strategy**: hand-written indentation-aware recursive-descent parser
   vs porting the Lark grammar semantics directly. How to model spans, trivia
   (comments/blank lines) and error recovery from day one so the formatter and
   linter don't need a second parser?
4. **Formatter strategy**: how to port the comment-handling and safety checks
   without regressions; oracle tests against `gdtoolkit` output across the
   existing corpus.
5. **Compatibility oracle**: how to run the Python test suite (or a subset)
   against the Blood binary — fixture files, golden outputs, exit-code and
   JSON-envelope parity, `gd-tools.toml` schema compatibility.
6. **Sidecar or big-bang**: keep `gdtoolkit` behind a subprocess boundary until
   the native parser/linter/formatter is proven? What is the first vertical
   slice that ends in a working native binary for real users?
7. **Native runtime boundaries**: what still shells out to Godot and gdtoolkit,
   and what does `gd-tools` need from the OS (process spawning, pipes, JSON,
   TOML/YAML, file walking, watch mode)? Any pinned Blood (0.0.23) gaps that
   force a workaround or a design change?
8. **Milestones and risks**: propose 3–5 concrete milestones starting from a
   walking skeleton, with the first spike scoped to fit a few sessions on this
   machine (~2.3 GB free RAM, 4 cores shared with containers).

## Prior discussion

Reference thread: **"Blood language for AI agents"**
(`thread_caee0f09-7f56-4116-951b-a72ebc81a3de`) — contains the deep research
report on Blood v0.0.19 and the scope discussion that led to this project.
