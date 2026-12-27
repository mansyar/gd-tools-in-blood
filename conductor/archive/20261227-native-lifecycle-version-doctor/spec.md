# Native lifecycle commands, version, and doctor contract — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

This track delivers the standalone pure-Blood lifecycle command surface for
`gdtools`: `version`, `doctor`, `init`, `addons`, `clean`,
`install-hooks`, and `completion`, plus `_GDTCoverage` autoload registration
and stale coverage artifact cleanup. It replaces Python/gdtoolkit-dependent
environment diagnostics with native-only checks, adds a lifecycle oracle golden
suite and `compare-native-lifecycle` comparator, enforces all existing native
parity comparators in CI, and reconciles stale documentation.

## Problem / Motivation

The parser, linter, formatter, shared CLI/config contract, and test-runner
vertical slice are complete and parity-verified, but the binary still has no
release identity (`version`, `--version`) and no environment diagnostics
(`doctor`), cannot scaffold or maintain a project (`init`, `addons`,
`install-hooks`), cannot clean generated artifacts (`clean`), and cannot emit
shell completions. Users must still install Python and `gdtoolkit` for the
surrounding workflow, defeating the goal of a single standalone binary. Upstream
`doctor`/`version` also probe Python and `gdtoolkit` via importlib/subprocess,
which is meaningless in a Python-free binary. In addition, CI currently enforces
only three of the six native parity comparators, leaving 98 contract vectors,
20 test-runner vectors, and addon asset integrity unguarded, and several docs
still claim no git remote or live CI exists.

## Goals & Success Metrics

- **Goal:** a single pure-Blood binary supports configuring, diagnosing,
  scaffolding, and cleaning a Godot project without a Python runtime or
  `gdtoolkit`, and registers the `_GDTCoverage` autoload required by coverage.
- **Metric:** zero mismatches in `compare-native-lifecycle` across the
  generated golden vectors; all six native comparators and
  `addon-assets --check` passing in CI; `blood check`, `blood lint`,
  `blood test`, `blood build`, and the Godot integration suite passing.

## Scope

### In Scope

- `version` and root `--version` with embedded native version `0.1.0`.
- `doctor` with native-only checks, `--json`, human table, exit 0/1, and
  idempotent `doctor --fix`.
- `init --non-interactive` (+ `--no-agent-setup`, `--skill-dir`).
- `addons`, `addons status [--check]`, `addons update [--dry-run]`.
- `clean` inventory + targeted flags + `REMOVED_COVERAGE_FILES` cleanup.
- `install-hooks` (`--all`, `--hooks`, `--non-interactive`).
- `completion SHELL` for bash, zsh, fish, and powershell.
- `_GDTCoverage` autoload registration in `project.godot`.
- Lifecycle oracle goldens, `compare-native-lifecycle`, CI comparator wiring,
  and stale documentation/tech-stack reconciliation (closes RM-27).

### Out of Scope

- Coverage planning, execution, and reports (RM-10); `watch` and combined
  `check` (RM-11); full test-runner parity (RM-9); legacy `migrate` (RM-14).
- Interactive `init` prompts, shell-completion edge-case polish (RM-15),
  macOS (RM-16), installer/signing (RM-17), Windows CI/MSI (RM-18).
