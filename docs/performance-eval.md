# Performance Evaluation Harness — Methodology and Invocation

The performance eval harness is an **informational, dev/CI-only** Python 3.11
harness under `compat/` that compares the pure-Blood `gdtools` standalone
binary (and the dev-only `gdscriptprobe` parser binary) against the pinned
Python `gd-tools` oracle on identical inputs, argv, working directory, and
environment. It reports median/p95 wall-clock time, peak RSS, throughput, and
Blood/Python ratios across six CLI workload families in cold and warm modes.

The harness **defines no numeric performance budget and does not gate CI**.
Correctness parity remains the sole CI gate via the six comparators and
`addon-assets --check` (see [`compat/README.md`](../compat/README.md) and
`.github/workflows/ci.yml`). Its purpose is to make speed and memory
regressions or wins from cache/worker changes quantifiable and repeatable on
Linux and on Windows/MSI hosts.

All commands below run from the repository root.

## Prerequisites

| Requirement | Linux | Windows / MSI | Notes |
| --- | --- | --- | --- |
| Pinned oracle venv | `bash compat/bootstrap.sh` → `compat/.venv/bin/python` | `bash compat/bootstrap.sh` or create `compat\.venv` with Python 3.11 → `compat\.venv\Scripts\python.exe` | Python **3.11** and hash-pinned `gdtoolkit==4.8.0` from `compat/requirements.lock`. `default_python()` selects the platform-specific launcher automatically, so `--python` is optional. |
| Pinned oracle source | `gd-tools/src` | `gd-tools\src` | Read-only upstream snapshot; `--oracle-src` overrides the default. Never edited by the harness. |
| Blood toolchain | `blood --version` → `blood 0.0.19` + Clang/LLD 18 | Blood 0.0.19 Windows toolchain | Required to build `--release` binaries (`blood build gdtools.main --release`) and `gdscriptprobe.main --release`. Not required on the eval host when `--binary <path>` points to a prebuilt executable and `parse` is excluded from `--workloads`. |
| Optional Godot | `GODOT_BIN=/path/to/Godot_v4.8-stable_linux.x86_64` | `$env:GODOT_BIN = 'C:\...\Godot_v4.8-stable_win64.exe'` | Godot >= 4.5 (pinned 4.8) is needed for full `test` and `check` workloads. Without it, both implementations exit `2` at Godot resolution; matched exit codes pass the sanity gate, but those samples measure only the error path. |
| Optional peak RSS | GNU `/usr/bin/time -f '%M'`; else `resource.getrusage` | `ctypes` `GetProcessTimes` + `psapi.GetProcessMemoryInfo` | No `/usr/bin/time` dependency on Windows. If neither strategy is usable, RSS is `null` with an explicit `rss_measurement`/`rss_caveat`. |

Bootstrap is the only network-dependent step; the harness itself is offline and
uses only the Python 3.11 standard library (`NFR-6`). Missing `--python`,
`--oracle-src`, or `--binary` fails with exit code `2` and an actionable
diagnostic (including a `bash compat/bootstrap.sh` hint).

## Linux invocation

Run the full default sweep (six workload families × cold and warm, one
unmeasured warmup and five measured samples per implementation and mode):

```bash
compat/.venv/bin/python -m gdtools_oracle.perf_eval \
  --json benchmarks/results/linux-baseline.json \
  --markdown benchmarks/results/linux-baseline.md
```

Without `--binary`, the harness builds `blood build gdtools.main --release -o
<tmp>/gdtools-release` and `blood build gdscriptprobe.main --release -o
<tmp>/gdscriptprobe-release` inside a temporary directory that it cleans up,
and records each binary's SHA-256, build mode, build flags, and
`blood --version` in the report.

To measure the real Godot `test`/`check` paths instead of the Godot-resolution
error path:

```bash
GODOT_BIN=/path/to/Godot_v4.8-stable_linux.x86_64 \
  compat/.venv/bin/python -m gdtools_oracle.perf_eval \
  --json /tmp/opencode/linux-godot.json \
  --markdown /tmp/opencode/linux-godot.md
```

To reuse an already built binary, override the release build with `--binary`
(mutually exclusive with `--build-release`):

```bash
compat/.venv/bin/python -m gdtools_oracle.perf_eval \
  --binary blood/.blood/bin/gdtools \
  --samples 3 --warmup 1 --modes warm \
  --workloads parse,lint,format \
  --json /tmp/opencode/perf-local.json \
  --markdown /tmp/opencode/perf-local.md
```

