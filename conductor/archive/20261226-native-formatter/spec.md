# Implement native formatter with byte parity and safety gates — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

Deliver the native `gdformat` formatter engine in pure Blood as part of
`gdtoolkit`, and wire it into `gdtools format`. The engine reproduces pinned
`gdtoolkit==4.8.0` formatting output byte-for-byte for parseable inputs,
including tabs/spaces indentation, statement and expression layout, blank-line
tables, line-length wrapping, inline/standalone comments, and `# gdformat:
off/on` untouched regions. It also implements the three pinned safety gates
(comment persistence, loosened tree invariant, formatting stability) so an
unsafe rewrite is reported and never written. A dev-only `formatprobe` and a
new `compat/` comparator prove exact parity against the committed formatter
baseline, and CI enforces it.

## Problem / Motivation

`gdtoolkit` currently implements the lint engine but `gd-tools format` has no
native equivalent: `blood/packages/gdtools` exposes `config`, `lint`, and
`test`, not `format`, and the product cannot yet provide the format step of
the core lint/format/test flow without Python. The pinned oracle already
commits 487 corpus formatter observations (460 exact UTF-8 outputs and 27
structured errors) plus format/check/diff runner observations. Without a
native engine, safety gates, CLI, and parity comparator, RM-11 (`check`/watch)
and RM-13 (release parity sweep) remain blocked and formatter drift could ship
undetected.

## Goals & Success Metrics

- **Goal:** `gdtools format` and the `gdtoolkit` formatter API produce exact
  pinned output and safety behavior without Python or `compat/` at runtime.
- **Metric:** all 487 corpus observations match the committed formatter
  baseline (460 exact output byte files and 27 structured failures); the 3
  runner fixtures match `format`, `check`, and `diff` mode results, stderr,
  diffs, and resulting files; `blood check`, `blood lint`, `blood test`,
  compat tests, comparator, manifest, and CI gates pass.
- **Goal:** formatting is safe and repeatable.
- **Metric:** safety-violation and idempotence tests prove unsafe rewrites are
  rejected/skipped, changed files are written only after all safety gates pass,
  and stable formatted output is unchanged when formatted again.
- **Goal:** the formatter remains native and independent of the upstream
  snapshot.
- **Metric:** no product package depends on or invokes Python, `compat/`, or
  `gd-tools/`; `gd-tools/` and committed formatter goldens remain untouched.

## Scope

### In Scope

- Pure-Blood formatter engine in `blood/packages/gdtoolkit`: public
  `format_code` and safety-check API, CST/token traversal over `gdscript`,
  syntax-error translation, and formatting context.
- Pinned statement, declaration, expression, annotation, pattern, type, literal,
  collection, lambda, and property formatting; indentation; blank-line tables.
- Configurable `max_line_length` wrapping and optional `spaces_for_indent`
  API behavior (default tab indent, line length 100).
- Inline and standalone comment attachment/placement, final newline behavior,
  and `# gdformat: off/on` region preservation.
- `check_formatting_safety` implementing comment persistence, loosened tree
  invariant, and reformat stability checks with typed violation details.
- `gdtools format [PATHS]...` with `--check`, `--diff`, `--jobs/-j`,
  `--no-cache`, existing root/project/verbosity/JSON flags, help, usage errors,
  config errors, format excludes, deterministic discovery, serial execution,
  skip warnings, exit codes, unified diffs, human messages, and root JSON
  envelope.
- Dev-only pure-Blood `formatprobe`, new `compare-native-formatter` compat
  command and tests over the committed formatter baseline, CI contract-job
  enforcement, authoritative documentation, and verification evidence.

### Out of Scope

- Persistent format cache, cache invalidation, and parallel formatting workers;
  `--jobs`, `--no-cache`, `format.jobs`, and `format.cache` are accepted and
  validated, but implementation is deterministic serial execution without cache
  side effects. This is recorded as follow-up optimization debt.
- Standalone `gdformat` executable; only the `gdtoolkit` API and `gdtools
  format` are shipped.
- `gdtools check`, watch mode (RM-11), test-runner parity (RM-9), coverage
  (RM-10), lifecycle/version/doctor (RM-12), packaging (RM-13), and
  Windows/macOS-specific behavior.
- Exposing `use_spaces`/`line_length` beyond the product's existing
  `format.max_line_length` config and `max_line_length` API parameter, or
  changing shared config/CLI contract semantics beyond registering `format`.
