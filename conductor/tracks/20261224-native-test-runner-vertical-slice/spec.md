# Implement native test-runner vertical slice — Specification

**Track:** `20261224-native-test-runner-vertical-slice`  
**Type:** feature  
**Priority:** high  
**Status:** approved

## Overview

Add the first native `gdtools test` command to the Blood CLI. The command owns project/config resolution, Godot discovery and version gating, suite discovery and filtering, deployment of the managed GDScript test addon, protocol v4 manifest/preflight/result exchange with Godot, sequential per-suite execution with timeouts and retries, result aggregation, JUnit XML output, JSON result payloads, and exit codes. Godot owns suite loading, lifecycle hooks, assertions, async execution, parameterization, and test isolation. This track delivers a complete end-to-end vertical slice for a single sequential runner, while batching/parallelism, caches, sharding/ordering, snapshots, changed-file selection, coverage, watch/check, and full `init`/asset management remain in follow-up tracks.

## Problem & Motivation

The pinned Python `gd-tools` implementation already has a native Godot test runner, but the incremental Blood port has only implemented `gdtools config` commands and shared CLI/config/envelope infrastructure. RM-5 is the first user-facing runtime command and the first real bridge between the native CLI and an external Godot process. Delivering it only after the full parity surface would leave the process orchestration, protocol v4 models, addon bundling, and test execution contract unproven. A vertical slice proves those risky seams now, establishes contract goldens and real-Godot verification, and unblocks RM-9/RM-10/RM-11.

## Goals & Success Metrics

### Goals

- Users can run `gdtools test` against a Godot project and get accurate pass/fail/skip results with stable exit codes and JSON/JUnit reporting.
- The CLI deploys the managed test addon without requiring a separate Python tool or manual copy.
- The CLI and addon exchange strict protocol v4 manifests, preflight results, and suite results with clear failure diagnostics for protocol, engine, and process errors.
- Behavior that can be compared without Godot matches the pinned Python `gd-tools` oracle; real-Godot tests verify the addon-driven end-to-end path.
- The implementation remains native Blood with no Python runtime or `compat/` dependency in product code.

### Success Metrics

- `blood check`, `blood lint`, and `blood test` pass in `blood/`.
- Contract/oracle parity checks pass for discovery, flag/runtime validation, result shaping, JSON envelopes, JUnit XML, addon deployment, and exit codes.
- Real Godot 4.8 Linux end-to-end tests pass for pass/fail/skip/retry/timeout/parameterized/filtered runs.
- No in-flight Godot process survives a timeout or interrupt in integration tests.
- A generated addon asset test proves all 9 shipped file byte sequences equal the pinned upstream addon files.

## Scope

### In Scope

- New `gdtools test [PATHS]...` command and in-scope options: `--runtime`, `--suite`, `--test` (repeatable), `--tag` (repeatable), `--test-timeout`, `--timeout`, `--junit-xml`, `--no-exit-code`.
- Existing root flags/behavior for `-p/--project`, `-v/-q`, and root-position `--json`, with the shared v1 envelope and exit-code table.
- Configuration loading via the existing config model, including rejection of `test.runtime = "gut"` and `--runtime gut` with the existing GUT migration message (exit 2).
- Project import command (`--headless --import`), Godot binary resolution/version probe/4.5+ gate, test directory resolution, suite discovery, filters, tag selection, timeout/retry propagation, and no-suite errors.
- Protocol v4 strict models and atomic JSON writes for preflight and per-suite manifests/results, environment setup/clearing, exit-code/status consistency checks, and process timeout/crash diagnostics.
- Sequential one-process-per-suite execution in discovery order, including preflight-resolved suites and headless/windowed integration execution mode.
- Aggregation into CLI test results, pass/fail/skip mapping, duration/count totals, flaky attempts awareness, author-facing failure shaping, human output, root JSON payloads, JUnit XML output, and exit codes 0/1/2/130.
- Bundling the 9 managed `addons/gd-tools-test/` GDScript files as generated Blood constants, plus automatic addon deployment/sync at the start of `gdtools test` (missing copy, identical untouched, differing file backed up then overwritten, `_version.txt`, idempotent updates).
- Linux process handling with process groups and termination on timeout/interrupt; Windows-specific termination deferred.
- Documentation updates and verification evidence, including compatibility-oracle coverage and real Godot 4.8 Linux end-to-end tests.

