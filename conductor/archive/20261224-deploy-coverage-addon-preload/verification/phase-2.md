# Phase 2 Verification — Regression Proof on a Fresh Project, Comparator Surface, and Provenance

- **Track:** 20261224-deploy-coverage-addon-preload
- **Phase:** 2 — Regression Proof on a Fresh Project, Comparator Surface, and Provenance
- **Date:** 2026-12-24
- **Branch:** `fix/20261224-deploy-coverage-addon-preload`
- **Base commit:** `98562b984d5a18f186f628da89344fcd9670b441`
- **Head commit:** `cc8c4cf`
- **Result:** verified

## Summary

The original fresh-project defect is covered by a real-Godot regression scenario,
the compat harness no longer pre-stages the coverage addon, the installed-addon
comparator checks the coverage addon against the pinned snapshot, and docs and
provenance record both managed addons.

- `compat/tests/test_native_test_runner_integration.py`: removed
  `stage_coverage_addon` and its constants/call. Every scenario starts from
  `copy_native_test_project` with **no** `addons/` directory and relies only on
  the CLI's own sync; `assert_managed_addons_synced()` asserts both addons, both
  `_version.txt` markers (`0.1.0\n`), the nine test-addon files (baseline
  hashes/sizes), and the two coverage files (pinned snapshot hashes/sizes).
  The new `GODOT_BIN`-gated
  `test_fresh_project_without_addons_runs_suites_and_deploys_both_addons`
  asserts no pre-existing `addons/`, runs `--json test --tag ordering`, and
  pins exit 0, `status: "passed"`, 2 total / 2 passed / 0 failed / 0 skipped,
  no compile errors, both coverage file digests/sizes, both markers, and the
  test addon deployment.
- `compat/src/gdtools_oracle/test_runner_compare.py`: the installed-addon
  comparator now checks the coverage snapshot files
  (`gd-tools/src/gd_tools/addons/gd-tools-coverage/coverage.gd`,
  `coverage_core.gd`) by SHA-256/size via `coverage_addon_expectations(root)`
  and pins both `_version.txt` markers separately to `ADDON_VERSION_MARKER`
  (`"0.1.0\n"`) via `ADDON_VERSION_RELATIVE_PATHS`.
- `compat/tests/test_test_runner_compare.py`: tiny fixture/baseline updated for
  the dual addons/markers, coverage mismatch surfaces, and the 11 `.gd`
  expectations.
- Docs/provenance updated: `docs/native-test-runner.md`, `compat/README.md`,
  `compat/NOTICE`, `blood/README.md`.

### Fresh-project full-fixture nuance

