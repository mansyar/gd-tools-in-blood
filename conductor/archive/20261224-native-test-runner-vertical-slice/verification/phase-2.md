# Phase 2 Verification — Native Test Front Half: Options, Validation, Discovery, Godot Gating

- Track: `20261224-native-test-runner-vertical-slice`
- Phase: `2`
- Date: `2026-12-24`
- Branch: `feat/20261224-native-test-runner-vertical-slice`
- Base commit: `a77c3a19ec4cfeb95159df883069cb6f8c8f2c4d`
- Head commit: `0e148c7fa7538e39081ed3609f01c9abc6f10e0a`
- Result: `verified`

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Typecheck | `cd blood && blood check` | 0 | `ok: check` |
| Lint | `cd blood && blood lint` | 0 | No failing warnings; only `advice lint[needless_clone]` / pre-existing `runtimeprobes` `unmarked_copy` advice |
| Unit tests | `cd blood && blood test` | 0 | `picked=151 executed=46 passed=151 failed=0 skipped=0 refused=0 cached=105` |
| Full verification | `cd blood && blood check && blood lint && blood test` | 0 | Chain passes end to end on the phase head commit (rework commit included) |

Full verification command (run synchronously in foreground, exit 0, after the
rework commit):

```sh
cd blood && blood check && blood lint && blood test
```

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | `gdtools test --help`, root help, option parsing/error cases and root `--json` routing match the contract; `--runtime gut` and config `test.runtime = "gut"` emit the migration message and exit 2 | `blood/packages/gdtools/test_options.blood`, `test_options_tests.blood` (value/flag options, attached and `=` values, missing values, unknown long/short options, `--` terminator, root `-v/-q/-p/--project/--json`, help text, deferred RM-9/10/11 flags rejected as unknown); `test_validation.blood`, `test_validation_tests.blood` (`--runtime gut` → `CommandError` + `GUT runtime support was removed in v0.6.0 (--runtime gut)…`, config `gut` → `ConfigError` + `gut_migration_message()`, unknown runtime → `BadParameter`) | verified |
| AC-2 | Discovery/filter oracle tests cover class/path-stem names, static/normal `test_*` functions, tags, helper files, GutTest rejection, missing-base error, invalid files, CLI-vs-config tags, suite/test selectors including `name[case]`, path files/dirs/nonexistent/dedup ordering, and no-suite error | `blood/packages/gdtools/test_discovery.blood`, `test_discovery_tests.blood` (oracle suite/test field shapes, tag/order cases, `test_ranked[1-admin]` selector preservation, static methods, helper ignoring, GUT and non-native-base messages, timeout/retries flow, ISOLATED/INTEGRATION declarations, PATHS vs config dirs, exact `.gd` file vs recursive directory, missing ignored, dedup + POSIX sort, invalid UTF-8 error, suite/tag/test filtering with empty suites omitted); no-suite error pinned by `no_suites_error()` in `test_validation.blood` (`No test suites were found. Add a suite extending GdToolsTest.`, exit 2) and asserted in `test_validation_tests.blood` | verified |
| AC-3 | Godot resolution tests cover every source/priority (config, three env vars, PATH names, common paths), probe timeout/failure/invalid version, below-4.5 rejection, actionable exit-2 envelopes; real Godot 4.8 passes version gating | `blood/packages/gdtools/godot.blood`, `godot_tests.blood` (config → `GODOT_BIN`/`GODOT4_BIN`/`GODOT_PATH` → PATH `godot`/`godot4` → pinned common locations, executable checks, version parse oracle cases, compatibility matrix `4.4.9`/`4.5`/`unknown` false and `4.5.0`/`4.8.0`/`5.0.1` true, fake-executable fixtures for valid/old/nonzero/garbage/slow/missing probes, not-found and unsupported messages, `GodotError` → `GdToolsError` exit 2 mapping); real binary probe of `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` asserted to resolve `4.8.0` when present | verified |
| AC-9 | Deferred flags/features behave as documented; product code contains no Python/`compat/` references; static/unit verification commands and Godot 4.8 asset details recorded in phase evidence | Deferred config fields `parallel`, `durations`, `random_order`, `seed`, `strict_orphans`, `snapshot_check` accepted and inert (`test_validation.blood`); deferred RM-9/10/11 CLI flags rejected as `No such option` (`test_options_tests.blood`); the Godot error-text helper is named `error_value_repr` with an oracle-neutral doc comment (no Python/`compat/` wording anywhere in the eight phase files); this evidence file records the commands and the Godot 4.8 path | verified |

## Task Mapping

