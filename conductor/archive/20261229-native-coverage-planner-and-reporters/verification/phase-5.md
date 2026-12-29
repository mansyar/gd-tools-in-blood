# Phase 5 Verification — Test & Check Stage Runtime Coverage Collection

- Track: `20261229-native-coverage-planner-and-reporters`
- Phase: 5 (rework)
- Date: 2026-12-29
- Branch: `feat/20261229-native-coverage-planner-and-reporters`
- Phase base: `1da9634`
- Head commit: `2f73c6e`
- Result: verified

## Summary

Implemented runtime coverage collection through the pinned Godot coverage addon for `test --coverage` and `check --coverage`:

- **P5.T1**: `test_prepare_coverage` generates `plan.json` and warms the instrumented cache before suite dispatch; `NativeRunContext.coverage`, `native_suite_env`, `native_suite_manifest`, and `native_batch_prepare_files` propagate `GD_TOOLS_COVERAGE_PLAN`, `GD_TOOLS_COVERAGE_OUTPUT`, and `GD_TOOLS_NATIVE_COVERAGE=1` into isolated and batched workers, with per-suite and batch coverage shard paths on `NativeCoverage`. `test_setup` enforces `check_coverage_addon_gate` refusal wording using effective coverage settings.
- **P5.T2**: `native_merge_coverage_shards` merges per-suite `suite-XXXX.coverage.json` shards into run `coverage.json`, deduplicates omissions, and attaches `<coverage>` engine diagnostics on merge failure; `native_publish_artifact_index` receives realized coverage files and omitted targets; `native_result_payload_json` receives `executed.coverage_data_path`; `test_coverage_lines`/`test_coverage_report` render inline summary, threshold footer, `--show-uncovered` panels, report output, and threshold exit code 1 with upstream precedence (infrastructure > test failure > coverage threshold).
- **P5.T3**: `run_check_command` reuses `run_test_pipeline` with `no_exit_code`, mapping test-stage results onto upstream check statuses/exit codes; Blood unit tests cover env propagation, manifests, addon-gate refusal wording, uncovered panels, and threshold failure.

All Blood static, lint, unit, build, baseline comparator, additive comparator, and live Godot 4.8 layers pass; the exact primary verification command exits 0.

### Phase 5 rework (P5.R1)

The initial Phase 5 verification (`c6b9388`) was blocked solely by two stale Phase 1 deferred-option sentinel vectors in the pinned additive compat suite: `cli_rm9a_deferred_coverage` (`["--json", "test", "--coverage"]`) pinned `No such option '--coverage'`, contradicting the RM-10 `test --coverage` capability delivered in Phase 5, and `cli_rm9a_deferred_changed` (`["--json", "test", "--changed"]`) pinned `No such option '--changed'`, contradicting `--changed` option parsing delivered in Phase 2 (`blood/packages/gdtools/test_options.blood`).

The rework removed only those two `_deferred_spec` entries from `_additive_specs()` in `compat/tests/test_test_runner_additive_vectors.py`, kept `cli_rm9a_deferred_watch` (RM-11 out of scope) and all other specs/tests intact, updated the deferred-count assertion in `test_deferred_unknown_option_contract` from `3` to `1`, and regenerated `compat/fixtures/test_runner/additive_specs.json` and `compat/fixtures/test_runner/additive_vectors.json` from the pinned Python oracle (`compat/.venv/bin/python compat/tests/test_test_runner_additive_vectors.py` → `wrote 70 additive specs and 70 additive vectors`). No `blood/`, `gd-tools/`, `compat/src/gdtools_oracle/`, `compat/corpus/`, or `compat/goldens/` file was modified.

Task commits:
- `1753111` `feat(gdtools): propagate coverage plan and env through native test workers` (P5.T1.1)
- `edfeb03` `feat(gdtools): collect, merge, and gate runtime coverage in test and check` (P5.T1.1, P5.T1.2, P5.T2.1–P5.T2.3, P5.T3.1)
- `f987d8a` `test(gdtools): cover coverage env, addon gate, and threshold failures` (P5.T3.2)
- `2f73c6e` `fix(compat): retire obsolete deferred --coverage and --changed vectors` (P5.R1)

