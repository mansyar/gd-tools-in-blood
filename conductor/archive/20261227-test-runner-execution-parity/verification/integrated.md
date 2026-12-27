# Phase 5 Verification — Integrated Verification & Doc Sync

- Track: `20261227-test-runner-execution-parity` (RM-9a)
- Phase: `5` — Integrated Verification & Doc Sync
- Date: 2026-12-28
- Branch: `feat/20261227-test-runner-execution-parity`
- Phase base: `7f05465`
- Result: **verified**

## Per-layer results

Every subcommand of the Phase 5 compound verification was run synchronously in
the foreground (the `conductor-phase` shell allowlist permits individual
commands only; the exact compound command is recorded below for the primary
agent to run verbatim).

| Layer | Command (exact) | Exit | Result |
| --- | --- | --- | --- |
| static | `blood check` (workdir `blood`) | 0 | `ok: check` |
| lint | `blood lint` (workdir `blood`) | 0 | Workspace-wide `advice` diagnostics only (`needless_clone`, `clone_then_clear`, `shadowed_param`, `swappable_str_params`, `unmarked_copy`); zero `warning`/`error` entries |
| unit | `blood test` (workdir `blood`) | 0 | `ok listed=0 picked=346 executed=145 passed=346 failed=0 skipped=0 refused=0 cached=201` |
| build | `blood build gdtools.main -o .blood/bin/gdtools` (workdir `blood`) | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| oracle manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, `total: 487` (`gd-tools` 107, `upstream-gdtoolkit-4.8.0` 380) |
| golden vectors | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482`, `mismatches: []`, `status: ok` |
| CLI contract comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []`, `status: ok` |
| test-runner comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 20`, `mismatches: []`, `status: ok` |
| additive comparator (opt-in) | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest compat.tests.test_test_runner_additive_vectors.AdditiveNativeComparatorTests -v` | 0 | `Ran 1 test in 8.147s`, `OK` — all 20 baseline + 38 additive `cli_rm9a_*` vectors byte-exact against the Python oracle |
| addon asset pins | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`, all 11 pinned `.gd` addon files (9 `gd-tools-test`, 2 `gd-tools-coverage`) byte-exact against the embedded Blood assets |
| live Godot 4.8 integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 152 tests in 524.596s`, `OK (skipped=1)` |
| upstream reference untouched | `git diff --exit-code main -- gd-tools` | 0 | No output; `gd-tools/` byte-identical to `main` |

