# Phase 4 Verification — Additive Oracle Parity Vectors and Frozen-Baseline Protection

- **Track:** `20270103-legacy-migrate-command`
- **Phase:** 4 (`P4`)
- **Date:** 2027-01-02
- **Branch:** `feat/20270103-legacy-migrate-command`
- **Base:** `53d2f27`
- **Head:** `<PRIMARY_FIX_SHA>` (P4.T1 `9156712`, P4.T2 `11fd13e`, P4.T3 `bea4787`, `73b8b10`, primary parity fixes `<PRIMARY_FIX_SHA>`)
- **Result:** `verified` — all 31 additive vectors are byte-exact against both the pinned Python oracle and the compiled native binary; exact Phase 4 chained verification exits 0.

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
| `compat/.venv/bin/python -m unittest compat/tests/test_migrate_additive.py` | 0 | `Ran 33 tests ... OK` after primary parity fixes; initially 3 mismatches, resolved below |
| `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, 487 corpus files |
| `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482, mismatches: [], status: ok` |
| `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98, mismatches: [], status: ok` |
| `git diff --exit-code main -- compat/goldens/contract/baseline.json` | 0 | frozen contract baseline unchanged |

## Acceptance Criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-10 — additive oracle parity vectors for `migrate` surface | Done | 31 vectors / 14 fixtures / 31 goldens; 31/31 byte-exact native parity |
| NFR-3 — opt-in native comparator, regenerable goldens, frozen baselines untouched | Done | `GDTOOLS_NATIVE_COMPARE=0` opt-out, `GDTOOLS_UPDATE_MIGRATE_GOLDENS=1` regeneration, `git diff --exit-code main -- compat/goldens/contract/baseline.json` exit 0 |
| AC-8 — comprehensive `migrate` coverage (help, errors, no findings, clean/dirty/aliases/catalog, gutconfig inventory/translation, `--config-only`, `--apply`, explicit PATH and root discovery) | Done | `compat/fixtures/migrate/vectors.json` catalog; all required scenarios present |
| AC-12 — byte-exact oracle and native parity including `after_files` | Done | 33/33 unittest pass, all 31 vectors byte-exact on exit code, stdout, stderr, and `after_files` |

## Evidence Paths

- `compat/fixtures/migrate/vectors.json`
- `compat/goldens/migrate_additive/*.json` (31 golden documents)
- `compat/tests/test_migrate_additive.py`
- `conductor/tracks/20270103-legacy-migrate-command/verification/phase-4.md`

## Deviations (exact oracle/native mismatches found and resolved)

No deviations remain. Three initial mismatches were fixed in
`blood/packages/gdtools/migrate_command.blood` (within the track touch
boundary) by the primary before re-running the exact Phase 4 verification:

1. **`migrate_help` — help text wrapping.** Removed the hardcoded hyphen break
   so `MIGRATE_HELP_TEXT` matches Click's 80-column formatting:
   `  (exit 1 when items are found, nothing is written). See docs/gut-migration.md.\n`
2. **`explicit_path` — positional PATH.** An explicit positional `PATH` is now
   used directly via `resolve_root_path(raw_path)` (matching
   `Path(path) if path else find_project_root()` in the Python command); root
   `--project` discovery remains for invocations without a positional path.
3. **`invalid_gutconfig_json` — JSON parser error wording.** Added
   `migrate_json_error_detail` to render CPython-compatible
   `json.JSONDecodeError` text from `std.json.Bad`'s offset and expectation,
   producing `Expecting property name enclosed in double quotes: line 1 column 2 (char 1)`.

No vector assertion was relaxed or removed to hide any divergence.

## Notes

- `oracle_terminal_environment()` in `compat/tests/test_migrate_additive.py` sets `TERM=xterm` only around `_invoke_snapshot_cli`; native replay keeps the specified deterministic `TERM=dumb` environment (`COLUMNS=10000`, `NO_COLOR=1`, `LANG=C`, `LC_ALL=C`, `GD_TOOLS_NO_UPDATE_CHECK=1`, `HOME=work`, isolated `PATH`).
- P4.T1 (fixtures/goldens), P4.T2 (comparator test), and P4.T3 (frozen-baseline invariance check) are complete; exact Phase 4 chained verification from `plan.md` exits 0.
