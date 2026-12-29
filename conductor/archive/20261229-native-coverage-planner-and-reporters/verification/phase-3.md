# Phase 3 Verification — Static Coverage Plan Generator & Instrument Cache

- Track: `20261229-native-coverage-planner-and-reporters`
- Phase: 3
- Date: 2026-12-29
- Branch: `feat/20261229-native-coverage-planner-and-reporters`
- Phase base: `901788f`
- Head commit: `9e0537c`
- Result: verified

## Summary

Implemented the native `PLAN_VERSION = 10` static coverage plan generator and `INSTRUMENT_CACHE_VERSION = 1` instrument-source cache in Blood, porting upstream `gd-tools/src/gd_tools/coverage/plan_generator.py` onto the Blood GDScript CST. The implementation covers compact ordered plan JSON serialization, payload/schema validation, `# gd-tools: no cover` annotations, illegal/continuation lines, statement/branch/ternary/assert/boolean-operator anchors, `tracked`/`syntax_skip`/`empty_skip`/`skipped` states, fail-open `plan.meta.json` content-hash caching, `plan.instrumented.json` source injection caching, and threshold-gated parallel parsing. Nine Blood unit tests verify byte-for-byte parity with the pinned fixture goldens plus cache invalidation, malformed sources, annotations, excludes, and empty projects.

Task commits:
- `134c4ad` `feat(gdtools): port static coverage plan generator and instrument cache` (P3.T1, P3.T2, P3.T3 implementation; includes minimal out-of-Touches `config_handlers.blood` fix needed for verification)
- `9e0537c` `test(gdtools): cover coverage planner parity, caches, and edge cases` (P3.T3.2 unit tests)

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | `ok: check` |
| Static | `cd blood && blood lint` | 0 | Non-fatal `advice lint[...]` only; no warnings/errors |
| Unit | `cd blood && blood test` | 0 | `ok listed=0 picked=407 executed=182 passed=407 failed=0 skipped=0 refused=0 cached=225` (9 new coverage planner tests) |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Compatibility | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage` | 0 | `Ran 53 tests in 121.761s — OK (skipped=33)` |
| Full verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage` | 0 | All layers passed synchronously |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-2 / P3.T1.1 | `generate_plan`, `write_plan_json`, `read_plan_json`, `parse_plan_payload` with `PLAN_VERSION = 10` and `INSTRUMENT_CACHE_VERSION = 1` | `blood/packages/gdtools/coverage_plan.blood` constants and functions; `coverage_plan_tests.blood` `"planner validates jobs and plan payload versions"`, `"instrument cache hits, rebuilds, and fails open"` | pass |
| FR-2 / P3.T1.2 / NFR-1 | Fail-open content-hash instrument caches with `(mtime_ns, size)` fast hits and source `sha256` fallback | `plan.meta.json` sidecar (`generate_plan_cached`, `plan_read_meta`, `plan_rebuild_cached`) and `plan.instrumented.json` (`prepare_instrumented_cache`, `instrumented_cache_miss_reason`, `plan_emit_warnings_failopen`); tests `"versioned cached planning reuses unchanged files and invalidates on change"`, `"instrument cache hits, rebuilds, and fails open"` | pass |
| AC-1 / P3.T1.3 | Plans byte-identical to upstream for all pinned fixtures | `coverage_plan_tests.blood` `"planner matches all eight pinned fixture plans byte-for-byte"` compares `plan_to_json(generate_plan(...))` against `compat/goldens/coverage/plans/<name>.json` for `simple`, `branches`, `loops`, `match_stmt`, `nested`, `edge_cases`, `edge_cases_advanced`, `ternary_anchors`; `"planner emits empty plans for empty and declaration-only projects"` and `"planner skips malformed sources with syntax_skip warning"` cover the remaining 4 pinned plan goldens; `baseline.json` untouched | pass |
| FR-2 / P3.T2.1-P3.T2.2 | Statement/branch/ternary/boolean-operator anchors, class-member handling, `# gd-tools: no cover` line/`start`/`end`, continuation lines, illegal-line detection | `coverage_plan.blood` `plan_visit_order`, `visit_cst`, `visitor_handle_node`, `find_excluded_lines`, `collect_continuation_lines`, `cst_illegal_lines`; guarded by 8 fixture goldens and `"no cover annotations exclude function bodies, blocks, and lines"` | pass |
| FR-2 / P3.T2.3 / NFR-5 | `tracked`, `syntax_skip`, `empty_skip`, `skipped` states with deterministic path/key order | `plan_parse_file`, `generate_plan`, `plan_to_json` (exact compact upstream key order); covered by empty, declaration-only, and malformed fixture tests | pass |
| FR-2 / NFR-6 / P3.T3.1 | Threshold-gated parallel planning: `>=4` files and `>=32 KiB`, `min(8, cpu_count or 1)` workers | `DEFAULT_JOBS = 8`, `PROCESS_POOL_MIN_FILES = 4`, `PROCESS_POOL_MIN_TOTAL_BYTES = 32768`, `plan_should_use_process_pool`, `plan_parse_files_in_order` via `std.tasks.for_n_bounded`; `"planner parallel threshold matches upstream constants and chunking"` | pass |
| P3.T3.2 | Blood unit tests for cache invalidation, malformed sources, empty projects | 9 tests in `blood/packages/gdtools/coverage_plan_tests.blood`; `blood test` 407/407 passed | pass |

