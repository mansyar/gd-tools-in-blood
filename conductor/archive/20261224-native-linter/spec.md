# Implement native linter with pinned gdtoolkit parity

## 1. Overview

Deliver the first native `gdtools lint` vertical slice in pure Blood. The new `gdtoolkit` package implements the pinned gdtoolkit 4.8.0 lint engine, all active rule families, default/configurable rule settings, inline directives, and syntax-error mapping against the native lossless GDScript parser. The existing `gdtools` package adds `gdtools lint`, gdlintrc resolution, project/path discovery, deterministic serial execution, the four pinned report formats, shared JSON envelopes, and exit codes. A dev-only probe and `compat/` comparator prove strict parity against the committed linter baseline and enforce it in CI.

## 2. Problem / Motivation

`blood/packages/gdtoolkit/gdtoolkit.blood` is only a marker stub and `gdtools` exposes only `config` and `test`. The pinned Python oracle already defines 20 active lint rules across 487 corpus files, 6 edge inputs, and 2 configurations, plus exact result and report-format observations. Without a native engine and CLI, users cannot lint from the Blood binary and RM-8/RM-11/RM-13 are blocked. A committed-engine and comparator track prevents rule, order, message, location, format, and exit-code drift before more commands depend on linting.

## 3. Goals & Success Metrics

- **Goal:** `gdtools lint` produces exact pinned lint diagnostics, exit codes, and report bytes for supported inputs without Python or `compat/` at runtime.
- **Metric:** 974 direct `lint_code` observations (487 corpus files × 2 configs plus 6 edge inputs × 2 configs), runner fixture results, all four report formats, and CLI/error matrices match the pinned oracle; `blood check`, `blood lint`, `blood test`, comparator, and CI contract checks pass.
- **Goal:** lint stays native and independent of the upstream Python snapshot.
- **Metric:** product packages contain no Python/`compat/` runtime dependency or invocation; `gd-tools/` and committed oracle goldens remain unchanged.

## 4. Scope

**In Scope**

- Pure-Blood lint engine in `gdtoolkit`: `DEFAULT_CONFIG`, rule evaluation, ordering, configurable thresholds/patterns/disable list, inline directives, syntax-error representation, and public API.
- All active pinned rule families: design, format/line checks, naming, class-definition order, basic checks, and if/return misc checks.
- Safe YAML config loading and merge-with-defaults for `gdlintrc`/`.gdlintrc`, explicit `--lint-config`, and project-bound discovery.
- `gdtools lint [PATHS]...` with `--report-format`, `--fix`, `--lint-config`, `--jobs/-j`, `--no-cache`, existing root flags, project resolution, config excludes, and JSON envelope integration.
- Deterministic serial execution over discovered files; validation/acceptance of `lint.jobs`, `lint.cache`, `--jobs`, and `--no-cache`; no persistent cache writes and no parallel workers in this track.
- Exact non-TTY text, JSON, SARIF 2.1.0, and GitHub Actions outputs, issue ordering, escaping, skipped-file warnings, syntax-error mapping, and exit codes 0/1/2.
- Dev-only pure-Blood lint probe, new `compat/` comparator and tests, CI contract-job enforcement, documentation, and verification evidence.

**Out of Scope**

- Parallel lint workers, persistent/SQLite lint cache, cache invalidation, and performance optimization of lint execution; these are recorded as follow-up debt for a later performance track.
- Standalone `gdlint` executable; only the `gdtoolkit` API and `gdtools lint` are shipped.
- Formatter (`RM-8`), `check`/watch (`RM-11`), `test` parity work (`RM-9`), coverage (`RM-10`), lifecycle/version/doctor (`RM-12`), packaging/release (`RM-13`), and Windows/macOS behavior.
- Fixing or altering `gd-tools/`, `compat/goldens/`, existing parser/test-runner contracts beyond intentional root-help/CLI additions, or adding Python to product code.
- Interactive terminal ANSI styling/color matching; strict output applies to captured non-TTY bytes, while interactive styling may remain visually equivalent.

