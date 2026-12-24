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

Scope: this track implements the vertical slice of the native runner
(`test` command, protocol v4 preflight/execution, JUnit, JSON payload). The
broader deferred surface is listed under [Deferred surface](#deferred-surface).

## Synopsis

```text
gdtools test [OPTIONS] [PATHS]...

Options:
  --runtime [native|gut]   Test runtime selection.
  --suite TEXT             Run only the suite with this class name.
  --test TEXT              Run only the named test method (repeatable).
  --tag TEXT               Run only suites with a matching tag (repeatable).
  --test-timeout FLOAT     Per-test timeout in seconds.
  --timeout INTEGER        Overall execution timeout in seconds.
  --junit-xml PATH         Write JUnit XML results to PATH.
  --no-exit-code           Exit 0 even when tests fail.
  --help                   Show this message and exit.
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
| `--suite TEXT` | Run only the suite whose class name matches. | Filters discovered suites by name. |
| `--test TEXT` | Run only the named test method. | The option is repeatable, but only the **last** value is applied (intentional divergence — see [Divergences](#divergences-from-the-pinned-oracle)). |
| `--tag TEXT` | Run only suites carrying a matching tag. | Repeatable. When supplied it overrides the configured `test.tags`; otherwise the configured tag list applies. |
| `--test-timeout FLOAT` | Per-test timeout in seconds. | Must be greater than 0. Defaults to the configured `test.timeout_seconds` (5.0). |
| `--timeout INTEGER` | Overall process/execution timeout in seconds. | Must be greater than 0. Defaults to 300 seconds. |
| `--junit-xml PATH` | Write the JUnit XML report to `PATH`. | Resolved against the current working directory. Defaults to `<project_root>/.gd-tools/results.xml`. |
| `--no-exit-code` | Suppress the exit-1 test-failure code. | Only exit 1 is suppressed; an infrastructure failure still exits 2. The JSON payload and the human report still show the failures. |
| `--help` | Print the `test` help and exit 0. | `-h` is not accepted (unknown option, exit 2). |

Long options accept `=` (`--suite=MySuite`); value-taking options without a
value exit 2 with `Option '<name>' requires an argument.`; a value on a flag
(`--no-exit-code=x`) exits 2 with `Option '<name>' does not take a value.`.

### Usage and config errors (exit 2)

- Unknown options — including every deferred RM-9/10/11/12/18 flag (see
  [Deferred surface](#deferred-surface)) — are rejected as unknown options:
  `Error: No such option '--parallel'.` for long forms and
  `Error: No such option '-x'.` for unknown short forms.
- Non-numeric numeric options fail their value parse:
  `Error: Invalid value for '--timeout': 'abc' is not a valid integer.` and
  `Error: Invalid value for '--test-timeout': 'abc' is not a valid float.`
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
| `2` | Usage/config/root errors, and infrastructure failures (Godot resolution, version gate, addon deployment, import, preflight, JUnit write, suite infrastructure error, no suites found, `test.runtime`/`--runtime` validation). A suite whose individual run reports an infrastructure status also makes the whole run exit 2, even with `--no-exit-code`. |
| `130` | The run was interrupted (SIGINT/SIGTERM). |

`--no-exit-code` maps only exit 1 to 0; it never masks an infrastructure
failure (exit 2) or an interrupt (exit 130).

## Pipeline

`gdtools test` runs the following stages in order:

1. **Runtime validation.** `--runtime` is checked before the project is
   resolved; the configured `test.runtime` is checked once the config is
   loaded (both exit 2 on `gut` or an invalid value).
2. **Root and config.** Resolve the project root (shared contract), load
   `gd-tools.toml`, and compute effective settings (process timeout, per-test
   timeout, retries, tags). Deferred config fields (`parallel`, `durations`,
   `random_order`, `seed`, `strict_orphans`, `snapshot_check`) are accepted by
   the model but are inert.
3. **Godot resolution and version gate.** Resolve a Godot binary and probe
   `--version`, then require 4.5+.
4. **Addon auto-sync.** Deploy both managed addons (the native test addon
   and the coverage addon it preloads; see below).
5. **Discovery and filtering.** Find suites under the inputs and apply the
   suite/test/tag filters (see below).
6. **Project import.** Run Godot `--headless --path <root> --import`. A
   completed nonzero exit is *not* fatal on its own; a spawn failure or a
   timeout is fatal.
7. **Protocol v4 preflight.** Write `<run_dir>/preflight.manifest.json`, run the
   bundled preflight script, and read back the preflight result.
8. **Sequential suite execution.** Run each suite in its own Godot process
   (one process per suite, sequentially).
9. **Aggregation.** Combine per-test results (status, attempts, duration,
   diagnostics), applying retries.
10. **JUnit report.** Write the JUnit XML atomically, creating parent
    directories.
11. **Report.** Emit the human report (stdout) or, in root `--json` mode, one
    JSON envelope on stdout with the result payload (human lines routed to
    stderr).

Run directory: `<project_root>/.gd-tools/artifacts/<run_id>` where
`run_id` is `native-<clock>` (a monotonic clock reading, unique per process).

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
nine test-addon files. The collector is inert unless a coverage plan is
supplied; no `_GDTCoverage` autoload entry in `project.godot` is needed for
suites to compile and run, and neither the autoload registration (RM-12) nor
real coverage execution/thresholds/reports (RM-10) is implemented here.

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
per-failure list), any flaky-test panel, and, on a failing run, the captured
`--- Godot stdout ---` / `--- Godot stderr ---` sections (truncated at the
pinned limit). The human tables are intentionally simpler than upstream where
the contract vectors compare exit codes only; the shared envelope/JSON/JUnit
surfaces are byte-exact.

### JSON (root `--json`)

In root `--json` mode the CLI emits exactly one envelope on stdout (key order
`schema_version, command, ok, exit_code, data, warnings, errors`) with
`command: "test"` and a `data` payload in upstream key order:

```json
{"status": "passed", "total": 3, "passed": 3, "failed": 0, "skipped": 0, "duration": 0.0, "junit_xml_path": "<path>", "coverage_data_path": null, "artifact_index_path": null, "failures": []}
```

`failures` is a compact array; each entry carries `suite`, `test`, `message`,
and optional `location`/`snippet` fields. Test failures add a
`TestFailureError` entry in the envelope `errors` array (and exit 1 unless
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
(parent directories created). Failed cases carry a `<failure>` element with
the structured failure text; skipped cases carry `<skipped>`; flaky cases carry
`flaky`/`attempts` properties. The `artifact_index` property is omitted because
artifact-index publication is deferred (see
[Divergences](#divergences-from-the-pinned-oracle)).

## Process and interrupt behavior

- Each suite runs in its own Godot process; the runner sets the
  `GD_TOOLS_NATIVE_*` protocol environment keys (`MANIFEST`, `RESULT`,
  `EVENTS`, `LOG`, `SCREENSHOT`, `RUN_ID`) plus `GD_TOOLS_SUITE_NAME` and
  `GD_TOOLS_WORKER_SLOT`.
- A suite whose process fails to spawn, or whose run directory is missing,
  is reported as a synthetic `<process>` result with diagnostic kind `engine`
  so one broken suite cannot abort the whole run (see
  [Divergences](#divergences-from-the-pinned-oracle)).
- On a per-test or process timeout, or on interrupt, each captured pipe gets
  one bounded ~200 ms drain read, then the process group is killed with
  SIGKILL. Captured engine output is best-effort; the guarantee is that no
  process survives and the run never hangs.
- Interactive SIGINT/SIGTERM is handled by a `std.sys.Signals` watcher: the run
  is cancelled, the human report prints the pinned interrupt message to stderr,
  a `command`/`interrupted` error is reported, the process exits 130, and **no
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
`gd-tools` snapshot:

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
7. **Deferred artifact index.** `artifact_index_path` is always `null` and the
   JUnit report omits the `artifact_index` property.
8. **Deferred flags rejected.** `--parallel`, `--durations`, `--coverage`,
   `--min`, `--min-branch`, `--show-uncovered`, `--no-cache`, `--watch`,
   `--changed`, `--base`, `--snapshot-check`, `--snapshot-update`,
   `--exitfirst`/`-x`, `--shard`, `--random-order`, `--seed`,
   `--strict-orphans`, `--isolate`, and `--compact` are rejected as unknown
   options with exit 2, not silently accepted.
9. **`--test` last-wins.** Only the **last** `--test` selector is applied
   (the upstream Click option is not repeated); `--tag` remains repeatable.
10. **Coverage addon shipped; autoload and coverage execution still deferred.**
    `gdtools test` deploys the pinned coverage addon (`coverage.gd`,
    `coverage_core.gd`) because the engine addon `preload`s
    `res://addons/gd-tools-coverage/coverage_core.gd` and references
    `GdToolsNativeCoverage` for every suite. `--coverage` and the related
    coverage flags remain rejected with exit 2, no instrumentation runs, and no
    `_GDTCoverage` autoload entry is registered in `project.godot`; autoload
    registration and the lifecycle commands remain with RM-12, and real coverage
    planning/thresholds/reports with RM-10. The integration harness stages
    nothing: the fresh-project scenario relies on the CLI's own sync.
11. **Signal handling.** Interactive SIGINT/SIGTERM uses a
    `std.sys.Signals` watcher; interrupt maps to exit 130 with an `interrupted`
    envelope and no JUnit write.
12. **Non-byte-exact human table.** Help text and human tables may be simpler
    where the contract vectors compare exit codes only. The exact
    JSON/envelope/payload and JUnit bytes are byte-compatible.

## Deferred surface

Not implemented by this vertical slice (the flags are rejected, not accepted):

- Parallel execution, durations/slowest-test limits, coverage `--coverage`
  runs/thresholds/reports (RM-10), watch/changed modes, snapshots, exit-first,
  sharding, random ordering/seeding, strict-orphans, isolation, and compact
  mode (RM-9/10/11/12/18 surface).
- Artifact-index publication.
- Coverage lifecycle extras: `_GDTCoverage` autoload registration in
  `project.godot`, `init`/`addons`/`doctor`/`clean` commands, and stale
  `REMOVED_COVERAGE_FILES` cleanup (RM-12). Deploying the coverage addon files
  themselves is now part of `gdtools test`.
- The deferred config fields (`parallel`, `durations`, `random_order`, `seed`,
  `strict_orphans`, `snapshot_check`) are accepted by the config model but do
  not change runner inputs.

## Verification

From `blood/`:

```bash
blood check
blood lint
blood test
blood build gdtools.main -o .blood/bin/gdtools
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
```

`compare-native` runs the 98 committed CLI contract vectors; it prints
deterministic `{command, status, binary, checked, mismatches}` JSON and exits
nonzero on any mismatch. `compare-native-test-runner` runs the 20 deterministic
test-runner vectors (CLI/JSON/JUnit/addon hashes) against the supplied binary.
See [`../compat/README.md`](../compat/README.md) for the oracle harness,
normalization rules, and the real-Godot fixture project.