- Editing `gd-tools/`, `compat/goldens/`, or prior parser/linter/test-runner
  contracts; adding Python to product code; interactive terminal ANSI
  styling/color byte matching.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | `gdtoolkit` provides a pure-Blood formatter API that parses source with `gdscript` and returns pinned formatted UTF-8 text for parseable input: default tab indentation, statement/declaration layout, annotations, class/func/enum/signal/var/const/property/accessor/control-flow/match/lambda/expression renderers, operator and punctuation spacing, blank-line tables, and final newline behavior matching gdtoolkit 4.8.0. | Must |
| FR-2 | The formatter supports pinned `max_line_length` wrapping and continuation layout for function/class headers, calls, parameters, arrays/dictionaries, and expressions, plus optional `spaces_for_indent` behavior; comments (inline and standalone) attach to the pinned lines with pinned offset/indent, and `# gdformat: off` / `# gdformat: on` regions preserve original source lines and final newline semantics. | Must |
| FR-3 | Syntax failures and formatter failures are returned as structured diagnostics/errors (with error kind, canonical message, line, column, offset, token/expected/previous-token details where present), never panics; the 27 unparseable corpus failures match the baseline observations under existing error normalization, and the runner skips such files with the pinned warning text. | Must |
| FR-4 | The formatter exposes safety checks equivalent to pinned `check_formatting_safety`: (a) every original comment remains in formatted comments, (b) the loosened parse tree is invariant, and (c) formatting the formatted output again is stable. Each failure produces a typed violation with usable diff/missing-comment detail; unsafe output is never written by the CLI runner. | Must |
| FR-5 | `gdtools format [PATHS]...` is registered in root help/dispatch and parses `--check`, `--diff`, `--jobs/-j N`, `--no-cache`, `--` termination, existing root `-p/--project`, `-v/-q`, `--json`, and help/error forms with shared usage/config exit 2; `--check` and `--diff` are mutually exclusive; explicit/invalid jobs values are validated. | Must |
| FR-6 | Format config and effective paths use the existing shared contract: `format.exclude` (default excludes), `format.max_line_length`, `format.jobs`, `format.cache`; defaults to the project root when known (else cwd), explicit `PATHS` override defaults, relative paths resolve consistently, directories recurse for `.gd` files, duplicates are de-duplicated in deterministic order, and jobs/cache fields and `--jobs`/`--no-cache` are accepted and validated without activating workers or a persistent cache. | Must |
| FR-7 | The runner processes discovered files serially: reads UTF-8 and normalizes CRLF/CR to LF before formatting as the pinned runner does (hashing raw bytes becomes irrelevant without cache), prefixes/wraps syntax or safety failures with exact `Warning: Skipping <path>: <detail>` stderr warnings and excludes skipped files from `files_checked`; default mode writes only changed, safe files and reports `files_formatted`; `--check` reports `files_needing_format`/`files_needing_format_paths` without writing and without requiring the safety re-parse, matching pinned runner ordering; `--diff` performs safety checks and reports diffs without writing. Exit codes follow the pinned command semantics (0 clean/formatted, 1 check/diff mismatch or any skipped file, 2 usage/config errors, including all-skipped handling and no-files messages). | Must |
| FR-8 | `--diff` emits exact pinned captured unified diff bytes for changed files (headers, hunk ranges, blank/newline handling, line endings matching Python `difflib.unified_diff` over the normalized original/formatted split lines), and default/check/diff human messages and verbose/quiet behavior match the pinned command wording for formatted, already-formatted, summary, no-files, and skipped cases. | Must |
| FR-9 | With root `--json`, `format` emits exactly one shared v1 envelope on stdout with command `format`, `ok`, `exit_code`, and data fields `files_checked`, `files_formatted`, `files_needing_format`, `files_needing_format_paths`, `files_skipped`, `diffs`, `check`, `diff`; human output/diagnostics route consistently to stderr without corrupting the envelope, and non-JSON mode keeps output streams and exit codes valid. | Must |
| FR-10 | Add a dev-only pure-Blood `formatprobe` and `compat/` comparator `compare-native-formatter --probe PATH --binary PATH` that compares all 487 committed corpus observations (status, exact UTF-8 output bytes for 460 inputs, structured failures for 27 inputs) and executes `gdtools format` over the materialized runner fixtures in `format`, `check`, and `diff` modes, checking normalized result fields, stderr, diffs, and resulting file bytes/absence of writes; missing/invalid binaries, malformed child output, mismatches, and missing baseline entries fail with structured JSON and nonzero exit while goldens remain unchanged. | Must |
| FR-11 | Wire the formatter probe build and comparator into the CI contract job beside parser and linter parity without Python in product checks, and keep workflow YAML valid and existing CI steps intact. | Must |
| FR-12 | Update authoritative documentation (`docs/cli-contract.md`, new `docs/native-formatter.md`, `blood/README.md`, `README.md`, `compat/README.md`, plus standalone/workspace notes as needed) with formatter/formatter-CLI/safety/probe/comparator usage, exact options/envelopes/exit codes, intentional divergences (serial no-cache/no-worker execution, structured config errors, non-byte-matched ANSI styling), deferred follow-up debt, and component ownership; include final scope/golden audit. | Must |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | **Native and standalone:** all runtime behavior lives in pure Blood under `blood/packages/gdtoolkit` and `blood/packages/gdtools`; product code never imports, executes, or reads Python, `compat/`, or `gd-tools/`. |
| NFR-2 | **Strict compatibility:** formatted bytes, error observations, comment/region preservation, safety decisions, runner mode results, warnings, diffs, and exit behavior match pinned goldens and snapshot behavior; any intentional divergence is limited to the documented serial/no-cache execution, clean structured config errors, and non-byte-matched interactive styling. |
| NFR-3 | **Determinism and idempotence:** output is independent of hash/set iteration, scheduling, locale, temp paths, or ambient cache state; formatting stable output twice in a row yields identical bytes; path normalization is deterministic. |
| NFR-4 | **Robust failure handling:** malformed source, unreadable/non-UTF-8 inputs, invalid configs/options, unsafe formatting, missing paths, and write failures produce deterministic warnings/errors without panics, hangs, partial writes, corrupted files, or traceback-style output. |
| NFR-5 | **Scope and resource discipline:** builds/tests stay in `blood/` and `compat/`; no full Blood repo build; serial execution avoids extra worker memory; comparator batches corpus inputs and stays within existing CI job expectations. |
| NFR-6 | **Verification and evidence:** static, unit, contract, comparator, CI-YAML, and golden-scope checks pass; phase evidence records commands, parity counts, exit codes, and scope audits; `gd-tools/` and `compat/goldens/` remain unchanged. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | Native direct comparison over all 487 corpus entries matches the committed formatter baseline: 460 parseable inputs have byte-identical UTF-8 outputs and 27 failures match structured error observations under existing normalization. | FR-1, FR-2, FR-3, FR-10, NFR-2 |
| AC-2 | Engine unit tests cover the full construct matrix (declarations, annotations, enums, signals, properties/accessors, control flow, match/patterns, lambdas, type hints/casts/tests, collections, literals, operators, blank-line tables), line-length wrapping at default and configured lengths, indent modes, comments, `gdformat: off/on` regions, CRLF/newline/empty/Unicode/whitespace inputs, and syntax failures. | FR-1, FR-2, FR-3 |
| AC-3 | Safety tests prove comment-persistence, tree-invariant, and stability violations are detected with typed details, clean changed sources pass all gates, unsafe outputs are never written, check mode follows pinned safety ordering, and repeated formatting is idempotent. | FR-4, NFR-3 |
| AC-4 | CLI and runner tests cover root registration/help/usage errors, `--check`/`--diff` conflict, jobs/cache validation and config fields, project/cwd resolution, explicit/default paths, directories/files/excludes/dedup/order, invalid UTF-8/unreadable/write failures, exact skip warnings, format/check/diff side effects and counts, human messages, diffs, root JSON envelope/routing, and exit 0/1/2 semantics. | FR-5, FR-6, FR-7, FR-8, FR-9 |
| AC-5 | Comparator fixture execution matches exact format/check/diff runner observations (normalized paths, counts, diffs, stderr, resulting file bytes, no-write in check/diff), and compat tests prove probe/comparator handling of full parity, mismatches, malformed output, missing/invalid binaries, deterministic JSON, and manifest/golden immutability. | FR-10, NFR-2, NFR-4 |
| AC-6 | CI contract job builds both probes and runs parser/linter/formatter comparators beside existing checks; workflow YAML validates and existing parity steps remain intact. | FR-11, NFR-5 |
| AC-7 | Final audit proves `blood check`, `blood lint`, `blood test`, probe/CLI builds, formatter comparator, compat unit tests, manifest check, and CI YAML gate pass; no product Python/compat dependency exists; `gd-tools/` and goldens are unchanged; docs describe delivered behavior, intentional divergences, and follow-up debt. | FR-11, FR-12, NFR-1, NFR-6 |

