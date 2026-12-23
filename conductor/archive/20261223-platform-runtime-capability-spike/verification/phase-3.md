# Phase 3 Verification — Data, CLI, Diagnostics, and Asset Probes

- **Track:** `20261223-platform-runtime-capability-spike`
- **Phase:** 3 — Data, CLI, assets, and diagnostics probes
- **Date:** 2026-12-23
- **Branch:** `chore/20261223-platform-runtime-capability-spike`
- **Base commit:** `1611c4e`
- **Head commit:** `775f2bb` (P3.T1 and P3.T2 share one code commit; evidence left uncommitted)
- **Result:** verified (with recorded capability GAP observations below)

## Commands

Exact verification command run from the repository root:

`cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets`

| Layer | Command (as run inside `blood/`) | Exit | Summary |
| --- | --- | --- | --- |
| Static check | `blood check` | 0 | `ok: check` |
| Lint | `blood lint` | 0 | `ok: 0 lint findings` |
| Unit tests | `blood test` | 0 | `ok listed=0 picked=16 executed=2 passed=16 failed=0 skipped=0 refused=0 cached=14` |
| Build | `blood build runtimeprobes.main -o .blood/bin/runtimeprobes` | 0 | `ok: built runtimeprobes.main -> .blood/bin/runtimeprobes` |
| Contract — data probe | `.blood/bin/runtimeprobes data` | 0 | 16 `data: PASS` observations, 2 recorded `data: GAP` observations |
| Contract — CLI/stdio probe | `.blood/bin/runtimeprobes cli` | 0 | 21 `cli: PASS` observations, 0 `cli: GAP` |
| Contract — asset probe | `.blood/bin/runtimeprobes assets` | 0 | 1 `assets: PASS` observation, 1 recorded `assets: GAP` observation |
| Exact combined verification | full command above | 0 | all stages succeeded; all probe suites completed with exit 0 |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| **FR-4** | Probe JSON/TOML/YAML parse, serialize/format, round-trip, editing, comments/shape handling, and invalid input. | `data` observations: JSON object/array/Unicode escape parse, typed decode/encode round-trip, parse/encode round-trip, invalid JSON diagnostics, duplicate-key policy, empty/partial objects; TOML `gd-tools.toml` tables/arrays/comments (including reserved `[gd-tools]`, inline comments, Unicode values, arrays of tables), format comment/semantic/idempotence preservation, `set_value` comment-preserving edit, `set_string_with` Unicode edit, empty/partial documents, and four invalid-input diagnostics. YAML recorded as availability/execution GAPs. | Pass (YAML GAPs recorded) |
| **FR-6** | Probe CLI/stdio parsing, help/error exits, UTF-8 stdout/stderr, and standalone-binary embedded-asset availability. | `cli` observations: manual `cli.Spec` subcommand switching, repeated options/positionals/flags, unknown option/subcommand and missing-subcommand usage errors; derived CLI short/long options, defaults, UTF-8 argv, `--help` stdout/exit 0, unknown option/missing positional/invalid value stderr/exit 2; UTF-8 stdout/stderr/argv self-child round-trips. `assets` observation: standalone binary source-literal fixture runs from a clean temporary cwd; first-class compile-time asset embedding recorded as GAP with workaround. | Pass (asset embedding GAP recorded) |
| **FR-7** | Probe explicit error handling/exit mapping and diagnostics behavior. | `cli` observations: explicit `ProbeFailure` enum categories/messages map usage/config→2 and runtime→1 without globals/exceptions; TOML parse failure maps to config exit 2; main entrypoint no-args and unknown mode map to exit 2. Cold/warm timing and binary sizes are measured in P4.T2.1 per plan. | Pass for Phase 3 scope |
| **NFR-1** | Pure Blood implementation with no Python/shell fixtures or sidecar probe runtime. | All probe logic and self-child helper modes live in `blood/packages/runtimeprobes/main.blood`; TOML support is the pure Blood `pkg/toml` dependency declared in `package.blood` and pinned in `blood/package.lock`; no Python/shell fixtures added. | Pass |
| **NFR-4** | Reproducible commands and deterministic assertions; timing/size observations not used as pass thresholds. | Exact combined verification command exits 0; 16 inline unit tests pass; observations compare exact statuses, fields, exit codes, diagnostics, and outputs without brittle timing/size thresholds. | Pass |
| **AC-4** | Data evidence covers JSON/TOML/YAML round-trip and invalid input. | JSON and TOML round-trip/format/edit and invalid-input observations PASS; YAML availability and parse/round-trip/invalid-input are explicit GAP observations because the offline package mirror lacks yaml blobs. Duplicate-key and Unicode/escape/empty/partial cases are covered. | Pass (YAML GAPs recorded) |
| **AC-6** | CLI/stdio and asset findings recorded. | 21 `cli` PASS observations cover parsing, help/error exits, and UTF-8 stdio; `assets` records clean-cwd standalone code-literal PASS and missing embedding API GAP with workaround/design implication. | Pass |
| **AC-7** | Diagnostics and cold/warm build timing/size measurements are recorded. | Phase 3 diagnostics/exit-mapping evidence is recorded above; P4.T2.1 owns cold/warm timing and binary-size measurements per plan. | Pass for Phase 3 scope |

