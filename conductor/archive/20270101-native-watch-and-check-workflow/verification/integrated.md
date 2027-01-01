# Integrated Verification — Native Watch and Check Workflow (RM-11)

- Track: `20270101-native-watch-and-check-workflow`
- Phase: 7 (final integrated verification)
- Date: 2027-01-01
- Branch: `feat/20270101-native-watch-and-check-workflow`
- Base commit: `476417a`
- Documentation checkpoint: `e30d855` (evidence: `686065e`; roadmap retirement and this report committed in the phase state commit)
- Overall result: **verified** (combined command exit code `0`)

## Exact Combined Verification Command

```sh
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json
```

Combined exit code: `0`. Full raw log:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2cf401e81001K3bCJxVZj4t3Tm.out`

## Full Verification Matrix

| # | Layer | Command | Exit | Result / counts |
| --- | --- | --- | --- | --- |
| 1 | Blood type check | `blood check` | 0 | `ok: check` |
| 2 | Blood lint | `blood lint` | 0 | Advice-only (`needless_clone`, `unmarked_copy`, `clone_then_clear`, `shadowed_param`, `manual_for_else`, `unused_needs`); no errors |
| 3 | Blood unit tests | `blood test` | 0 | `ok listed=0 picked=499 executed=225 passed=499 failed=0 skipped=0 refused=0 cached=274` |
| 4 | Native build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| 5 | Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, `total: 487` (`gd-tools`: 107, `upstream-gdtoolkit-4.8.0`: 380) |
| 6 | Golden verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `status: ok`, `checked: 482`, `mismatches: []` |
| 7 | Native parser comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `status: ok`, `checked: 499`, `mismatches: []` |
| 8 | Native linter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 994`, `mismatches: []` |
| 9 | Native formatter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 490`, `mismatches: []` |
| 10 | CLI contract comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 98`, `mismatches: []` |
| 11 | Test-runner comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 19`, `mismatches: []` |
| 12 | Lifecycle comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 37`, `profile: native`, 7 suites (`version`, `doctor`, `init`, `addons`, `clean`, `install-hooks`, `completion`), `mismatches: []` |
| 13 | Addon asset hashes | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`, 11 files across `gd-tools-coverage` (2) and `gd-tools-test` (9) |
| 14 | Compat unittest discovery | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 331 tests ... OK (skipped=23)` |
| 15 | Live Godot 4.8 compat discovery | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 331 tests ... OK (skipped=7)` |
| 16 | Upstream/baseline immutability | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | Clean (no differences) |

Additional RM-11 additive contract suite (opt-in, recorded in Phase 6 evidence and unchanged on this tree):
`GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest compat.tests.test_watch_check_contract` — 30 tests OK (27 consolidated additive vectors plus 3 SHA-256 baseline-integrity checks).

## Acceptance Criteria and NFR Coverage

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-12 | Documentation and roadmap sync: new `docs/native-watch-and-check.md`, updated `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`, retired RM-11 + stale shipped rows | `docs/native-watch-and-check.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`, `conductor/roadmap.md`, checkpoint `e30d855` | Pass |
| AC-10 | Full Blood check/lint/test/build, all oracle comparators, addon-assets check, contract tests, live Godot 4.8 discovery pass with no regressions | Matrix rows 1–16 above; exit code `0` | Pass |
| AC-11 | No deferred `check`/`watch`/`--changed`/`--base` claims remain; docs and README reflect delivered behavior; RM-11 and stale shipped rows retired | `docs/native-watch-and-check.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`, `conductor/roadmap.md`; `verification/phase-7.md` | Pass |
| AC-12 | All edits remain inside the NFR-4 touch boundary | `git diff --name-only main` plus untracked files audit in `verification/phase-7.md`; matrix row 16 | Pass |
| NFR-3 | Phase-gated Blood checks plus all comparators in the final phase | Matrix rows 1–16; exact combined command above | Pass |
| NFR-4 | Touch boundary: only `blood/packages/gdtools/*.blood`, additive `compat/fixtures/`, additive `compat/goldens/` dirs, `compat/tests/`, `docs/`, `README.md`, Conductor state | `git diff --name-only main` audit; matrix row 16 | Pass |
| NFR-5 | No regressions to Blood unit tests, pinned oracle vectors, or live Godot compat tests | Matrix rows 3, 5–15; all `passed` / `OK` / `mismatches: []` | Pass |

## Notes and Deviations

- `blood lint` reports advice-only diagnostics across the workspace (pre-existing plus RM-11 modules) and exits `0`; none are errors.
- Two frozen pre-RM-11 flag combinations (`test --base` without `--changed`, and `test --watch --changed`) intentionally preserve their pinned `NoSuchOption` wording in `compat/goldens/test_runner/baseline.json` and are documented as exceptions in `docs/native-watch-and-check.md` and `docs/native-test-runner.md`; they are excluded from the additive contract catalog.
- The live watch loop uses `watch_session_snapshot` with `std.sys.Fs.lstat` on a 0.1 s poll tick rather than holding the linear `WatchEventSource` (Blood use-after-move rule); documented in `docs/native-watch-and-check.md`.
- Phase 7 additionally corrected stale `RM-28` debt references in `docs/native-coverage.md`, `docs/native-lifecycle.md`, and `docs/runtime-capabilities.md`; these are inside the NFR-4 `docs/` touch boundary and recorded in `verification/phase-7.md` deviations.