### Out of Scope

- Batching, worker pools, `--parallel`, preflight/import caches, `--no-cache`, artifact index publication/retention/cleanup, per-event NDJSON streaming output, and coverage flags/hooks (`--coverage`, `--min`, `--min-branch`, `--show-uncovered`, coverage data paths/thresholds) — remaining RM-9/RM-10 work.
- `--shard`, `--random-order`/`--no-random-order`, `--seed`, `--durations`, `--compact`, `--exitfirst/-x`, `--isolate`, `--strict-orphans`/`--no-strict-orphans`, `--snapshot-check`/`--snapshot-update`, `--changed`/`--base`, `--watch` — remaining RM-9/RM-11 work.
- `gdtools init`, `gdtools addons` management/removal/stale-file cleanup, version/doctor commands, release packaging changes, and editor/coverage addons — RM-12/RM-13.
- Replacing or modifying GDScript addons, editing the `gd-tools/` reference snapshot, or adding Python/`compat/` runtime dependencies to product code.
- Windows/macOS process-tree verification; Windows support remains deferred to RM-18.
- Design-time/editor plugin behavior and config/format/lint/parser changes.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | `gdtools test [PATHS]...` is registered in the root CLI and help. It parses the in-scope options and root flags with the shared CLI option rules (`--` terminator, `=`/attached values, unknown options/missing values/unexpected extra arguments exit 2). | Must |
| FR-2 | `--runtime` accepts only the native-compatible values; `gut` behavior matches the pinned contract: `--runtime gut` and config `test.runtime = "gut"` fail before execution with the GUT migration message and exit 2. Unknown runtime values fail as usage/config errors with exit 2. | Must |
| FR-3 | Effective test inputs follow upstream resolution: `PATHS` override `test.test_dirs`; relative paths resolve against the project root; a `.gd` path is exact and a directory is recursed for `*.gd`; missing paths are ignored; test files/paths are de-duplicated and sorted deterministically by POSIX path. Config `test.prefix`/`suffix` remain accepted config fields but discovery follows the pinned scanner behavior (all `.gd` files under selected paths; method names use the fixed `test_` prefix). CLI tags replace config `test.tags` when any `--tag` is supplied; otherwise config tags apply. | Must |
| FR-4 | Suite discovery reproduces the pinned regex/semantic oracle: files extending `GdToolsTest` become suites (class-name or path-stem name); `func test_*` functions (including `static`) become tests; `const TAGS = [...]` string arrays become tags; isolated/integration declarations are parsed for manifest/preflight parity; helper files are ignored; `GutTest` files fail with the migration error; a file declaring `test_*` without `GdToolsTest`/`GutTest` fails naming the unsupported base; unreadable files, invalid UTF-8, or malformed declarations surface a clean exit-2 discovery error. | Must |
| FR-5 | `--suite NAME` filters by exact suite name; `--test SELECTOR` matches exact test names or parameterized selectors `name[case]`, preserving the selector for preflight; repeatable `--tag` filters suites by any tag intersection; suites with no tests after filtering are omitted; if no suites remain the command fails with `No test suites were found. Add a suite extending GdToolsTest.` and exit 2. | Must |
| FR-6 | Godot resolution order is config `godot.binary`, environment `GODOT_BIN`/`GODOT4_BIN`/`GODOT_PATH`, `PATH` (`godot`, then `godot4`), then the pinned common installation locations. Each binary is probed with `--version` (10s timeout), parsed for leading `major.minor[.patch]`, and must be >= 4.5.0. Missing, unprobeable, unparseable, or old binaries fail with an actionable exit-2 error and JSON error payload. | Must |
| FR-7 | After addon sync, the command runs project import: `[godot, "--headless", "--path", project_root, "--import"]` with capture, UTF-8 replacement decoding, and the effective process timeout (`--timeout`, default 300s). Spawn/timeout failures are exit 2; matching the pinned oracle, a completed import with nonzero exit is not itself fatal because preflight validates project usability. | Must |
| FR-8 | The CLI writes a protocol v4 `NativeManifest` atomically for preflight with discovered suites/tests/timeouts/retries/tags/integration/coverage metadata and invokes Godot with `--headless --path <root> --script res://addons/gd-tools-test/gd_tools_test_preflight.gd --log-file <log>`, setting `GD_TOOLS_NATIVE_PREFLIGHT_MANIFEST` and `_RESULT` and clearing stale runner environment keys. It validates `NativePreflightResult` strictly (forbid unknown fields, check enum/field constraints), verifies status/exit consistency (`ok`→0, `error`→2), merges preflight-resolved suites with discovered metadata, and fails exit 2 on malformed/missing/timeout/engine errors with bounded diagnostics. | Must |
| FR-9 | Each selected suite runs sequentially in discovery order as its own Godot process with strict per-suite `NativeManifest`, environment (`GD_TOOLS_NATIVE_MANIFEST`, `_RESULT`, `_EVENTS`, `_LOG`, `_SCREENSHOT`, `_RUN_ID`, `GD_TOOLS_SUITE_NAME`, `GD_TOOLS_WORKER_SLOT`, and defined clearing of snapshot/strict-orphan env), `--path <root> --script res://addons/gd-tools-test/gd_tools_test_runner.gd --log-file <log>`, and `--headless` except when preflight resolved windowed integration mode. Suite status/exit consistency is `passed`→0, `failed`/`cancelled`→1, `error`→2. | Must |
| FR-10 | Process execution handles stdout/stderr capture, timeouts, spawn failures, missing/unparseable/invalid result JSON, exit/status mismatch, crashes, and test-level timeout/retry/flaky metadata. Process timeouts kill the whole process tree/process group, reap the child, and yield synthetic failed/error details with bounded diagnostics; infrastructure/protocol failures from a suite classify the overall run as `error` (exit 2), test failures as `failed` (exit 1). | Must |
| FR-11 | Tests accept configured/CLI per-test timeout and retries in the manifest; `--test-timeout` overrides `test.timeout_seconds` and config `test.retries` applies. Native test status mapping is `passed`→pass, `skipped`/`pending`→skip, `failed`/`error`/`timeout`/`crashed`→fail. Totals/durations/suite/test ordering reflect the run; passed-after-retry tests retain attempts/flaky information. | Must |
| FR-12 | The 9 managed `addons/gd-tools-test/` files are embedded byte-for-byte via generated Blood constants from the read-only upstream source (single generated module and deterministic regeneration/hash check). The product does not read the Python snapshot or `compat/` at runtime. | Must |
| FR-13 | Before import/preflight, `gdtools test` auto-syncs the addon into `<project>/addons/gd-tools-test/`: byte-identical files are untouched (mtime preserved), missing files are created, differing files are backed up to `addons/gd-tools-test/.backups/<filename>.bak` with a warning and then replaced, and `_version.txt` is written as `<version>\n` only when content differs (idempotent); no stale-file removal occurs; I/O/deployment failures exit 2 with actionable diagnostics. This deliberate divergence from upstream `test` is documented and tested. | Must |
| FR-14 | On every completed native run (including test failures and infrastructure results produced after suite execution), the CLI atomically writes JUnit XML to the resolved `--junit-xml` path (computed against process CWD) or default `<project_root>/.gd-tools/results.xml`, creating parents. XML matches the pinned shape: UTF-8 declaration, `<testsuites>`, one `gd-tools-native` `<testsuite>`, counts/time, testcases with classname/name/time, skip/failure children, diagnostics JSON with sorted keys, and flaky/attempt properties. | Must |
| FR-15 | Root `--json` emits exactly one shared-envelope line on stdout (`schema_version: 1`, `command: "test"`, `ok` iff exit 0, `exit_code`, `data`, `warnings`, `errors`), with human output on stderr. Result `data` fields preserve upstream order `status,total,passed,failed,skipped,duration,junit_xml_path,coverage_data_path,artifact_index_path,failures`; error prefix failures use `status` and zeroed counters/duration/empty failures; test failure data includes failed counts and compact failures. `failure` entries preserve key order `suite,test,message` plus optional `location`/`snippet` using the pinned truncation/collapse rules. | Must |
| FR-16 | Exit codes follow the shared map: 0 when all selected tests pass (warnings allowed; skipped-only also succeeds), 1 for test failures, 2 for usage/config/Godot/addon/discovery/import/preflight/protocol/infrastructure errors, 130 for interrupt. `--no-exit-code` suppresses only test-failure exit 1 (still reporting `status: "failed"`), never infrastructure exit 2 or interrupt 130. Human output on success/failure is semantically equivalent to upstream (summary, failure details, diagnostics, aggregate counts); under root `--json` it is routed to stderr. | Must |
| FR-17 | SIGINT and SIGTERM during preflight/execution terminate in-flight Godot process trees, stop dispatching further suites, leave no orphan processes, report interruption with exit 130 and the shared envelope/human path, and do not leave truncated JSON/JUnit files. | Must |
| FR-18 | Deferred features/flags remain rejected or documented as out of scope without silently pretending to implement runtime behavior: unsupported `test` options that belong to RM-9/RM-10/RM-11 are either rejected with usage exit 2 (for undeclared options) or accepted per existing config only where config already defines fields; runtime execution must not claim parallelism/coverage/watch/cache/shard/ordering/snapshot semantics. | Must |
| FR-19 | Update authoritative docs (`docs/cli-contract.md` and/or a dedicated native-test-runner doc) for command usage, options, config usage, JSON payloads, JUnit XML, exit codes, addon sync divergence, Godot requirement, and deferred features. Add oracle contract fixtures/goldens for test-runner behavior and real-Godot fixture tests that can run from a locally supplied official Godot 4.8 Linux binary. | Must |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | **Native and standalone:** all product logic is Blood in `blood/packages/gdtools`; no Python, `compat/`, or `gd-tools/` runtime dependency; asset constants are generated at development/build time only. |
| NFR-2 | **Determinism:** discovery order, output ordering, generated asset bytes, JSON key order, JUnit bytes, and manifest payloads are deterministic; atomic writes use a neighbor temporary file and replace, leaving old content intact on failure. |
| NFR-3 | **Exact compatibility seams:** config behavior, exit codes, shared JSON envelope, test result/error payload keys, compact failure shaping, and JUnit XML match pinned oracle goldens; documented intentional divergences are limited to auto-sync during `test`, deferred flags/index paths, and non-byte-exact human presentation. |
| NFR-4 | **Process safety:** Godot children run in their own process group on Linux; timeout/SIGINT/SIGTERM kill the group, reap the process, close pipes, and never leave the CLI waiting on inherited handles. Diagnostics/output snippets are bounded (matching upstream truncation). |
| NFR-5 | **Robust failure handling:** missing/invalid files, permission/write failures, malformed protocol JSON, invalid UTF-8, spawn timeouts, and process crashes produce structured errors without panics/backtraces, with correct exit codes and no partial output files. |
| NFR-6 | **Resource discipline:** tests use small fixtures; real Godot verification downloads a pinned official Linux 4.8 asset into `/tmp/opencode` (not committed); no full Blood repo clone/build; phase commands stay scoped to `blood/` and `compat/`. |
| NFR-7 | **Asset integrity/security:** generated addon constants are checked byte-for-byte against the pinned snapshot via hashes; backups never overwrite unrelated files; user-provided paths are only used for their advertised config/CLI purpose; no telemetry or new network access in the product. |
| NFR-8 | **Quality gates:** `cd blood && blood check`, `blood lint`, and `blood test` pass; contract oracle checks pass; real-Godot integration tests pass with `GODOT_BIN` pointing to Godot 4.8; phase evidence records commands/results. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | `gdtools test --help`, root help, option parsing/error cases, and root `--json` routing match the contract; `--runtime gut` and config `test.runtime = "gut"` emit the migration message and exit 2 in human and JSON modes. | FR-1, FR-2, FR-15, FR-16 |
| AC-2 | Discovery/filter oracle tests cover class/path-stem names, static/normal `test_*` functions, tags, non-matching helper files, GutTest rejection, missing-base error, invalid files, CLI-vs-config tags, suite/test selectors including `name[case]`, path files/dirs/nonexistent/dedup ordering, and no-suite error. | FR-3, FR-4, FR-5 |
| AC-3 | Godot resolution tests cover every source/priority (config, three env vars, PATH names, common paths), probe timeout/failure/invalid version, below-4.5 rejection, and actionable exit-2 envelopes; real Godot 4.8 passes version gating. | FR-6, FR-16 |
| AC-4 | Protocol v4 fixtures validate strict manifest/preflight/result parsing, unknown-field rejection, env clearing/setting, argv construction, status/exit mismatches, malformed/missing results, preflight merge, and suite headless/windowed selection. | FR-7, FR-8, FR-9, FR-10 |
| AC-5 | Real Godot 4.8 E2E fixture project runs through addon sync, import, preflight, and sequential suite execution with passing, failing, skipped, retry/flaky, parameterized, filtered, and timeout/interrupt cases; results and exit codes match expectations and no child processes remain. | FR-7, FR-9, FR-10, FR-11, FR-17 |
| AC-6 | Generated addon constants are deterministic and byte-identical to all 9 upstream files; auto-sync tests cover missing copy, untouched identical mtime, modified backup+overwrite+warning, `_version.txt` first/matching update, idempotent second run, stale-file preservation, and I/O errors. | FR-12, FR-13, NFR-7 |
| AC-7 | JUnit and root JSON goldens check default/explicit paths, parent creation, atomic write, XML declaration/elements/properties/failure diagnostics/flaky attempts, payload key order, compact failures (collapse/truncation/location/snippet), zeroed error payloads, and human output separation. | FR-14, FR-15, NFR-2, NFR-3 |
| AC-8 | Exit-code/error matrix passes: pass 0, skipped-only 0, failure 1, failure with `--no-exit-code` 0, infrastructure 2 (even with `--no-exit-code`), usage/config 2, interrupt 130; human and JSON modes both match. | FR-16, FR-17, NFR-5 |
| AC-9 | Deferred flags/features behave as documented; no product code references Python/compat; docs describe the delivered surface and divergences; static/unit/contract/integration verification commands and Godot 4.8 asset details are recorded in phase evidence. | FR-18, FR-19, NFR-1, NFR-6, NFR-8 |

