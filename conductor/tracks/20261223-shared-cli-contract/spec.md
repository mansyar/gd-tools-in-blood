# Implement Shared CLI Contract for Config, Discovery, Exclusions, JSON Envelopes, and Exit Codes — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

Deliver the shared native `gdtools` CLI contract that every later command depends on: project-root resolution, `gd-tools.toml` loading/validation/serialization, file discovery and exclusion matching, the JSON envelope/error/exit-code contract, root CLI framing, and the `config` command (`show`, `validate`, `schema`). Extend the pinned Python compatibility oracle under `compat/` with contract goldens and a dev-only native-binary comparison command so these surfaces are verified against the pinned gd-tools snapshot.

This track implements no parser, linter, formatter, test-runner, coverage, watch, doctor, or lifecycle command behavior.

## Problem / Motivation

Later tracks (RM-5, RM-7, RM-8, RM-12) all need the same config model, project discovery, exclusion rules, JSON envelopes, error codes, and exit statuses. Without one shared contract implemented and oracle-verified first, each command would risk duplicating or diverging from gd-tools behavior. The temporary `gdtools --smoke` binary has none of these surfaces yet, and the existing `compat/` harness covers gdtoolkit workflows but not CLI/config/discovery contracts.

## Goals & Success Metrics

- **Goal:** A pure-Blood `gdtools` binary implements the shared CLI/config/discovery contract and `config` command with strict data parity to the pinned gd-tools snapshot.
- **Metric:** All contract oracle vectors verify deterministically, pure Blood tests pass, the dev-only native comparison command reports zero mismatches against the built binary, existing `gdtools --smoke` and Blood CI checks still pass, and `gdscript`, `gdtoolkit`, `gd-tools/`, and the existing no-Python `linux` CI job are unchanged.

## Scope

### In Scope

- Project-root resolution via explicit `--project` and upward `project.godot` search.
- Complete `gd-tools.toml` schema model with defaults, validation, unknown-key rejection, coercion parity, path warnings, and `$schema` handling.
- Exact TOML/JSON parsing and serialization relevant to config output and deterministic schema output.
- Native `config show`, `config validate`, and `config schema` commands, including `schema --output/-o`.
- `discover_gd_files` / multi-root discovery and hybrid exclusion matching matching the source algorithm.
- JSON envelope v1 bytes, error entries, exit-code mapping, stdout/stderr routing, and root parse-error envelopes.
- Root global options (`--verbose/-v`, `--quiet/-q`, `--project/-p`, `--json`), conflict handling, help/error framing, root versus command-local `--json`, and an extensible command registry wired to `config`.
- Hidden internal `--smoke` path preserved for existing CI/workspace smoke.
- Dev-only extension of `compat/` with full contract oracle vectors, committed goldens, verify/drift tests, and a native-binary comparison command.
- Documentation updates for the contract, intentional divergences, and the temporary smoke path.
- Adding the pinned pure-Blood `pkg/toml` dependency to `gdtools` and lockfile updates if required.

### Out of Scope

