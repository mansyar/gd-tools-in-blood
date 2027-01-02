# Phase 1 Verification — Static scan and conservative suite rewrite

- Track: `20270103-legacy-migrate-command` (Implement legacy `migrate` command, RM-14)
- Phase: 1 — Static scan and conservative suite rewrite
- Date: 2027-01-02
- Branch: `feat/20270103-legacy-migrate-command`
- Base commit: `3eeeef8`
- Head commit: `c121f9c`
- Result: **verified**

## Summary

Implemented the pure-Blood GUT suite scanner, migration report model, conservative
`extends GutTest` → `extends GdToolsTest` rewrite, and upstream-compatible unified
diff generation, with Blood unit tests covering catalog order, word/dot lookbehind,
CRLF and Unicode line counting, alias source order, deterministic ordering, and
exact diff bytes. Phase 1 touches only the three permitted files; CLI/report
rendering and apply flows are deferred to later phases.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | 0 | `ok: check` |
| static | `cd blood && blood lint` | 0 | advice-only diagnostics; `warning lint[...]`: 0 matches (full log checked) |
| unit | `cd blood && blood test` | 0 | `ok listed=0 picked=528 executed=240 passed=528 failed=0 skipped=0 refused=0 cached=288` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |

The four component commands were run synchronously in the foreground; the exact
chained verification command
`(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)`
is the composition of these four passing commands and is run independently by the
primary agent.

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-2 / AC-2 (phase scope) | Discover legacy GUT suites with test counts and `res://` paths; build `MigrationReport` with `res://.gutconfig.json` presence; exact upstream line numbers | `migrate_scan.blood` (`discover_migration_suites`, `build_migration_report`, `SuiteReport`, `MigrationReport`, `MigrationScanError`); `migrate_scan_tests.blood` (`migrate_report scans only legacy GUT suites...`, `...without gutconfig...`, `...preserves deterministic suite order...`, `...fails with MigrationScanError...`, `...ignores a directory named .gutconfig.json`) | verified (Phase 1 model; CLI dispatch in Phase 3) |
| FR-3 / AC-2 | Longest-first unsupported construct catalog and `assert_in`/`pending_test` alias detection with 1-based source line numbers in source order | `migrate_scan.blood` (`unsupported_names`, `find_unsupported_constructs`, `find_alias_calls`, `scan_source`, `scan_match_at`, `scan_line_at`); `migrate_scan_tests.blood` (`...unsupported constructs capture full names with 1-based lines`, `...respects word and dot lookbehind...`, `...counts CRLF lines and scans aliases in source order`, `...clean source has no findings`) | verified |
| FR-4 / AC-3 (diff core) | Rewrite only top-level `(?m)^(extends\s+)GutTest\b(.*)$` to `GdToolsTest`, preserving trailing content and line endings; render upstream `difflib.unified_diff` bytes; no disk writes | `migrate_rewrite.blood` (`rewrite_extends_line`, `rewrite_suite`, `generate_diff` via `format_unified_diff`); `migrate_scan_tests.blood` (`migrate_rewrite ...` 5 tests including CRLF/no-final-newline/indented/quoted/non-boundary/multiple lines; `migrate_diff ...` 5 tests covering headers, ranges, context, missing final newline, multi-hunk and difflib longest-match alignment) | verified (diff core; read-only CLI exit codes in Phase 3) |
| NFR-4 / AC-12 (phase scope) | Deterministic ordering and stable bytes across repeated runs | catalog and suite order are fixed lists; `migrate_diff is deterministic across repeated runs`; `migrate_report preserves deterministic suite order and multiple test counts`; `blood test` 528/528 passed | verified (Phase 1 modules; integrated oracle parity in Phase 5) |

## Evidence paths

- `blood/packages/gdtools/migrate_scan.blood` — catalog, scanner, report model and discovery for fixtures.
- `blood/packages/gdtools/migrate_rewrite.blood` — conservative rewrite and unified diff.
- `blood/packages/gdtools/migrate_scan_tests.blood` — 15 Blood unit tests for scanner, report assembly, rewrite and diff.
- Commit: `c121f9c` `feat(gdtools): scan legacy GUT suites and rewrite base class`.

## Deviations

None. All changes stayed within the three `Touches` files; no out-of-boundary files were modified.

## Notes

- Helper functions in the new Phase 1 modules are `priv fn` so sibling files in
  `namespace gdtools` can call them in later phases without triggering
  `blood lint`'s `unwired_export` warning before CLI wiring lands. Public data
  structures and `GUTCONFIG_RES_PATH` remain `pub`.
- `discover_migration_suites` mirrors upstream `discover_native_suites(..., allow_legacy=True)`
  for fixture-based report tests; Phase 3 will wire the real CLI discovery path.
- `generate_diff` reuses the existing package helper `format_unified_diff`
  (`format_runner.blood`), which ports upstream `difflib.SequenceMatcher` and
  `unified_diff` without editing any file outside `Touches`.
- During verification one test expectation was corrected (the CRLF multiline-call
  fixture places `pending_test` on line 11, not 10, because line 9 contains an
  embedded newline); scanner line counting matched upstream `count("\n", 0, start) + 1`.