## Edge Cases

- **Project/config:** missing `project.godot`, `--project` file/missing path, invalid config/TOML, unknown keys, `test.runtime` non-native, missing test directories, duplicate/overlapping test paths, explicit file outside configured dirs, relative `PATHS` and relative `--junit-xml` resolved against different bases (project root for tests, process CWD for JUnit).
- **Discovery/filtering:** nested directories, symlinks/duplicate paths, case/whitespace around declarations, comments/strings containing fake declarations, `class_name` collisions, static `test_*` functions, tags with single/double quotes, malformed TAGS, explicit `const ISOLATED = false` vs other values, parameterized selector with unknown case, selector matching one method, suite with zero tests after filtering.
- **Godot/process:** no binary, non-executable binary, probe hangs/times out/exits nonzero/garbage version, Godot 4.5 boundary vs older, import timeout/nonzero exit, preflight timeout/nonzero/cancel, result file missing/empty/unparseable/extra fields/wrong protocol version, suite process exits without writing result, mismatched exit status, killed/crashed child, timeout on one suite followed by no further dispatch, inherited `GD_TOOLS_*` variables.
- **Results/reporting:** all skipped (exit 0), zero tests selected after preflight (exit 2), failed with multiple diagnostics, failure without message, duration/message escaping in XML/JSON, unicode/non-ASCII and control characters, very long messages/lines truncated to oracle limits, JUnit write permission/parent-is-file failure, interrupt during preflight and during a suite with cleanup, old JUnit file preserved when early error occurs before result.
- **Addon sync:** addon directory absent, `.backups` directory absent/read-only, existing file differs vs identical, existing `.bak` overwritten by latest backup, `_version.txt` missing/stale/current, symlink/file collision, partial write failure, repeated run preserving identical files.
- **Deferred flags/config:** `test.parallel`, `durations`, `random_order`, `seed`, `strict_orphans`, `snapshot_check` accepted in config but not acted on unless explicitly required for protocol parity; flags belonging to RM-9/RM-10/RM-11 rejected as unknown options; `--runtime native` accepted.

