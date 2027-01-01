## Summary

Implements the native Blood `gdtools check` staged pipeline (format → lint → test) with aggregate reporting in text, JSON, SARIF, and GitHub Actions formats, plus `gdtools test --watch` interactive watch mode and `--changed`/`--base` git change collection. Ports the upstream dependency graph, change-to-suite mapping, scope, coalescer, loop, TTY hotkeys, and watch session while keeping every pinned oracle baseline and upstream source byte-stable.

## Track

- **ID:** `20270101-native-watch-and-check-workflow`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20270101-native-watch-and-check-workflow/spec.md`](conductor/archive/20270101-native-watch-and-check-workflow/spec.md)
- **Plan:** [`conductor/archive/20270101-native-watch-and-check-workflow/plan.md`](conductor/archive/20270101-native-watch-and-check-workflow/plan.md)
- **Review:** [`conductor/archive/20270101-native-watch-and-check-workflow/review.md`](conductor/archive/20270101-native-watch-and-check-workflow/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Watch/change flags, validation rules, and git change collection | Add `--watch`/`--changed`/`--base`, exact staged validation, and git change collection | verified | `5d33aaf` | `changes.blood`; 23 additive oracle vectors |
| 2: Dependency graph, change mapping, and watch scope | Port GDScript/scene/resource dependency graph and transitive suite selection | verified | `306f69f` | 14 Blood unit tests, 14 additive vectors |
| 3: Watch event source, coalescer, loop, and TTY hotkeys | Blood-native watch event source, 0.5s debounce coalescer, loop, hotkeys | verified | `6634787` | Added `watch` Blood dep with `.Clock`/`.Env`/`.Fs` and `allow_ffi` for TTY/poll |
| 4: Watch session and test-runner integration | Wire `run_watch_mode`, `--changed` suite narrowing, banner, flag forwarding | verified | `171dbb4` | Interactive extern capability propagation to `cli.blood`/`main.blood`/`format_tests.blood` |
| 5: Combined `check` staged pipeline and aggregate reporting | `gdtools check` sequential stages, fail-fast/skip reasons, 4 report formats | verified | `4903fa4` | 27 additive check vectors, 98/98 pinned contract vectors |
| 6: Full additive oracle parity and pinned-baseline protection | Full verification matrix and pinned-baseline byte stability | verified | `99352fa` | 27 consolidated additive CLI vectors; all comparators zero mismatches |
| 7: Documentation and roadmap sync with integrated verification | Docs/README/roadmap sync and integrated verification evidence | verified | `e30d855` | `docs/native-watch-and-check.md`; RM-11 and stale shipped rows retired |
| R1: Review Fixes | Resolve F1–F6 | verified | `2b6541e` | `WatchSuite {name,path}` matching, monotone check exit code, event batch, error stdout, `-j=` validation |
| R2: Review Fixes | Resolve delta finding N1 | verified | `d692e92` | Direct Blood unit test for `check_max_stage_code` monotone max |

## Requirements

- [x] `FR-1` — `check` staged pipeline `format → lint → test` with upstream exit codes (`blood/packages/gdtools/check_command.blood`, `check_command_tests.blood`)
- [x] `FR-2` — `check` options, forwarding, and Click-compatible validation (`check_command.blood`, `compat/tests/test_watch_check_contract.py`)
- [x] `FR-3` — Aggregate text/JSON/SARIF/GitHub Actions reporting (`check_report.blood`, `compat/goldens/check_additive/`)
- [x] `FR-4` — `test --watch`/`--changed`/`--base` staged validation (`test_validation.blood`, `compat/tests/test_changed_additive.py`)
- [x] `FR-5` — Git working-tree and `--base` change collection (`changes.blood`, `compat/goldens/changed_additive/`)
- [x] `FR-6` — Dependency graph, transitive mapping, watch scope (`watch_dep_graph.blood`, `watch_mapping.blood`, `watch_scope.blood`)
- [x] `FR-7` — Native watch scope and event source (`watch_events.blood`, `watch_scope.blood`)
- [x] `FR-8` — RunCoalescer debounce and watch loop (`watch_coalescer.blood`, `watch_loop.blood`)
- [x] `FR-9` — Banner and TTY hotkeys (`watch_keys.blood`, `compat/tests/test_watch_session_additive.py`)
- [x] `FR-10` — `run_watch_mode` session orchestration and flag forwarding (`watch_session.blood`)
- [x] `FR-11` — Additive oracle vectors and pure-Blood unit tests (`compat/fixtures/watch_check_contract/`, `blood/packages/gdtools/*_tests.blood`)
- [x] `FR-12` — Docs, README, and roadmap sync (`docs/native-watch-and-check.md`, `README.md`, `conductor/roadmap.md`)
- [x] `NFR-1` — Deterministic and injectable pure logic (`watch_loop_tests.blood`, `check_command_tests.blood`)
- [x] `NFR-2` — Fail-safe runtime and unchanged upstream/oracle (`git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`)
- [x] `NFR-3` — Full verification layers (`conductor/archive/20270101-native-watch-and-check-workflow/verification/integrated.md`)
- [x] `NFR-4` — Touch boundary respected; zero edits to upstream, oracle sources, pinned addon `.gd`, or pinned baselines
- [x] `NFR-5` — No regressions across Blood tests, pinned vectors, and live Godot compat tests
- [x] `NFR-6` — Output discipline (`test_command.blood` stdout error routing for watch, JSON mode purity)
- [x] `AC-1`–`AC-12` — All acceptance criteria verified by `conductor/archive/20270101-native-watch-and-check-workflow/review.md`

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static / unit / build | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | pass (`blood lint` advice-only; 501 passed / 0 failed / 276 cached) | `conductor/archive/20270101-native-watch-and-check-workflow/verification/phase-R2.md` |
| oracle corpus | `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify` | pass (487 manifest, 482 checked, 0 mismatches) | `conductor/archive/20270101-native-watch-and-check-workflow/verification/phase-R2.md` |
| native comparators | `compare-native-parser`, `compare-native-linter`, `compare-native-formatter`, `compare-native`, `compare-native-test-runner`, `compare-native-lifecycle`, `addon-assets --check` | pass (499, 994, 490, 98, 19, 37 checked, 0 mismatches; 11 addon files) | `conductor/archive/20270101-native-watch-and-check-workflow/verification/phase-R2.md` |
| compat suite | `compat/.venv/bin/python -m unittest discover -s compat/tests` (both without and with `GODOT_BIN`) | pass (336 OK, skipped=26 / skipped=10) | `conductor/archive/20270101-native-watch-and-check-workflow/verification/phase-R2.md` |
| touch boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | pass (clean) | `conductor/archive/20270101-native-watch-and-check-workflow/verification/integrated.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 2 fix rounds
- **Fixed:** 7 findings (F1–F6 from round 1, N1 from delta review)
- **Accepted/deferred:** 0 (see `review.md`); two intentional divergences remain documented (two frozen pre-RM-11 `NoSuchOption` strings and live snapshot polling instead of linear `WatchEventSource` due to Blood use-after-move constraints).

## Deviations and risks

- `blood/packages/gdtools/package.blood` adds a `watch` Blood dep (`.Clock`, `.Env`, `.Fs`, `allow_ffi: true`) and `ffi: Ffi {}` for native watch event source and `std.os.Libc` TTY/poll operations (spec A-1).
- `cli.blood`, `main.blood`, and `format_tests.blood` declare required interactive extern capabilities (`std.os.Libc`, `std.sys.Poll.Live`, `std.sys.Tty.Live`) propagated from `run_cli`.
- `docs/native-coverage.md`, `docs/native-lifecycle.md`, and `docs/runtime-capabilities.md` received minimal wording updates to remove stale deferred claims contradicting AC-11 (all inside NFR-4 `docs/` boundary).
- Live watch uses snapshot polling at 0.1s ticks instead of a linear `WatchEventSource`, and `WatchEventSource` remains test-only; captured by `verification/phase-R1.md`.

## Follow-ups

- none

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migrations, feature flags, or data changes.
