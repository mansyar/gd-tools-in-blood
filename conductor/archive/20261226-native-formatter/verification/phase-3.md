# Phase 3 Verification — `gdtools format` CLI, runner, diffs, and JSON envelope

- Track: 20261226-native-formatter
- Phase: 3
- Date: 2026-12-27
- Branch: feat/20261226-native-formatter
- Base commit: 2fdf041
- Head commit: 1bcd80a
- Result: verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Typecheck / ownership | `cd blood && blood check` | 0 | `ok: check` |
| Lint | `cd blood && blood lint` | 0 | No `warning lint` lines (advice only) |
| Tests | `cd blood && blood test` | 0 | `ok listed=0 picked=311 executed=130 passed=311 failed=0 skipped=0 refused=0 cached=181` |
| Combined verification | `cd blood && blood check && blood lint && blood test` | 0 | All three layers pass |
| Binary build | `cd blood && blood build -o /tmp/opencode/gdtools_bin gdtools.main` | 0 | Built native binary for golden comparison |
| Python CLI comparison | `/root/projects/gd-tools-in-blood/compat/.venv/bin/python /tmp/opencode/compare_format2.py` | 0 | 54/61 scenarios byte-identical after normalizing approved divergences; 7 residual diffs are a leading blank line left by stripping Python's human-mode usage block |
| Runner golden comparison | `/root/projects/gd-tools-in-blood/compat/.venv/bin/python /tmp/opencode/compare_runner_golden.py` | 0 | `GOLDEN RESULT 3/3` (check/diff/format result, warning prefix, exit code, `files_after`) |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-5 | `gdtools format` registered in root help/dispatch; `--check`, `--diff`, `--jobs/-j`, `--no-cache`, conflict and usage errors exit 2 | `blood/packages/gdtools/cli.blood`, `blood/packages/gdtools/format_command.blood`, `blood/packages/gdtools/format_tests.blood` (`format registers in root help and error dispatch`, `format parses options paths order and help`, `format usage errors match pinned envelope codes and messages`, `format rejects conflicting check and diff and config failures`) | pass |
| FR-6 | Shared project/config/exclude resolution, deterministic discovery/dedup/order, jobs/cache validation without workers or persistent cache | `blood/packages/gdtools/format_command.blood`, `blood/packages/gdtools/format_runner.blood`, `blood/packages/gdtools/format_tests.blood` (`format config validates jobs cache exclude and max_line_length`, `format runner normalizes line endings dedups paths and applies excludes`, `format accepts validates and ignores jobs and no-cache while remaining serial`) | pass |
| FR-7 | UTF-8/CRLF normalization, mode ordering, safety gates, exact skip warnings, `files_checked` accounting, default writes only safe changed files | `blood/packages/gdtools/format_runner.blood`, `blood/packages/gdtools/format_tests.blood` (`format runner skips invalid utf8 and directories with exact warnings`, `format default write failure reports exact OSError warning`, `format runner matches captured three-fixture goldens in check diff and default modes`, runner goldens 3/3) | pass |
| FR-8 | Exact `difflib.unified_diff` bytes, human messages/summaries, verbose lines, stream routing | `blood/packages/gdtools/format_runner.blood` (`format_unified_diff`), `blood/packages/gdtools/format_command.blood` (`format_human_output`), `blood/packages/gdtools/format_tests.blood` (`format human output covers all pinned messages and exit codes`) | pass |
| FR-9 | Single v1 root JSON envelope with `command: "format"`, exact 8 data fields/order, human/diagnostics to stderr | `blood/packages/gdtools/format_command.blood` (`format_data_json`, `run_format_pipeline`), `blood/packages/gdtools/format_tests.blood` (`format json payload preserves field order and keeps diagnostics on stderr`, `format json no-files warning appears in envelope and diagnostics stay on stderr`) | pass |
| NFR-2 | Byte parity with pinned Python behavior (formatting, diffs, warnings, envelope, exit codes) | Runner goldens 3/3; 54/61 normalized CLI scenarios byte-identical; exact syntax-error expectation filtering (`format_lark_accepts`) and Rich diff tab expansion | pass |
| NFR-3 | Deterministic serial discovery, idempotent formatting, no cache/worker nondeterminism | `run_format_files` serial execution and `discover_gd_files_many_in` exact-path dedup; repeated default-mode runs are idempotent | pass |
| NFR-4 | Robust failure handling without panics on malformed input or I/O errors | `utf8_decode_error`, `io_error_warning`, `format_safety_error_message`, `format_one_file` write-error handling; tests for invalid UTF-8, syntax errors, directories, and write failures | pass |
| AC-4 | CLI and runner tests for registration/help/usage errors, conflict, jobs/cache config, project/cwd resolution, paths/excludes/dedup/order, bad paths, invalid UTF-8/write failures, skip warnings, mode side effects/counts, human messages, diffs, envelope/routing, exit 0/1/2 | 14 tests in `blood/packages/gdtools/format_tests.blood`; `blood test` 311/311 passed | pass |