`--compare-dev` adds a third `Dev` aggregate/ratio row per case. When
`--binary` is absent it builds a dev `gdtools.main` binary alongside the
release binary; when `--binary` is present, `--compare-dev` requires
`--dev-binary <path>` (otherwise exit `2`). For the `parse` workload,
`--compare-dev` also builds a dev `gdscriptprobe.main` via
`build_probe_binary(release=False)` and uses it for the `Dev` row, so all
three implementations receive the same `--batch <path>...` argv.

The committed Linux baseline snapshot is
[`benchmarks/results/linux-baseline.json`](../benchmarks/results/linux-baseline.json)
and [`benchmarks/results/linux-baseline.md`](../benchmarks/results/linux-baseline.md)
(`schema_version: "1.0"`, 12 cases, `rss_strategy: time_rss`).

## Windows / MSI invocation

On the linked `MSI` Windows machine, pass the installed Blood executable via
`--binary` from PowerShell. The Windows Python launcher default is
`compat/.venv/Scripts/python.exe`:

```powershell
# From the repository root, with the pinned oracle venv bootstrapped:
$env:GODOT_BIN = 'C:\Program Files\Godot\Godot_v4.8-stable_win64.exe'
compat\.venv\Scripts\python.exe -m gdtools_oracle.perf_eval `
  --binary 'C:\Program Files\GD Tools\gdtools.exe' `
  --json benchmarks\results\windows-msi.json `
  --markdown benchmarks\results\windows-msi.md