## 5. Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | `gdtoolkit` provides a pure-Blood lint API that parses source with `gdscript` and returns ordered issues or a structured syntax-error result. It evaluates every active pinned rule family—design (`function-arguments-number`, `max-public-methods`, `max-returns`), format (`max-line-length`, `max-file-lines`, `trailing-whitespace`, `mixed-tabs-and-spaces`), naming rules, `class-definitions-order`, basic (`unnecessary-pass`, `expression-not-assigned`, `duplicated-load`, `unused-argument`, `unused-variable`, `comparison-with-itself`), and if/return checks (`no-elif-return`, `no-else-return`)—with pinned messages, line/column locations, severity `error`, and exact check-family ordering. | Must |
| FR-2 | `DEFAULT_CONFIG` matches the pinned gdtoolkit defaults and supported keys. Config can disable rules (`disable` list), override thresholds and naming regexes, set `class-definitions-order`, `excluded_directories`, and toggles while preserving defaults for missing entries. Safe YAML loading rejects malformed YAML/non-mapping configs/invalid known value types or regexes cleanly; unknown gdlintrc keys are tolerated as upstream. | Must |
| FR-3 | Inline directives reproduce pinned `# gdlint: ignore=...`, `disable=...`, and `enable=...` parsing and filtering, including comma lists, the ignore line+1 rule, comment-vs-inline disable start line, and disable/enable ranges through EOF. | Must |
| FR-4 | `gdtools lint [PATHS]...` is registered in root help/dispatch and parses `--report-format [text\|json\|github-actions\|sarif]`, `--fix`, `--lint-config PATH`, `--jobs/-j N`, `--no-cache`, `--` termination, existing root `-p/--project`, `-v/-q`, `--json`, and help/error forms with shared usage/config exit 2. `--fix` emits the pinned read-only warning and changes no files. | Must |
| FR-5 | Lint config resolution follows pinned precedence: explicit `--lint-config`; else project-root `gdlintrc` then `.gdlintrc`; outside a project, walk upward from cwd; else `DEFAULT_CONFIG`. Explicit missing/directory paths and unreadable/invalid configs produce structured errors and exit 2. | Must |
| FR-6 | Effective lint paths use the existing project/config resolution: default to project root when known (else cwd), explicit `PATHS` override defaults, relative paths resolve consistently, directories recurse for `.gd` files, `lint.exclude` directories are excluded, discovered files are de-duplicated in deterministic pinned order, and `lint.jobs`/`lint.cache`/`--jobs`/`--no-cache` are accepted and validated without activating cache or parallel execution. | Must |
| FR-7 | The runner lints discovered files deterministically in one process, maps parser failures to `SYNTAX_ERROR` issues with pinned `line`/`column` (0 defaults), rule name, message, and error severity, preserves result issue ordering (`files_checked`, `errors`, `warnings=[]`), skips unreadable/invalid-UTF-8 files with the pinned warning and excludes them from `files_checked`, and returns exit 0 when there are no lint errors (including no files), 1 when errors exist, and 2 on usage/config/discovery failures. | Must |
| FR-8 | All four report renderers match the pinned baseline bytes for captured non-TTY output: line-based text with clean/no-file/issue/blank-line summary forms at 10000-column non-TTY capture behavior, JSON with exact key order/indentation/newline, SARIF 2.1.0 with exact structure/sorting/locations, and GitHub Actions annotations with exact escaping/POSIX paths and empty output when clean. | Must |
| FR-9 | Root `--json` emits exactly one shared v1 envelope on stdout for success/failure with command `lint`, `ok`, `exit_code`, and data fields `files_checked`, `error_count`, `warning_count`, `errors`, `warnings`; report-format rendering and human diagnostics route to stderr without corrupting the envelope. Without root `--json`, the selected report format writes to stdout and diagnostics to stderr. | Must |
| FR-10 | Add a dev-only pure-Blood probe for direct linter observations and a compat comparator that materializes configs/inputs, compares all committed direct observations and CLI runner fixtures/formats/exit codes against `compat/goldens/linter/baseline.json` using the existing path/error normalization rules, handles missing/invalid binaries and mismatches with structured failures, and keeps committed goldens unchanged. | Must |
| FR-11 | Add the linter probe build and comparator to the CI contract job alongside parser parity, without introducing Python into the product binary checks or altering the read-only upstream snapshot. | Must |
| FR-12 | Update authoritative documentation (`docs/cli-contract.md`, `blood/README.md`, `README.md`, `compat/README.md`, attribution/tech-stack notes as needed, and linter-specific docs) with API/CLI/config/format/error/cache-and-jobs behavior, comparator workflow, intentional divergences, and deferred follow-ups. | Must |