- Network update checks, addon-version notices, and any Python/FFI sidecar.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | `version` and root `--version` report embedded native version `0.1.0`; `--json` emits the shared CLI envelope with `data.versions` containing native-only keys `gd-tools` and `godot`; human output is a component table; exit 0. The upstream `gdtoolkit` and `python` keys are intentionally omitted. | must |
| FR-2 | `doctor` runs native-only checks for Godot binary/version, legacy GUT, managed native test/coverage addons and their assets, editor plugin, `gd-tools.toml` validity, and autoloads; emits `all_passed`, `checks`, `passed`, `total` in `--json` and a human table; exits 0 when all pass and 1 otherwise. No Python/gdtoolkit checks are performed. `doctor --fix` applies safe, idempotent remediations (managed addons, `gd-tools.toml`, `gdlintrc`, `gdformatrc`, `.gd-tools/`) with backup preservation, re-runs checks, and emits `fix`, `fixed`, `fixed_checks`, `remaining`, `remaining_checks`, `errors`. | must |
| FR-3 | `init --non-interactive` (with `--no-agent-setup`, `--skill-dir`) deterministically creates `gd-tools.toml`, `gdlintrc`, `gdformatrc`, `.gd-tools/`, and managed addon files byte-identical to the oracle; refuses to clobber existing configuration; never depends on a TTY. | must |
| FR-4 | `addons`, `addons status [--check]`, and `addons update [--dry-run]` report managed addon status, install/update managed addons with `.backups/` preservation, and honor the shared JSON envelope and exit codes. | must |
| FR-5 | `clean` reports an inventory with no flags and never mutates anything; `--coverage`, `--artifacts`, `--baselines`, `--cache`, `--snapshots`, `--all`, `--dry-run` target only generated files under `.gd-tools/`; humanized byte sizes and `--json` payload match the oracle. | must |
| FR-6 | `install-hooks` (`--all`, `--hooks`, `--non-interactive`) idempotently installs supported pre-commit hooks and returns a structured error outside a git repository. | should |
| FR-7 | `completion SHELL` generates non-empty scripts for `bash`, `zsh`, `fish`, and `powershell` derived from the native CLI spec; unsupported shells produce a structured usage error with exit 2. | should |
| FR-8 | `init` and `doctor --fix` register the `_GDTCoverage` autoload in `project.godot` idempotently; `clean --coverage` removes stale files listed in `REMOVED_COVERAGE_FILES`. | must |
| FR-9 | `compat/` gains deterministic lifecycle golden vectors (`compat/goldens/lifecycle/`), fixtures, normalization, and `compare-native-lifecycle --binary --suite` covering JSON, exit codes, stdout/stderr, and generated file bytes, with no network or Godot dependency in the goldens. | must |
| FR-10 | CI enforces `compare-native`, `compare-native-test-runner`, `compare-native-lifecycle`, and `addon-assets --check` in addition to the existing parser/linter/formatter comparators; stale no-remote/no-CI claims in `conductor/tech-stack.md`, `README.md`, `blood/README.md`, `compat/README.md`, and `docs/` are reconciled and RM-27 is closed. | must |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Pure Blood product code using std and locked `pkg/toml`; no Python runtime, FFI, network, or subprocess sidecar, except `std.sys.Process` for Godot version/doctor probes. |
| NFR-2 | Deterministic, repeat-clean behavior: no timestamps, random values, absolute temp paths, or unsorted traversal in golden outputs; fixes are idempotent. |
| NFR-3 | No data loss: back up before overwriting managed files; inventory and `--dry-run` never mutate; `clean` is strictly scoped to `.gd-tools/`. |
| NFR-4 | Shared CLI error contract: JSON envelope with `schema_version`, `command`, `ok`, `exit_code`, `data`, `warnings`, `errors`; usage/config errors exit 2, runtime errors exit 1, no Python tracebacks. |
| NFR-5 | Linux is authoritative; Windows remains RM-18. Intentional divergences (native-only doctor/version checks, non-interactive init, disabled notices, shell-completion edge cases) are documented in `docs/native-lifecycle.md` and `docs/cli-contract.md`. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | `version` / `--version` report `0.1.0`; `--json` envelope `data.versions` has only `gd-tools` and `godot`; human output matches the golden. | FR-1, NFR-4 |
| AC-2 | `doctor` runs native-only checks (no Python/gdtoolkit check names), exits 0 when all pass and 1 otherwise, and `--json` payload has `all_passed`, `checks`, `passed`, `total`. | FR-2, NFR-1, NFR-5 |
| AC-3 | Running `doctor --fix` twice yields zero fixed actions on the second run, preserves `.backups/`, and emits the documented fix payload fields. | FR-2, NFR-2, NFR-3 |
| AC-4 | `init --non-interactive` creates byte-identical scaffolding to the oracle golden and refuses to overwrite an existing config; no TTY is required. | FR-3, NFR-2, NFR-5 |
| AC-5 | `addons`, `addons status --check`, and `addons update --dry-run` match oracle status/JSON/exit-code goldens. | FR-4, NFR-4 |
| AC-6 | `clean` with no flags leaves the tree unchanged; each target flag affects only its documented `.gd-tools/` subtree; `--dry-run` mutates nothing. | FR-5, NFR-3 |
| AC-7 | `install-hooks` is idempotent on re-run and returns a structured exit-2 error outside a git repository. | FR-6, NFR-3, NFR-4 |
| AC-8 | `completion` emits valid non-empty scripts for all four shells and rejects an invalid shell with exit 2. | FR-7, NFR-4 |
| AC-9 | `_GDTCoverage` autoload is registered idempotently in `project.godot`, and `clean --coverage` removes stale `REMOVED_COVERAGE_FILES` entries. | FR-8, NFR-2 |
| AC-10 | `compare-native-lifecycle` passes with 0 mismatches and all six comparators plus `addon-assets --check` are wired into CI; stale docs and `conductor/tech-stack.md` are updated. | FR-9, FR-10 |
| AC-11 | `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools`, the full oracle comparator suite, and the Godot 4.8 integration suite pass. | NFR-1..NFR-5 |