```

`--binary` accepts relative or absolute paths (including `.exe` names on
`PATH`, e.g. `--binary gdtools.exe`) and resolves them with
`os.path.abspath`. `--python` and `--oracle-src` default to
`compat/.venv/Scripts/python.exe` and `gd-tools/src` on Windows; pass them
explicitly if the venv or checkout layout differs.

**Windows/MSI caveats:**

- The `parse` workload always compares the dev-only `gdscriptprobe` against
  the Python `gdtoolkit` parser. Even with `--binary`, `provision_binaries()`
  builds `gdscriptprobe.main --release` via `blood build`, and with
  `--compare-dev` also builds `gdscriptprobe.main` (dev), so the Blood
  toolchain and `blood/` workspace must be available for `parse`. On an MSI
  machine without the Blood toolchain, omit `parse`:
  `--workloads lint,format,test,coverage,check`.
- Windows peak RSS is sampled with `ctypes` `GetProcessTimes` and
  `GetProcessMemoryInfo` (`PeakWorkingSetSize`) polling; short peaks can be
  missed, and `null` RSS is reported with `rss_measurement: unavailable` if
  `psapi` is unavailable. There is no `/usr/bin/time` dependency on Windows.
- Committing Windows numbers is optional (spec assumption A-2). Do not edit
  RM-13-owned release scripts, `.gitignore`, `README.md`, `docs/cli-contract.md`,
  or `conductor/roadmap.md` to store them; write to a new
  `benchmarks/results/windows-*.{json,md}` file instead. Windows product
  validation itself remains tracked as RM-18.

## Workload definitions

`benchmarks/workloads.json` (`schema_version: "1.0"`) pins the six workload
families. Both implementations receive the identical argv (excluding the
launcher), working directory, and environment:

```text
GD_TOOLS_NO_UPDATE_CHECK=1  COLUMNS=10000  NO_COLOR=1
PYTHONDONTWRITEBYTECODE=1   PYTHONPATH=<abs gd-tools/src>
```

`PYTHONPATH` is set identically for both sides: the pinned Python driver uses
it to import `gd_tools`, while the native binary ignores it.

| Family | Driver | Input copy | Base argv (Blood / Python share these tokens) | Cold `--no-cache` argv | Files | Godot |
| --- | --- | --- | --- | --- | ---: | --- |
| `parse` | `parse` (`gdscriptprobe` vs `gdtoolkit.parser.parse` batch driver) | 200-file generated corpus | `--batch scripts/corpus_*.gd` (sorted `argv_glob: scripts/*.gd`) | same (`supports_no_cache: false`) | 200 | no |
| `lint` | `cli` | 200-file generated corpus | `lint --report-format json scripts` | `lint --no-cache --report-format json scripts` | 200 | no |
| `format` | `cli` | 200-file generated corpus | `format --check scripts` | `format --no-cache --check scripts` | 200 | no |
| `test` | `cli` | 200-file generated corpus + pinned addons | `test` | `test --no-cache` | 201 | yes |
| `coverage` | `cli` | `compat/fixtures/coverage/projects/basic` | `coverage report --report-format json` | same (`supports_no_cache: false`) | 4 | no |
| `check` | `cli` | 200-file generated corpus + pinned addons | `check --report-format json` | `check --no-cache --report-format json` | 201 | yes |

- `parse` invokes the pinned Python driver
  (`from gdtoolkit.parser import parser; parser.parse(...)`) over the exact
  same `.gd` paths as `gdscriptprobe --batch` and compares per-file `ok` /
  `error` statuses in addition to exit codes.
- `test` and `check` stage the pinned `gd-tools-test` and `gd-tools-coverage`
  addon `.gd` assets plus `_version.txt = "1.0.0\n"` into the identical
  per-case input copy so the Python runner can execute while the native runner
  overwrites managed addons with its bundled assets.
- `coverage` consumes the pinned fixture `compat/fixtures/coverage/projects/basic`'s
  `plan.json` / `coverage.json` through `coverage report --report-format json`
  (rather than `coverage run`, which needs autoload/main-scene state on a fresh
  generated project). **Accepted debt (review F4, Low):** the spec's "coverage
  planner" wording (FR-4 / AC-4) is not measured directly because Blood's
  `coverage` CLI has no `coverage plan` subcommand; using the shared
  `coverage report` path keeps argv and exit-code parity between the Blood
  binary and the Python oracle while retaining all six workload families in
  the committed baseline. Revisit only if a native planner CLI is added in a
  later track; the approved specification is intentionally not weakened.
- **Generated corpora:** seeded (`20270101`), generator v1, canonical-formatted
  GDScript with LF line endings; `benchmarks/corpora/manifest.json` records
  digests for the 200-file and 1000-file corpora
  (`3c3cde1245ce4aec…` and `0bfa2eec14765f82…`). Workloads currently bind the
  200-file corpus; `build_corpus_files(1000)` plus the manifest support larger
  custom sweeps without checking thousands of generated `.gd` files into git.
  Regenerate the manifest with `--write-corpus-manifest <path>`.

## Cold/warm methodology and flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `--samples N` | `5` (`>= 1`) | Number of measured invocations per implementation, workload, and mode. |
| `--warmup N` | `1` (`>= 0`) | Unmeasured invocations run before measured samples in both modes. |
| `--modes cold\|warm\|both` | `both` | Measurement modes; `both` expands to `cold` and `warm` case pairs. |
| `--workloads LIST` | all six families | Comma-separated subset of `parse,lint,format,test,coverage,check`. |
| `--binary PATH` | none | Prebuilt Blood executable; replaces the `--release` build. |
| `--build-release` | implicit without `--binary` | Explicitly request the `--release` build (conflicts with `--binary`). |
| `--compare-dev` / `--dev-binary PATH` | off | Add dev-build measurements; `--dev-binary` required with `--binary`. |
| `--python PATH` | `compat/.venv/bin/python` (Linux) / `compat/.venv/Scripts/python.exe` (Windows) | Pinned Python 3.11 interpreter. |
| `--oracle-src PATH` | `gd-tools/src` | Read-only pinned Python source tree. |
| `--json PATH` / `--markdown PATH` | none | Write the structured JSON result / Markdown comparison table atomically. |
| `--quiet` | off | Suppress stdout progress output. |

- **Cold mode** copies the workload input into a fresh temporary directory for
  every warmup and every measured sample and inserts `--no-cache` where the
  workload supports it. This isolates startup cost and cold-cache behavior,
  bypassing both the upstream SQLite cache (`cache.sqlite3`) and the native
  per-file JSON cache (`.gd-tools/cache/{lint,format}/`).
- **Warm mode** prepares one working directory and reuses it across all
  warmups and samples with caches enabled, measuring steady-state throughput.
- **Correctness sanity gate:** every paired Blood and Python sample must agree
  on exit code (and per-file parse status for `parse`). Non-zero exit codes are
  valid when both sides agree; a mismatch aborts with exit `2` and a diagnostic
  instead of reporting timings. All temporary working directories are cleaned
  up on every path.

Use `--samples` / `--warmup` / `--workloads` / `--modes` for quick smoke runs
and `--json` / `--markdown` to persist results; default configuration is
bounded to under five minutes on the Linux evaluation host (NFR-5).

## Metrics, reports, and caveats

| Field | Definition |
| --- | --- |
| `median_seconds`, `p95_seconds` (`min`/`max`) | Linearly interpolated percentiles of monotonic `time.perf_counter_ns` wall-clock elapsed seconds; includes process launch and any measurement wrapper overhead. |
| `peak_rss_median_bytes`, `peak_rss_max_bytes` | Peak resident set size in bytes from the selected strategy; `null` when unavailable. Each sample records `rss_measurement` and `rss_caveat`. |
| `throughput_files_per_second` | `files / median_seconds`, where `files` is the workload's declared file count in `benchmarks/workloads.json` (200/201/4). |
| `ratios.*` | Blood / Python aggregate ratios for median, p95, min, max, peak RSS median/max, and throughput; `null` when undefined. **Below `1.0`** means Blood used less time or memory; **above `1.0`** means Blood had higher throughput. |

Both reporters emit `schema_version: "1.0"` (shared with
`benchmarks/workloads.json` and `benchmarks/corpora/manifest.json`) and write
atomically via sibling temp file + `fsync` + `os.replace`:

- **JSON** (`--json`): `generator`, `environment` (OS, release, platform,
  architecture, CPU model, CPU count, Python/Blood version, binary hashes,
  UTC timestamp, RSS strategy/measurement/caveat), `config`, `binaries`
  (release/dev/probe path, SHA-256, build mode, flags, provisioning status),
  `cases` (workload, mode, driver, argv, cwd, files, input, Blood/Python
  aggregates, ratios, per-invocation samples), and `report`
  (`schema_version`, `generated_at`, `caveats`). Timings, ratios, and
  timestamp are intentionally excluded from byte-determinism assertions.
- **Markdown** (`--markdown`): environment header, binary-hash table, an
  11-column per-case table (median/p95 wall time, peak RSS in MiB, throughput,
  four Blood/Python ratios) with `—` for undefined values, and the caveat list.
- `compat/.venv/bin/python -m gdtools_oracle.perf_report <result.json> --json
  ... --markdown ...` re-renders reports from an existing JSON result with an
  optional `--timestamp` override.

**Caveats to keep when comparing runs:**

1. **Informational only:** no thresholds, no CI gating; never override a
   correctness parity failure with a favorable ratio.
2. **Null RSS and platform RSS differences:** on Linux, GNU `/usr/bin/time -f
   '%M'` reports per-process peak KiB in the wall-clock wrapper (whose startup
   is included in elapsed time); `resource.getrusage(RUSAGE_CHILDREN)` is a
   cumulative high-water mark across all children and can overstate a single
   invocation. On Windows, `PeakWorkingSetSize` is polled every 1 ms and short
   peaks can be missed; when unavailable, RSS is `null` and renders as `—`
   with `rss_measurement: unavailable`. RSS aggregates and ratios are omitted
   for null-RSS samples.
3. **Startup, JIT, and host noise:** interpreter startup (Python) versus native
   launch (Blood), OS page-cache state, CPU throttling, and shared-host load
   dominate small cases. Warmups plus five samples reduce noise but do not
   eliminate it; compare interleaved runs on the same machine and treat ratios
   as indicative, not absolute guarantees.
4. **SQLite vs JSON caches:** the pinned Python oracle uses SQLite
   `cache.sqlite3`, whereas the native binary uses fail-open versioned per-file
   JSON cache entries under `.gd-tools/cache/{lint,format}/` with a `.lock`
   file. Warm-mode ratios therefore include cache-format effects alongside
   parser/engine cost; cold mode (`--no-cache`) isolates uncached work.
5. **Godot resolution:** without `GODOT_BIN`, the four `test`/`check` cases
   (cold and warm) measure only the matched exit-`2` error path; the baseline
   Markdown states this explicitly. Set `GODOT_BIN` to a Godot 4.8+ binary
   for full runner measurements.
6. **Probe requirement:** `parse` measures the dev-only `gdscriptprobe`
   release build, not the shipped `gdtools` binary; the harness builds it when
   `parse` is selected. With `--compare-dev`, a dev `gdscriptprobe` is built
   too, so the `Dev` row for `parse` also uses `--batch <path>...` argv rather
   than the `gdtools.main` CLI.
7. **Coverage planner caveat (accepted debt F4):** the `coverage` case measures
   `coverage report --report-format json` on the pinned
   `compat/fixtures/coverage/projects/basic` fixture because Blood has no
   `coverage plan` subcommand; planner generation is not timed.

## Optional deeper profiling

When the harness identifies a slow workload, use Blood's own profiling tools
inside `blood/` to attribute the cost (see `blood guide perf`):

```bash
cd blood
blood profile gdtools.main --release --lines -- --no-cache -j 1 lint /path/to/scripts
blood profile gdtools.main --release --alloc
blood profile gdtools.main --release --save before-change
# after an optimization:
blood profile gdtools.main --release --compare before-change
```

`blood profile` reports hot functions/lines, callers (`--callers SUBSTR`),
allocations (`--alloc`, `--heap-live`), static traps/copies (`--static`),
saved snapshots (`--save` / `--compare`), or paired A/B timing (`--against
CMD`). `blood bench` runs `bench_*` functions for microbenchmarks. These tools
are optional follow-ups; they are not invoked by `perf_eval` and never affect
the correctness parity gates.
