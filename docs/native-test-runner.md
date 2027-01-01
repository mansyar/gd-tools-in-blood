# Native Test Runner (`gdtools test`)

This document is the authoritative reference for the native `gdtools test`
command implemented by `blood/packages/gdtools`. It describes the delivered
command surface, discovery and filtering, the Godot resolution/import/preflight/
execution pipeline, addon auto-sync, the JSON and JUnit outputs, exit codes,
process/interrupt behavior, the real-Godot verification setup, and the
intentional divergences from the pinned Python `gd-tools` snapshot.

The shared CLI contract (root flags, project-root resolution, config model,
JSON envelope v1, exit-code table, and the `.gd` discovery/exclusion rules) is
in [`cli-contract.md`](cli-contract.md); this document covers only the `test`
command and its runtime. The compatibility oracle for the deterministic
surfaces is described in [`../compat/README.md`](../compat/README.md).

Scope: this document covers the delivered native runner including RM-9a
execution and flag parity (parallel workers, suite batching, preflight/import
caches, fail-fast, durations, compact output, and strict-orphan controls) and
RM-9b selection, ordering, snapshot, and artifact parity (`--shard`,
`--random-order`/`--no-random-order`, `--seed`, `--snapshot-check`,
`--snapshot-update`, `[test]` config fallback, seeded replay, and
`artifacts.json` publication), RM-10 coverage planning, runtime collection,
and reporting (`--coverage`, `--min`, `--min-branch`, `--show-uncovered`,
`[coverage]` config, and the `coverage` command group; see
[`native-coverage.md`](native-coverage.md)), and the RM-11 `--watch`,
`--changed`, and `--base` selection modes and the combined `check` command
(documented in [`native-watch-and-check.md`](native-watch-and-check.md)).
The broader deferred surface is listed under
[Deferred surface](#deferred-surface).

## Synopsis

```text
gdtools test [OPTIONS] [PATHS]...

Options:
  --runtime [native|gut]          Select the test runtime (default: native).
  --parallel INTEGER              Cap concurrent Godot worker processes at N
                                  (1-32). Bare --parallel defaults to 4 workers.
  --durations INTEGER             Report the N slowest tests after the run. Bare
                                  --durations defaults to 10; --durations 0
                                  lists every test. Omit to disable.
  --coverage                      Generate coverage report.
  --min INTEGER                   Minimum coverage threshold.
  --min-branch INTEGER            Minimum branch coverage threshold.
  --suite TEXT                    Specify which test suite to run.
  --test TEXT                     Specify which test to run.
  --tag TEXT                      Run native suites matching this class tag
                                  (repeatable).
  --test-timeout FLOAT            Per-test timeout in seconds for native tests.
  --junit-xml PATH                Path to write JUnit XML report.
  --no-exit-code                  Don't exit with non-zero on test failure.
  --timeout INTEGER               Timeout in seconds for the test run.
  --show-uncovered                Show uncovered lines and branches when
                                  coverage is below 100%.
  --no-cache                      Bypass caching: regenerate the coverage plan
                                  and re-run the integration preflight instead
                                  of serving cached results.
  -x, --exitfirst                 Stop dispatching new batches after the first
                                  failing suite result.
  --strict-orphans / --no-strict-orphans
                                  Fail tests that leak orphan nodes instead of
                                  warning. Off unless [test] strict_orphans
                                  enables it; --no-strict-orphans restores
                                  warning-only mode for one run.
  --isolate [suite]               Run every suite in its own Godot worker
                                  process (--isolate=suite), disabling default
                                  batching of compatible headless unit suites.
  --compact                       Print one short line per failing test instead
                                  of the verbose failure dump and Godot process
                                  output.
  --snapshot-check                Fail missing snapshots instead of writing
                                  them on first sight. Implied by CI=true;
                                  mutually exclusive with --snapshot-update.
  --snapshot-update               Rewrite mismatched and malformed snapshots
                                  with the rendered output instead of failing
                                  their tests.
  --shard TEXT                    Run only shard K of N suites: suite i of the
                                  plan order goes to shard (i % N) + 1. For
                                  CI matrix splitting, e.g. --shard 2/4.
  --random-order / --no-random-order
                                  Shuffle the execution order of suites and of
                                  the test methods within each suite. Off
                                  unless [test] random_order enables it; --no-
                                  random-order restores the discovery order
                                  for one run.
  --seed INTEGER RANGE            Shuffle seed for --random-order; passing it
                                  implies the flag. Omit to generate a fresh
                                  seed per run. Replay a reported seed to
                                  reproduce its order.  [x>=0]
  --watch                         Watch .gd, .tscn, .tres and project.godot
                                  files (including atomic-save moves) and
                                  re-run the dependency-graph selected
                                  affected suites on change; interactive TTY
                                  keys: a=run all, f=failed, r/Enter=rerun
                                  last, q=quit (native runtime only).
  --changed                       Run only suites selected from git-changed
                                  files (uncommitted vs HEAD) through the
                                  static GDScript/scene/resource dependency
                                  graph: editing a helper, scene, or .tres
                                  resource runs every transitively dependent
                                  suite. Root global config (project.godot,
                                  gd-tools.toml) runs all suites; non-runtime
                                  changes are ignored, and a genuinely
                                  unmapped runtime file falls back to the full
                                  suite.
  --base TEXT                     With --changed: diff from merge-base of this
                                  ref and HEAD instead of the working tree
                                  (for CI on pull requests).
  --help                          Show this message and exit.
```

The root flags (`--verbose/-v`, `--quiet/-q`, `--project/-p DIRECTORY`,
`--json`, `--help`) apply to `test` exactly as documented in
[`cli-contract.md`](cli-contract.md). `gdtools test --help` prints the usage
block above and exits 0; the help text omits the root `--json`/`-v`/`-q`/`-p`
flags, which are accepted before the `test` subcommand.

`PATHS...` are optional file or directory inputs. When omitted, discovery uses
the configured `test.test_dirs` (default `["test", "tests"]`). A single
`.gd` file may be passed directly.

## Options

| Option | Meaning | Notes |
| --- | --- | --- |
| `PATHS...` | Explicit file/directory roots to discover. | Defaults to `test.test_dirs`. Deduplicated by exact path string, first-seen order. |
| `--runtime [native\|gut]` | Select the runtime. | Only `native` is accepted. `gut` is a special migration error (see below); any other value is a `BadParameter` usage error. Validated *before* the project is resolved. |
| `--parallel [INTEGER]` | Cap concurrent Godot worker processes at N (1–32). | Click `flag_value` option: bare `--parallel` defaults to `4`; `--parallel N` or `--parallel=N` sets the cap. Invalid integers exit 2 with `'<value>' is not a valid integer.`; out-of-range values exit 2 with `must be an integer between 1 and 32.`. |
| `--durations [INTEGER]` | Report the N slowest tests after the run. | Click `flag_value` option: bare `--durations` defaults to `10`; `--durations 0` lists every test; `--durations=N` sets the limit. Omit to disable. Negative values exit 2 with `must be a non-negative integer (0 shows all tests).`, or `Error: No such option '-1'.` for Click's negative-literal parse (see below). Does not alter the JSON envelope. |
| `--suite TEXT` | Run only the suite whose class name matches. | Filters discovered suites by name. |
| `--test TEXT` | Run only the named test method. | Single-value upstream option: repeated occurrences apply the **last** value; `--tag` remains repeatable. |
| `--tag TEXT` | Run only suites carrying a matching tag. | Repeatable. When supplied it overrides the configured `test.tags`; otherwise the configured tag list applies. |
| `--test-timeout FLOAT` | Per-test timeout in seconds. | Must be greater than 0. Defaults to the configured `test.timeout_seconds` (5.0). |
| `--timeout INTEGER` | Overall process/execution timeout in seconds. | Must be greater than 0. Defaults to 300 seconds. |
| `--junit-xml PATH` | Write the JUnit XML report to `PATH`. | Resolved against the current working directory. Defaults to `<project_root>/.gd-tools/results.xml`. |
| `--no-exit-code` | Suppress the exit-1 test-failure code. | Only exit 1 is suppressed; an infrastructure failure still exits 2. The JSON payload and the human report still show the failures. |
| `--no-cache` | Bypass both on-disk caches. | Complete bypass of reads and writes of `.gd-tools/native/preflight-cache` and `.gd-tools/native/import-cache`; the import and protocol preflight always run fresh. |
| `-x`, `--exitfirst` | Stop dispatching new batches after the first failing suite result. | In-flight batches finish before results are merged; no exit-2 infrastructure failure is masked. |
| `--strict-orphans` / `--no-strict-orphans` | Fail tests that leak orphan nodes instead of warning. | `--strict-orphans` sets `GD_TOOLS_STRICT_ORPHANS=1` in worker processes; `--no-strict-orphans` restores warning-only mode for one run. Effective default comes from `test.strict_orphans` in `gd-tools.toml` (default `false`), overridden by either CLI flag. |
| `--isolate [suite]` | Run every suite in its own Godot worker process. | `--isolate=suite` forces singletons for all suites, disabling default batching; any other choice exits 2 with `'<value>' is not 'suite'.`. |
| `--compact` | Print one short line per failing test. | Suppresses verbose failure dumps and Godot process output in human mode; root `--json` payloads are unaffected. |
| `--snapshot-check` | Fail missing snapshots instead of writing them on first sight. | Implied by `CI=true` and `test.snapshot_check = true`; sets `GD_TOOLS_SNAPSHOT_CHECK=1` in worker processes. Mutually exclusive with `--snapshot-update`. |
| `--snapshot-update` | Rewrite mismatched and malformed snapshots with the rendered output. | Sets `GD_TOOLS_SNAPSHOT_UPDATE=1` and clears `GD_TOOLS_SNAPSHOT_CHECK` from inherited env, overriding `CI=true` / config check mode. |
| `--coverage` | Generate coverage report. | Enables `PLAN_VERSION = 10` planning, runtime collection via `GD_TOOLS_COVERAGE_PLAN` / `GD_TOOLS_COVERAGE_OUTPUT` / `GD_TOOLS_NATIVE_COVERAGE=1`, suite merge, report generation, and threshold gating; equivalent to `[coverage] enabled = true`. `--no-coverage-cache` is accepted as an alias for `--no-cache`. See [`native-coverage.md`](native-coverage.md). |
| `--min INTEGER` | Minimum line coverage threshold (0–100). | CLI else `[coverage] min_percent` else `0`; below-threshold runs exit 1 with the upstream threshold footer. |
| `--min-branch INTEGER` | Minimum branch coverage threshold (0–100). | Enforced only when `total_branches > 0`; below-threshold runs exit 1. |
| `--show-uncovered` | Show uncovered lines and branches when coverage is below 100%. | Prints compact uncovered panels from the merged `coverage.json`. |
| `--shard K/N` | Run only shard K of N suites. | Plan-order suite `i` maps to shard `(i % N) + 1`, selected before random ordering and batching. Exact `_validate_shard` errors; mutually exclusive with `--watch`. |
| `--random-order` / `--no-random-order` | Shuffle suites and each suite's test methods. | Enabled by flag, `test.random_order`, or an effective seed; explicit `--no-random-order` overrides a configured/explicit seed. Prints `Random order: seed <seed> (replay with --seed <seed>)` (stderr under root `--json`). |
| `--seed INTEGER RANGE` | Shuffle seed (`[x>=0]`); passing it implies `--random-order`. | CLI else `test.seed` (`is not None`, so `0` is legal); a random 31-bit seed is generated when unset. Effective seed is recorded in `artifacts.json`. |
| `--watch` | Watch `.gd`, `.tscn`, `.tres`, and root `project.godot` for changes and re-run affected suites. | Interactive dev loop; rejected with `CI=true` or path arguments. Re-runs are coalesced with a 0.5 s debounce and dependency-graph selection; TTY keys `a`, `f`, `r`/Enter, `q` work on a real interactive TTY. See [`native-watch-and-check.md`](native-watch-and-check.md). |
| `--changed` | Run only suites transitively affected by git-changed files. | Uncommitted changes vs `HEAD` by default, or `--base <ref>` for a merge-base diff; global config changes or unmapped runtime files fall back to all suites. Propagated by `check --changed`. |
| `--base TEXT` | Name a git ref whose merge-base with `HEAD` is the diff source. | Requires `--changed`; rejects unknown refs with `Unknown base ref '<ref>': --base must name an existing git ref (branch, tag, or commit).`. |
| `--help` | Print the `test` help and exit 0. | `-h` is not accepted (unknown option, exit 2). |

Long options accept `=` (`--suite=MySuite`, `--parallel=8`,
`--isolate=suite`); value-taking options without a value exit 2 with
`Option '<name>' requires an argument.`; a value on a flag
(`--no-exit-code=x`) exits 2 with `Option '<name>' does not take a value.`.

### Usage and config errors (exit 2)

- Unknown options are rejected as unknown options with exact Click wording:
  `Error: No such option '--base'.` for long forms and
  `Error: No such option '-z'.` for unknown short forms. Two RM-11 flag
  combinations (`test --base` without `--changed`, and `test --watch --changed`)
  deliberately preserve the frozen pre-RM-11 `NoSuchOption` wording in the
  pinned test-runner baseline; see
  [Divergence 8](#divergences-from-the-pinned-oracle) and
  [`native-watch-and-check.md`](native-watch-and-check.md).
- Value and mutual-exclusion validation (exit 2, `Error: ` prefix, first
  violation wins, in order):
  - `--seed` requires a non-negative integer; `--seed -1` exits 2 with
    `-1 is not in the range x>=0.`.
  - `--shard` rejects malformed values with exactly
    `must be of the form K/N (e.g. --shard 2/4).`,
    `must be of the form K/N with integer parts (e.g. --shard 2/4).`, or
    `requires 1 <= K <= N (e.g. --shard 2/4).`.
  - `--base` without `--changed` fails with `--base requires --changed.`.
  - `--changed` and `--watch` cannot be combined:
    `--changed and --watch cannot be combined; --watch already selects suites per change.`.
  - `--shard` and `--watch` cannot be combined:
    `--shard and --watch cannot be combined; --shard is a CI concern and --watch is a dev-loop concern.`.
  - `--snapshot-check` and `--snapshot-update` cannot be combined:
    `--snapshot-check and --snapshot-update cannot be combined.`
  - `--min` or `--show-uncovered` without `--coverage` emits a warning and is
    ignored (`--min is only valid with --coverage; ignoring.` /
    `--show-uncovered is only valid with --coverage; ignoring.`).
  - `--watch` with `CI=true` fails with
    `--watch is interactive and cannot run with CI=true.`, and `--watch` with
    path arguments fails with
    `--watch does not accept path arguments; it watches the whole project scope.`.
- Non-numeric numeric options fail their value parse:
  `Error: Invalid value for '--timeout': 'abc' is not a valid integer.` and
  `Error: Invalid value for '--test-timeout': 'abc' is not a valid float.`
- `--parallel` accepts 1–32 (`must be an integer between 1 and 32.`) and
  `--durations` accepts >= 0 (`must be a non-negative integer (0 shows all
  tests).`); because both are Click `flag_value` options, a negative literal
  like `--durations -1` or `--durations=-1` is parsed as an unknown option and
  exits 2 with `Error: No such option '-1'.` before the range callback runs.
- A non-positive `--timeout`/`--test-timeout` exits 2 with
  `must be greater than 0.`.
- `--runtime gut` prints the pinned GUT migration message and exits 2:

  ```text
  Error: GUT runtime support was removed in v0.6.0 (--runtime gut). The native runtime is the default. Run `gd-tools migrate` or see docs/gut-migration.md.
  ```

- A configured `test.runtime = "gut"` (with no `--runtime`) is a load-time
  config error: exit 2 with the GUT migration message; any other configured
  `test.runtime` value exits 2 with `test.runtime: Input should be 'native'`.
- `--runtime <other>` exits 2 with
  `Invalid value for '--runtime': '<value>' is not one of 'native', 'gut'.`
- Discovery or root/config failures follow the shared contract: root
  resolution, config load, and discovery failures exit 2 with `Error: ...`. When
  no suites are found:

  ```text
  Error: No test suites were found. Add a suite extending GdToolsTest.
  ```

### Infrastructure errors (exit 2)

After setup, these surfaces report an infrastructure failure and exit 2:

- Godot cannot be resolved (`godot.binary` / environment / PATH / common
  locations) — the actionable "Godot binary not found." message.
- The resolved Godot version is below 4.5.0 —
  `Godot <version> is not supported; gd-tools requires Godot 4.5+ ...`.
- The addon cannot be deployed.
- The project import or the protocol preflight fails or times out.
- The JUnit report cannot be written
  (`Could not write the JUnit report: <detail>`).
- A suite run ends in an infrastructure (`error`) status.

Infrastructure failures surface envelope code `GdToolsError` by default and
`NativePreflightError` for preflight failures (see [Divergences](#divergences-from-the-pinned-oracle)).

## Exit codes

| Exit | Meaning |
| --- | --- |
| `0` | Run completed with no failing tests (including a run where every test was skipped, and warnings-only outcomes). |
| `1` | One or more tests failed. Suppressed to 0 by `--no-exit-code`. |
| `2` | Usage/config/root errors, and infrastructure failures (Godot resolution, version gate, addon deployment, import, preflight, JUnit write, suite infrastructure error, no suites found, `test.runtime`/`--runtime` validation, `--changed` git errors, `--watch` pre-dispatch conflicts). A suite whose individual run reports an infrastructure status also makes the whole run exit 2, even with `--no-exit-code`. |
| `130` | The run was interrupted (SIGINT/SIGTERM). In `--watch` mode, SIGINT/SIGTERM and the `q` key end the watch session cleanly with exit 0 (`Quitting watch session.`). |

`--no-exit-code` maps only exit 1 to 0; it never masks an infrastructure
failure (exit 2) or an interrupt (exit 130).

## Pipeline

`gdtools test` runs the following stages in order:

1. **Runtime validation.** `--runtime` is checked before the project is
   resolved; the configured `test.runtime` is checked once the config is
   loaded (both exit 2 on `gut` or an invalid value).
2. **Root and config.** Resolve the project root (shared contract), load
   `gd-tools.toml`, and compute effective settings (process timeout, per-test
   timeout, retries, tags) with CLI > `[test]` config > upstream default
   precedence for `parallel`, `durations`, `strict_orphans`, `random_order`,
   `seed`, and `snapshot_check`. `seed` uses `is not None` so `0` is legal;
   when `--random-order`/`--no-random-order` is omitted, any of the flag,
   `config.test.random_order`, or an effective seed enables ordering, and an
   explicit `--no-random-order` wins over a configured seed. Effective snapshot
   check is `bool(snapshot_check or config.test.snapshot_check or
   CI.lower() == "true")`, forced `False` when `--snapshot-update` is set.
3. **Godot resolution and version gate.** Resolve a Godot binary and probe
   `--version`, then require 4.5+.
4. **Addon auto-sync.** Deploy both managed addons (the native test addon
   and the coverage addon it preloads; see below).
5. **Discovery, sharding, and filtering.** Find suites under the inputs, apply
   the suite/test/tag filters (see below), narrow suites with `--changed`
   (or with the dependency-graph selection computed for a `--watch` re-run),
   then select the requested `--shard K/N` in discovery/plan order (`suite i` →
   shard `(i % N) + 1`) before random ordering and worker batching. An empty
   shard prints `--shard K/N: no suites assigned to this shard; nothing to
   run.` and returns a zeroed passed result without failing. `--changed` with no
   affected suites prints `--changed: no changes detected (working tree vs
   HEAD); nothing to run.` or `--changed: no affected suites; nothing to run.`
   and returns a zeroed passed result.
6. **Project import.** Run Godot `--headless --path <root> --import`. A
   completed nonzero exit is *not* fatal on its own; a spawn failure or a
   timeout is fatal. With caching enabled, a content-keyed import check may
   satisfy this step without spawning Godot; `--no-cache` forces a fresh import.
7. **Protocol v4 preflight.** Write `<run_dir>/preflight.manifest.json`, run the
   bundled preflight script, and read back the preflight result. With caching
   enabled, a content-keyed cached preflight may be materialized into the run
   directory instead; `--no-cache` forces a fresh preflight.
8. **Seeded ordering.** After preflight, apply one `random.Random(seed)` stream
   to shuffle suites and then each suite's methods when ordering is enabled
   (flag, config, or effective seed). The effective seed is a generated 31-bit
   integer when none was supplied; replay a run with `--seed <seed>`. The exact
   `Random order: seed <seed> (replay with --seed <seed>)` line is printed to
   stdout in human mode and stderr under root `--json`.
9. **Concurrent suite execution.** Plan batches of compatible suites (default
   chunks of at most 12 headless unit suites; ineligible suites and
   `--isolate=suite` run as singletons) and dispatch them across up to
   `native_worker_count(suite_count, cpu_count, parallel)` worker processes.
   By default that cap is `max(1, min(cpus, ceil(suites / 12)))`; with
   effective `parallel` it is `max(1, min(cpus, parallel, suites))`. Each
   worker gets `GD_TOOLS_WORKER_SLOT` (and `GD_TOOLS_STRICT_ORPHANS=1` when
   strict orphans are enabled). In both isolated and batched paths,
   `GD_TOOLS_SNAPSHOT_UPDATE=1` is set iff update mode, and
   `GD_TOOLS_SNAPSHOT_CHECK=1` is set iff check mode; otherwise
   `GD_TOOLS_SNAPSHOT_CHECK` is removed from inherited env so `CI=true` check
   mode cannot leak into an `--snapshot-update` run. When `-x`/`--exitfirst` is
   active, no new batches are dispatched after the first failing result, but
   already in-flight batches finish.
10. **Deterministic aggregation.** Merge completed batch results in discovery
    order (using per-batch indices, not completion order), combine per-test
    results (status, attempts, duration, diagnostics), and apply retries. The
    merged suite/test ordering is independent of worker finish timing.
11. **Artifact index publication.** Write `.gdtools-run` at run start and
    publish `<run_dir>/artifacts.json` with statuses
    `passed|failed|error|cancelled|incomplete`, additive `omitted`, skip
    `fail_fast: "skipped"`, effective `seed`, `flaky` and per-suite
    `flaky_tests`, and realized `preflight/*` and `native/suite-%04d.*` paths
    (including `.events.ndjson`). Only existing files appear as realized paths.
    On interrupt, publish `status="incomplete"` with the seed and print
    `Run interrupted: artifacts marked incomplete at <run_dir>`. Retention
    pruning deletes only direct child run directories containing `.gdtools-run`
    or `artifacts.json`.
12. **JUnit report.** Write the JUnit XML atomically, creating parent
    directories, including the `artifact_index` property when the index path is
    non-null.
13. **Report.** Emit the human report (stdout) or, in root `--json` mode, one
    JSON envelope on stdout with the result payload (human lines routed to
    stderr). `--compact` prints one short line per failing test instead of the
    verbose failure dump and Godot process output; `--durations N` appends the
    N slowest test durations (`0` shows all, omit to disable). Human output
    includes `Run artifacts: <run_dir>` (stderr under root `--json`). Neither
    option changes the JSON payload.

Run directory: `<project_root>/.gd-tools/artifacts/<run_id>` where `run_id` is
a 32-character lowercase hex Safe Run ID (`^[A-Za-z0-9][A-Za-z0-9._-]*$`,
unique per process).

### Content-keyed caches

Two fail-open caches avoid repeated import and preflight work:

- `<project_root>/.gd-tools/native/import-cache` — content-keyed by the
  project's `.gd` sources (via a stat index of `path`, `size`, `mtime`).
- `<project_root>/.gd-tools/native/preflight-cache` — content-keyed by the
  preflight manifest and run inputs; a cache hit writes the cached preflight
  artifacts into the current run directory.

Both caches are keyed by SHA-256 digests of the relevant content, never by wall
clock. Corrupt, missing, or unreadable entries are ignored (fail open) and the
corresponding step runs normally; failed imports/preflights are never cached.
`--no-cache` bypasses both reads and writes for the whole run.

### Godot resolution

1. `[godot].binary` in `gd-tools.toml` (when set and executable).
2. Environment: `GODOT_BIN`, then `GODOT4_BIN`, then `GODOT_PATH` (first
   executable value).
3. `PATH`: `godot`, then `godot4`.
4. Common locations: `$HOME/.local/bin/godot`, `/usr/bin/godot`,
   `/usr/local/bin/godot`.

The binary is probed with `--version` (10 second timeout); the leading
`major.minor.patch` is parsed (a missing patch becomes `0`, suffixes such as
`.stable.official` are ignored). A version below 4.5.0 fails the gate. Setting
`GODOT_BIN` is the recommended way to point the runner at a real Godot for
local/integration verification.

### Discovery and filtering

- Inputs default to the configured `test.test_dirs` (default
  `["test", "tests"]`); explicit `PATHS...` override them.
- Discovery walks the inputs with the shared `.gd` discovery/exclusion rules
  (suffix `.gd`, default excludes `addons`, `.godot`, `.gd-tools`, `.git`,
  deterministic per-directory name order on Linux).
- `test.prefix` (default `test_`) and `test.suffix` (default `.gd`) constrain
  the suite file names.
- `--suite` filters by suite class name; `--test` filters by test method name
  (last value wins); `--tag`/`test.tags` filter by suite tag.
- Finding zero suites exits 2 with the "No test suites were found." message.

### Addon auto-sync

`gdtools test` deploys two managed addons into `<project_root>/addons/` before
the import, after Godot resolution and before discovery/import:

| Addon | Target directory | Bundled files | `_version.txt` |
| --- | --- | --- | --- |
| `gd-tools-test` | `addons/gd-tools-test/` | nine `.gd` files (runner, preflight, mocks, coverage collector, snapshot helpers) | `0.1.0\n` |
| `gd-tools-coverage` | `addons/gd-tools-coverage/` | `coverage.gd`, `coverage_core.gd` | `0.1.0\n` |

**Why the coverage addon is required.** The pinned runner
(`addons/gd-tools-test/gd_tools_test_runner.gd`) references the
`GdToolsNativeCoverage` class, and `gd_tools_native_coverage.gd` preloads
`res://addons/gd-tools-coverage/coverage_core.gd`, so Godot compiles the
coverage collector for **every** suite even when no coverage plan is supplied.
On a fresh project with no pre-existing `addons/` directory, a missing coverage
addon fails suite compilation with
`SCRIPT ERROR: Compile Error: Failed to compile dep` and exit 2. The shipped
product therefore syncs both addons as part of `gdtools test`, not only the
nine test-addon files. Without `--coverage` / `[coverage] enabled = true` the
collector is inert and no `_GDTCoverage` autoload entry is needed for suites to
compile and run; with coverage enabled, `gdtools test` generates the plan,
propagates the coverage env to Godot workers, merges per-suite
`suite-XXXX.coverage.json` into `coverage.json`, renders reports, and applies
line/branch thresholds as documented in [`native-coverage.md`](native-coverage.md).

Auto-sync is a documented divergence from the upstream `test` command (which
does not deploy on every run). Both addons share the same managed-file
semantics:

- **Missing** bundled files are written.
- **Byte-identical** files are left untouched (their mtime is preserved).
- **Differing** files are backed up to
  `addons/<addon>/.backups/<name>.bak` and then overwritten, each with a
  warning printed to stdout as `[WARN] <warning>` (suppressed in root `--json`
  mode, where the same warnings appear in the envelope's `warnings` array). The
  warning text is
  `Warning: <name> was modified. Backed up to <backup path> before overwriting.`
- Each addon's version marker `addons/<addon>/_version.txt` is written only when
  its bytes differ, and holds `0.1.0\n` (the Blood package version — see
  [Divergences](#divergences-from-the-pinned-oracle)).
- **No stale removal**: files not owned by the addon are preserved; files the
  runner no longer ships are not deleted.

The nine test-addon `.gd` files and the two coverage-addon `.gd` files are
embedded byte-for-byte in the generated modules
`blood/packages/gdtools/test_addon_assets.blood` and
`blood/packages/gdtools/coverage_addon_assets.blood` (regenerated and checked
by the dev-only `compat/.venv/bin/python -m gdtools_oracle addon-assets
[--check]`). Provenance is recorded in [`../compat/NOTICE`](../compat/NOTICE)
and [`../compat/README.md`](../compat/README.md).

The real-Godot integration regression copies
`compat/fixtures/native_test_project/` to a temporary directory with **no**
pre-existing `addons/` directory and **no** harness pre-staging, then runs the
built CLI against real Godot 4.8. It asserts exit 0, the fixture's real totals,
and both addons deployed byte-identically to the snapshot, proving the CLI's
own sync is what makes a fresh project work (the harness previously masked the
missing coverage addon by staging it itself).

## Output

### Human report (stdout)

The default report prints a summary table, the `[OK]` success line (or a
per-failure list), any flaky-test panel, `Random order: seed <seed> (replay
with --seed <seed>)` when ordering is active, `Run artifacts: <run_dir>`, and,
on a failing run, the captured `--- Godot stdout ---` / `--- Godot stderr ---`
sections (truncated at the pinned limit). `--compact` replaces the verbose
failure dump and Godot process output with one short line per failing test;
`--durations N` appends a table of the N slowest test durations (`0` shows all,
omit to disable). The human tables are intentionally simpler than upstream
where the contract vectors compare exit codes only; the shared
envelope/JSON/JUnit surfaces are byte-exact.

### JSON (root `--json`)

In root `--json` mode the CLI emits exactly one envelope on stdout (key order
`schema_version, command, ok, exit_code, data, warnings, errors`) with
`command: "test"` and a `data` payload in upstream key order:

```json
{"status": "passed", "total": 3, "passed": 3, "failed": 0, "skipped": 0, "duration": 0.0, "junit_xml_path": "<path>", "coverage_data_path": null, "artifact_index_path": "<run_dir>/artifacts.json", "failures": []}
```

The payload key order is `status,total,passed,failed,skipped,duration,
junit_xml_path,coverage_data_path,artifact_index_path,failures`;
`artifact_index_path` is non-null and points to the published index for every
non-empty run (null only when no index is published, e.g. a zeroed empty shard
or an interrupt before the run marker is created). `failures` is a compact
array; each entry carries `suite`, `test`, `message`, and optional
`location`/`snippet` fields. Human lines (`Random order:`, `Run artifacts:`) are
routed to stderr under root `--json` so stdout remains a single JSON envelope.
Test failures add a `TestFailureError` entry in the envelope `errors` array
(and exit 1 unless
`--no-exit-code`). Infrastructure and interrupt failures emit a zeroed error
payload:

```json
{"status": "error", "total": 0, "passed": 0, "failed": 0, "skipped": 0, "duration": 0.0, "failures": []}
```

with `status` `"error"` for infrastructure failures and `"interrupted"` for an
interrupt.

### JUnit XML

The default JUnit path is `<project_root>/.gd-tools/results.xml`; `--junit-xml`
overrides it (resolved against the CWD). The document is
`<?xml version='1.0' encoding='utf-8'?>` followed by
`<testsuites><testsuite name="gd-tools-native" tests=... failures=...
skipped=... time=...>` with one `<testcase>` per result, written atomically
(parent directories created), plus `<properties><property name="artifact_index"
value="..." /></properties>` when the artifact index path is non-null. Failed
cases carry a `<failure>` element with the structured failure text; skipped
cases carry `<skipped>`; flaky cases carry `flaky`/`attempts` properties.

## Process and interrupt behavior

- Each scheduled suite/batch runs in its own Godot process; the runner sets the
  `GD_TOOLS_NATIVE_*` protocol environment keys (`MANIFEST`, `RESULT`,
  `EVENTS`, `LOG`, `SCREENSHOT`, `RUN_ID`) plus `GD_TOOLS_WORKER_SLOT`
  (`0..workers-1`, assigned by batch index modulo worker count for deterministic
  slot directories). `GD_TOOLS_SUITE_NAME` is set only for isolated suite
  processes; batches unset it so one worker cannot claim a single suite's name.
  `GD_TOOLS_STRICT_ORPHANS=1` is added when strict orphans are enabled. Both
  isolated and batched worker processes receive `GD_TOOLS_SNAPSHOT_UPDATE=1`
  iff update mode and `GD_TOOLS_SNAPSHOT_CHECK=1` iff check mode; otherwise
  `GD_TOOLS_SNAPSHOT_CHECK` is removed from the inherited environment. The
  addon's `GD_TOOLS_SNAPSHOT_BASE` default (`res://.gd-tools/snapshots`) is
  honored.
- Worker count is `max(1, min(cpus, ceil(suites / 12)))` by default (using the
  native default batch size of 12) or `max(1, min(cpus, parallel, suites))`
  with effective `parallel`. Batches contain at most 12 consecutive batch-eligible
  suites; ineligible suites and `--isolate=suite` runs are singletons. Results
  are merged in deterministic discovery/plan order, not completion order.
  `--exitfirst`/`-x` stops new dispatches after the first failing result while
  allowing in-flight batches to finish.
- A suite whose process fails to spawn, or whose run directory is missing,
  is reported as a synthetic `<process>` result with diagnostic kind `engine`
  so one broken suite cannot abort the whole run (see
  [Divergences](#divergences-from-the-pinned-oracle)).
- On a per-test or process timeout, or on interrupt, each captured pipe gets
  one bounded ~200 ms drain read, then the process group is killed with
  SIGKILL. Captured engine output is best-effort; the guarantee is that no
  process survives and the run never hangs.
- Interactive SIGINT/SIGTERM is handled by a `std.sys.Signals` watcher: the run
  is cancelled, the artifact index (if the run marker was created) is republished
  with `status="incomplete"` and the effective `seed`, the human report prints
  `Run interrupted: artifacts marked incomplete at <run_dir>` (or the pinned
  interrupt message when no run directory exists) to stderr, a
  `command`/`interrupted` error is reported, the process exits 130, and **no
  JUnit report is written**. This covers every phase, not only suite execution:
  an interrupt during the Godot project import or during the protocol preflight
  stops the run at that point, before the run directory is created or any suite
  is dispatched.
- The protocol integer fields accept integral floats (Godot's JSON parser types
  all numbers as float); non-integral numbers are rejected.

## Real-Godot test setup

Real-Godot integration and the runner's own E2E tests expect a pinned Godot 4.8
Linux binary at `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` and select
it with `GODOT_BIN`:

```bash
GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 \
  compat/.venv/bin/python -m unittest discover -s compat/tests
```

The binary is not committed (Godot is an external dependency). Evidence:

- Release zip:
  `https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip`
- Zip SHA-256:
  `df6cc1aa1dab73ae61bfe9607a4cbcd8e9d8312f1c2792bc7234c2c3bb3b8893`
- Binary SHA-256:
  `282e94c68452b889e85f8ce42bc08ddc3bab8fce0633c567ddd4856c02e1942a`
- `--version`: `4.8.stable.official.6b1d9928d`

On this host the binary prints a harmless `libfontconfig.so.1` stderr warning
and a root-superuser warning; neither is a test failure. Provisioning evidence
lives in `.conductor/evidence/godot-4.8-download.txt`.

## Divergences from the pinned oracle

These are intentional, accepted divergences from the read-only Python
`gd-tools` snapshot (original numbering retained; retired items omitted):

1. **`_version.txt` marker.** Both managed addons write the Blood package
   version `0.1.0\n`, not upstream `1.0.0\n`. Byte-for-byte equality with
   upstream applies to the eleven `.gd` addon files (nine test addon plus two
   coverage addon) only; the oracle comparator pins both markers separately
   (`ADDON_VERSION_MARKER` in
   `compat/src/gdtools_oracle/test_runner_compare.py`). The runtime stamps each
   addon with the version of the implementation that wrote it.
2. **Embedded addon assets.** Both addons' bytes are embedded as generated Blood
   constants in `blood/packages/gdtools/test_addon_assets.blood` and
   `blood/packages/gdtools/coverage_addon_assets.blood`, regenerated and
   checked by the dev-only oracle command `gdtools_oracle addon-assets
   [--check]`. There is no runtime dependency on the snapshot.
3. **Integral floats in protocol integers.** Protocol integer fields accept
   integral floats (Godot's JSON parser types all numbers as float);
   non-integral numbers are rejected.
4. **Preflight error code.** Preflight failures surface envelope code
   `NativePreflightError`; import failures keep `GdToolsError`.
5. **Synthetic `<process>` result.** A spawn failure or missing run directory is
   reported as a synthetic `<process>` result with diagnostic kind `engine`
   instead of raising, so one broken suite cannot abort the run.
6. **Bounded drain on teardown.** On timeout/interrupt each pipe gets one
   bounded ~200 ms drain read before the process group is SIGKILLed. Captured
   engine output is best-effort; the guarantee is no surviving process and no
   hang.
8. **Frozen pre-RM-11 `NoSuchOption` wording.** The RM-9a execution/output
   flags (`--parallel`, `--durations`, `--no-cache`, `--exitfirst`/`-x`,
   `--strict-orphans`/`--no-strict-orphans`, `--isolate=suite`, `--compact`),
   the RM-9b selection/ordering/snapshot flags (`--shard`, `--random-order`/
   `--no-random-order`, `--seed`, `--snapshot-check`, `--snapshot-update`), the
   RM-10 coverage flags (`--coverage`, `--min`, `--min-branch`,
   `--show-uncovered`, `--no-coverage-cache`), and the RM-11 watch/changed flags
   (`--watch`, `--changed`, `--base`) are all implemented. Two RM-11 flag
   combinations — `test --base` without `--changed`, and `test --watch
   --changed` — intentionally preserve the frozen pre-RM-11 `NoSuchOption`
   wording (`Error: No such option '<flag>'.`, exit 2) pinned in
   `compat/goldens/test_runner/baseline.json`, so those vectors remain
   byte-compatible and are excluded from the additive `watch_check_contract`
   catalog. See [`native-watch-and-check.md`](native-watch-and-check.md).
10. **Coverage addon shipped and exercised.** `gdtools test` deploys the pinned
    coverage addon (`coverage.gd`, `coverage_core.gd`) because the engine addon
    `preload`s `res://addons/gd-tools-coverage/coverage_core.gd` and references
    `GdToolsNativeCoverage` for every suite. With coverage enabled, the
    `PLAN_VERSION = 10` planner and `INSTRUMENT_CACHE_VERSION = 1` instrument
    cache feed `GdToolsNativeCoverage` in the Godot workers, merged
    `COVERAGE_DATA_VERSION = 1` hit maps are written to `coverage.json` and
    reported in all six formats; no `_GDTCoverage` autoload entry in
    `project.godot` is required. The integration harness stages nothing: the
    fresh-project scenario relies on the CLI's own sync.
11. **Signal handling.** Interactive SIGINT/SIGTERM uses a
    `std.sys.Signals` watcher; interrupt maps to exit 130 with an `interrupted`
    envelope and no JUnit write.
12. **Non-byte-exact human table.** Help text and human tables may be simpler
    where the contract vectors compare exit codes only. The exact
    JSON/envelope/payload and JUnit bytes are byte-compatible.

## Deferred surface

No `test` command options remain deferred: every upstream `test` flag is
implemented. `migrate` (RM-14) is the only deferred CLI command; see
[`cli-contract.md`](cli-contract.md#intentional-divergences-and-limits).
Stale `REMOVED_COVERAGE_FILES` cleanup is handled by `gdtools clean --coverage`,
and deploying the coverage addon files plus backing up/removing legacy
`pre_run_hook.gd`/`post_run_hook.gd` is part of `gdtools test` and
`gdtools clean --coverage`.

Implemented in RM-9a (no longer deferred): `--parallel`, `--durations`,
`--no-cache`, `-x`/`--exitfirst`, `--strict-orphans`/`--no-strict-orphans`,
`--isolate=suite`, and `--compact`, together with concurrent worker dispatch,
≤12-suite batching, deterministic result merging, slowest-N durations, and
content-keyed fail-open import/preflight caches.

Implemented in RM-9b (no longer deferred): `--shard K/N`,
`--random-order`/`--no-random-order`, `--seed`, `--snapshot-check`, and
`--snapshot-update`; CLI > `[test]` config > default resolution for `parallel`,
`durations`, `strict_orphans`, `random_order`, `seed`, and `snapshot_check`;
single-value last-wins `--test`; CPython-exact seeded suite/method ordering with
seed replay; snapshot env propagation; 32-hex Safe Run IDs; and
`artifacts.json` index publication (`artifact_index_path` in JSON,
`artifact_index` JUnit property, `Run artifacts:` / `Random order:` lines,
`Run interrupted:` incomplete status, and retention pruning).

Implemented in RM-10 (no longer deferred): `--coverage`, `--min`,
`--min-branch`, `--show-uncovered`, and `--no-coverage-cache`, with
`[coverage]` config fallback, `PLAN_VERSION = 10` planning, versioned plan and
instrument caches, coverage env propagation to isolated/batched Godot workers,
per-suite data merge into `coverage.json`, `coverage_data_path` on the JSON
envelope, six report formats, threshold gating, and the full
`gdtools coverage` command group. See [`native-coverage.md`](native-coverage.md).

Implemented in RM-11 (no longer deferred): `--watch`, `--changed`, `--base`,
dependency-graph suite selection across `.gd`/`.tscn`/`.tres` and root config,
watch event coalescing and interactive TTY hotkeys (`a`, `f`, `r`/Enter, `q`),
and the combined `check` command (`--skip-format`, `--skip-lint`, `--skip-test`,
`--coverage`, `--changed`, `--fail-fast`, `--no-cache`, `-j/--jobs`,
`--report-format`). See [`native-watch-and-check.md`](native-watch-and-check.md).

## Verification

From `blood/`:

```bash
blood check
blood lint
blood test
blood build gdtools.main -o .blood/bin/gdtools
blood build lintprobe.main -o .blood/bin/lintprobe
blood build formatprobe.main -o .blood/bin/formatprobe
.blood/bin/gdtools --smoke
```

From the repository root:

```bash
compat/.venv/bin/python -m gdtools_oracle manifest --check
compat/.venv/bin/python -m gdtools_oracle generate        # expects 0 written
compat/.venv/bin/python -m gdtools_oracle verify
GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 \
  compat/.venv/bin/python -m unittest discover -s compat/tests
compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools
compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools
GDTOOLS_NATIVE_COMPARE=1 \
  compat/.venv/bin/python -m unittest discover -s compat/tests \
  -p 'test_test_runner_additive_vectors.py' \
  -k test_compare_native_runner_all_vectors
GDTOOLS_NATIVE_COMPARE=1 \
  compat/.venv/bin/python -m unittest compat.tests.test_watch_check_contract
compat/.venv/bin/python -m gdtools_oracle addon-assets --check
```

`compare-native` runs the 98 committed CLI contract vectors; it prints
deterministic `{command, status, binary, checked, mismatches}` JSON and exits
nonzero on any mismatch. `compare-native-test-runner` runs the 19 deterministic
pinned baseline test-runner vectors (CLI/JSON/JUnit/addon hashes) against the
supplied binary. The 72 additive vectors (38 RM-9a + 38 RM-9b) under
`compat/fixtures/test_runner/` are opt-in and run by the
`GDTOOLS_NATIVE_COMPARE=1` unittest command above, which checks the 19 pinned
baselines and all 72 additive vectors. The RM-11 `test_watch_check_contract`
suite runs the 27 consolidated additive `check`/`--watch`/`--changed` vectors
plus SHA-256 digest checks of all seven pinned baselines. The
`compare-native-linter` and `compare-native-formatter` comparators additionally
require `--probe blood/.blood/bin/lintprobe` and
`--probe blood/.blood/bin/formatprobe`, respectively. See
[`../compat/README.md`](../compat/README.md) for the oracle harness,
normalization rules, and the real-Godot fixture project.