## Edge Cases

- Empty files, whitespace-only/comment-only files, missing final newline, CRLF/CR/LF inputs, NUL/control bytes, non-UTF-8/unreadable files, Unicode identifiers/strings/comments, very long unbreakable tokens, tabs vs spaces, and mixed indentation.
- Multiline strings, raw/triple-quoted strings and quote/escape normalization, string names/node paths, numeric literals/signs, comments inside/after expressions, comments at EOF/start/blank lines, consecutive comments, inline comment offset, and standalone comment indentation.
- `# gdformat: off` / `# gdformat: on` variants with spacing/case/indent, multiple regions, unclosed regions, nested/misordered markers, off/on around odd indentation or syntax, and untouched region bytes/final newline.
- Blank-line placement across top-level declarations, nested classes, functions, enums/signals/properties, decorators/annotations, docstrings, and surrounding comments.
- Line wrapping at exact boundary, below/above configured lengths, nested calls/collections/lambdas/types, operator chains, comments on wrapped lines, and lines that cannot be split without changing semantics.
- Syntax errors from malformed declarations/expressions/indentation/tokens; syntax failures in one discovered file while others still format; all files skipped; no `.gd` files matched.
- CLI: `--check --diff` together, invalid/zero/negative/missing `--jobs`, `--jobs` attached/`=`, `--no-cache`, unknown options, option-like paths after `--`, duplicate paths, overlapping directory/file arguments, excluded directories, paths outside project root, project/config discovery failures, root `--json` before/after subcommand, conflicting/repeated root/subcommand flags.
- Safety gates: comment lost or merged, tree changed by an unsafe rewrite, reformat not stable, parse failure on formatted output, violation details with diffs/missing comment, and write failure after safe formatting.