## Dependencies

- **Satisfied completed tracks (metadata `depends_on`):**
  - `20261223-platform-runtime-capability-spike` — process spawn/capture/streaming/timeout/process-group abort/temp files/atomic writes proven on Linux.
  - `20261223-gdtoolkit-compatibility-oracle-harness` — `compat/` oracle runner, comparator commands, and test-suite structure to extend.
  - `20261223-shared-cli-contract` — root CLI flags, project-root resolution, config model including `[test]` and `[godot].binary`, envelope v1, exit-code map, and `docs/cli-contract.md`.
- **Existing Blood code:** `config`/`config_command`/`config_handlers`/`config_schema`, `project_root`, `envelope`, `cli`, `main`, `discovery` (.gd exclusion utilities) within `blood/packages/gdtools`.
- **External runtime:** Godot 4.5+ (real verification uses official Godot 4.8 stable Linux x86_64 build, recorded in verification evidence, not committed). No Godot binary is preinstalled on this machine.
- **Reference/oracle:** pinned `gd-tools/` snapshot (`1d8cbac…`) including `native_test/*`, `commands/test.py`, `test_results.py`, `init.py`, addon GDScript files, and tests. `gd-tools/` is read-only; Python environment is dev/verification-only.
- **Follow-ups (not dependencies):** RM-9 full parity (batching/parallel/caches/artifacts/sharding/order/snapshots/changed/compact/durations/exitfirst/isolate/strict-orphans), RM-10 coverage, RM-11 watch/check, RM-12 lifecycle/addons/version/doctor, RM-13 packaging, RM-18 Windows.