| Task | Files | Commits |
| --- | --- | --- |
| P2.T1.1 | `blood/packages/gdtools/test_options.blood`, `test_options_tests.blood` | `353a96b` |
| P2.T1.2 | `blood/packages/gdtools/test_validation.blood`, `test_validation_tests.blood` | `af0c93c` |
| P2.T2.1 | `blood/packages/gdtools/test_discovery.blood`, `test_discovery_tests.blood` | `46f7a83` |
| P2.T2.2 | `blood/packages/gdtools/test_discovery_tests.blood`, `test_options_tests.blood` (filter/selector and oracle alignment) | `46f7a83` |
| P2.T3.1 | `blood/packages/gdtools/godot.blood`, `godot_tests.blood` | `c852792` |
| P2.T3.1 (rework) | `blood/packages/gdtools/godot.blood` (AC-9/NFR-1 oracle-neutral repr rename) | `0e148c7` |

## Evidence Paths

- `blood/packages/gdtools/test_options.blood`
- `blood/packages/gdtools/test_options_tests.blood`
- `blood/packages/gdtools/test_validation.blood`
- `blood/packages/gdtools/test_validation_tests.blood`
- `blood/packages/gdtools/test_discovery.blood`
- `blood/packages/gdtools/test_discovery_tests.blood`
- `blood/packages/gdtools/godot.blood`
- `blood/packages/gdtools/godot_tests.blood`
- `compat/goldens/test_runner/baseline.json` (read-only oracle reference)
- `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` (real Godot 4.8 probe asset)

## Deviations

None. All new code and tests are within the phase `Touches` paths
(`blood/packages/gdtools/test*.blood`, `godot*.blood`); `package.blood` needed
no dependency or manifest change because Blood auto-discovers workspace files.
The evidence file is the permitted uncommitted report.

## Notes

- New product items are `priv` rather than `pub`: the phase-5 CLI wiring will
  call them from `cli.blood`, and `priv` avoids the `unwired_export` lint while
  staying package-visible to the sibling test files.
- Discovery is line/regex based, matching the upstream seams exactly (labels,
  ordering, `res://` paths, `name[case]` selector preservation) rather than
  parsing GDScript.
- Recursive directory collection uses a plain suffix check, so a stemless
  `.gd` file is included, matching the oracle walker; an explicit PATHS entry
  still requires a non-empty stem and exact lowercase `.gd`.
- `probe_godot_version_with_timeout` maps both a timeout status and an
  `IoKind.TimedOut` spawn failure to the same pinned timeout message, and
  rounds sub-second timeouts up to `1 seconds`.
- Rework (AC-9/NFR-1): the Godot error-text helper is now `error_value_repr`
  with the doc comment “Deterministic single/double-quoted `repr` for error
  text, matching the pinned oracle output for the common single-line string
  cases.” The obvious neutral name `value_repr` was already taken by
  `config.blood`, so the loader rejected it as a duplicate definition and the
  `error_`-prefixed name was used instead. Only the identifier and comment
  changed: emitted error text is byte-identical, so all pinned oracle strings
  and tests are unaffected (commit `0e148c7`, 1 file, +6/−5).
- Case-insensitive searches across the eight phase files find no `python`,
  `compat/`, `compat.`, `gd_tools`, or `gdtoolkit` references. Repo-wide
  matches remain only in pre-existing phase-1 files (`config.blood`,
  `config_tests.blood`, `envelope.blood`, `envelope_tests.blood`,
  `discovery.blood` comments) and in the legitimate `gdtoolkit` Blood package
  dependency in `package.blood`/`main.blood`/`gdtools.blood`. The Godot helper
  `check_version_compatible` is kept: it names Godot version compatibility and
  mirrors the pinned oracle API name, not the `compat/` oracle harness.
- Lint is clean of failing warnings; the remaining output is advice-only
  `needless_clone` in new and pre-existing test files plus the pre-existing
  `runtimeprobes.ProbeHarness` `unmarked_copy` advice.
- `blood lint --fix` was never used in the final state; one earlier attempt
  rewrote `blood/packages/runtimeprobes/main.blood`, which was restored with
  `git restore` and is unmodified in the final tree.
- Commits: `353a96b` (options), `af0c93c` (validation), `46f7a83` (discovery),
  `c852792` (Godot), `0e148c7` (Godot repr rework).

## Primary verification

- Command: `cd blood && blood check && blood lint && blood test`
- Exit code: `0` (run by the primary agent on the rework head `0e148c7`)
- Result: typecheck `ok: check`; lint exits 0 with advice-only output; unit
  tests `picked=151 executed=46 passed=151 failed=0 skipped=0 refused=0
  cached=105`.
- Independent grep over the eight phase files for
  `python|compat/|compat\.|gd_tools|gdtoolkit` returns no matches.
- Phase guard on the five reported commits (`353a96b`, `af0c93c`, `46f7a83`,
  `c852792`, `0e148c7`): `ok: true`; `working_tree.clean: true`; no
  `state_violations`, `secret_violations`, or `outside_touches`; `can_squash:
  true`; all eight changed files inside Touches. The only unexpected dirty file
  was this uncommitted evidence file.
- `git diff --exit-code` confirms `gd-tools/`, `compat/`, and `runtimeprobes`
  are untouched by this phase.
