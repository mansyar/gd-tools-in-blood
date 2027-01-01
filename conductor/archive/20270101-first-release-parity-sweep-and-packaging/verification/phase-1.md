# Phase 1 Verification — Full Parity Sweep and Divergence Audit

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: 1
- Date: 2027-01-01
- Branch: `chore/20270101-first-release-parity-sweep-and-packaging`
- Phase base: `bee65d4`
- Head commit: `b67cfd3` (task commit; evidence commit follows)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | All 16 checks passed (see `parity-sweep.md` for full per-command result table) |
| Blood toolchain pin | `blood --version` | 0 | `blood 0.0.19 (#5e13f0cd, store vintage #c0ae8ad1)` |
| Static (Blood) | `(cd blood && blood check)` | 0 | `ok: check` |
| Lint (Blood) | `(cd blood && blood lint)` | 0 | 4157 advice-only lines; no errors |
| Unit (Blood) | `(cd blood && blood test)` | 0 | `picked=501 executed=501 passed=501 failed=0 skipped=0 refused=0` |
| Build | `(cd blood && blood build gdtools.main -o .blood/bin/gdtools)` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Dev probes | `(cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe)` | 0 | all three built |
| Manifest / goldens | `manifest --check`, `verify` | 0 | total 487; `checked: 482`, `mismatches: []` |
| Six comparators | `compare-native-parser`, `compare-native-linter`, `compare-native-formatter`, `compare-native`, `compare-native-test-runner`, `compare-native-lifecycle` | 0 | 499 / 994 / 490 / 98 / 19 / 37 vectors; all `mismatches: []` |
| Addon assets | `addon-assets --check` | 0 | `status: ok` |
| Compat unittests (offline) | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 336 tests in 497.519s`, `OK (skipped=26)` |
| Compat unittests (live Godot 4.8) | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 336 tests in 608.369s`, `OK (skipped=10)` |
| Upstream / baseline immutability | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | clean |

Exact combined verification output:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d1349d76001ymnfKaKKTgCpMf.out`

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-1 / AC-1 | Every comparator, offline unittest suite, and live Godot 4.8 discovery passes with zero mismatches | `parity-sweep.md` command table; `verify` 482, parser 499, linter 994, formatter 490, contract 98, test-runner 19, lifecycle 37; 336 unittests offline and with Godot 4.8 | Pass |
| FR-2 / AC-2 | Divergence statements match shipped behaviour; stale shipped divergences retired, only genuine intentional divergences retained | `parity-sweep.md` divergence audit table; `docs/cli-contract.md` and `docs/native-test-runner.md` edits in `b67cfd3`; `docs/native-watch-and-check.md` audited with no stale entries | Pass |
| NFR-2 | Live Godot 4.8 discovery runs with pinned `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` | `Ran 336 tests ... OK (skipped=10)` | Pass |
| NFR-4 / AC-8 | Underlying Python oracle, pinned goldens, and addon assets untouched | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` exit 0; `addon-assets --check` `status: ok` | Pass |
| AC-11 | Blood toolchain pinned at `0.0.19`; `blood check`, `blood lint`, `blood test`, `blood build gdtools.main` pass | `blood --version` reports `0.0.19`; 501/501 Blood tests passed; build ok; lint advice-only exit 0 | Pass |

## Evidence Paths

- `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-1.md`
- `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/parity-sweep.md`
- `/tmp/opencode/p1-*.out`, `/tmp/opencode/blood-lint.out` (initial per-command runs)
- `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d1349d76001ymnfKaKKTgCpMf.out` (exact combined command after doc edits)

## Deviations

- `compat/.venv` was missing in this worktree and was bootstrapped locally by copying the pinned prebuilt venv from `/root/projects/gd-tools-in-blood/compat/.venv` and rewriting its two `.pth` files to point at this worktree's `compat/src` and `gd-tools/src`; the venv is gitignored and no tracked oracle files changed.
- `blood lint` emits 4157 pre-existing advice-only diagnostics and exits `0`; no advice cleanup was attempted.
- The exact combined verification command exceeded the 600 s foreground cap and moved to the background (shell `sh_2d1349d76001ymnfKaKKTgCpMf`); its completion was awaited before recording results.
- `docs/native-watch-and-check.md` was audited but required no edits; Touches permits but does not require modifying every listed file.

## Notes

- Retired stale divergence claims: the formatter's "Invalid TOML / config produces clean structured `ConfigError` output without Python TOML parser detail", "Linux-first; Windows deferred under RM-18" as an intentional divergence, and `docs/native-test-runner.md`'s "Deferred surface" note claiming unimplemented test flags / RM-12 cleanup. The "Pure-Blood product" statement was moved out of the divergence list into a new "Implementation boundary and platform status" section.
- Retained genuine intentional divergences: `migrate` (RM-14), F8 root help omission of five lifecycle commands, interactive ANSI styling, standalone `gdlint`/`gdformat` wrappers, schema-1 JSON caches, and sorted discovery order (RM-21), plus verified implementation-specific differences in linter, formatter, and test runner.
- Task commit: `b67cfd3`; evidence path relocation commit: `b653244`.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- Exit code: `0`
- Output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d1481284001UE9gFDH5lzB600.out`
- Summary: `ok: check`, 501/501 Blood tests, `ok: built gdtools.main`, manifest 487, verify 482, parser 499, linter 994, formatter 490, contract 98, test-runner 19, lifecycle 37, addon-assets `status: ok`, 336 offline unittests `OK (skipped=26)`, 336 live Godot 4.8 unittests `OK (skipped=10)`, baseline diff clean.