- Parser, linter, formatter, test runner, coverage, watch, check, init, addons, clean, install-hooks, completion, migrate, doctor, and version command semantics.
- Exact human/table/help output parity; human output may be simpler while preserving meaning.
- Network update checks and addon-version notices (intentional divergence).
- `version --json` fields, `doctor` Python/gdtoolkit checks, and release identity (RM-12).
- Windows runtime validation (RM-18) and macOS.
- Changes to `gd-tools/`, `gdscript/`, `gdtoolkit/`, or the Python-free Blood `linux` CI job.
- Python or `compat/` dependencies in shipped product code.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Resolve project root from explicit `--project` (directory must exist and contain `project.godot`) or by walking upward from cwd; missing/invalid root yields `ConfigError` exit 2 with source-compatible message/data. | must |
| FR-2 | Load `gd-tools.toml` with exact defaults for `godot`, `test`, `lint`, `format`, and `coverage`; missing file yields defaults; invalid TOML, empty config, unknown keys (except top-level `$schema`), invalid types/coercions, `test.runtime="gut"`, invalid coverage format, and out-of-range `min_percent` match pinned Python behavior. `config show` load failures exit 2; `config validate` follows source exits (invalid TOML/Pydantic schema errors 1, `gut` 2, missing project root 2, missing config/path-warning-only 0). | must |
| FR-3 | Produce source-compatible advisory path warnings for configured paths without turning warnings into fatal errors; `config validate` reports schema errors as fatal and warnings as advisory, with exact source-compatible data payloads and exit codes. | must |
| FR-4 | `config show` supports default human output, exact `--format toml` bytes (omitting `None`), and exact `--json` config output; mutually exclusive options fail with exit 2 and preserve source-compatible error/data payload. | must |
| FR-5 | `config schema` emits deterministic JSON Schema matching pinned Pydantic output, including draft 2020-12 declaration, `$id`, titles, descriptions, defaults, and constraints captured as a golden; `--output/-o PATH` creates parent directories and writes the exact schema text, with write/path failures exiting 2 and source-compatible data/error payload. | must |
| FR-6 | File discovery and exclusions match source semantics: case-insensitive `.gd`, bare-name directory pruning at any depth, path-prefix excludes relative to search root, single-file cwd/segment matching, mixed separators, missing/non-`.gd` returning empty, first-seen deduplication, source traversal order, no `.gitignore` honoring, and no symlink-directory following by default. | must |
| FR-7 | JSON envelope v1 has fields `schema_version`, `command`, `ok`, `exit_code`, `data`, `warnings`, `errors` with exact key order/spacing/UTF-8 one-line stdout; errors are `{code, message, hint}` with exception-class-style codes; exit mapping matches source (`ConfigError`/usage 2, runtime/domain failures 1, interrupt 130 reserved); root parse errors still emit an envelope; root `--json` routes human output to stderr and only root-position `--json` triggers the root envelope. | must |
| FR-8 | Root CLI framing supports global flags `--verbose/-v`, `--quiet/-q`, `--project/-p`, `--json`, verbosity conflict exit 2, help/unknown-command/unknown-option behavior, and command dispatch; `config` is wired; hidden `--smoke` still prints `gdtools-dev-smoke-ok` and exits 0 without appearing as a gd-tools compatibility command. | must |
| FR-9 | `compat/` adds deterministic full-matrix contract oracle goldens for config, discovery, CLI/envelope/exit, and schema; generation is repeat-clean, verification detects drift, and a dev-only native compare command runs the built Blood binary against contract vectors with normalized volatile fields documented. | must |
| FR-10 | Document the shared contract, intentional no-update-check divergence, deferred version/doctor surface, and temporary hidden smoke path; preserve existing Blood checks, smoke, CI workflow validity, `gd-tools/` read-only status, and unchanged `gdscript`/`gdtoolkit` packages. | should |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Shipped product code is pure Blood with no Python, subprocess fallback, network, or telemetry; Python exists only under dev/CI `compat/`. |
| NFR-2 | Use minimal explicit Blood capabilities; config/discovery commands do not mutate project files (except explicit `config schema --output`). |
| NFR-3 | Contract goldens are deterministic, committed, and offline-verifiable; only documented volatile fields are normalized. |
| NFR-4 | Product code avoids Unix-only path assumptions and keeps Windows compatibility in mind; actual Windows validation remains deferred to RM-18. |
| NFR-5 | Keep the Blood build/test loop scoped and fast on the constrained development host; keep the existing no-Python `linux` CI job unchanged and extend `contract` verification for new oracle tests. |
| NFR-6 | Preserve MIT provenance/notices and scope boundaries; do not edit `gd-tools/` or add Python to the Blood product. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | Explicit valid `--project`, explicit invalid/missing `project.godot`, upward discovery, and missing-root error paths match oracle goldens and exit codes. | FR-1 |
| AC-2 | Defaults, valid/partial/invalid TOML, unknown keys, `$schema`, coercion edges, `test.runtime="gut"`, coverage format/min/max rules, path warnings, and source exit codes match the pinned Python oracle. | FR-2, FR-3 |
| AC-3 | `config show`, `config validate`, and `config schema` (including `--output/-o`) exact JSON/TOML/schema bytes, data payloads, file effects, and exit codes match goldens; human output remains meaning-equivalent. | FR-4, FR-5 |
| AC-4 | Discovery/exclusion matrix matches goldens, including bare/prefix excludes, single-file matching, mixed separators, dedup, case-insensitive extension, missing inputs, and traversal behavior. | FR-6 |
| AC-5 | Envelope bytes/key order, error entries, exit mapping, root parse errors, root `--json` stderr routing, and command-local `--json` behavior match oracle vectors. | FR-7 |
| AC-6 | Built binary passes root global-flag/help/conflict/unknown-command/config dispatch checks and still passes the hidden `--smoke` check. | FR-8 |
| AC-7 | `compat` generate writes zero changes on repeat, verify passes all goldens, drift tests pass, and native compare reports zero mismatches against the built binary. | FR-9 |
| AC-8 | `blood check`, `blood lint`, `blood test`, build and smoke pass; workflow YAML/hygiene checks pass; `gd-tools/`, `gdscript/`, `gdtoolkit/`, and existing `linux` CI job are unchanged; docs/divergences are updated. | FR-10, NFR-1..6 |

