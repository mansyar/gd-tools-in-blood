# Phase 6 Verification — Full additive oracle parity and pinned-baseline protection

- Track: `20270101-native-watch-and-check-workflow` (RM-11)
- Phase: 6
- Date: 2027-01-01
- Branch: `feat/20270101-native-watch-and-check-workflow`
- Base commit: `3fe4e77`
- Head commit: `7e450e2` (phase implementation and additive contract vectors; evidence recorded in the following commit)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | `ok: check` |
| Static | `cd blood && blood lint` | 0 | `advice lint` only; no `warning lint` |
| Unit | `cd blood && blood test` | 0 | `ok listed=0 picked=499 executed=225 passed=499 failed=0 skipped=0 refused=0 cached=274` |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Corpus | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status=ok`, `total=487`, `gd-tools=107`, `upstream-gdtoolkit-4.8.0=380` |
| Goldens | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked=482, mismatches=[], status=ok` |
| Parser | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked=499, mismatches=[], status=ok` |
| Linter | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked=994, mismatches=[], status=ok` |
| Formatter | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked=490, mismatches=[], status=ok` |
| Contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked=98, mismatches=[], status=ok` |
| Test runner | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked=19, mismatches=[], status=ok` |
| Lifecycle | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked=37, suites=7, mismatches=[], status=ok` |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status=ok`, `errors=[]`, all 11 `.gd` asset SHA-256 hashes match |
| Compat unit | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 331 tests in 484.341s — OK (skipped=23)` |
| Compat unit (Godot) | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 331 tests in 610.874s — OK (skipped=7)` |
| Pinned diff | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | no output; zero diff in upstream, oracle sources, and all 7 pinned baselines |
| Opt-in native | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest compat.tests.test_watch_check_contract` | 0 | `Ran 30 tests in 0.997s — OK` (27 consolidated vectors + 3 integrity tests, native parity enabled) |

Combined verification command (run exactly as specified in the phase brief; moved to background by the harness after 600s and awaited to completion):

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json
```

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-11 | Consolidated additive watch/check contract vectors and deterministic oracle checks | `compat/fixtures/watch_check_contract/vectors.json` (27 opt-in CLI vectors across 7 groups), `compat/goldens/watch_check_additive/` (27 pinned Python goldens), `compat/tests/test_watch_check_contract.py` (catalog integrity, pinned baseline byte-stability, golden integrity, oracle drift, opt-in `GDTOOLS_NATIVE_COMPARE=1` native replay) | done |
| AC-9 | Additive vectors and deterministic unit tests pass; pinned baselines byte-stable; `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` clean | `test_pinned_baselines_byte_stable` compares SHA-256 of all 7 `compat/goldens/*/baseline.json`; `GDTOOLS_NATIVE_COMPARE=1` suite 30/30 OK; both `unittest discover` runs 331 tests OK; final diff check exit 0 with no output | done |
| NFR-2 | Purity and fail-safe runtime; unchanged `gd-tools/` and `compat/src/gdtools_oracle/*` enforced by diff check | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` exit 0; watch event/terminal/coalescer degradation tests in `blood test` 499/499 and `compare-native-lifecycle` 37/37 | done |
| NFR-3 | Full verification layers pass: Blood gate, all seven comparators, addon-assets check, both unittest suites | Commands table above: every layer exit 0, zero mismatches across 482 verified goldens, 499 parser, 994 linter, 490 formatter, 98 contract, 19 test-runner, 37 lifecycle vectors | done |
| NFR-5 | No regressions in Blood unit tests, pinned oracle vectors, goldens, or live Godot compat tests | `blood test` 499/499; `compare-native` 98/98, `compare-native-test-runner` 19/19; `unittest discover` 331 tests OK both without and with live Godot 4.8 (`skipped=7`) | done |
| AC-10 | Full Blood check/lint/test/build, all comparators, contract tests, and Godot discovery pass with no regressions | Combined verification command exit 0; `blood lint` advice-only; all 331 compat tests pass with `GODOT_BIN` | done |

## Evidence paths

- `compat/fixtures/watch_check_contract/vectors.json` — declarative fixtures, 27 consolidated additive CLI vectors, `goldens_root`, `native_binary`, and SHA-256 digests of all 7 pinned baseline files.
- `compat/goldens/watch_check_additive/` — 27 pinned Python oracle goldens covering `check --help`, `--watch`/`--changed` option validation, `check` config errors, `--changed`/`--coverage`/`--fail-fast` staged pipeline, all-skips usage errors, and JSON/SARIF/GitHub Actions aggregate reports.
- `compat/tests/test_watch_check_contract.py` — catalog integrity, pinned baseline byte-stability, golden set integrity, pinned-oracle drift, and `GDTOOLS_NATIVE_COMPARE=1` opt-in byte-for-byte native replay (`GDTOOLS_UPDATE_WATCH_CHECK_GOLDENS=1` regenerates goldens).

## Deviations

- None. All phase changes stayed within `Touches`; `gd-tools/`, `compat/src/gdtools_oracle/`, and `compat/goldens/*/baseline.json` are unmodified.
- Two flag combinations (`test --base` without `--changed`, and `test --watch --changed`) deliberately preserve the frozen pre-RM-11 `NoSuchOption` text pinned in `compat/goldens/test_runner/baseline.json`; they are therefore excluded from the new byte-exact additive catalog and remain covered by `compare-native-test-runner` (19/19).

## Notes

- Probe binaries `blood/.blood/bin/{gdscriptprobe,lintprobe,formatprobe,gdtools}` were built into gitignored `.blood/bin/` before running the comparators.
- Full combined verification output was streamed to `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2cefe8f0200151lN84WQH5VIDS.out` (4333 lines, `advice lint` only; exit 0).
- Task-level commit: `7e450e2`; evidence recorded in the following commit.

## Primary verification

Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
Exit code: 0
Result: `blood check` ok; `blood lint` advice-only; `blood test` 499 passed/0 failed; `blood build` ok; `manifest --check` counts total=487; `verify` checked=482; `compare-native-parser` 499; `compare-native-linter` 994; `compare-native-formatter` 490; `compare-native` 98; `compare-native-test-runner` 19; `compare-native-lifecycle` 37; `addon-assets --check` status ok; unittest 331 tests OK (skipped=23) without Godot and 331 tests OK (skipped=7) with `GODOT_BIN`; `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` clean (exit 0). Checkpoint: `99352fa`.