## Evidence Paths

- `blood/packages/gdtools/coverage_plan.blood` (3402 lines: planner, annotations, CST visitor, caches, instrumentation)
- `blood/packages/gdtools/coverage_plan_tests.blood` (222 lines: 9 Blood tests)
- `blood/packages/gdtools/config_handlers.blood` (out-of-Touches minimal compatibility fix, see Deviations)
- `compat/goldens/coverage/plans/*.json` (13 pinned goldens, read-only)
- Full verification output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c155bb84001naSZw7SRKUktdg.out`

## Deviations

- `blood/packages/gdtools/config_handlers.blood` (outside Touches): 4-line routing fix in `InvalidConfig` of `config_validate_handler` — for non-JSON output (`json_output == false`), schema error text now goes to stdout (matching upstream `click.echo("Schema Errors:")` and the pinned `config_validate_invalid_format` / `config_validate_invalid_min_percent` goldens), while `--output json` continues to emit it on stderr so `config_handler_tests.blood` remains green. This fixes a pre-existing Phase 2 native mismatch that made the Phase 3 verification command fail.
- `blood/packages/gdtools/package.blood` declares no `.Ffi` capability, so `std.os.cpu_count()` cannot be wired in `gdtools`; `default_jobs()` returns constant `DEFAULT_JOBS = 8` (the upstream `min(8, cpu_count or 1)` cap), matching the existing `format_runner.blood` approach.
- Upstream parses files in a Python `ProcessPoolExecutor`; Blood's `std.sys.Process` exposes only blocking `run(cmd)`. Threshold-gated parallel parsing uses bounded scoped tasks (`std.tasks.for_n_bounded`) with `worker_count = min(jobs, len(gd_files))` and upstream chunking/thresholds.
- Planner functions are `priv fn` and not yet wired into `gdtools.main`: CLI/runtime coverage execution is a later phase (Phase 4+). Consequently the additive compatibility harness skips `mode="planner"` vectors on native (`native_capability=none`); planner parity is proven directly by Blood unit tests reading the pinned goldens.
- File discovery preserves `discover_gd_files` order (deterministic `std.sys.Fs.list` order) instead of sorting paths, matching Python `os.walk` order in `compat/goldens/coverage_additive/planner_basic_gdscript.json` (`player.gd` before `no_cover.gd`).

## Notes

- The Blood CST visitor reproduces Lark `Visitor.visit` (`iter_subtrees`) point order via `plan_visit_order`, normalizing Blood's `Suite`/`SimpleStmt`, function-local `VarDecl`, and control-flow-header expression levels; this was required for byte-for-byte parity on all 8 fixture goldens.
- Annotation semantics match upstream: only a `# gd-tools: no cover` / `start` on the same line as a `func` definition excludes the whole function body; `start`/`end` blocks, nested/stray/unterminated warnings, and continuation lines follow upstream `find_excluded_lines`.
- All commands ran synchronously in the foreground; no permission denials or blockers occurred.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -k coverage`
- Exit: 0 (`ok: check`; lint exit 0; `ok listed=0 picked=407 executed=182 passed=407 failed=0 skipped=0 refused=0 cached=225`; `ok: built gdtools.main -> .blood/bin/gdtools`; `Ran 53 tests in 121.761s — OK (skipped=33)`)