## Dependencies

- **Tracks:** `20261223-gdtoolkit-compatibility-oracle-harness` (RM-3), `20261223-shared-cli-contract` (RM-4), `20261223-lossless-gdscript-parser` (RM-6) — all complete. Prior native linter track (`20261224-native-linter`) is complete and supplies reusable config/discovery/CLI/error patterns.
- **External/reference:** pinned `gdtoolkit 4.8.0` (`79bd258d3c048e842403088708f82365e8fefd8f`) and `gd-tools` snapshot (`1d8cbac3a9b11d8de90f8b698a460575f3c0800d`) are read-only development references; the existing Python compat environment is verification-only.
- **Follow-up debt:** persistent format cache and parallel format workers (capture as a roadmap item when the track completes); `RM-11` check/watch, `RM-13` release, `RM-18` Windows.

## Open Questions & Assumptions

- **Assumption:** the parity target is pinned `gdtoolkit 4.8.0` with default tab indentation, `max_line_length=100` plus configured line lengths exercised by tests; optional `spaces_for_indent` is part of the engine/safety API but no new `use_spaces` CLI/config surface is added in this track.
- **Assumption:** `gdtools format` executes serially with no persistent cache or worker processes, while accepting/validating `--jobs`, `--no-cache`, `format.jobs`, and `format.cache`; repeated runs are deterministic and side-effect-free. Cache/parallel optimization is explicit follow-up debt (matching the linter track's treatment).
- **Assumption:** malformed/unreadable format configs use the shared structured config error path (exit 2), intentionally differing from Python tracebacks; unknown top-level keys follow existing config behavior, and `format.*` validation follows the shared contract.
- **Assumption:** no standalone `gdformat` executable is added; the public engine API in `gdtoolkit` and `gdtools format` cover the product surface.
- **Assumption:** root `--json` envelopes follow the existing shared CLI contract for the `format` data shape; under root JSON, human/diff rendering is routed so stdout remains one valid envelope, while non-JSON diff output is exact captured bytes.
- **Assumption:** syntax diagnostics reuse the existing native parser/linter error translation where possible; any discrepancy against the formatter baseline is fixed in the formatter adapter or reported as a tracked parser parity issue, never by editing goldens.
- **Assumption:** strict byte matching uses captured non-TTY output; interactive ANSI styling/colors need not be byte-identical.

## References

- `conductor/product.md`, `conductor/product-guidelines.md`, `conductor/tech-stack.md`, `conductor/workflow.md`, `conductor/roadmap.md`
- `gd-tools/src/gd_tools/commands/format.py`, `gd-tools/src/gd_tools/format_runner.py`, `gd-tools/src/gd_tools/config.py`
- Pinned `gdtoolkit/formatter/{__init__,formatter,safety_checks,exceptions,comments,block,class_statement,const_statement,var_statement,function_statement,property,expression,expression_to_str,expression_utils,annotation,constants,context,types}.py`
- `compat/goldens/formatter/baseline.json` and `compat/goldens/formatter/outputs/**`
- `compat/src/gdtools_oracle/formatter_baselines.py`, `compat/src/gdtools_oracle/linter_compare.py`, `compat/README.md`
- `blood/packages/gdscript`, `blood/packages/gdtoolkit`, `blood/packages/gdtools`
- `docs/cli-contract.md`, `docs/parser-contract.md`, `docs/native-linter.md`, `blood/README.md`, `README.md`