## Primary verification

Exact command:

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests
```

Exit code: `0`

Summary: every chained layer passed — `blood check` (`ok: check`), `blood lint` (non-fatal `advice lint[...]` only), `blood test` (`picked=425 passed=425 failed=0`), build (`ok: built gdtools.main -> .blood/bin/gdtools`), `compare-native-test-runner` (`checked: 19, mismatches: [], status: ok`), `GDTOOLS_NATIVE_COMPARE=1 unittest discover -s compat/tests` (`Ran 205 tests in 485.211s — OK (skipped=50)`), and the final live Godot 4.8 `GODOT_BIN=... unittest discover -s compat/tests` (`Ran 205 tests in 592.878s — OK (skipped=1)`).

Additional checks: `compat/.venv/bin/python -m gdtools_oracle manifest --check` → `status: ok` (`total: 487`); `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` → `0`.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | `ok: check` |
| Static | `cd blood && blood lint` | 0 | Non-fatal `advice lint[...]` only; no warnings/errors |
| Unit | `cd blood && blood test` | 0 | `ok listed=0 picked=425 executed=199 passed=425 failed=0 skipped=0 refused=0 cached=226` |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Contract (baseline) | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 19, "mismatches": [], "status": "ok"}` |
| Contract (additive) | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 205 tests in 485.211s — OK (skipped=50)`; 70 additive vectors green, 0 mismatches |
| Live Godot 4.8 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 205 tests in 592.878s — OK (skipped=1)`; live `test --coverage` with pinned addon passes |
| Manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, `total: 487` |
| Upstream cleanliness | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` | 0 | No upstream or oracle source drift |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-3 / P5.T1.1 | Generate instrumented plan before dispatch and set `GD_TOOLS_COVERAGE_PLAN`, `GD_TOOLS_COVERAGE_OUTPUT`, `GD_TOOLS_NATIVE_COVERAGE` in isolated and batched workers | `test_command.blood` (`test_prepare_coverage`, `test_execute`), `test_orchestrator.blood` (`NativeRunContext.coverage`, `native_run_context_with_coverage`, `native_suite_env`, `native_suite_manifest`, `native_batch_prepare_files`); `test_orchestrator_tests.blood` `"coverage plan and output env reach isolated and batched workers"`, `"isolated and batched manifests carry per-suite coverage shard paths"`; live Godot 4.8 unittest layer | pass |
| FR-3 / P5.T1.2 / AC-3 | Enforce `check_coverage_addon_gate` refusal wording when coverage addon missing | `test_command.blood` (`test_setup` using `resolve_effective_coverage(config, options).enabled` and `coverage_addon_gate_refusal`), `test_command_tests.blood` `"coverage addon gate emits upstream refusal wording"` | pass |
| FR-3 / P5.T2.1 / AC-3 | Read per-suite `suite-XXXX.coverage.json` events and merge into run `coverage.json` | `test_orchestrator.blood` (`native_coverage_shard_path`, `native_batch_coverage_path`, `native_split_batch_coverage`, `native_merge_coverage_shards`, `native_merge_outcomes`); live Godot 4.8 unittest layer | pass |
| FR-3 / P5.T2.2 / AC-3 | Expose `coverage_data_path` on JSON payloads and include realized coverage files in artifact index | `test_command.blood` (`native_result_payload_json` passed `executed.clone().coverage_data_path`), `test_orchestrator.blood` (`coverage_data_path: merged_coverage_path.clone()`, `unique_omissions` to `native_publish_artifact_index`), `test_io.blood` (`native_suite_paths` includes `"coverage"`); live Godot 4.8 unittest layer | pass |
| FR-3 / P5.T2.3 / AC-4 | Print `--show-uncovered` panels and apply `--min`/`--min-branch` threshold footer and exit code | `test_command.blood` (`test_coverage_lines`, `test_coverage_report`), `test_command_tests.blood` `"coverage threshold footer, uncovered panels and gate failure"`; live Godot 4.8 unittest layer | pass |
| FR-3 / FR-9 / P5.T3.1 / AC-4 | Reuse test-stage collection in `check --coverage` with upstream failure semantics | `test_command.blood` (`run_check_command`, `check_result_envelope`, `check_help_text`), `cli.blood` (`check` dispatch) | pass |
| NFR-2 / AC-11 | Full configured verification passes with all layers green | Exact primary verification command exits 0 across Blood check/lint/test/build, baseline comparator, additive comparator (70 vectors), and live Godot 4.8; `manifest --check` and upstream cleanliness pass | pass |
| P5.R1 | Retire obsolete deferred-option sentinel vectors and regenerate pinned additive fixtures | `compat/tests/test_test_runner_additive_vectors.py`, `compat/fixtures/test_runner/additive_specs.json`, `compat/fixtures/test_runner/additive_vectors.json`; `cli_rm9a_deferred_watch` retained; additive comparator passes 70/70 | pass |

## Evidence Paths

- `blood/packages/gdtools/test_command.blood` (plan preparation, coverage report/threshold gate, `check --coverage`, deferred-option baseline accommodation)
- `blood/packages/gdtools/test_command_tests.blood` (addon gate and threshold/uncovered unit tests)
- `blood/packages/gdtools/test_orchestrator.blood` (coverage env/manifest propagation, isolated and batched shards, shard merging, omissions, `coverage_data_path`)
- `blood/packages/gdtools/test_orchestrator_tests.blood` (env and shard-path unit tests)
- `blood/packages/gdtools/cli.blood` (`check` dispatch)
- `compat/tests/test_test_runner_additive_vectors.py`, `compat/fixtures/test_runner/additive_specs.json`, `compat/fixtures/test_runner/additive_vectors.json` (P5.R1 rework)
- `.conductor/evidence/phase-1-rm9b-red-comparator.json` (machine-readable additive comparator result: `additive_checked: 70`, `additive_mismatch_count: 0`, `additive_red_ids: []`)
- Full primary verification output (rework, exit 0): `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c1e209f7001QYJv6LewCa5YkN.out`
- Full primary verification output (pre-rework, exit 1 on stale vectors): `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c1bc3b800019jJF63GkLWvxA7.out`
- Full live Godot 4.8 unittest output (pre-rework): `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c1c52055001Nvjyqfctq9w5zv.out`

## Deviations

- `blood/packages/gdtools/cli.blood` (outside Phase 5 Touches): added the smallest `check` dispatch (`if cmd == "check" { return run_check_command(...) }`) required by P5.T3.1 `check --coverage`; full `check` command group belongs to a later phase.
- `blood/packages/gdtools/test_command.blood` `test_deferred_option_rejection`: rejects `--base` and `--watch` (without `--shard`) with the exact pinned baseline `NoSuchOption` wording required by `compat/goldens/test_runner/baseline.json`, while routing `--shard --watch` to declarative validation for additive parity.
- P5.R1: `compat/tests/test_test_runner_additive_vectors.py` `test_deferred_unknown_option_contract` expected deferred-vector count changed from `3` to `1` to match the single still-valid deferred sentinel (`cli_rm9a_deferred_watch`); the other two deferred sentinels were retired because `--coverage` (Phase 5) and `--changed` (Phase 2) are supported options.

## Notes

- Upstream precedence is preserved: infrastructure error > test failure > coverage threshold error; human/JSON test output, JUnit XML, random seed, and fail-fast warning are rendered before threshold gating, and the coverage report is written before the threshold error is raised.
- `test_setup` and `test_execute` now activate coverage from either CLI `--coverage` or `[coverage].enabled`, matching `resolve_effective_coverage`.
- Task-level changes are committed in `1753111`, `edfeb03`, `f987d8a`, and rework `2f73c6e`; this evidence file is committed separately.