## Captured Probe Observations

### Data suite (`blood/.blood/bin/runtimeprobes data`, cwd `blood/`)

```text
data: PASS json parse object, array, and unicode escapes: name=true bool=true number=true array=true unicode=true
data: PASS json typed decode/encode round-trip: decoded JsonConfigProbe and re-decoded encoded JSON
data: PASS json parse/encode round-trip: encoded-length=134
data: PASS json invalid input rejected with diagnostics: truncated(at=1 expected='str' format='expected str, found Token.Other at byte 1') trailing-comma(at=7 expected='str' format='expected str, found Token.Close at byte 7') unclosed-array(at=5 expected='`,` or `]`' format='expected `,` or `]`, found Token.End at byte 5') unterminated-string(at=5 expected='a JSON value' format='expected a JSON value, found Token.Other at byte 5')
data: PASS json duplicate keys observed policy: accepted last-wins a=2
data: PASS json empty and partial objects: empty=true partial=true
data: PASS toml parse gd-tools.toml tables/arrays/comments: test=true lint=true coverage=true
data: PASS toml parse empty table, array-of-tables, unicode values: reserved-table=true array-of-tables=true unicode=true
data: PASS toml format preserves comments, semantics, and idempotence: comments=true idempotent=true semantic=true formatted-bytes=660
data: PASS toml set_value edits value and preserves comments: comments=true value=true
data: PASS toml set_string_with encodes unicode value: value=true
data: PASS toml empty and partial documents: empty=true partial=true
data: PASS toml invalid duplicate key rejected: line=3 col=1 offset=20 msg='duplicate key'
data: PASS toml invalid missing value rejected: line=2 col=14 offset=24 msg='expected a value'
data: PASS toml invalid unclosed array rejected: line=2 col=1 offset=29 msg='unterminated array'
data: PASS toml invalid unterminated string rejected: line=1 col=16 offset=15 msg='control character in a string'
data: GAP yaml package availability: pkg/yaml API is declared in bundled pkg.sig, but the local offline mirror lacks yaml blobs and blood pkg add yaml --offline failed; dependency not added
data: GAP yaml parse round-trip and invalid input: not executed because yaml dependency is unavailable offline; workaround: populate offline mirror or allow fetch, add yaml Dep, then run parse/emit/invalid-input probes
```

### CLI/stdio and diagnostics suite (`blood/.blood/bin/runtimeprobes cli`, cwd `blood/`)

