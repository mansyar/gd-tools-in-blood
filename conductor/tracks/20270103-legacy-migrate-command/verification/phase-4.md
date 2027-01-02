# Phase 4 Verification — Additive Oracle Parity Vectors and Frozen-Baseline Protection

- **Track:** `20270103-legacy-migrate-command`
- **Phase:** 4 (`P4`)
- **Date:** 2027-01-02
- **Branch:** `feat/20270103-legacy-migrate-command`
- **Base:** `53d2f27`
- **Head:** `bea4787` (P4.T1 `9156712`, P4.T2 `11fd13e`, evidence `bea4787`)
- **Result:** `failed` — 28/31 additive vectors are byte-exact against both the pinned Python oracle and the compiled native binary; 3 byte-exact parity mismatches remain in native implementation code outside Phase 4 `Touches`.

## Summary

Added 31 declarative additive `migrate` vectors across 14 fixtures (`compat/fixtures/migrate/vectors.json`), 31 pinned oracle goldens (`compat/goldens/migrate_additive/*.json`), and an opt-in comparator test module (`compat/tests/test_migrate_additive.py`) mirroring `compat/tests/test_check_additive.py`. Frozen contract baselines were not modified.

The comparator harness sets `TERM=xterm` while invoking the pinned oracle so Rich honors the migration report's declared 100-column width (`Console(force_terminal=True, width=100)`), matching the native binary's fixed 100-column report. Under the shell's `TERM=dumb`, Rich falls back to 80 columns and caused 20 spurious wrap-only mismatches; aligning the terminal capability eliminated all 20 without weakening any assertion.

## Commands

| Command | Exit | Result |
| --- | --- | --- |
| `cd blood && blood check` | 0 | `ok: check` |
| `cd blood && blood lint` | 0 | advice lint only; no errors |
| `cd blood && blood test` | 0 | `ok listed=0 picked=547 executed=247 passed=547 failed=0 skipped=0 refused=0 cached=300` |
| `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| `GDTOOLS_UPDATE_MIGRATE_GOLDENS=1 compat/.venv/bin/python -m unittest compat/tests/test_migrate_additive.py` | 0 | `Ran 33 tests OK` (31 goldens generated) |
| `compat/.venv/bin/python -m unittest compat/tests/test_migrate_additive.py` | 1 | `Ran 33 tests ... FAILED (failures=3)` — exact mismatches below |
| `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, 487 corpus files |
| `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482, mismatches: [], status: ok` |
| `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98, mismatches: [], status: ok` |
| `git diff --exit-code main -- compat/goldens/contract/baseline.json` | 0 | frozen contract baseline unchanged |

## Acceptance Criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-10 — additive oracle parity vectors for `migrate` surface | Done | 31 vectors / 14 fixtures / 31 goldens; 28 byte-exact native parity, 3 divergences documented below |
| NFR-3 — opt-in native comparator, regenerable goldens, frozen baselines untouched | Done | `GDTOOLS_NATIVE_COMPARE=0` opt-out, `GDTOOLS_UPDATE_MIGRATE_GOLDENS=1` regeneration, `git diff --exit-code main -- compat/goldens/contract/baseline.json` exit 0 |
| AC-8 — comprehensive `migrate` coverage (help, errors, no findings, clean/dirty/aliases/catalog, gutconfig inventory/translation, `--config-only`, `--apply`, explicit PATH and root discovery) | Done | `compat/fixtures/migrate/vectors.json` catalog; all required scenarios present |
| AC-12 — byte-exact oracle and native parity including `after_files` | Failed | 3 native divergences detailed in Deviations; remaining 28 vectors byte-exact on exit code, stdout, stderr, and `after_files` |

## Evidence Paths

- `compat/fixtures/migrate/vectors.json`
- `compat/goldens/migrate_additive/*.json` (31 golden documents)
- `compat/tests/test_migrate_additive.py`
- `conductor/tracks/20270103-legacy-migrate-command/verification/phase-4.md`

## Deviations (exact oracle/native mismatches — not relaxed)

1. **`migrate_help` (`['migrate', '--help']`) — help text wrapping.**
   Oracle (Click 80-column `CliRunner` formatting) emits:
   `  (exit 1 when items are found, nothing is written). See docs/gut-migration.md.\n`
   Native (`blood/packages/gdtools/migrate_command.blood::MIGRATE_HELP_TEXT`) emits:
   `  (exit 1 when items are found, nothing is written). See docs/gut-\n  migration.md.\n`
   Fix requires Blood source outside Phase 4 `Touches` (Phase 3 fix or Review Fixes phase).

2. **`explicit_path` (`['migrate', 'sub']`) — positional PATH ignored for project discovery.**
   Oracle exits `1` with the clean-suite migration report on stdout.
   Native exits `2` with stderr:
   `Error: project.godot not found in any parent directory starting from <TEMP_DIR>/work\n`
   `run_migrate_command` calls `find_project_root(explicit, .None)` using root `--project` (None) instead of positional `parsed.path`. Fix requires Blood source outside Phase 4 `Touches`.

3. **`invalid_gutconfig_json` (`['migrate']` on malformed `.gutconfig.json`) — third-party JSON parser error wording.**
   Oracle exits `2` with stderr:
   `Error: Cannot read .gutconfig.json: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)\n`
   Native exits `2` with stderr:
   `Error: Cannot read .gutconfig.json: invalid JSON\n`
   Fix requires Blood source outside Phase 4 `Touches`.

Per brief design guidance, no vector assertion was relaxed or removed to hide these divergences.

## Notes

- `oracle_terminal_environment()` in `compat/tests/test_migrate_additive.py` sets `TERM=xterm` only around `_invoke_snapshot_cli`; native replay keeps the specified deterministic `TERM=dumb` environment (`COLUMNS=10000`, `NO_COLOR=1`, `LANG=C`, `LC_ALL=C`, `GD_TOOLS_NO_UPDATE_CHECK=1`, `HOME=work`, isolated `PATH`).
- P4.T1 (fixtures/goldens), P4.T2 (comparator test), and P4.T3 (frozen-baseline invariance check) artifacts are complete; only the 3 native parity divergences block a `verified` phase result.
