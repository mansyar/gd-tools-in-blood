# Phase 1 — Full Parity Sweep and Divergence Audit

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: 1
- Date: 2027-01-01
- Branch: `chore/20270101-first-release-parity-sweep-and-packaging`
- Phase base: `bee65d4`
- Toolchain: `blood 0.0.19 (#5e13f0cd, store vintage #c0ae8ad1)`
- Godot: `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` (`4.8.stable.official.6b1d9928d`)

## Environment bootstrap

`compat/.venv` was absent in this worktree; the prebuilt pinned venv from
`/root/projects/gd-tools-in-blood/compat/.venv` was copied locally (gitignored)
and its two `.pth` files rewritten to this worktree's `compat/src` and
`gd-tools/src`. `compat/.venv/bin/python -m gdtools_oracle env --check` reported
`status: ok`, Python 3.11.18, `gdtoolkit 4.8.0`. Dev-only probe binaries
(`gdscriptprobe`, `lintprobe`, `formatprobe`) were built before running the
comparators.

## Full command result table

Every command below ran synchronously in the foreground; each exited before the
next started.

| Layer | Command | Exit | Result summary |
| --- | --- | --- | --- |
| Toolchain pin | `blood --version` | 0 | `blood 0.0.19 (#5e13f0cd, store vintage #c0ae8ad1)` |
| Static (Blood) | `(cd blood && blood check)` | 0 | `ok: check` |
| Lint (Blood) | `(cd blood && blood lint)` | 0 | 4157 lines of pre-existing `advice lint[...]` (`needless_clone`, `unused_needs`, `shadowed_param`, `manual_for_else`, `unmarked_copy`); no errors |
| Unit (Blood) | `(cd blood && blood test)` | 0 | `ok listed=0 picked=501 executed=501 passed=501 failed=0 skipped=0 refused=0` |
| Build | `(cd blood && blood build gdtools.main -o .blood/bin/gdtools)` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Dev probes | `(cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe)` | 0 | all three built |
| Manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`; gd-tools 107, upstream-gdtoolkit-4.8.0 380, total 487 |
| Goldens | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482`, `mismatches: []`, `status: ok` |
| Parser comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499`, `mismatches: []` |
| Linter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 994`, `mismatches: []` |
| Formatter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490`, `mismatches: []` |
| CLI contract comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []` |
| Test-runner comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 19`, `mismatches: []` |
| Lifecycle comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked: 37`, `profile: native`, suites `version,doctor,init,addons,clean,install-hooks,completion`, `mismatches: []` |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, module `blood/packages/gdtools/test_addon_assets.blood` |
| Oracle / baseline immutability | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | clean |
| Compat unittests (offline) | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 336 tests in 527.085s`, `OK (skipped=26)` |
| Compat unittests (live Godot 4.8) | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 336 tests in 609.118s`, `OK (skipped=10)` |

Initial command outputs: `/tmp/opencode/p1-*.out` and `/tmp/opencode/blood-lint.out`.
One transient setup failure occurred before bootstrap: `manifest --check` exited
127 (`No such file or directory`) while `compat/.venv` was missing; resolved by
the local venv bootstrap and re-run cleanly.

## Divergence audit

