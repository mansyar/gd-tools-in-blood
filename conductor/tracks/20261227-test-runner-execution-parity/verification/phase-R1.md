# Phase R1 Verification — Review Fixes (F1–F7)

**Track:** 20261227-test-runner-execution-parity
**Phase:** R1 (review-fix round 1)
**Branch:** feat/20261227-test-runner-execution-parity
**Base:** 687fbdc

## Summary

Resolved all round-1 review findings F1–F7 (0 Critical, 0 High, 4 Medium,
3 Low) with root-cause fixes and Blood unit test coverage. No edits to
`gd-tools/`, `compat/src/gdtools_oracle/*`, `compat/goldens/**`, or Conductor
state outside this evidence file. The AC-2 evidence claim corrections in
`verification/integrated.md` and `verification/phase-3.md` remain owned by the
primary agent.

## Tasks and commits

| Task | Finding(s) | Commit(s) | Result |
| --- | --- | --- | --- |
| R1.T1 | F1 | `5de26c7` | `native_batch_outcomes_from_process` detects the first `result.tests` entry whose `suite` is outside `batch.suites` and returns `native_batch_failure_outcomes` with retryable `native_protocol_diagnostics` matching the oracle message/expected/found/remedy; Blood test `"unattributed worker result entry becomes a retryable protocol failure"` |
| R1.T2 | F2, F6 | `139dbcb` | Effective worker count resolved once via `native_resolve_execution_options` (`native_worker_count(suites.len(), native_cpu_count(), exec.parallel)`), stored as `NativeExecutionOptions.effective_workers`; `index % exec.effective_workers` used for `GD_TOOLS_WORKER_SLOT` on isolated/serial/batch paths; dead `NativeRunContext.worker_slot` field/parameter removed and `"0"` argument dropped at `test_command.blood`; Blood test `"worker slots follow effective worker count on serial and parallel paths"` |
| R1.T3 | F3 | `2d8f410`, `fef3b59` | Blood unit tests `"native worker count matches oracle sizing for AC-2 suite counts"` and `"native batch planning matches oracle chunks and slots for AC-2 suite counts"` cover 0, 1, 12, 13, 25 suites with default, `--parallel 1`, `--parallel 4`, and `--isolate=suite`; second commit pins exact expected batch chunk sizes/slots and removes the preliminary generic formulas (no amend per phase rules) |
| R1.T4 | F4 | `b018264` | `cache_digest_import_file` reads `cache_read_bytes(path)` first, returns `"absent"` only on `.None`, falls back to `cache_sha256(data.view_of())` when UTF-8 decoding fails, and projects declarations otherwise; Blood test `"non-UTF-8 .gd bytes invalidate the import cache key"` |
| R1.T5 | F5, F7 | `47b5c5c` | `test_command.blood` header describes concurrent batch/worker execution and lists only deferred RM-9b/RM-10/RM-11 flags; `compat/tests/test_test_runner_additive_vectors.py` docstring records that the two contradictory legacy expectations were retired in favor of pinned oracle output |

## Per-finding resolution

| Finding | Severity | Resolution |
| --- | --- | --- |
| F1 | Medium | Unattributed worker result entries now fail the whole batch with a retryable protocol diagnostic instead of being silently dropped. |
| F2 | Medium | Worker slots use the oracle's effective `context.parallel` instead of raw `--parallel` or serial `cpu_count=1`. |
| F3 | Medium | Real Blood unit tests now back the AC-2 worker and batch sizing claims; primary updates `integrated.md:58` and `phase-3.md` to reference them. |
| F4 | Medium | Non-UTF-8 `.gd` bytes hash their full content; distinct unreadable bodies no longer collide on `"absent"`. |
| F5 | Low | Stale sequential/deferred-flags header corrected. |
| F6 | Low | Dead `NativeRunContext.worker_slot` field/parameter removed. |
| F7 | Low | Stale additive-vector docstring corrected. |

## Verification

Exact compound command from the phase brief, run synchronously (exit 0):

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools
```

Results:

| Layer | Result |
| --- | --- |
| `blood check` | `ok: check` |
| `blood lint` | exit 0; only pre-existing workspace-wide `advice lint[...]` diagnostics (no warnings/errors) |
| `blood test` | `ok listed=0 picked=351 executed=148 passed=351 failed=0 skipped=0 refused=0 cached=203` |
| `blood build gdtools.main -o .blood/bin/gdtools` | `ok: built gdtools.main -> .blood/bin/gdtools` |
| `gdtools_oracle manifest --check` | `status: ok`, 487 total (107 gd-tools, 380 upstream-gdtoolkit-4.8.0) |
| `gdtools_oracle verify` | `status: ok`, checked 482, mismatches `[]` |
| `gdtools_oracle compare-native` | `status: ok`, checked 98, mismatches `[]` |
| `gdtools_oracle compare-native-test-runner` | `status: ok`, checked 20, mismatches `[]` |
| `gdtools_oracle addon-assets --check` | `status: ok`, 11 pinned `.gd` assets unchanged |
| `unittest discover -s compat/tests` | `Ran 152 tests in 488.066s`, `OK (skipped=1)` |
| `git diff --exit-code main -- gd-tools` | clean (exit 0) |

## Primary verification

Primary ran the exact compound verification from Phase R1 verbatim on the final R1 code tree; exit 0.

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools
```

| Layer | Result |
| --- | --- |
| `blood check` | `ok: check` |
| `blood lint` | exit 0; pre-existing workspace-wide `advice` diagnostics only |
| `blood test` | `ok listed=0 picked=351 executed=148 passed=351 failed=0 skipped=0 refused=0 cached=203` |
| `blood build gdtools.main -o .blood/bin/gdtools` | `ok: built gdtools.main -> .blood/bin/gdtools` |
| `gdtools_oracle manifest --check` | `status: ok`, 487 files |
| `gdtools_oracle verify` | `status: ok`, checked 482, mismatches `[]` |
| `gdtools_oracle compare-native` | `status: ok`, checked 98, mismatches `[]` |
| `gdtools_oracle compare-native-test-runner` | `status: ok`, checked 20, mismatches `[]` |
| `gdtools_oracle addon-assets --check` | `status: ok`, 11 pinned `.gd` assets unchanged |
| `unittest discover -s compat/tests` | `Ran 152 tests in 589.178s`, `OK (skipped=1)` |
| `git diff --exit-code main -- gd-tools` | exit 0, upstream reference unchanged |

`phase_guard.py --phase R1 --reported-commits 5de26c7,139dbcb,2d8f410,fef3b59,b018264,47b5c5c,c89ae53` returned `ok: true` (clean tree, no state/secret violations, `outside_touches: []`, `can_squash: true`). Primary corrected the AC-2 evidence claim in `verification/integrated.md:58` and `verification/phase-3.md:23` to reference the real Blood unit tests added in R1.T3. Result: **PASS**; all F1–F7 resolved.

## Deviations

None in Phase R1. `verification/integrated.md` and `verification/phase-3.md`
were intentionally left untouched for the primary agent to correct the AC-2
evidence claim as specified in the phase brief.