Exact compound verification command (for the primary agent, per brief):

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools
```

## Requirements coverage

| ID | Status | Evidence |
| --- | --- | --- |
| FR-1 | PASS | `test_options.blood` (`test_help_text`, `take_optional_option_value`, numeric/choice validation); `test_options_tests.blood`; 38 additive `cli_rm9a_*` vectors; `docs/native-test-runner.md` synopsis/options table |
| FR-2 | PASS | `test_orchestrator.blood` (`native_default_batch_size` = 12, `native_worker_count`, `native_plan_batches`); AC-2 plan vectors; live Godot concurrency tests |
| FR-3 | PASS | `test_orchestrator.blood` (concurrent dispatch, `GD_TOOLS_WORKER_SLOT`, `GD_TOOLS_STRICT_ORPHANS`, `fail_fast_trigger`, retry, bounded teardown); `test_process.blood`; live Godot integration |
| FR-4 | PASS | `test_preflight.blood` (SHA-256 content keys, stat index, fail-open reads/writes); `test_command.blood` (`--no-cache` wiring); `test_preflight_tests.blood`; AC-4 vectors |
| FR-5 | PASS | `test_command.blood` (`test_human_lines`, `durations` table, bare = 10, `0` = all); `--durations` additive vectors; JSON payload unchanged |
| FR-6 | PASS | `test_command.blood` (`compact` short failure lines); `--compact` additive vectors; JSON payload unchanged |
| FR-7 | PASS | `test_orchestrator.blood` (plan-order deterministic merge), `test_results.blood`, `test_validation.blood`; AC-6 equivalence vectors with `--parallel 1`, `--parallel 4`, default |
| FR-8 | PASS | `test_validation.blood` (`PRE_CONFIG`/`POST_CONFIG`/`PRE_DISPATCH` rules, first-violation-wins, warnings); 3 deferred unknown-option baseline vectors retain exact `Error: No such option '<flag>'.` exit 2 |
| FR-9 | PASS (location adapted) | 20 baseline vectors byte-stable + 38 additive RM-9a vectors; `compare-native-test-runner` and opt-in `GDTOOLS_NATIVE_COMPARE=1` comparator green in every phase. Additive vectors are stored under `compat/fixtures/test_runner/` rather than `compat/goldens/test_runner/` (see Deviations) |
| FR-10 | PASS | `docs/native-test-runner.md` synopsis, options table, unknown-options bullet, pipeline, caches, human report, process behavior, divergence 8 (RM-9a retired), divergence 13 (config fields), deferred surface, verification; `docs/cli-contract.md` `test` options list and config rows |
| NFR-1 | PASS | Pure Blood product code under `blood/packages/gdtools/test_*.blood`; stdlib + locked `pkg/toml`; `std.sys.Process` only for Godot worker/import/preflight processes; no Python runtime/FFI/network sidecar |
| NFR-2 | PASS | Plan-order deterministic merge independent of worker count; process-group SIGKILL and bounded ~200 ms pipe drain on timeout/interrupt; signal watcher exits 130 with no JUnit write |
| NFR-3 | PASS | SHA-256 content-keyed caches under `.gd-tools/native/{preflight-cache,import-cache}`; fail open on missing/corrupt/unwritable input; no cache write on failed import; `--no-cache` complete read/write bypass |
| NFR-4 | PASS (documented deviations) | `git diff --exit-code main -- gd-tools` exit 0; `addon-assets --check` confirms all 11 pinned `.gd` files byte-unchanged; no `compat/src/gdtools_oracle/*` edits in Phase 5. Branch-level deviations from Phases 2–4 are recorded in `phase-2.md`, `phase-3.md`, `phase-4.md` and below |
| NFR-5 | PASS | All static (`blood check`/`lint`), unit (`blood test`), build, contract (`manifest --check`, `verify`, `compare-native`, `compare-native-test-runner`, `addon-assets --check`), and live Godot 4.8 integration layers green; per-phase evidence in `phase-1.md`..`phase-4.md` |
| AC-1 | PASS | Flag parse/validation via `test_options_tests.blood` and additive vectors (bare/`=`/value forms, `--parallel 0`/`33`/`abc`, `--durations -1`/`abc`, Click `No such option '-1'.` quirk) |
| AC-2 | PASS | Blood unit tests `"native worker count matches oracle sizing for AC-2 suite counts"` and `"native batch planning matches oracle chunks and slots for AC-2 suite counts"` in `blood/packages/gdtools/test_orchestrator_tests.blood:573,588` cover 0, 1, 12, 13, 25 suites with default, `--parallel 1`, `--parallel 4`, `--isolate=suite`; added in review-fix phase R1 (F3), with per-phase implementation verification in `verification/phase-3.md` |
| AC-3 | PASS | Concurrent dispatch, per-test/overall timeout enforcement, env propagation, retryable non-isolated batches, `--exitfirst` draining in-flight work; live Godot 4.8 integration |
| AC-4 | PASS | Cache hit on repeat run, invalidation on input change, fail-open on corruption, no write on failed import, full `--no-cache` bypass; `test_preflight_tests.blood` and additive vectors |
| AC-5 | PASS | `--durations`, `--durations 0`, `--compact` human output compared against oracle; `--json` payload byte-identical |
| AC-6 | PASS | Deterministic JSON envelope, JUnit bytes, failure ordering, and exit codes for `--parallel 1`, `--parallel 4`, default |
| AC-7 | PASS | 38/38 additive + 20/20 baseline vectors; `compare-native` 98/98; `verify` 482/482; `addon-assets --check` ok; `Ran 152 tests`, `OK (skipped=1)` |
| AC-8 | PASS | Live Godot 4.8 suite exercises `--parallel`, `--isolate=suite`, `--exitfirst`, `--durations`, `--compact`, and cache reuse with no surviving child processes (`Ran 152 tests`, `OK (skipped=1)`) |
| AC-9 | PASS | Deferred RM-9b/RM-10/RM-11 flags keep exact unknown-option exit-2 rejection; `gd-tools/` and 11 embedded addon `.gd` bytes unchanged; docs synced with shipped RM-9a behavior |

## Primary verification

Primary agent ran the exact Phase 5 integrated verification command verbatim on
branch `feat/20261227-test-runner-execution-parity` (exit 0):

| Layer | Command | Exit | Result |
| --- | --- | --- | --- |
| static/unit/build + contract + live Godot + touch boundary | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools` | 0 | `ok: check`; lint advice-only (pre-existing workspace-wide); 346 passed, 0 failed; built `gdtools.main`; manifest 487 ok; verify 482 checked / 0 mismatches; compare-native 98 checked / 0 mismatches; compare-native-test-runner 20 checked / 0 mismatches; addon-assets ok (11 pinned .gd unchanged); `Ran 152 tests in 494.298s`, `OK (skipped=1)`; no diff in `gd-tools/` |

Result: pass. `phase_guard.py --phase 5` clean before state commit.

## Touch-boundary evidence

| Check | Result |
| --- | --- |
| `git diff --exit-code main -- gd-tools` | PASS (exit 0, no output) — upstream reference snapshot untouched |
| `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | PASS (`status: ok`, `errors: []`) — all 11 pinned addon `.gd` files (9 `gd-tools-test`, 2 `gd-tools-coverage`) byte-identical to `blood/packages/gdtools/{test,coverage}_addon_assets.blood` and upstream snapshot |
| `compat/src/gdtools_oracle/*` edits in Phase 5 | None — Phase 5 touched only `docs/native-test-runner.md`, `docs/cli-contract.md`, and this evidence file |
| Branch-level changes (`git diff --stat main..HEAD` before Phase 5 commits) | `blood/packages/gdtools/test_*.blood`, `compat/fixtures/test_runner/`, `compat/goldens/test_runner/baseline.json`, `compat/src/gdtools_oracle/test_runner_baselines.py` (Phase 2 documented deviation, no oracle logic changed), `compat/tests/`, docs, and Conductor track state; no `gd-tools/` edits |

## Deviations carried from earlier phases

| Phase / File | Reason |
| --- | --- |
| Phase 1 — `compat/fixtures/test_runner/{additive_specs,additive_vectors}.json` (FR-9 location) | `compat/.venv/bin/python -m gdtools_oracle verify` rejects extra files under `compat/goldens/test_runner/`; additive vectors are stored under `compat/fixtures/test_runner/` and exercised by `compat/tests/test_test_runner_additive_vectors.py` with `GDTOOLS_NATIVE_COMPARE=1`. The 20 baseline goldens under `compat/goldens/test_runner/` remain byte-stable. |
| Phase 2 — `compat/src/gdtools_oracle/test_runner_baselines.py`, `compat/goldens/test_runner/baseline.json`, `compat/tests/test_test_runner_baseline.py` | Required reconciliation of 2 contradictory legacy native-divergence vectors with FR-1/AC-1 and the pinned Python oracle; no oracle comparison logic changed. Stale `len(baseline_deferred) == 5` assertion corrected to 3 by primary. |
| Phase 3 — `compat/tests/test_native_test_runner_integration.py` | Rich table header and `--isolate=suite` on interrupt test accepted to match implemented RM-9a behavior. |
| Phase 4 — `blood/packages/gdtools/test_command.blood` | Required to wire `options.no_cache` and `godot.version` into `native_ensure_project_imported` / `native_run_preflight_cached` and propagate import `PreflightError` with the oracle's `GdToolsError` code. |

## Notes

- Blood 0.0.19 has no stdlib crypto, so SHA-256 for cache keys is implemented
  directly in Blood (`@overflow(wrap)` for 32-bit word arithmetic); the stat
  index uses `std.sys.Fs.lstat`.
- Config fields `test.parallel`, `test.durations`, and `test.strict_orphans` are
  parsed by the config model but do not feed execution (RM-9a settings come from
  CLI options); divergence 13 in `docs/native-test-runner.md` documents this
  explicitly alongside the retained RM-9b/RM-10/RM-11 divergences.
- Live Godot integration takes ~525 s; re-runs should allow a 600000 ms timeout.
