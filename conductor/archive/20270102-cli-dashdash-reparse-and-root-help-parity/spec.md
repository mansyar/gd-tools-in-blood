# Fix Click `--` group-reparse and root `--help` framing parity (RM-20 + F8) — Specification

## Overview

Close the last two documented shared-CLI framing divergences: (1) RM-20 / review F6 — Click group-reparse semantics when `--` is followed by option-like tokens at root and `config` dispatch; (2) F8 — root `--help` omitting lifecycle commands added after Phase 1. Bring the native binary's root framing to exact byte parity with the pinned Python `gd-tools` snapshot while leaving all 98 frozen contract vectors byte-stable.

## Problem / Motivation

`blood/packages/gdtools/cli.blood` implements a custom root token scan and `config` dispatch. After `--`, it currently emits ad hoc `NoSuchCommand`/`NoSuchOption` results instead of Click's `Group.resolve_command` reparse behavior, so valid CLI inputs using `--` followed by option-like tokens diverge in exit envelopes and root `--json` framing. Separately, root `--help` advertises only `check`, `coverage`, `doctor`, and `version` (plus the Phase 1 commands), omitting `init`, `addons`, `clean`, `install-hooks`, and `completion` so the frozen `root_help` golden stays compatible — even though that golden compares stdout `exit_only` and therefore does not require the omission. Both gaps are the final residuals of the shared-CLI contract track and are called out in `docs/cli-contract.md` and the RM-13 review.

## Goals & Success Metrics

- Exact parity with pinned Python/Click behavior for every `--` + option-like token case at root and `config` dispatch (exit code, stderr/stdout where exact, and root `--json` envelope).
- Exact byte-for-byte root `--help` stdout matching the pinned upstream output (14 commands, including `migrate`, which remains RM-14).
- Frozen `compat/goldens/contract/baseline.json`, all other pinned goldens, `gd-tools/`, `compat/src/gdtools_oracle/*`, and pinned addon `.gd` files untouched.
- RM-20 retired in `conductor/roadmap.md` and F8 retired in `docs/cli-contract.md`.

## Scope

### In Scope

- RM-20: Click `Group.resolve_command` reparse after `--` for root and `config` dispatch, including `BadOptionUsage` (option does not take a value / missing argument), `--help` behavior, and `NoSuchCommand` on non-option-like tokens.
- F8: exact pinned upstream root `--help` text (options and 14-command list with descriptions).
- Root `--json` envelope framing for reparse outcomes.
- Additive opt-in contract vectors proving both behaviors against the pinned Python oracle.
- Doc sync (`docs/cli-contract.md`), roadmap retirement of RM-20, integrated verification.

### Out of Scope

- RM-14 `migrate` implementation (still unimplemented; root help matches upstream and advertises it).
- RM-15..RM-18 (completion polish, macOS, installer/code-signing, Windows CI/MSI).
- ANSI styling, standalone `gdlint`/`gdformat` binaries, SQLite cache store, raw `os.walk` traversal order, network update checks.
- Edits to `gd-tools/`, `compat/src/gdtools_oracle/*`, `compat/goldens/*/baseline.json`, pinned addon `.gd` files, or any file owned by an active track.
- Numeric performance targets (correctness parity is the gate).

## Functional Requirements

- **FR-1 — Root `--` group reparse:** When root `parse_root_args`/dispatch sees `--` followed by tokens whose first token starts with `-`, reparse the remaining tokens as root group options using Click semantics instead of ad hoc errors:
  - `-- --json=x` → `BadOptionUsage: Option '--json' does not take a value.` (exit 2).
  - `-- --project` and `-- -p` → missing-argument `BadOptionUsage` (exit 2).
  - `-- -v`, `-- --help`, and other valid group options → Click's normal group option handling (`NoSuchCommand` for remaining non-option tokens, help output for `--help`).
  - Non-option-like first token after `--` → `NoSuchCommand` using the original token (exit 2).
- **FR-2 — `config` group reparse:** Apply the same after-`--` reparse rule to `dispatch_config`: `config -- --` → `NoSuchCommand` (exit 2); option-like first tokens reparse as config group options; non-option-like tokens yield `NoSuchCommand`.
- **FR-3 — Root JSON envelope parity:** Reparse successes and failures emit the same root `--json` envelope structure and exit codes as the pinned Python oracle (including `-p`/`--project` values and `--json` root-position detection).
- **FR-4 — Exact root `--help` output:** `gdtools --help` emits the exact pinned Python `gd-tools` root help bytes (usage, `--version`, `-v`, `-q`, `-p`, `--json`, `--help` option block and the 14-command alphabetical list: `addons`, `check`, `clean`, `completion`, `config`, `coverage`, `doctor`, `format`, `init`, `install-hooks`, `lint`, `migrate`, `test`, `version`), retiring F8.
- **FR-5 — Additive parity vectors:** Add opt-in additive vectors under `compat/fixtures/contract_additive/` and `compat/goldens/contract_additive/` exercised by `compat/tests/`, covering FR-1..FR-4 including exact root `--help` stdout and paired exit codes, while keeping the 98 frozen `compat/goldens/contract/baseline.json` vectors byte-stable.
- **FR-6 — Docs and roadmap retirement:** Update `docs/cli-contract.md` (root help block, after-`--` reparse description, retire F8/F6 notes) and move RM-20 to `Dropped` in `conductor/roadmap.md` with a reason linking this track and checkpoint.