Every documented divergence entry in `docs/cli-contract.md` ("Intentional
divergences and limits"), `docs/native-test-runner.md` ("Divergences from the
pinned oracle", "Deferred surface", and inline claims), and
`docs/native-watch-and-check.md` ("Flag validation" and frozen compatibility
note) was checked against shipped Blood code and, where relevant, directly
against the pinned Python oracle (`compat/.venv/bin/python -m gd_tools`).

Retained genuine intentional divergences: `migrate` (RM-14) deferred, F8 root
help omission of five lifecycle commands, interactive ANSI styling, standalone
`gdlint`/`gdformat` wrappers, schema-1 JSON caches (lint/format), and sorted
discovery order (RM-21), plus the verified implementation-specific differences
listed below.

| Source | Statement | Verdict | Action |
| --- | --- | --- | --- |
| `docs/cli-contract.md` — No network update/addon checks | Native binary performs no network update/addon checks (`GD_TOOLS_NO_UPDATE_CHECK=1` equivalent) | Genuine, matches pure-Blood code | Retain |
| `docs/cli-contract.md` — Deferred lifecycle surface | Only `migrate` (RM-14) remains unimplemented; all other commands (including RM-11 `check`, `--watch`, `--changed`, coverage, lifecycle) are shipped | Stale phrasing implying multiple deferred slices; root help F8, ANSI styling, standalone `gdlint` omitted from the bullet | Rewrote bullet to name only `migrate` plus F8 root help, ANSI styling, and standalone wrappers (`gdlint`, `gdformat`) |
| `docs/cli-contract.md` — Linter divergences | Structured gdlint config/YAML/path errors exit 2 instead of bare Python tracebacks (`--lint-config bad.yml` upstream: Python `ParserError` traceback exit 1; native: `Error: Invalid gdlint config ...` exit 2); ANSI styling not byte-matched; schema-1 JSON cache instead of SQLite; deterministic bounded-fiber ordering; `--fix` warning + cache bypass | Genuine; `--fix` read-only warning itself is parity, cache bypass is native-only | Retain, clarified `--fix` warning parity and added "no standalone `gdlint` executable" |
| `docs/cli-contract.md` — Formatter divergences | Pure-Blood engine, schema-1 JSON cache, deterministic bounded-fiber ordering, no standalone `gdformat`, no indent CLI/config surface, ANSI/human/help blocks, startup addon warnings, cache-file creation | Mostly genuine; startup addon warnings confirmed (upstream prints `WARNING: ... version file not found ...`, native omits); `Invalid TOML / config produces clean structured ConfigError output without Python TOML parser detail` is stale/misleading (upstream emits structured `Error: Invalid TOML in <file>: <detail>` too; native pins exact bytes on committed vectors and differs only on unpinned parser detail) | Retained genuine divergences; retired the stale TOML/ConfigError sentence |
| `docs/cli-contract.md` — Linux-first; Windows deferred | "Linux is the authoritative platform ... Windows runtime validation is deferred under RM-18" | Stale as an intentional divergence: RM-18 is permanent Windows CI/MSI, not a decision to forgo Windows validation; Windows release packaging/validation is in this track (Phases 3–4) | Retired from divergence list; replaced with "Implementation boundary and platform status" section pointing to `README.md`, `runtime-capabilities.md`, and RM-18 |
| `docs/cli-contract.md` — Discovery traversal order (RM-21) | Native `std.sys.Fs.list` name-sorted traversal; raw `os.walk`/`os.scandir` order not reproduced; additive vector pins sorted order | Genuine accepted divergence | Retain |
| `docs/cli-contract.md` — Simplified human output | Help text and human tables may be simpler where vectors use `exit_only`/`ignore` | Genuine | Retain (cross-referenced with ANSI styling) |
| `docs/cli-contract.md` — Pure-Blood product | Only Blood + declared std capabilities in shipped code; `compat/` dev-only | Accurate implementation boundary, not an upstream CLI divergence | Moved to "Implementation boundary and platform status" section |
| `docs/native-test-runner.md` — Divergence 1 (`_version.txt` `0.1.0\n`) | Both managed addons stamp Blood package version `0.1.0\n` vs upstream `1.0.0\n`; comparator pins marker separately | Genuine, matches shipped code | Retain |
| `docs/native-test-runner.md` — Divergence 2 (embedded addon assets) | Eleven `.gd` files embedded as generated constants checked by `addon-assets --check` | Genuine; `addon-assets --check` exit 0 | Retain |
| `docs/native-test-runner.md` — Divergence 3 (integral floats in protocol integers) | Godot JSON float-valued integers accepted, non-integral rejected | Genuine, matches shipped protocol parsing | Retain |
| `docs/native-test-runner.md` — Divergence 4 (`NativePreflightError`) | Preflight failures use `NativePreflightError`; import failures keep `GdToolsError` | Genuine (`test_preflight.blood:native_preflight_error_code()`) | Retain |
| `docs/native-test-runner.md` — Divergence 5 (synthetic `<process>` result) | Spawn failure/missing run dir yields synthetic `<process>` `engine` result | Genuine (`test_orchestrator.blood`) | Retain |
| `docs/native-test-runner.md` — Divergence 6 (bounded drain on teardown) | ~200 ms drain before SIGKILL | Genuine (`test_process.blood:process_term_grace_ns() == 200_000_000`) | Retain |
| `docs/native-test-runner.md` — Divergence 8 (frozen pre-RM-11 `NoSuchOption`) | Two combinations preserve pinned wording (`test --base` without `--changed`, `test --watch --changed`) | Genuine (`test_command.blood:test_deferred_option_rejection`) | Retain |
| `docs/native-test-runner.md` — Divergence 10 (coverage addon shipped and exercised) | Both addons auto-synced on every `test` run; upstream does not deploy per run | Genuine, verified by real-Godot integration tests | Retain |
| `docs/native-test-runner.md` — Divergence 11 (signal handling) | `std.sys.Signals` watcher maps interrupt to exit 130, no JUnit write | Genuine (`test_process.blood:process_interrupt_signals()`) | Retain |
| `docs/native-test-runner.md` — Divergence 12 (non-byte-exact human table) | Human tables/help simpler where vectors compare exit codes only | Genuine | Retain |
| `docs/native-test-runner.md` — Deferred surface | "Not implemented by this vertical slice (the flags are rejected, not accepted): Stale `REMOVED_COVERAGE_FILES` cleanup beyond `clean --coverage` (RM-12)" | Stale/self-contradictory: every upstream `test` flag is implemented (verified against `python -m gd_tools test --help`), and `clean_removed_coverage_files` in `clean.blood` handles the cleanup | Rewrote section to state no `test` options remain deferred and named `migrate` (RM-14) as the only deferred CLI command |
| `docs/native-watch-and-check.md` — Flag validation table and frozen pre-RM-11 note | Declarative rule table in `test_validation.blood`, two frozen `NoSuchOption` strings | Genuine; all documented messages match shipped `test_validation.blood`, `test_command.blood`, `check_command.blood` | No edit required |