## Edge Cases

- Empty `gd-tools.toml`, partial sections, only `$schema`, duplicate/invalid TOML, wrong scalar/list types, float/integer/bool coercion edges, and invalid coverage formats.
- Explicit `--project` pointing to a file or directory without `project.godot`; cwd outside any project.
- Paths with spaces, Unicode, mixed separators, excluded directories at root and nested depths, excluded single files, and non-`.gd` inputs.
- Symlinked directories (not followed by default), missing files, and duplicate roots/files.
- Root `--json` before/after `--project` value, parse errors before command resolution, `config show --json` with and without root `--json`, `config show --format toml --json` conflicts, and `-v`/`-q` conflicts.
- `config schema --output` with nested missing parent directories, unwritable path, and output plus root `--json`.
- Hidden `.gd` files/dirs included unless explicitly excluded; `.gitignore` ignored.

## Dependencies

- **Tracks:** `20261223-foundation-workspace-smoke`, `20261223-platform-runtime-capability-spike`, `20261223-gdtoolkit-compatibility-oracle-harness` — all complete.
- **External:** read-only gd-tools snapshot (`1d8cbac…`), pinned Python 3.11 `compat/.venv` with snapshot dependencies, Blood 0.0.19, locked `pkg/toml`.

## Open Questions & Assumptions

- **Assumption:** Exact schema JSON from Pydantic is deterministic and can be committed as a golden; any genuinely volatile field will be normalized and documented.
- **Assumption:** Human help/table output may be simpler than gd-tools; strict parity applies to JSON envelopes, config acceptance, exit codes, TOML/JSON/schema bytes, discovery results, and command data payloads.
- **Assumption:** Root `--version`/`version --json`/`doctor` exact contract remains RM-12; RM-4 only establishes root framing.
- **Assumption:** Discovery preserves source traversal grouping, exclusion, and dedup semantics; fixture tests use deterministic directory creation/order and document OS-enumeration caveat. **Implementation note (2026-12-23):** production discovery uses name-sorted `std.sys.Fs.list`, so raw OS traversal order is a documented deterministic sorted-order divergence tracked as Medium debt/RM-21 (FR-6 and AC-4 partial); no capability/FFI expansion was taken.
- **Assumption:** `gd-tools.toml` config is read from the resolved project root; config/discovery operations do not rewrite project config files except explicit `config schema --output`.

## References

- `README.md`, `conductor/product.md`, `conductor/tech-stack.md`, `conductor/product-guidelines.md`, `conductor/roadmap.md` (RM-4)
- `gd-tools/src/gd_tools/{cli.py,config.py,file_discovery.py,project_root.py,json_envelope.py,errors.py,schema.py,commands/config.py}`
- `compat/README.md`, `compat/src/gdtools_oracle/`, `blood/packages/gdtools/`, `blood/README.md`