The new scenario uses `--tag ordering` (2 passing suites) because the full
fixture intentionally contains failing and skipped tests. The existing
default-run scenario pins the full fixture's real totals: exit 1,
`status: "failed"`, 12 total / 8 passed / 2 failed / 2 skipped (intentional
`PassFailSkipSuite.test_fails` and `PerTestTimeoutSuite.test_times_out`), with
no compile errors. Before the Phase 1 fix, a copy with no addons failed at
compile time (`SCRIPT ERROR: Parse Error: Preload file
"res://addons/gd-tools-coverage/coverage_core.gd" does not exist` /
`Compile Error: Failed to compile dep` at
`res://addons/gd-tools-test/gd_tools_native_coverage.gd:15`), exit 2,
`status: "error"`, 10 failed / 8 passed / 2 skipped, and
`addons/gd-tools-coverage` absent (captured in `/tmp/opencode/rm26-check/proj`
and `/tmp/opencode/rm26-check/stderr.txt`).

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| focused unit | `compat/.venv/bin/python -m unittest compat/tests/test_test_runner_compare.py -v` | 0 | `Ran 9 tests ... OK` |
| focused integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest compat/tests/test_native_test_runner_integration.py -v` | 0 | `Ran 16 tests ... OK` |
| audit | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `"status": "ok"`; both modules match snapshot (11 `.gd` hashes/sizes); test-addon hashes unchanged |
| audit | `git diff --exit-code 406628d -- blood/packages/gdtools/test_addon_assets.blood compat/goldens` | 0 | empty diff: nine test-addon assets and goldens unchanged |
| audit | `git diff --name-status 406628d -- gd-tools` + `git status --short -- gd-tools` | 0 | empty: upstream snapshot untouched |
| audit | `blood/.blood/bin/gdtools -p compat/fixtures/native_test_project test --coverage` | 2 | `Error: No such option '--coverage'.` |
| audit | deferred flags loop (see Notes) | 2 each | all 20 flags + `init` exit 2 |
| static | `blood check` | 0 | `ok: check` |
| static | `blood lint` | 0 | advice-only; zero `warning lint[` diagnostics |
| unit | `blood test` | 0 | `ok listed=0 picked=234 executed=94 passed=234 failed=0 skipped=0 refused=0 cached=140` |
| build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| smoke | `.blood/bin/gdtools --smoke` | 0 | `gdtools-dev-smoke-ok` |
| contract | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `"status": "ok"`, `total: 487` (gd-tools 107, upstream-gdtoolkit 380) |
| contract | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `"status": "ok"`, `total: 481`, **`written: 0`** |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 481`, `mismatches: []` |
| integration | `GODOT_BIN=... compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 113 tests in 541.275s — OK` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 20`, `mismatches: []` |
| gate | `git diff --exit-code -- compat/goldens` | 0 | empty diff (no golden drift) |

Exact Phase 2 full chain (one foreground/backgrounded shell line from repo
root, completed exit 0):

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && git diff --exit-code -- compat/goldens
```

## Primary verification

The primary independently reran the exact Phase 2 verification chain after
accepting the subagent's commits (`ae0fe5c`, `cc8c4cf`) at checkpoint candidate
`cc8c4cf`, before squashing and updating Conductor state. The chain completed
with `CHAIN_EXIT=0` (log:
`/tmp/opencode/phase2-primary.log`, saved from background shell
`sh_2a6eae827001nPQYAOdd3dnEVA`):

- `blood check` ok; `blood lint` zero `warning lint[` diagnostics;
  `blood test` picked=234 passed=234 failed=0 skipped=0;
  `blood build gdtools.main` built `blood/.blood/bin/gdtools`;
  `.blood/bin/gdtools --smoke` printed `gdtools-dev-smoke-ok`.
- `manifest --check` ok, total 487; `generate` status ok, total 481,
  `written: 0`; `verify` checked 481, `mismatches: []`.
- `GODOT_BIN=... unittest discover -s compat/tests` -- `Ran 113 tests in 485.632s`, `OK`.
- `compare-native` checked 98, `mismatches: []`;
  `compare-native-test-runner` checked 20, `mismatches: []`.
- `git diff --exit-code -- compat/goldens` exited 0 (no golden drift).
- Working tree before state edits contained only the untracked
  `conductor/tracks/20261224-deploy-coverage-addon-preload/verification/phase-2.md`;
  commits `ae0fe5c` (P2.T1) and `cc8c4cf` (P2.T2) are confined to the brief's
  `Touches`, with `gd-tools/` and `compat/goldens` untouched. The temporary
  log and evidence paths named here are verification artifacts, not product
  dependencies.

===

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-6 | Fresh-project copy with no `addons/` runs real Godot 4.8 with exit 0 and no compile errors | `test_fresh_project_without_addons_runs_suites_and_deploys_both_addons` (exit 0, 2/2 passed, zero engine errors); full chain compat run `Ran 113 tests in 541.275s — OK` | pass |
| FR-7 | Compat E2E harness no longer stages coverage addon | `stage_coverage_addon`/`COVERAGE_ADDON_FILES` removed from `test_native_test_runner_integration.py`; `setUp` only copies fixture with no `addons/`; scenarios assert both addons synced | pass |
| FR-8 | Docs/provenance describe both addons, file sets, marker divergence, deferred autoload/coverage | `docs/native-test-runner.md` (managed addons table, sync semantics, coverage preload rationale, fresh-project proof, divergences), `compat/README.md`, `compat/NOTICE`, `blood/README.md`; RM-10/RM-12 deferred | pass |
| NFR-2 | Deterministic order/idempotence | Phase 1 unit matrix; integration sync assertions; full chain `blood test` 234 passed / 0 failed | pass |
| NFR-4 | Small temp fixtures, no committed binaries | Integration tests copy small fixture to temp dirs; `git status` shows no binaries; oracle tests use temp roots | pass |
| NFR-5 | Quality gates | full chain all exit 0: `blood check`, `blood lint` (zero warnings), `blood test`, build+smoke, manifest/generate/verify, compat 113 tests, both comparators, goldens diff | pass |
| AC-1 | Fresh-project run exits 0, no `Compile Error`, real totals | new regression test asserts exit 0, `status: "passed"`, 2 total / 2 passed / 0 failed / 0 skipped, `errors: []`; full-fixture default run pins 12/8/2/2 exit 1 with intentional failures only | pass |
| AC-4 | Regression fails before fix, passes after, no harness pre-staging | Pre-fix `/tmp/opencode/rm26-check/stderr.txt` compile error/exit 2; new scenario passes after fix; harness removed pre-staging | pass |
| AC-5 | Docs/provenance and full verification chain pass with evidence | docs edits committed in `cc8c4cf`; full chain log + this file | pass |

## Evidence Paths

- Pre-fix reproduction: `/tmp/opencode/rm26-check/proj`, `/tmp/opencode/rm26-check/stderr.txt`
- Full chain log:
  `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2a6dfc790001CO7kB5FxCSdRQF.out`
  (all layers scrolled to completion, final `git diff --exit-code` empty)
- Phase 1 evidence: `conductor/tracks/20261224-deploy-coverage-addon-preload/verification/phase-1.md`

## Deviations

None. All changed files are inside the brief's `Touches`. No manual edits to
`compat/goldens/**`; no edits to `gd-tools/` or Conductor state files except
this evidence file.

## Notes

- Fresh-project scenario totals pinned: exit 0, `status: "passed"`, 2 total,
  2 passed, 0 failed, 0 skipped, no `Compile Error`/`Failed to compile dep`,
  `coverage.gd` 21634 B `4c991eb3035c85e6dcb010a9502a0b2f1a13e4f1be12d922fb7fffd9fc24d237`,
  `coverage_core.gd` 22301 B `227aece5e13b9bfd7696588ac1212ee22bc31d571c1a362813c218c882c35914`,
  both `_version.txt` = `0.1.0\n`.
- Default full-fixture run pins 12 total / 8 passed / 2 failed / 2 skipped,
  exit 1, `status: "failed"` (intentional fixture failures; no compile errors).
- Pre-fix counterpart: exit 2, `status: "error"`, 10 failed / 8 passed /
  2 skipped, compile error at `gd_tools_native_coverage.gd:15`, no coverage
  addon. The new fresh-project test uses `--tag ordering` (2 tests) because the
  full fixture intentionally fails; the default-run test covers the real
  full-fixture totals.
- Deferred CLI flags audit (`blood/.blood/bin/gdtools -p compat/fixtures/native_test_project test <flag>`):
  `--coverage`, `--min`, `--min-branch`, `--show-uncovered`, `--no-cache`,
  `--watch`, `--changed`, `--shard`, `--random-order`, `--snapshot-check`,
  `--snapshot-update`, `--isolate`, `--strict-orphans`, `--compact`,
  `--durations`, `--parallel`, `--base`, `--seed`, `--exitfirst`, `-x` all exit
  2; `init` subcommand exits 2. `--coverage` stderr:
  `Error: No such option '--coverage'.`
- Native-only audit: grep over touched product Blood files
  (`test_addon.blood`, `test_command.blood`, `coverage_addon_assets.blood`)
  finds only provenance comments/upstream identifiers and embedded GDScript
  addon bytes; no Python, `compat/`, or `gd-tools/` runtime reference.
- Commits: P2.T1 `ae0fe5c`
  (`feat(compat): prove fresh-project coverage addon deployment`), P2.T2
  `cc8c4cf` (`docs: document coverage addon deployment and provenance`). This
  evidence file is left uncommitted for the primary's state commit.