## 6. Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | **Native and standalone:** all runtime behavior is pure Blood in `blood/packages/gdtoolkit` and `blood/packages/gdtools`; product code never imports, executes, or reads Python, `compat/`, or `gd-tools/`. |
| NFR-2 | **Strict compatibility:** issue order, rule messages, locations, severity, config acceptance/defaults, directive filtering, syntax-error records, runner ordering, and machine report bytes match pinned goldens; intentional divergences are limited to clean structured config errors and interactive ANSI styling. |
| NFR-3 | **Determinism:** no dependence on hash/set iteration order, process scheduling, temp paths, or locale; path normalization and output ordering are stable across runs and CI environments. |
| NFR-4 | **Robust failure handling:** malformed source/config, invalid UTF-8, missing/unreadable files, bad paths, invalid option values, and IO/render failures produce deterministic errors without panics, hangs, partial reports, or traceback-style output. |
| NFR-5 | **Scope and resource discipline:** builds/tests remain within `blood/` and `compat/`; no full Blood repo build; serial execution avoids worker-process risk and extra memory; CI comparator batches inputs and completes within existing job expectations. |
| NFR-6 | **Verification and evidence:** static, unit, contract, and CI-YAML checks pass; phase evidence records commands, parity counts, exit codes, and scope audits; `gd-tools/` and goldens remain unchanged. |

## 7. Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | A native direct-API comparison over all 487 corpus files × 2 configs and 6 edge inputs × 2 configs matches every status, issue record, message, line/column, order, and structured syntax error in the committed linter baseline. | FR-1, FR-2, FR-3, FR-10, NFR-2 |
| AC-2 | Rule/config/directive unit tests cover every rule family and active rule, default vs configured thresholds/disable/name patterns/class order, syntax errors, inline ignore/disable/enable ranges and comment/inline behavior, multiline strings/tabs/trailing whitespace, and edge inputs. | FR-1, FR-2, FR-3 |
| AC-3 | CLI tests cover root registration/help, option parsing and invalid values (`--jobs 0`, unknown format/option, missing values, extra args, `--`), `--fix` warning/no mutation, explicit/project/outside-project/unreadable/invalid lint configs, and structured exit-2 errors in human and root-JSON modes. | FR-4, FR-5, FR-6, FR-9, NFR-4 |
| AC-4 | Discovery/runner tests cover default and explicit paths, directories/files, excludes, dedup/order, missing/unreadable/invalid-UTF-8 files and warnings, `files_checked`, syntax-error mapping, clean/no-files/issue exit codes, and acceptance of jobs/cache flags without cache/worker side effects. | FR-6, FR-7 |
| AC-5 | Runner fixture comparison matches exact text, JSON, SARIF 2.1.0, and GitHub Actions bytes and normalized paths for all 3 fixtures, with JSON key order, issue ordering, escaping, clean/empty outputs, root envelope routing, and exit 0/1 behavior. | FR-7, FR-8, FR-9, NFR-2 |
| AC-6 | Compat tests prove the linter comparator and probe handle full baseline parity, fixture execution, missing/non-executable binaries, malformed probe/CLI output, mismatches, and deterministic results; CI’s contract job builds/runs linter parity alongside parser parity. | FR-10, FR-11, NFR-5 |
| AC-7 | Final audit proves `blood check`, `blood lint`, `blood test`, probe build, linter comparator, compat unit tests, and CI YAML parse/validation pass; no product Python/compat dependency exists; `gd-tools/` and goldens are unchanged; docs cover delivered behavior, divergences, and follow-ups. | FR-10, FR-11, FR-12, NFR-1, NFR-3, NFR-6 |

## 8. Edge Cases

