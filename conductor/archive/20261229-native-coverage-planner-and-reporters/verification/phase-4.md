# Phase 4 Verification — Coverage Data Model & Six Report Formats

- Track: `20261229-native-coverage-planner-and-reporters`
- Phase: 4
- Date: 2026-12-29
- Branch: `feat/20261229-native-coverage-planner-and-reporters`
- Phase base: `47fc6ad`
- Head commit: `95b75bf`
- Result: verified

## Summary

Implemented the native coverage data model, JSON I/O, merging, summary/uncovered-target computation, and all six report renderers in Blood, porting upstream `gd-tools/src/gd_tools/coverage/{reporter,terminal_reporter,lcov_reporter,cobertura_reporter,html_reporter}.py` and the `--report-format` / `--format` option rules from `gd-tools/src/gd_tools/commands/coverage.py`. Covers `parse_coverage_payload`, `read_coverage_json`, `write_coverage_json`, `merge_coverage_data`, `compute_summary`, `compute_file_summaries`, omitted targets, `format_line_ranges`, `build_uncovered_summaries`, uncovered panels, GitHub Actions annotations, repeatable/comma-separated `--report-format` with deprecated `--format` alias and exact errors, `--html-open` gating, and `--min`/`--min-branch` threshold gating with report-before-threshold semantics. HTML/CSS/JS templates from upstream Jinja2 files are embedded verbatim (including Jinja whitespace blank lines) so rendered bytes match the pinned additive goldens without any Python runtime dependency.

Task commits:
- `96de9a7` `feat(gdtools): implement coverage data model, merging, and summaries` (P4.T1.1, P4.T1.2)
- `c9885de` `test(gdtools): cover coverage parsing, merging, summaries, and annotations` (P4.T1.3)
- `ff12928` `feat(gdtools): implement six report formats and threshold gating` (P4.T2.1-P4.T2.4)
- `95b75bf` `test(gdtools): cover report formats, option parsing, and threshold gating` (P4.T2.3, P4.T2.4)

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | `ok: check` |
| Static | `cd blood && blood lint` | 0 | Non-fatal `advice lint[...]` only; no warnings/errors in the four Phase 4 files |
| Unit | `cd blood && blood test` | 0 | `ok listed=0 picked=421 executed=196 passed=421 failed=0 skipped=0 refused=0 cached=225` (14 new Blood tests) |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Compatibility | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage` | 0 | `Ran 53 tests in 155.826s — OK (skipped=33)` |
| Full verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage` | 0 | All layers passed synchronously |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-4 / P4.T1.1 | `parse_coverage_payload`, `read_coverage_json`, `write_coverage_json`, `merge_coverage_data` with typed errors, version 1 validation, omitted targets, insertion-order hits, and first-seen `generated_at` | `blood/packages/gdtools/coverage_data.blood` (`CoverageData`, `FileCoverage`, `OmittedTarget`, `parse_coverage_payload`, `read_coverage_json`, `coverage_data_to_json`, `write_coverage_json`, `merge_coverage_data`, `cov_read_omitted`); `coverage_data_tests.blood` `"parse rejects duplicate and corrupt coverage payloads"`, `"read_coverage_json reports missing and invalid files"`, `"coverage data parses additive golden JSON and round-trips stably"`, `"merge_coverage_data sums hits, preserves order, and deduplicates omitted targets"` | pass |
| FR-4 / P4.T1.2 / NFR-5 | `compute_summary`, `compute_file_summaries`, omitted-target handling, `_format_line_ranges`, deterministic sorted paths/key order | `coverage_data.blood` (`compute_file_summary`, `compute_file_summaries`, `compute_summary`, `line_range_tokens`, `format_line_ranges`, `build_uncovered_summary`, `build_uncovered_summaries`, `render_uncovered_panels`, `cov_float_text`); `coverage_data_tests.blood` `"compute_summary and file summaries match additive golden report"`, `"line range tokens and uncovered summaries match upstream"`, `"uncovered panels and branch type labels match upstream"` | pass |
| P4.T1.3 | Unit tests for empty, duplicate, corrupt, and merged payloads | 7 tests in `blood/packages/gdtools/coverage_data_tests.blood`; `blood test` 421/421 passed | pass |
| FR-5 / P4.T2.1 / AC-5 | Six formats (`html`, `lcov`, `cobertura`, `text`, `json`, `github-actions`) byte-identical to upstream goldens, including HTML layout and GH annotations | `coverage_report.blood` (`generate_text_report`, `generate_lcov_report`, `generate_cobertura_report`, `generate_json_report`, `generate_html_report`, `html_index_report`, `html_file_report`, `build_html_line_views`, `generate_report`, `render_github_actions_annotations`); `coverage_report_tests.blood` `"text, lcov, cobertura, and json reports match additive goldens byte-for-byte"`, `"html report matches additive golden index and file pages byte-for-byte"`, `"generate_report writes exact golden bytes for every format"` comparing against `compat/goldens/coverage_additive/report_{text,lcov,cobertura,json,html,github_actions}.json` | pass |
| FR-5 / AC-2 / P4.T2.2 | Repeatable/comma-separated `--report-format`, deprecated `--format` alias, conflict/empty/unknown errors | `coverage_report.blood` (`supported_report_formats`, `parse_report_formats`, `resolve_report_formats`, `format_error_message`); `coverage_report_tests.blood` `"format parsing handles repeatable, comma separated, aliases and errors"` | pass |
| FR-5 / P4.T2.3 | Uncovered panels, GH Actions annotations, `--html-open` gated on interactive stdout | `coverage_data.blood` (`render_uncovered_panels`, `render_github_actions_annotations`, `escape_gh_message_data`, `escape_gh_property`); `coverage_report.blood` (`should_open_html`, `html_file_report` uncovered panel); `coverage_report_tests.blood` `"github actions annotations escape and sort deterministically"`, `"html open gating, threshold footer, and compact show match upstream"` | pass |
| FR-5 / AC-4 / P4.T2.4 | `--min`/`--min-branch` threshold footer and pass/fail return codes, report written before failure | `coverage_report.blood` (`generate_report`, `print_threshold_footer`, `show_threshold_error`, `show_coverage_summary`, `threshold_error_message`); `coverage_report_tests.blood` `"generate_report enforces thresholds after writing the report"`, `"html open gating, threshold footer, and compact show match upstream"` | pass |