```text
cli: PASS subcommand, options, and positionals parse: chosen=true paths=2 excludes=2 strict=true
cli: PASS second subcommand switches parser context: chosen=true write=true path=1
cli: PASS unknown option maps to usage error and exit 2: code=2 kind=UnknownFlag message='error: unexpected argument '--bogus' found\n\n  tip: to pass '--bogus' as a value, use '-- --bogus'\n\nUsage: gd-tools-probe check [OPTIONS] [PATH]...\n\nFor more information, try '--help'.\n'
cli: PASS missing subcommand maps to usage error and exit 2: code=2 kind=MissingSubcommand
cli: PASS unknown subcommand maps to usage error and exit 2: code=2 kind=UnknownSubcommand
cli: PASS help and usage include options and positionals: help-bytes=241 usage-bytes=47
cli: PASS derived CLI exits 0 and prints UTF-8 args: status=code:0 stdout=`cli-ok:verbose=true count=3 target=café/世界.gd\n` stderr=``
cli: PASS derived CLI parses long option and default flag: status=code:0 stdout=`cli-ok:verbose=false count=2 target=scripts/main.gd\n` stderr=``
cli: PASS derived CLI --help writes stdout and exits 0: status=code:0 stdout-bytes=257 stderr=``
cli: PASS derived CLI unknown option writes stderr and exits 2: status=code:2 stdout=`` stderr=`error: unexpected argument '--bogus' found\n\n  tip: to pass '--bogus' as a value, use '-- --bogus'\n\nUsage: gd-tools-probe [OPTIONS] <TARGET>\n\nFor more information, try '--help'.\n`
cli: PASS derived CLI missing positional writes stderr and exits 2: status=code:2 stdout=`` stderr=`error: the following required arguments were not provided:\n  <TARGET>\n\nUsage: gd-tools-probe [OPTIONS] <TARGET>\n\nFor more information, try '--help'.\n`
cli: PASS derived CLI invalid option value writes stderr and exits 2: status=code:2 stdout=`` stderr=`error: invalid value 'abc' for '--count <COUNT>': expected a number\n\nUsage: gd-tools-probe [OPTIONS] <TARGET>\n\nFor more information, try '--help'.\n`
cli: PASS UTF-8 stdout round-trip via self-child: status=code:0 stdout=`café 世界 ✓\n` stderr=``
cli: PASS UTF-8 stderr round-trip via self-child: status=code:0 stdout=`` stderr=`erreur: café 世界\n`
cli: PASS UTF-8 argv forwarding round-trip via self-child: status=code:0 stdout-bytes=80 stderr=``
cli: PASS diagnostics usage failure maps to message/category/exit: category=usage exit=2 message='usage: missing required argument target'
cli: PASS diagnostics config failure maps to message/category/exit: category=config exit=2 message='config: invalid gd-tools.toml'
cli: PASS diagnostics runtime failure maps to message/category/exit: category=runtime exit=1 message='runtime: script execution failed'
cli: PASS parse failure maps to config exit 2 without globals: exit=2
cli: PASS main entrypoint no-args maps to usage exit 2: status=code:2 stdout=`` stderr=`usage: runtimeprobes <process|fs|data|cli|assets|watch> | <helper mode> ...\n`
cli: PASS main entrypoint unknown mode maps to error exit 2: status=code:2 stdout=`` stderr=`runtimeprobes: unknown mode\n`
```

### Asset suite (`blood/.blood/bin/runtimeprobes assets`, cwd `blood/`)

```text
assets: PASS standalone binary source-literal fixture from clean cwd: status=code:0 stdout-bytes=49 stderr=`` cwd=temp
assets: GAP compile-time asset embedding API: no user-facing asset/include API found in blood guide packages, blood build --help, skill references, or public signatures; only compiler-internal blood_core.AssetSpec/WorkspaceImage.assets store metadata exists; standalone binary embeds compiled code only; workaround: generate Blood source string/byte constants at build time or ship sidecar files resolved relative to the executable; implication: gd-tools addons/templates need codegen or an install-layout strategy
```

### Static, lint, unit, and build output

```text
ok: check
ok: 0 lint findings
ok listed=0 picked=16 executed=2 passed=16 failed=0 skipped=0 refused=0 cached=14
ok: built runtimeprobes.main -> .blood/bin/runtimeprobes
```

## Recorded Capability GAPs (for Phase 4)

1. **YAML package unavailable offline:** `pkg/yaml` APIs are present in the bundled `pkg.sig`, but the local offline package mirror has no readable yaml blobs. `blood pkg add yaml --offline` failed with `unable to read sha1 file ...` for yaml sources; no network fetch was attempted. YAML parse, round-trip, and invalid-input probes therefore could not be executed. Workaround: populate the offline mirror or allow a fetch, add `Dep { name: "yaml", source: .Blood }`, then add YAML probes and lock entries.
2. **No first-class compile-time asset embedding API:** `blood guide packages`, `blood build --help`, skill references, and public signatures expose no user asset/include API; only compiler-internal `blood_core.AssetSpec`/`WorkspaceImage.assets` store metadata exists. A source-literal string constant embedded in Blood code works from a clean temporary cwd in the standalone binary, but binary/template/addon assets have no dedicated embedding facility. Workarounds: build-time generation of Blood source string/byte constants, or sidecar files resolved relative to the executable. Design implication: bundled GDScript addons/templates need codegen or an install-layout strategy.