- Empty/comment-only files, single-line files, CRLF/CR/LF splitting, Unicode identifiers/comments, invalid UTF-8, NUL/control bytes, long lines/tabs, multiline-string whitespace, and syntax errors without line/column attributes.
- Naming-rule matches against PascalCase, snake_case, private prefixes, leading underscores, load/preload calls, typed args, lambdas, class vars, enums/constants/signals, and loop variables; disabled rules and custom regexes.
- Inline directives: comma spacing, multiple directives on one line, comments after code, ignore affecting the next line only, disable/enable ranges, enable before disable, unknown rule names, multiline strings containing directive-like text.
- `class-definitions-order`: annotations, tools/class_name/extends/docstrings, signals, enums, constants, static/export/onready/public/private vars, methods, nested classes, and others.
- Config: missing `gdlintrc`, both dotted/non-dotted present, doted variant fallback, explicit override, project-bound search not escaping, cwd walk outside project, empty YAML, non-mapping YAML, malformed YAML, invalid known value types/regexes, unknown keys, unreadable file, and explicit directory path.
- Paths: relative/absolute paths, duplicate files/paths, overlapping directories, missing paths, excluded subdirectories, paths outside project root, cwd differences, and path spelling normalization.
- CLI: root `--json` before/after subcommand, `--report-format` variants and `=`, `--jobs` negative/zero/attached, `--lint-config` replacement, `--fix` with `--no-cache`, unknown/invalid flags, `--` followed by option-like paths, and no files matched.

## 9. Dependencies

- **Completed prerequisite tracks:** `20261223-gdtoolkit-compatibility-oracle-harness` (RM-3), `20261223-shared-cli-contract` (RM-4), `20261223-lossless-gdscript-parser` (RM-6). Other completed tracks used opportunistically: `20261223-foundation-workspace-smoke`, `20261223-platform-runtime-capability-spike`.
- **External/reference:** pinned `gdtoolkit 4.8.0` (`79bd258d3c048e842403088708f82365e8fefd8f`) and `gd-tools` snapshot (`1d8cbac3a9b11d8de90f8b698a460575f3c0800d`) are read-only development references; the existing Python compat environment is verification-only.
- **Follow-up debt:** cache/parallel lint execution and performance work (to be captured as a roadmap item when the track completes, or tracked in the final track note); `RM-8` formatter, `RM-11` watch/check, `RM-13` release, `RM-18` Windows.

## 10. Open Questions & Assumptions

- No unresolved interview questions after two rounds.
- **Assumption:** strict text matching uses the pinned non-TTY/width-10000 capture; interactive terminal colors/ANSI styling are not required byte-for-byte.
- **Assumption:** `gdtools lint` executes serially with no persistent cache or worker processes, while accepting/validating `--jobs`, `--no-cache`, `lint.jobs`, and `lint.cache`; repeated runs must remain deterministic and side-effect-free. Cache/parallel optimization is explicit follow-up debt.
- **Assumption:** malformed/unreadable lint configs fail through the shared structured config error path (exit 2), intentionally differing from Python tracebacks; valid but unknown gdlintrc keys remain tolerated like upstream.
- **Assumption:** no standalone `gdlint` binary is added; the public engine API in `gdtoolkit` and `gdtools lint` cover the product surface.
- **Assumption:** root `--json` envelopes follow the existing shared CLI contract; report-format output and human diagnostics go to stderr under that mode, with the report-format data also represented in the envelope where specified by the contract.
- **Assumption:** existing parser diagnostics are reused for `SYNTAX_ERROR` message mapping; any discrepancy against the linter baseline is fixed in the linter adapter or reported as a tracked parser parity issue, never by editing goldens.

## 11. References

- `conductor/product.md`, `conductor/product-guidelines.md`, `conductor/tech-stack.md`, `conductor/workflow.md`, `conductor/roadmap.md`
- `gd-tools/src/gd_tools/lint_runner.py`, `gd-tools/src/gd_tools/commands/lint.py`
- Pinned `gdtoolkit/linter/{__init__,basic_checks,class_checks,design_checks,format_checks,if_return_checks,misc_checks,name_checks}.py`
- `compat/goldens/linter/baseline.json`, `compat/src/gdtools_oracle/linter_baselines.py`, `compat/README.md`
- `blood/packages/gdtoolkit`, `blood/packages/gdtools/{cli,config,discovery,envelope,main}.blood`, `blood/packages/gdscript`
- `docs/cli-contract.md`, `blood/README.md`, `README.md`
