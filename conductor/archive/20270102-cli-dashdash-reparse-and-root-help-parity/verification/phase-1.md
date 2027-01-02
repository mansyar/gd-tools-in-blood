# Phase 1 — Click group reparse and exact root help in Blood

- Track: `20270102-cli-dashdash-reparse-and-root-help-parity`
- Phase: `phase-1`
- Date: `2027-01-02`
- Branch: `fix/20270102-cli-dashdash-reparse-and-root-help-parity`
- Base commit: `fa4f3e4`
- Head commit: `300bfaa`
- Result: **verified**

## Summary

Root and `config` dispatch now reproduce Click `Group.resolve_command` after `--`: an option-like first remaining token triggers a group-option reparse that propagates eager `--help`/`--version` and `NoSuchOption`/`BadOptionUsage` parser errors before falling back to `NoSuchCommand` with the original token. Root `--help` emits the byte-exact pinned upstream 14-command help (1556 bytes, including `migrate`), and root JSON envelope framing (`command`, stdout/stderr split) matches the pinned Python oracle on reparse paths. Blood unit tests cover the reparse rules, envelopes, and exact help bytes.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | 0 | `ok: check` (toolchain 0.0.23; 0 refused definitions) |
| static | `cd blood && blood lint` | 0 | Advice-only lints (pre-existing workspace-wide advice), no blocking errors |
| unit | `cd blood && blood test` | 0 | `ok listed=0 picked=508 executed=230 passed=508 failed=0 skipped=0 refused=0 cached=278` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "mismatches": [], "status": "ok"}` |
| full chain | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | All layers green; 98/98 contract vectors, 0 mismatches |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | `-- --json=x` yields `Option '--json' does not take a value.` and exit 2 | `cli_tests.blood` `"click group reparse after dashdash propagates option parse errors"`; `run_cli` unit test on `["--json", "--", "--json=x", "config"]` asserts exit 2, `Error: Option '--json' does not take a value.\n`, exact envelope; oracle probe `["--", "--json=x"]` | pass |
| AC-2 | `-- --project`, `-- -p` yield Click missing-argument `BadOptionUsage` and exit 2 | `cli_tests.blood` reparse error test asserts `Option '--project' requires an argument.` and `Option '-p' requires an argument.`; oracle probe matches | pass |
| AC-3 | `-- -v`, `-- --help`, and non-option-like tokens after `--` follow Click group reparse (`NoSuchCommand` or help as appropriate) | `cli_tests.blood` `"click group reparse after dashdash honors help version and original no such command token"`, `"root json envelope framing survives click group reparse"`; `compare-native` `root_dashdash_help_human` and `root_dashdash_before_json_root_json` | pass |
| AC-4 | `config -- --` and option-like tokens after `config --` match Click reparse | `cli_tests.blood` `"config group reparse after dashdash mirrors click resolve_command"`; `dispatch_config` reparse helper; 28-case native parity probe on `config -- ...` vectors | pass |
| AC-5 | Root `--json` envelopes and exit codes for all reparse cases match the pinned oracle | `compare-native` 98/98 zero mismatches; unit tests assert exact envelope bytes for `BadOptionUsage`, `NoSuchCommand`, `ReparseHelp`, `ReparseVersion` | pass |
| AC-6 | Root `--help` stdout is byte-identical to the pinned Python `gd-tools` root help (14 commands, including `migrate`) | `root_help.blood` pins exact 1556-byte text; `root_help_tests.blood` asserts length 1556, exact 14 command lines, and equality with `root_help_text()`; `compare-native` `root_help` exact stdout vector | pass |

## Evidence paths

- `blood/packages/gdtools/cli.blood` — root/config reparse, eager help/version framing, root JSON envelope provenance, wired `root_help_text()`.
- `blood/packages/gdtools/root_help.blood` — byte-exact pinned upstream 14-command help string.
- `blood/packages/gdtools/cli_tests.blood` — reparse, envelope, and config dispatch tests.
- `blood/packages/gdtools/root_help_tests.blood` — pinned help byte/length/order tests.
- `blood/.blood/bin/gdtools` — built native binary used by `compare-native` (ignored build artifact).
- Full verification log: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d49a243800130iLyk8YSp57Vo.out`

## Deviations

- The local default Blood toolchain was 0.0.19 while `conductor/tech-stack.md` and `blood/package.lock` require 0.0.23; switched the machine-level default with `blood toolchain default 0.0.23` (no repo file changed, `package.lock` untouched).

## Notes

- `RootAction` enum variants were kept unchanged to avoid touching out-of-scope `test_options.blood`, which matches exhaustively on `RootAction`; eager help/version reparse framing is derived by `eager_after_dashdash(args)`.
- Root reparse failures emit `command: "cli"` when `--json` was parsed in the first root pass (matching `GdToolsGroup.invoke` catch path), and best-effort `parse_error_command` when `--json` only appears after `--` (matching `GdToolsGroup.main` catch path, frozen vector `root_dashdash_before_json_root_json`).
- Known contract-allowed divergence: Blood reports `gd-tools 0.1.0` vs upstream `1.0.0`, omits Click fuzzy `"Did you mean ...?"` hints, and omits Click usage preamble on human stderr (`compare[surface] == "exit_only"`).
- A-2 honored: root help advertises `migrate`; `gdtools migrate` remains an unknown command (exit 2).
- Task commits: `7db0354` (implementation), `300bfaa` (tests).

## Primary verification

Independent verification by the primary agent on `300bfaa` (phase base `fa4f3e4`, tree clean, no state/secret/touch violations, squash allowed):

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| full chain | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `ok: check`; advice-only lint; `picked=508 executed=230 passed=508 failed=0`; `ok: built gdtools.main -> .blood/bin/gdtools`; `{"checked": 98, "mismatches": [], "status": "ok"}` |

Result: **verified** — all 98 frozen contract vectors pass with zero mismatches and AC-1..AC-6 are evidenced.