## Evidence Paths

- `blood/packages/gdtools/coverage_data.blood` (P4.T1 data model, JSON I/O, merging, summaries, uncovered summaries, GH annotations)
- `blood/packages/gdtools/coverage_data_tests.blood` (7 Blood unit tests)
- `blood/packages/gdtools/coverage_report.blood` (P4.T2 six renderers, format parsing, threshold gating, footer, embedded HTML templates)
- `blood/packages/gdtools/coverage_report_tests.blood` (7 Blood unit tests)
- `compat/goldens/coverage_additive/report_*.json` and `merge_two_files.json` (pinned additive goldens, read-only)
- Full verification output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c1865c74001CexfjfLiyznYNl.out`

## Deviations

- All Phase 4 functions are declared `priv fn` (package-local in `namespace gdtools;`), following the Phase 3 precedent in `coverage_plan.blood`. They are callable from sibling files in the `gdtools` package, so Phase 5/6 wiring needs no visibility change; this avoids `unwired_export` lint warnings until the `coverage` CLI group is wired.
- HTML report templates are embedded as Blood string builders emitting the exact Jinja2-rendered bytes (including `{% for %}`/`{% if %}` indentation-only blank lines), rather than reading Python `.html` template files at runtime; this keeps the native binary self-contained.
- CLI `coverage` group wiring (`cli.blood`, `coverage_command.blood`, runtime collection) belongs to Phases 5/6, so the compat report vectors gated on `native_capability: "coverage_report"` skip native comparison in this phase; byte-exact parity is asserted directly by Blood unit tests against the pinned additive report goldens.

## Notes

- `compute_file_summary` always records every plan point (including zero-hit lines) so `total_lines`, LCOV `DA:`/`LF:`, and Cobertura `lines-valid` match upstream.
- `generate_report` writes the formatted report to disk before raising `CoverageThresholdError`, matching upstream behavior; `github-actions` uses `annotate_min_percent` or `round(min_threshold * 100)` and emits `::error`/`::warning` lines with upstream percent/newline escaping.
- `read_html_source_lines` tolerates missing source files (returning `[]`), matching upstream `_read_source_lines` catching `OSError`; HTML source root is passed explicitly by tests so golden source files can be supplied from a temp dir.
- All commands ran synchronously in the foreground; no permission denials or blockers occurred.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage`
- Exit: 0 (`ok: check`; lint exit 0 with advice only; `ok listed=0 picked=421 executed=196 passed=421 failed=0 skipped=0 refused=0 cached=225`; `ok: built gdtools.main -> .blood/bin/gdtools`; `Ran 53 tests in 155.826s — OK (skipped=33)`)
