# Phase 7 Verification — Documentation and Roadmap Sync with Integrated Verification

- Track: `20270101-native-watch-and-check-workflow`
- Phase: 7
- Date: 2027-01-01
- Branch: `feat/20270101-native-watch-and-check-workflow`
- Base commit: `476417a`
- Head commit (squashed verified delivered tree): `e30d855`
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Full integrated matrix (exact brief command) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | All 16 checks passed; full per-command counts in [`integrated.md`](integrated.md) |
| Blood toolchain | `blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: check`; lint advice-only; `picked=499 executed=225 passed=499 failed=0 cached=274`; built `gdtools.main` |
| Oracle comparators (7 + verify + manifest + addon assets) | `compat/.venv/bin/python -m gdtools_oracle ...` | 0 | manifest 487; verify 482; parser 499; linter 994; formatter 490; contract 98; test-runner 19; lifecycle 37; addon-assets 11 files; all `mismatches: []` |
| Compat unittest discovery | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | 331 tests OK (`skipped=23`) |
| Live Godot 4.8 discovery | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | 331 tests OK (`skipped=7`) |
| Upstream/baseline immutability | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | Clean |
| Touch boundary audit | `git diff --name-only main` (plus `git status --short` for untracked files) | 0 | All paths inside NFR-4 boundary |
| Deferred-claim audit | `grep` over `docs/` for `deferred|not implemented|future` | 0 | Only legitimate remaining deferrals (`migrate`, RM-15/RM-18, debt F8/F10) and "frozen pre-RM-11"/"no longer deferred" notes |

Full combined verification log:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2cf2be28c0015OVrml8xHfLkIY.out`

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-12 | Add `docs/native-watch-and-check.md`, retire deferred `check`/`watch`/`--changed`/`--base` divergences in `docs/cli-contract.md`, update `docs/native-test-runner.md` and stale `README.md`, retire RM-11 and stale shipped roadmap rows | `docs/native-watch-and-check.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`, `conductor/roadmap.md`, commit `6c02cce` | Pass |
| AC-10 | Full Blood, oracle, addon-assets, contract, and live Godot 4.8 checks pass without regressions | Exact combined command exit `0`; [`integrated.md`](integrated.md) matrix rows 1–16 | Pass |
| AC-11 | Docs/README reflect delivered behavior; roadmap RM-11 (RM-9, RM-30, RM-10, RM-28, RM-29) retired, RM-19/RM-21 already retired with shipped reasons | `conductor/roadmap.md` (`Next` now RM-13, RM-20 only); deferred-claim audit; [`integrated.md`](integrated.md) | Pass |
| AC-12 | All edits stay inside NFR-4 boundary | `git diff --name-only main` + `git status --short`: `blood/packages/gdtools/*.blood`, additive `compat/fixtures/` and `compat/goldens/` dirs, `compat/tests/`, `docs/`, `README.md`, Conductor state; matrix row 16 clean | Pass |
| NFR-3 | Phase-gated checks plus all comparators/addon/unittest/live-Godot layers in final phase | Exact combined command exit `0`; [`integrated.md`](integrated.md) | Pass |
| NFR-4 | No edits to `gd-tools/`, `compat/src/gdtools_oracle/`, pinned addon `.gd`, or existing pinned baseline goldens | Touch-boundary audit; `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` exit `0` | Pass |
| NFR-5 | No regressions to Blood unit tests, pinned oracle vectors, or live Godot compat tests | `blood test` 499 passed / 0 failed; all comparators `mismatches: []`; both unittest discovery runs `OK` | Pass |

## Evidence Paths

- `conductor/tracks/20270101-native-watch-and-check-workflow/verification/integrated.md`
- `conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-7.md`
- `conductor/tracks/20270101-native-watch-and-check-workflow/verification/phase-{1..6}.md`
- `docs/native-watch-and-check.md` (new authoritative RM-11 contract)
- `docs/cli-contract.md`, `docs/native-test-runner.md`, `docs/native-coverage.md`, `docs/native-lifecycle.md`, `docs/runtime-capabilities.md`, `README.md`
- `conductor/roadmap.md`
- `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2cf2be28c0015OVrml8xHfLkIY.out`

## Deviations

- `docs/native-coverage.md`, `docs/native-lifecycle.md`, and `docs/runtime-capabilities.md` were outside the Phase 7 `Touches` list but inside the NFR-4 `docs/` boundary; they still claimed `debt F8 / RM-28`, RM-11 as out of scope, and "Watch (future RM-11)". Minimal wording updates were required to satisfy AC-11's no-stale-deferred-claims requirement.
- `blood lint` emits advice-only diagnostics (`needless_clone`, `unmarked_copy`, `clone_then_clear`, `shadowed_param`, `manual_for_else`, `unused_needs`) and exits `0`; no code changes were made in Phase 7 to silence advice.

## Notes

- Two frozen pre-RM-11 flag combinations (`test --base` without `--changed`, `test --watch --changed`) intentionally preserve pinned `NoSuchOption` wording in `compat/goldens/test_runner/baseline.json` and are documented as exceptions in `docs/native-watch-and-check.md` and `docs/native-test-runner.md`.
- Roadmap retirement follows the established precedent (commit `79b0a96`): shipped `Next` rows removed and recorded in `Dropped` with `Fixed in <track-id> via ... (checkpoint <sha>)` reasons. RM-13's `depends_on: RM-11` dependency history was left intact.
- The combined verification exceeded the 600 s foreground cap and moved to the background (shell ID `sh_2cf2be28c0015OVrml8xHfLkIY`); completion was awaited synchronously before recording results.
- Squashed documentation checkpoint: `e30d855` (`docs: document native watch/check workflow and retire stale claims`); the conductor-owned roadmap retirement and `integrated.md` evidence are committed by the orchestrator in the phase state commit.

## Primary verification

Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
Exit code: 0
Result: `blood check` ok; `blood lint` advice-only; `blood test` 499 passed/0 failed (274 cached); `blood build` ok; `manifest --check` total=487; `verify` checked=482; `compare-native-parser` 499; `compare-native-linter` 994; `compare-native-formatter` 490; `compare-native` 98; `compare-native-test-runner` 19; `compare-native-lifecycle` 37; `addon-assets --check` ok (11 files); unittest `Ran 331 tests ... OK (skipped=23)`; Godot unittest `Ran 331 tests ... OK (skipped=7)`; upstream/baseline diff clean. Checkpoint: `e30d855`.