## Evidence paths

- `blood/packages/gdtools/format_runner.blood` — serial runner, UTF-8/CRLF read normalization, Lark-style syntax error and safety exception formatting, `difflib.unified_diff`-compatible diff, per-file mode semantics.
- `blood/packages/gdtools/format_command.blood` — `format` option parsing, root `--json`/`-p`/`-v/-q` handling, config/project resolution, human output, v1 envelope payload.
- `blood/packages/gdtools/cli.blood` — root help and dispatch registration for `format`.
- `blood/packages/gdtools/format_tests.blood` — 14 CLI/runner/envelope tests.
- `compat/goldens/formatter/baseline.json` — captured runner goldens (`runner` section) used for 3/3 comparison.

## Deviations

- Approved divergence: execution is serial without persistent cache or worker side effects; `--jobs`/`-j`, `--no-cache`, `format.jobs`, and `format.cache` are accepted and validated but do not spawn workers or write cache files.
- Approved divergence: structured config errors are emitted cleanly without Python TOML parser detail.
- Approved divergence: no standalone `gdformat` binary and no new indent CLI/config surface.
- Human-mode `Usage:`/`Try` usage blocks, root help program name/command list, Python startup addon warnings, and Python's `.gd-tools/cache/format/cache.sqlite3` creation differ from the Python CLI; JSON envelopes, error codes/messages, data payloads, and runner observations match.

## Notes

- Runner golden comparison against `compat/goldens/formatter/baseline.json` (`runner`, 3 fixtures, `<TEMP_DIR>` normalized) passed 3/3: `check` (`files_checked=2`, `files_needing_format=1`, `files_skipped=1`), `diff` (exact unified diff in `data.diffs`), and `format` (`files_formatted=1`, `files_after` byte-identical), with the exact skip warning `Warning: Skipping <TEMP_DIR>/work/invalid_syntax.gd: Unexpected token Token('LPAR', '(') at line 3, column 6.\nExpected one of: \n\t* NAME\nPrevious tokens: [Token('FUNC', 'func')]\n\n` on stderr and exit 1. CLI stderr prepends/append human report lines after the identical warning prefix; the captured runner baseline records only the warning.
- Lark `UnexpectedToken.__str__` prints `accepts` (non-underscore terminals) rather than raw `expected`; `format_lark_accepts` filters `_NL`-style terminals so skip warnings match Python exactly.
- Rich `Syntax(..., "diff")` expands tab characters to three spaces in human diff display while `data.diffs` retains raw `+\tpass` bytes; `print_summary` lines carry no `[OK] ` prefix.
- `print_info("No .gd files found.")` calls `capture_warning`, so root JSON mode includes `"warnings": ["No .gd files found."]` while printing `No .gd files found.\n` to stderr.

## Primary verification (orchestrator)

- Command: `cd blood && blood check && blood lint && blood test`
- Exit: 0
- Result: `ok: check`; `blood lint` advisory lints only (no warnings); `ok listed=0 picked=311 executed=130 passed=311 failed=0 skipped=0 refused=0 cached=181`.
- Guard: `phase_guard.py --track 20261226-native-formatter --phase 3 --reported-commits 925086a,cff9622,ccb58f0,d746e2b,23a4434,1bcd80a` → `ok: true`, clean tree, no state/secret/outside-Touches violations, `squash_guard.can_squash: true`; squashed to `b9872ed`.
- Accepted deviations: approved serial/no-cache/no-worker execution, structured config errors, no standalone `gdformat` binary, no new indent CLI/config surface, and the recorded human-mode Python CLI cosmetic differences. Residual full-corpus formatter parity remains Phase 4 scope.