Additional observations for Phase 4:

- JSON duplicate keys are accepted with last-wins behavior (`{"a":1,"a":2}` produced `a=2`).
- `std.cli` derived and manual specs both map usage errors to exit 2 with Clap-style diagnostics; help prints to stdout and exits 0; missing subcommands/options/positionals and invalid option values map to exit 2 on stderr.
- `std.cli` diagnostics use `Usage { message, usage, code, kind }`; `cli.parse_versioned` supports `--help` and `--version`; `cli.report` renders help to stdout and errors to stderr.
- TOML formatting preserves comments and is idempotent/semantically invariant on the `gd-tools.toml` fixture; `set_value`/`set_string_with` preserve comments and encode Unicode.

## Evidence Paths

- Implementation and inline tests: `blood/packages/runtimeprobes/main.blood`
- Manifest and lock entry: `blood/packages/runtimeprobes/package.blood`, `blood/package.lock`
- Built probe binary: `blood/.blood/bin/runtimeprobes` (ignored)
- Verification record: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-3.md` (this file)
- Temp asset fixture cleanup: `runtimeprobes-assets` TempDir is closed via deferred `TempDir.close_quiet`

## Deviations

- `package.blood` and the new `blood/package.lock` are within Phase 3 `Touches`; `toml` was added with `blood pkg add toml --offline` from `blood/packages/runtimeprobes` and pins `toml 0.1.0` at commit `2d107f137191...` (lock hash `blake3:f0aad192...`). No network fetch was used.
- `yaml` could not be added offline (see GAP 1); no manifest/lock entry was invented and the suite records the limitation honestly.
- Evidence file added outside `Touches` as permitted by the phase brief; left uncommitted so the implementation head remains `775f2bb`.

## Notes

- P3.T1-T1.1 (JSON parse/serialize/invalid input), P3.T1-T1.2 (TOML shapes/format/edit/invalid input and YAML availability GAP), P3.T2-T2.1 (CLI parsing/help/error exits/UTF-8 stdio), and P3.T2-T2.2 (standalone asset availability and diagnostics/exit mapping) are all covered by commit `775f2bb`.
- Added focused inline tests for CLI/asset helper parsing, JSON helpers, TOML fixture/format/edit/invalid rejection, CLI spec parsing and diagnostic mapping, and asset fixture determinism, bringing the suite to 16 passing tests.
- New self-child helper modes `--helper-cli` (forwards args to derived `std.cli` demo) and `--helper-asset` (writes embedded source-literal fixture) stay in the same binary per track design.
- FR-7/AC-7 cold/warm check/test/build timing and binary-size measurements remain explicitly assigned to P4.T2.1 by `plan.md`; this phase verifies the diagnostics/exit-mapping portion.

## Primary verification

Primary independently ran the exact verification command from the repository root after `phase_guard.py` reported `ok: true` with only the three in-scope implementation files changed:

```text
ok: check
ok: 0 lint findings
ok listed=0 picked=16 executed=2 passed=16 failed=0 skipped=0 refused=0 cached=14
ok: built runtimeprobes.main -> .blood/bin/runtimeprobes
data: PASS ... (16 PASS, 2 GAP: YAML offline availability)
cli: PASS ... (21 PASS, 0 GAP)
assets: PASS ... (1 PASS, 1 GAP: compile-time asset embedding API)
```

Exit 0. Scope check confirmed `blood/package.lock`, `blood/packages/runtimeprobes/package.blood`, and `blood/packages/runtimeprobes/main.blood` stayed within Touches; the single commit (`775f2bb`) was squashed with this evidence into the Phase 3 checkpoint. The YAML and asset-embedding GAPs are recorded for the Phase 4 capability report.

## Post-review correction (Phase R1)

- The YAML `GAP` observations above were based on an incorrect offline-mirror assumption; `pkg/yaml` was subsequently added and probed successfully in Phase R1. YAML is now covered by real parse/emit/invalid-input probes (`data` suite: 21 PASS, 0 GAP). See `verification/phase-R1.md` and `docs/runtime-capabilities.md` for current evidence. The asset-embedding GAP remains current.