## Non-Functional Requirements

- **NFR-1 — Verification layers:** Every phase passes `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)`; final phase passes all six `gdtools_oracle` comparators, `addon-assets --check`, `unittest discover -s compat/tests` (including live Godot 4.8 via `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64`), and `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json`.
- **NFR-2 — Touch boundary:** Only `blood/packages/gdtools/*.blood`, additive `compat/fixtures/contract_additive/`, `compat/goldens/contract_additive/`, `compat/tests/`, `docs/cli-contract.md`, `conductor/roadmap.md`, and Conductor state. No `gd-tools/`, no `compat/src/gdtools_oracle/*`, no pinned baselines, no pinned addon `.gd`.
- **NFR-3 — No regressions:** All 98 frozen contract vectors and every comparator remains green with zero changes to pinned goldens; no standalone `migrate` command is added or claimed.
- **NFR-4 — Determinism:** Same argv/cwd/env yields identical stdout, stderr, JSON envelope, and exit code across repeated runs; no network calls.
- **NFR-5 — Informational docs accuracy:** Documented root help and after-`--` behavior match the shipped binary and pinned Python snapshot verbatim.

## Acceptance Criteria

| ID | Criterion | Covers |
| --- | --- | --- |
| AC-1 | `-- --json=x` yields `Option '--json' does not take a value.` and exit 2 | FR-1 |
| AC-2 | `-- --project`, `-- -p` yield Click missing-argument `BadOptionUsage` and exit 2 | FR-1 |
| AC-3 | `-- -v`, `-- --help`, and non-option-like tokens after `--` follow Click group reparse (`NoSuchCommand` or help as appropriate) | FR-1 |
| AC-4 | `config -- --` and option-like tokens after `config --` match Click reparse | FR-2 |
| AC-5 | Root `--json` envelopes and exit codes for all reparse cases match the pinned oracle | FR-3 |
| AC-6 | Root `--help` stdout is byte-identical to the pinned Python `gd-tools` root help (14 commands, including `migrate`) | FR-4 |
| AC-7 | Additive vectors prove FR-1..FR-4 against the pinned oracle while `compat/goldens/contract/baseline.json` is unchanged | FR-5, NFR-2 |
| AC-8 | `docs/cli-contract.md` no longer lists F8 or F6 as open divergences and shows the exact root help block | FR-6 |
| AC-9 | `conductor/roadmap.md` RM-20 row is moved to `Dropped` with a shipped reason; Later rows remain intact | FR-6 |
| AC-10 | Full verification chain (NFR-1) passes, including live Godot 4.8 and all comparators | NFR-1, NFR-3 |
| AC-11 | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` is clean | NFR-2 |

## Edge Cases

- `--` followed by root option with `=` value (`-- --json=x`, `-- --project=DIR`).
- `--` followed by root option requiring a value with no value (`-- -p`, `-- --project`).
- `--` followed by boolean root flag (`-- -v`, `-- -q`, `-- --version`, `-- --help`).
- `--` followed by an unknown option token (`-- --bogus`) and by a subcommand-like token (`-- lint`).
- `config -- --`, `config -- --help`, `config -- bogus`, `config -- --json`.
- Root `--json` combined with `--` reparse in both success and error paths.
- Root `--help` with `-p`/`--project` discovery succeeds in a directory containing `project.godot` and in a plain temp dir.
- `migrate` remains an unknown command (exit 2) even though root help advertises it; documented as RM-14.

## Dependencies

- `20261223-shared-cli-contract` (archived complete; RM-20/F6 origin).
- Pinned Python `gd-tools` snapshot in `gd-tools/` and `compat/.venv` oracle.

## Open Questions & Assumptions

- **A-1:** Click's `Group.resolve_command` reparse is implemented in pure Blood using the existing root/config token scanner and help formatter, without adding a new dependency.
- **A-2:** Advertising `migrate` in root `--help` is acceptable because root help is documentation of the upstream CLI surface, while RM-14 tracks its implementation; `gdtools migrate` still exits 2 until RM-14 ships.

## References

- `docs/cli-contract.md` (root help block, after-`--` reparse note, intentional divergences F8).
- `conductor/archive/20261223-shared-cli-contract/review.md` (F6 exact examples and fix guidance).
- `conductor/roadmap.md` (RM-20).
- `blood/packages/gdtools/cli.blood`, `compat/goldens/contract/baseline.json` (`root_help`, `root_dashdash_help_human`).
- `gd-tools/src/gd_tools/cli.py`, `gd-tools/src/gd_tools/commands/config.py` (upstream Click group behavior).