## Open Questions & Assumptions

- No unresolved product questions after interview.
- Assumption: the official Godot 4.8 Linux asset `Godot_v4.8-stable_linux.x86_64.zip` from `https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip` will be downloaded to `/tmp/opencode/godot` during verification; record binary/asset SHA-256 and version output in phase evidence. If a newer 4.8 patch is required, document the substitution.
- Assumption: `_version.txt` contains the Blood `gdtools` package version (`0.1.0`) with trailing newline; exact version source will be wired once and covered by golden tests.
- Assumption: deferred config fields are parsed/accepted exactly as the existing config contract already requires and do not alter vertical-slice execution; deferred CLI flags are not advertised and fail as unknown options. `--runtime native` is accepted as a harmless explicit default.
- Assumption: addon deployment happens before project import on every `gdtools test` invocation, and its warning/backup messages are human diagnostics routed per root `--json` rules.
- Assumption: any divergence from the pinned Python oracle discovered during implementation must be documented in `docs/cli-contract.md` and covered by a compat golden/vector rather than silently accepted.

## References

- `README.md` — project brief and scope.
- `conductor/product.md`, `conductor/tech-stack.md`, `conductor/workflow.md`, `conductor/product-guidelines.md` — product/engineering constraints.
- `conductor/roadmap.md` — RM-5 definition and follow-up boundaries (RM-9/RM-10/RM-11/RM-12/RM-18).
- `docs/cli-contract.md` — existing CLI/config/envelope/exit contract.
- `docs/runtime-capabilities.md` — proven process/IO capabilities and asset limitations.
- `gd-tools/docs/ARCHITECTURE.md` (Part II), `gd-tools/docs/USER_GUIDE.md`, `gd-tools/conductor/archive/native_test_foundation_20260925/spec.md` — upstream behavior reference.
- `gd-tools/src/gd_tools/native_test/` (`command.py`, `discovery.py`, `protocol.py`, `preflight.py`, `orchestrator.py`, `artifacts.py`, `flaky.py`), `gd-tools/src/gd_tools/commands/test.py`, `gd-tools/src/gd_tools/test_results.py`, `gd-tools/src/gd_tools/init.py`, `gd-tools/src/gd_tools/addons/gd-tools-test/` — pinned oracle implementation/assets.
- `gd-tools/tests/unit/test_native_*.py`, `gd-tools/tests/e2e/test_native_*.py`, fixtures under `gd-tools/tests/fixtures/projects/native_test_project/` — oracle behavior tests.
- `compat/` — existing oracle comparators/goldens/tests to extend.
