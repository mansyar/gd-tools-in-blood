# Phase 4 Verification: Run Identity, Artifact Index & Output Publication

- Track: `20261228-test-runner-selection-ordering-artifacts`
- Phase: 4
- Date: 2026-12-28
- Branch: `feat/20261228-test-runner-selection-ordering-artifacts`
- Base commit: `b9cdf67`
- Head commit: `a10b995` (P4.T1/P4.T2/P4.T3 `ba41cb4`, deferred-spec retirement `c8c1c7b`, live integration assertion `df0a6ab`, user-approved stale baseline retirement `ee53f9c`, deferred baseline count alignment `a10b995`; evidence recorded here)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `ok: check`; advice-only lint (zero warnings); `ok listed=0 picked=371 executed=155 passed=371 failed=0 skipped=0 refused=0 cached=216`; `ok: built gdtools.main -> .blood/bin/gdtools`; both `compare-native-test-runner` runs `checked: 19`, `mismatches: []`, `status: ok`; full live Godot unittest `159` tests, `OK (skipped=1)` |
| Lint log capture | `cd blood && blood check && blood lint > .conductor/evidence/phase-4-lint.log 2>&1 && blood test` | 0 | `ok: check`, lint exit `0` (advice-only), `ok listed=0 picked=371 executed=155 passed=371 failed=0 skipped=0 refused=0 cached=216` |
| Pinned baseline regeneration | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `status: ok`, `written: 1` — only `compat/goldens/test_runner/baseline.json` changed; pinned baseline vector count drops `20 → 19` (`cli_test_flag_shard_unknown` removed) |
| Oracle integrity | `compat/.venv/bin/python -m gdtools_oracle manifest --check` and `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `manifest --check` `status: ok` (`gd-tools: 107`, `total: 487`); `verify` `checked: 482`, `mismatches: []`, `status: ok` |
| Additive fixture regeneration | `compat/.venv/bin/python compat/tests/test_test_runner_additive_vectors.py` | 0 | `wrote 72 additive specs and 72 additive vectors` (retired 4 `cli_rm9a_deferred_*` specs) |
| Deferred-baseline count alignment | `compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_test_runner_additive_vectors.py' -k test_deferred_unknown_option_contract -v` | 0 | Updated `baseline_deferred` count `3 → 2` after `--shard` retirement; `Ran 1 test ... OK` |
| Live Godot artifact probe | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 blood/.blood/bin/gdtools --json -p .conductor/evidence/live-godot-probe/project test --random-order --seed 42` | 0 | `Run artifacts: .../.gd-tools/artifacts/bfaa217bcd4f4cc7a0feba9776ba0979/artifacts.json`, `Random order: seed 42 (replay with --seed 42)`, 15/15 passed, JSON `artifact_index_path` matches, JUnit carries `artifact_index` property; run dir holds `.gdtools-run` (0 bytes), `artifacts.json`, `preflight/`, `native/`; index has sorted keys, `protocol_version: 4`, `seed: 42`, raw 3-key `preflight`, realized `suites` entries |
| Live Godot retention probe | `GODOT_BIN=... blood/.blood/bin/gdtools --json -p .conductor/evidence/live-godot-probe/project test --shard 2/4` | 0 | New run `4ce6ea903a02926f15d8f08dc5421289` pruned the prior marked run, left legacy `native-<clock>` dirs (no marker/index) untouched; `artifact_index_path` non-null in JSON, `Run artifacts:` on stderr |

## Primary verification

- Independently re-run by the primary on `a10b995`:
  - Exact Phase 4 verification command → exit `0`; `ok: check`; advice-only lint (zero warnings); `ok listed=0 picked=371 executed=155 passed=371 failed=0 skipped=0 refused=0 cached=216`; `ok: built gdtools.main -> .blood/bin/gdtools`; both `compare-native-test-runner` runs `checked: 19`, `mismatches: []`, `status: ok`; `Ran 159 tests in 617.372s — OK (skipped=1)`.
- Deterministic phase guard on `a10b995`: `ok: true`, clean tree, zero state/secret/outside-`Touches` violations, single-Phase-4 squash possible.
- User decision on the second minimal oracle edit (`cli_test_flag_shard_unknown` retirement) recorded in `plan.md` Phase 4 Touches/Primary note.

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-7 | `run_id` 32 lowercase hex conforming to `^[A-Za-z0-9][A-Za-z0-9._-]*$`; `.gdtools-run` written at run start; `.gd-tools/artifacts/<run_id>/{artifacts.json,preflight/*,native/suite-%04d.*}` with realized paths; retention prunes only marked direct child dirs | `test_io.blood` (`test_run_id`, `NativeArtifactLayout`, `native_mark_run_started`, `native_preflight_paths`, `native_suite_paths`, `native_realized_paths`, `native_prune_old_runs`); `test_io_tests.blood` 3 unit tests; `test_command_tests.blood` run-id test; live Godot probes | done (run ID derived via blake3, see Deviations) |
| FR-8 / NFR-1 | `artifacts.json` statuses, additive `omitted`, skip `fail_fast: "skipped"`, `seed`, `flaky`/per-suite `flaky_tests`; `status="incomplete"` on interrupt; retention pruning bounded | `test_io.blood` `native_publish_artifact_index` (validates statuses, atomic write before pruning, sorted keys/2-space indent); `test_orchestrator.blood` `native_merge_outcomes` aggregates skipped/flaky/seed and republishes `status="error"` on publish failure; `test_command.blood` `test_report_interrupted_run` publishes `status="incomplete"` with seed only when index absent, then prints `Run interrupted: artifacts marked incomplete at <run_dir>`; live retention probe | done |
| FR-9 / NFR-2 | JSON key order `status,total,passed,failed,skipped,duration,junit_xml_path,coverage_data_path,artifact_index_path,failures`; non-null index; `Run artifacts:` line; JUnit `artifact_index` property | `test_results.blood` serializers; `test_command.blood` passes `Option.Some(index_path)` to JUnit/human/JSON; `test_command_tests.blood`, oracle comparator vectors (19 pinned + 72 additive), live Godot probes | done |
| AC-5 | Seed recorded in `artifacts.json` | Live `--random-order --seed 42` probe `artifacts.json` `"seed": 42`; `native_merge_outcomes` `seed` parameter; `test_report_interrupted_run` seed param | done |
| AC-7 / AC-8 | Safe run identity, marker, realized layout, index statuses/seed/flaky/fail-fast/omitted, retention safety, incomplete-on-interrupt | 4 new Blood unit tests (371 passing), live Godot artifact/retention probes | done |
| AC-9 | Non-null `artifact_index_path`, `Run artifacts:` line, JUnit `artifact_index` property | Both `compare-native-test-runner` runs `checked: 19`, `status: ok`; 72 additive vectors; updated live Godot integration test; live probe inspection | done |
| AC-10 | Pinned baseline parity (`compare-native-test-runner`, normal and `GDTOOLS_NATIVE_COMPARE=1`) | User-approved retirement of stale `cli_test_flag_shard_unknown` vector (`compat/src/gdtools_oracle/test_runner_baselines.py`, `compat/goldens/test_runner/baseline.json`, `compat/tests/` count assertions); both comparators `checked: 19`, `mismatches: []`, `status: ok` | done |

## Evidence Paths

- `blood/packages/gdtools/test_io.blood` — `NativeArtifactLayout`, `ArtifactPublishError`, `native_artifact_layout_create`, `native_mark_run_started`, `native_preflight_paths`, `native_suite_paths`, `native_realized_paths`, `native_publish_artifact_index`, `native_prune_old_runs`, `native_remove_tree`, `native_artifact_json_pretty`.
- `blood/packages/gdtools/test_orchestrator.blood` — `NativeRunContext.artifact_layout`, `native_run_context_with_layout`, `native_interrupt_message_with_layout`, `native_interrupt_error_for`, `native_merge_outcomes` (seed/flaky/skipped aggregation and index publication).
- `blood/packages/gdtools/test_command.blood` — `test_run_id`, `test_report_interrupted_run`, `test_human_lines`, `test_execute` (layout creation, `.gdtools-run` marker, preflight/native dir wiring, index path propagation).
- `blood/packages/gdtools/test_io_tests.blood`, `blood/packages/gdtools/test_command_tests.blood` — 4 new Blood unit tests (371 total passing).
- `compat/tests/test_test_runner_additive_vectors.py`, `compat/fixtures/test_runner/additive_specs.json`, `compat/fixtures/test_runner/additive_vectors.json` — 4 RM-9b deferred specs retired (76 → 72); `test_deferred_unknown_option_contract` tightened to 3; baseline count assertions updated `20 → 19` and `baseline_deferred` `3 → 2`.
- `compat/tests/test_native_test_runner_integration.py` — default-run integration assertion updated from RM-9a `assertIsNone(data["artifact_index_path"])` to FR-9 non-null/index-file/JUnit-property assertions.
- `compat/tests/test_test_runner_baseline.py` — retired vector removed from `deferred_flags` list.
- `compat/src/gdtools_oracle/test_runner_baselines.py`, `compat/goldens/test_runner/baseline.json` — user-approved 10-line removal of stale `cli_test_flag_shard_unknown` vector; regenerated baseline (`19` pinned vectors).
- `.conductor/evidence/phase-4-lint.log` — full advice-only lint output (gitignored).
- `.conductor/evidence/live-godot-probe/project/.gd-tools/artifacts/` — live Godot 4.8 artifact layout, `.gdtools-run` marker, `artifacts.json`, JUnit XML (gitignored).

## Deviations

- `compat/src/gdtools_oracle/test_runner_baselines.py` — user-approved ("Retire stale vector (Recommended)") minimal 10-line generator edit removing `cli_test_flag_shard_unknown`, whose RM-9a `NoSuchOption` expectation directly contradicted RM-9b `--shard` validation and `cli_rm9b_shard_zero_k`; `compat/goldens/test_runner/baseline.json` regenerated with the pinned oracle generator (`20 → 19` pinned vectors). No other generator changes.
- `blood/packages/gdtools/test_command.blood` — run ID uses 32 hex chars from `std.hash.blake3` over clock/wall_ns instead of literal `uuid.uuid4().hex`; `std.Uuid.v4()` needs `std.sys.Random`, absent from root `main`/`cli` capability ceilings, and widening those breaks `format_tests.blood` callers of `run_cli` outside `Touches`. 32-hex satisfies the safe-run-id regex and oracle `<RUN_ID>` normalization.
- `compat/tests/test_native_test_runner_integration.py` — inside `Touches`; updated RM-9a assertion `assertIsNone(data["artifact_index_path"])` to FR-9 assertions on non-null index path, file existence, and JUnit `artifact_index` property.
- `blood/packages/gdtools/test_orchestrator.blood` — `omitted` is always `[]` because Blood models `NativeCoverage { enabled: false }` with no `coverage_omissions`, matching upstream for disabled coverage.
- `preflight` paths are published raw (all three), matching upstream `publish_artifact_index`; only `suites` entries are filtered to realized regular files.

## Notes

- Full live Godot 4.8 unittest suite passes on `ee53f9c` (`159` tests, `OK (skipped=1)`); both pinned comparator modes pass (`19` vectors each, zero mismatches).
- `compat/.venv/bin/python -m gdtools_oracle verify` passes (`482` checked, `0` mismatches) with the regenerated baseline and additive fixtures.
- Evidence file left uncommitted (Conductor evidence); all task-level code/test/golden changes committed in `ba41cb4`, `c8c1c7b`, `df0a6ab`, `ee53f9c`, `a10b995`.
