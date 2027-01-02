# Phase 2 Verification — `.gutconfig.json` classification and ANSI migration report

- Track: `20270103-legacy-migrate-command` (Implement legacy `migrate` command, RM-14)
- Phase: 2 — `.gutconfig.json` inventory classification, `gd-tools.toml` update plan, and Rich-compatible ANSI report
- Date: 2027-01-02
- Branch: `feat/20270103-legacy-migrate-command`
- Base commit: `158b0a7`
- Head commit: `ff49a39`
- Result: **verified**

## Summary

Implemented the ordered eight-entry `.gutconfig.json` inventory and classification
buckets (`mapped`, `noop`, `dropped`, `unknown`), pure `gd-tools.toml` update
planning that never clobbers existing `[test]` values, and a Rich-compatible
width-100 ANSI migration report renderer with byte-exact upstream output. Seven
new Blood unit tests pin the inventory order/notes, classification order,
directory normalization, skipped/untouched key handling, and exact ANSI report
bytes (including proposed-diff filtering and long-line wrapping). All four
permitted checks passed synchronously in the foreground; the primary agent runs
the exact chained verification command independently.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | 0 | `ok: check` |
| static | `cd blood && blood lint` | 0 | advice-only workspace diagnostics (`warning lint[...]`: 0 matches) |
| unit | `cd blood && blood test` | 0 | `ok listed=0 picked=536 executed=245 passed=536 failed=0 skipped=0 refused=0 cached=291` (13 targeted `migrate_gutconfig`/`migrate_translate`/`migrate_report` tests passed) |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |

The four component commands were run separately in the foreground; their
composition is the exact verification command
`(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)`
run by the primary agent.

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-5 / AC-4 | Ordered `.gutconfig.json` inventory (`dirs`, `prefix`, `suffix`, `junit_xml_file`, `include_subdirs`, `should_exit`, `pre_run_script`, `post_run_script`) with exact handling, targets, and notes; `ConfigTranslation` in JSON order with unknown keys last | `migrate_gutconfig.blood` (`GutconfigOption`, `ConfigTranslation`, `gutconfig_options`, `gutconfig_option_for`, `gutconfig_object_keys`, `translate_gutconfig`); `migrate_config_tests.blood` (`migrate_gutconfig inventory preserves upstream order handling targets and notes`, `migrate_gutconfig classifies keys in JSON order with unknown keys last`) | verified (Phase 2 model; CLI wiring in Phase 3) |
| FR-6 / AC-5 | `build_config_update` translates `dirs` → `test.test_dirs` (`res://` prefix and trailing `/` stripped), `prefix`/`suffix`, `junit_xml_file` → `--junit-xml`; never clobbers existing `[test]` keys; reports `skipped`, `untouched_keys`, and malformed `dirs` | `migrate_translate.blood` (`ConfigUpdate`, `normalize_gut_dir`, `build_config_update`, `existing_section_entries`, `toml_entries_have`, `gutconfig_json_to_toml`, `gutconfig_json_python_str`); `migrate_config_tests.blood` (`migrate_translate normalizes GUT directory values`, `... preserves existing gd-tools.toml values and reports skipped`, `... produces normalized test_dirs ...`, `... leaves malformed dirs untouched`) | verified (Phase 2 planning; apply in Phase 3) |
| FR-7 / AC-6 | `render_migration_report` returns ANSI-colored string matching upstream bytes: cyan `"Migration Report"` / `"Proposed rewrites (--apply):"`, green `[OK]`, red `[FAIL]`, width-100 Rich word/fold wrapping, blank lines, singular/plural summary, `_DOC_POINTER`, config classification lines, proposed diffs only for clean suites | `migrate_report.blood` (`MIGRATE_REPORT_WIDTH`, `MIGRATE_ANSI_*`, `GUT_MIGRATION_DOC_POINTER`, `rich_strip_markup`, `rich_wrap_line`, `rich_print_plain`, `rich_print_styled`, `render_migration_suite`, `render_migration_config`, `render_migration_report`); `migrate_config_tests.blood` (`migrate_report renders exact upstream ANSI report with config and proposed diff`, `migrate_report renders empty suites singular summary and width-100 wrapping`) | verified (exact oracle bytes; CLI printing in Phase 3) |
| AC-13 / NFR-4 | Deterministic ordering and stable bytes across repeated calls | `render_migration_report` uses ordered lists, stable inventory order, and deterministic Rich wrap helpers; test asserts `deterministic repeat` equals the exact oracle report; `blood test` 536/536 passed | verified (Phase 2 modules; full CLI oracle in Phase 4/5) |

## Evidence paths

- `blood/packages/gdtools/migrate_gutconfig.blood` — ordered inventory and `ConfigTranslation` classification.
- `blood/packages/gdtools/migrate_translate.blood` — `ConfigUpdate` planning and JSON/TOML value conversion.
- `blood/packages/gdtools/migrate_report.blood` — Rich-compatible ANSI report renderer (width 100, markup stripping, word wrap, styled lines).
- `blood/packages/gdtools/migrate_config_tests.blood` — 7 Blood unit tests with exact oracle expectations.
- `.conductor/evidence/phase2_oracle_probe.py` — pinned Python oracle probe used to capture exact expected report/translation bytes.
- Task commits:
  - `590940e` `feat(gdtools): add .gutconfig.json inventory and classification` (P2.T1)
  - `9fc6800` `feat(gdtools): plan gd-tools.toml updates preserving existing values` (P2.T2)
  - `57466bb` `feat(gdtools): render ANSI migration report with upstream byte parity` (P2.T3)
  - `ff49a39` `test(gdtools): cover gutconfig inventory translation and ANSI report` (P2.T4)

## Deviations

None. All changes stayed within the four `Touches` files; the evidence file and
oracle probe are permitted evidence artifacts outside code/tests.

## Notes

- Helper functions in the new Phase 2 modules are `priv fn` free functions in
  `namespace gdtools` so sibling files (including Phase 3 CLI wiring) can call
  them without triggering `blood lint`'s `unwired_export` warning while the CLI
  entry point is not yet wired. Public structs and report/style constants remain `pub`.
- `ConfigUpdate.test_values` is `Vec<toml.Entry>` and `existing` is
  `toml.Value`, preserving TOML document order so Phase 3 can merge `[test]`
  entries and serialize without clobbering existing keys.
- `render_migration_report` reproduces the inner `Console(file=buf,
  force_terminal=True, width=100, highlighter=NullHighlighter())` ANSI bytes.
  Upstream `_render_config` emits `[translate]`/`[no-op]`/`[drop]`/`[unknown]`
  Rich markup tags, which Rich strips before wrapping; `rich_strip_markup`
  reproduces that behavior. Phase 3 prints the returned string through
  `output.console.print(...)` so piped mode strips ANSI while keeping inner
  width-100 wrapping.
- `blood test` first exposed a mismatch where raw markup tags appeared in the
  config section; fixed by adding Rich markup stripping before wrapping, then
  all 536 tests passed. `blood lint` initially failed with 9 `unwired_export`
  warnings from the new `pub fn` helpers; converting them to `priv fn` restored
  exit 0.
- Evidence file left uncommitted for the primary agent's state commit; head
  commit `ff49a39` is the last Phase 2 code/test commit.