## Edge Cases

- Missing or invalid `gd-tools.toml`, missing project root, unreadable `project.godot`.
- Godot binary absent, wrong version, or not executable; `GODOT_BIN` override.
- Unwritable `.gd-tools/`, existing hook files, existing `.backups/` entries, symlinked paths and dot-prefixed directories.
- `doctor --fix` when config is invalid (must not overwrite invalid config).
- `--json` combined with command failures, `--quiet` / `--verbose` flags, and `--` separators.
- Empty `.gd-tools/`, empty `REMOVED_COVERAGE_FILES`, autoload already present with a different path.
- No TTY for `init`, unsupported `completion` shell, `clean --dry-run --all`.

## Dependencies

- **Tracks:** `20261223-platform-runtime-capability-spike` (RM-2),
  `20261223-gdtoolkit-compatibility-oracle-harness` (RM-3),
  `20261223-shared-cli-contract` (RM-4) — all complete and merged.
- **External:** read-only `gd-tools/` Python snapshot, `compat/.venv` pinned
  oracle, optional pinned Godot 4.8 binary via `GODOT_BIN` for integration
  tests. No network services or credentials.

## Open Questions & Assumptions

- **Assumption:** embedded native version is `0.1.0`, matching the addon
  `_version.txt` marker; upstream `1.0.0` is retained only in the read-only
  snapshot.
- **Assumption:** `init` is non-interactive-only; interactive prompt parity is
  intentionally out of scope.
- **Assumption:** network update checks and addon-version notices are disabled
  for determinism and the no-network product constraint.
- **Assumption:** native doctor check names/order replace the upstream 12 checks
  with native equivalents, documented in `docs/native-lifecycle.md`; this
  resolves the open product question on `version --json` and `doctor`
  divergence wording.

## References

- `conductor/roadmap.md` (RM-12, RM-27), `conductor/product.md`,
  `conductor/workflow.md`, `docs/cli-contract.md`,
  `docs/native-test-runner.md`, `docs/runtime-capabilities.md`,
  `compat/README.md`.
- Read-only upstream reference: `gd-tools/src/gd_tools/` (`version.py`,
  `doctor.py`, `init.py`, `clean.py`, `addons_manager.py`,
  `pre_commit.py`, `agent_scaffolding.py`, `commands/*.py`).
