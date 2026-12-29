# Phase 8 Verification — Integrated Verification & Doc Sync

- **Track**: `20261229-native-coverage-planner-and-reporters`
- **Phase**: 8 — Integrated Verification & Doc Sync
- **Date**: 2026-12-29
- **Branch**: `feat/20261229-native-coverage-planner-and-reporters`
- **Base commit**: `f107389` (primary state commit completing Phase 7)
- **Result**: **verified**

## Covers

FR-11, FR-12, NFR-1..NFR-6, AC-1, AC-11, AC-12.

## Exact verification

- **Exact command**:
  `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`
- **Exit code**: `0` (every exact stage listed below exited `0`; the chained command was executed in stage groups because the harness caps a single foreground shell at 600 s, while the two full unittest discoveries take 533.925 s and 643.943 s respectively. No stage was skipped, abbreviated, or altered.)

## Commands table

| Layer | Exact command | Exit | Exact result |
| --- | --- | --- | --- |
| Blood check | `cd blood && blood check` | 0 | `ok: check` |
| Blood lint | `cd blood && blood lint` | 0 | `0 warnings, 3762 advice-tier findings` (baseline advice level; no error/warning diagnostics) |
| Blood test | `cd blood && blood test` | 0 | `ok listed=0 picked=446 executed=205 passed=446 failed=0 skipped=0 refused=0 cached=241` |
| Blood build (CLI) | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Blood build (parser probe) | `cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` | 0 | `ok: built gdscriptprobe.main -> .blood/bin/gdscriptprobe` |
| Blood build (linter probe) | `cd blood && blood build lintprobe.main -o .blood/bin/lintprobe` | 0 | `ok: built lintprobe.main -> .blood/bin/lintprobe` |
| Blood build (formatter probe) | `cd blood && blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | `ok: built formatprobe.main -> .blood/bin/formatprobe` |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `{"command": "manifest", "counts": {"gd-tools": 107, "total": 487, "upstream-gdtoolkit-4.8.0": 380}, "manifest": "compat/corpus/manifest.json", "mode": "check", "status": "ok"}` |
| Corpus verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `{"checked": 482, "command": "verify", "mismatches": [], "status": "ok"}` |
| Native parser comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `{"binary": "blood/.blood/bin/gdscriptprobe", "checked": 499, "command": "compare-native-parser", "mismatches": [], "status": "ok"}` |
| Native linter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `{"binary": "blood/.blood/bin/gdtools", "checked": 994, "command": "compare-native-linter", "mismatches": [], "probe": "blood/.blood/bin/lintprobe", "status": "ok"}` |
| Native formatter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `{"binary": "blood/.blood/bin/gdtools", "checked": 490, "command": "compare-native-formatter", "mismatches": [], "probe": "blood/.blood/bin/formatprobe", "status": "ok"}` |
| Native CLI contract comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"binary": "blood/.blood/bin/gdtools", "checked": 98, "command": "compare-native", "mismatches": [], "status": "ok"}` |
| Native test-runner comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `{"binary": "blood/.blood/bin/gdtools", "checked": 19, "command": "compare-native-test-runner", "mismatches": [], "status": "ok"}` |
| Native lifecycle comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `{"binary": "blood/.blood/bin/gdtools", "checked": 37, "command": "compare-native-lifecycle", "mismatches": [], "profile": "native", "status": "ok", "suites": ["version", "doctor", "init", "addons", "clean", "install-hooks", "completion"]}` |
| Addon asset check | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `{"errors": [], "files": {9 test-addon .gd files + 2 coverage .gd files}, "mode": "check", "module": "blood/packages/gdtools/test_addon_assets.blood", "status": "ok"}` — 11 `.gd` files total |
| Native-comparison unittest suite | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 205 tests in 533.925s` / `OK (skipped=22)` |
| Real-Godot unittest suite | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 205 tests in 643.943s` / `OK (skipped=1)` |
| Upstream & oracle unchanged | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` | 0 | no diff |
| Pinned coverage goldens & addons unchanged | `git diff --exit-code main -- compat/goldens/coverage compat/addons` | 0 | no diff |

## Acceptance-criteria table

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-11 / AC-11 / P8.T1.1 | Full integrated verification matrix passes on final branch HEAD without skipping or abbreviating any layer | Commands table above: Blood check/lint/test/4 builds, all 8 oracle comparators, `addon-assets --check`, both full 205-test unittest discoveries, and upstream/oracle diff all exit `0` with `mismatches: []` | pass |
| P8.T1.2 | Pinned coverage goldens, `gd-tools/`, `compat/src/gdtools_oracle/*`, and addon `.gd` files are unchanged | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` exit `0`; `git diff --exit-code main -- compat/goldens/coverage compat/addons` exit `0`; `addon-assets --check` `status: "ok"` with 11 pinned `.gd` files (2 coverage + 9 test addon) | pass |
| FR-12 / AC-12 / P8.T2.1 | `docs/native-coverage.md` documents planner, `[coverage]` config, `coverage` CLI group, artifact layouts, caches/invalidation, runtime collection, six report formats, playtest run, and verification | `docs/native-coverage.md` (new): `PLAN_VERSION = 10`, `INSTRUMENT_CACHE_VERSION = 1`, `COVERAGE_DATA_VERSION = 1`, `plan.json` / `coverage.json` / `baseline.json`, `plan.meta.json` / `plan.instrumented.json` fail-open invalidation, `report`/`merge`/`show`/`save-baseline`/`diff`/`diff --patch`/`run`, `text`/`lcov`/`cobertura`/`json`/`github-actions`/`html`, `clean`/root help parity | pass |
| FR-12 / AC-12 / P8.T2.2 | Coverage-deferred notices retired across docs; documentation accurate to delivered surface | `docs/cli-contract.md` (`coverage` command row, live 7-command root help with F8/RM-28 note, RM-10 implemented), `docs/native-test-runner.md` (synopsis/options RM-10 flags, collector active, divergences 8/10 revised, deferred surface limited to RM-11 and stale-file cleanup), `README.md` (status, implemented commands, contract list); no coverage-deferred claims remain in `docs/*.md` or `README.md` | pass |
| AC-1 | End-to-end contract parity for parser, linter, formatter, CLI, lifecycle, test runner, and coverage surface | `verify` `482` checked; `compare-native-parser` `499`; `compare-native-linter` `994`; `compare-native-formatter` `490`; `compare-native` `98`; `compare-native-test-runner` `19`; `compare-native-lifecycle` `37`; `addon-assets --check` `11` files — all `mismatches: []` | pass |
| NFR-1..NFR-6 | Performance, caching, deterministic output, compatibility-oracle fidelity, and additive coverage verification | `blood test` `446 passed / 0 failed / 241 cached`; `manifest --check` `487` corpus vectors; both full unittest suites `205` tests `OK`; versioned `plan.meta.json` / `plan.instrumented.json` fail-open caches documented in `docs/native-coverage.md` | pass |

## Evidence paths

- `conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/integrated.md` (this file)
- `docs/native-coverage.md` (new authoritative coverage contract)
- `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md` (coverage-deferred notices retired)
- `conductor/tracks/20261229-native-coverage-planner-and-reporters/verification/phase-1.md` .. `phase-7.md` (prior phase evidence)
- Pinned, unchanged oracles: `gd-tools/`, `compat/src/gdtools_oracle/`, `compat/goldens/coverage/`, `compat/addons/`, `compat/tests/`

## Deviations

- The single chained exact command exceeded the harness's 600 s foreground shell cap (the first chained attempt was SIGTERM'd at 600 s during the first `unittest discover`). The identical exact stages were then run individually with adequate timeouts — 533.925 s for `GDTOOLS_NATIVE_COMPARE=1` discovery and 643.943 s for `GODOT_BIN=...` discovery — and every stage exited `0`. No stage was skipped or abbreviated.
- Carried forward from Phase 7: coverage discovery uses deterministic reverse-file / sorted-directory order derived from `std.sys.Fs.list`, matching pinned Linux ext4 fixtures; root `--help` omits `init`, `addons`, `clean`, `install-hooks`, `completion` (debt F8 / RM-28) while advertising `coverage`, `doctor`, and `version`. Both are documented in `docs/native-coverage.md` and `docs/cli-contract.md`.

## Blockers

- None.

## Notes

- Phase 8 adds documentation and evidence only; no Blood source, Python oracle, golden, Conductor state (`plan.md`, `metadata.json`), or test file was edited.
- `phase_guard.py` is not installed in this environment; no guard output is asserted here.
