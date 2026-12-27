# Phase R1 verification — review round-1 fixes

- **Track:** `20261227-native-lifecycle-version-doctor`
- **Branch:** `feat/20261227-native-lifecycle-version-doctor`
- **Scope:** F1–F7 code/test/fixture/golden fixes and F8–F10 documentation/consistency notes from `review.md` (round 1, verdict `BLOCK`).
- **Upstream snapshot integrity:** `gd-tools/` untouched (`git diff --exit-code main -- gd-tools` → exit 0, empty diff).

## Primary verification chain (exact brief command)

Command:

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary .conductor/evidence/oracle_gdtools_wrapper --profile python && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools
```

- **Overall exit code:** `0` — every step in the corrected brief chain passed synchronously in the foreground.
- Both lifecycle comparator profiles report `status: ok`, `checked: 37`, `mismatches: []` across all 7 suites: native binary (`profile: "native"`) and pinned oracle wrapper (`profile: "python"`).

### Per-command exit codes

| Command | Exit | Result |
| --- | --- | --- |
| `cd blood && blood check` | 0 | `ok: check` |
| `cd blood && blood lint` | 0 | 2512 advice-only findings, `warnings: 0`, zero `warning lint[...]` |
| `cd blood && blood test` | 0 | `ok listed=0 picked=328 executed=140 passed=328 failed=0 skipped=0 refused=0 cached=188` |
| `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` (ignored artifact, never committed) |
| `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, `total: 487` (107 `gd-tools`, 380 `upstream-gdtoolkit-4.8.0`) |
| `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `status: ok`, `checked: 482`, `mismatches: []` |
| `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 98`, `mismatches: []` (contract golden vectors unchanged) |
| `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 20`, `mismatches: []` |
| `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 37`, `mismatches: []`, all 7 suites (`version`, `doctor`, `init`, `addons`, `clean`, `install-hooks`, `completion`) |
| `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary .conductor/evidence/oracle_gdtools_wrapper --profile python` | 0 | `status: ok`, `checked: 37`, `mismatches: []`, all 7 suites (raw pinned oracle expectations; see Deviation D1) |
| `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []` (both addons) |
| `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 141 tests in 471.697s — OK` (pinned Godot 4.8) |
| `git diff --exit-code main -- gd-tools` | 0 | empty diff |

### Additional checks

| Command | Exit | Result |
| --- | --- | --- |
| `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `status: ok`, `total: 482`, `written: 0` — regenerated goldens leave the tree unchanged; `git status --short` unchanged after run |
| `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary .conductor/evidence/oracle_gdtools_wrapper --profile python` | 0 | `status: ok`, `checked: 37`, `mismatches: []` — `--profile python` self-verification against pinned oracle wrapper intact |
| `compat/.venv/bin/python -m unittest compat.tests.test_lifecycle_compare -v` | 0 | `Ran 7 tests — OK`, including `test_extra_file_mismatch_reported` (F6), `test_python_profile_keeps_raw_expectations`, `test_committed_baseline_self_verifies_against_python_oracle` |

### Idempotency confirmation

- `doctor_json_fix_repeat` (fixture `doctor_fixed`, argv `["--json", "doctor", "--fix"]`, `expected_files: "__all__"`): second `doctor --fix` produces zero fixed actions and byte-identical files; passed under `compare-native-lifecycle --binary blood/.blood/bin/gdtools` (37/37, 0 mismatches).
- `hooks_repeat` (fixture `hooks_installed`, argv `["--json", "install-hooks", "--all", "--non-interactive"]`, `expected_files: "__all__"`): second `install-hooks` leaves hooks/config byte-identical; passed under the same 37/37 run.
- Blood unit tests in `init_tests.blood` assert a second `register_coverage_autoload` call leaves `project.godot` byte-identical; `install_hooks_tests.blood` asserts no writes on the guarded error paths.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary .conductor/evidence/oracle_gdtools_wrapper --profile python && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools`
- Exit code: `0`
- Result: pass — `blood check` ok; advice-only lint with zero warnings; `328` Blood unit tests passed; build succeeded; `487` corpus entries; `482` goldens verified; `98` CLI contract, `20` test-runner, and `37` native lifecycle vectors matched; `37` oracle-wrapper python-profile lifecycle vectors matched; `addon-assets --check` ok; `Ran 141 tests in 488.366s — OK` with pinned Godot 4.8; `gd-tools/` unchanged.
- Scope: primary ran the exact corrected chain independently on the final tree, confirmed clean working tree, no state or secret violations, and all changes within Phase R1 Touches.

## Findings resolved (F1–F10)

| ID | Severity | Resolution | Verification |
| --- | --- | --- | --- |
| F1 | High | Removed the `outside_project` `GD Toolkit` slot from `doctor_json_checks`; `doctor` and `doctor --fix` always emit 8 native checks inside and outside a project; removed the workaround paragraph from `docs/native-lifecycle.md`; set `doctor_missing_project` expectation to `"doctor-json"` and regenerated lifecycle goldens; rewrote `doctor_tests.blood` to assert native-only checks (no `GD Toolkit`, `"total": 8`) outside a project. | `doctor_tests.blood`, `compare-native-lifecycle` (`doctor_missing_project`, `doctor_json_incomplete`, `doctor_json_invalid_config`, `doctor_json_missing_godot`), `blood test` 328/328 |
| F2 | High | Ported `gd-tools/src/gd_tools/init.py::register_coverage_autoload` into `doctor.blood`: creates `[autoload]` when absent, inserts `_GDTCoverage` as the first entry, fixes a wrong path in place when first, moves a later entry to position 0, preserves other lines, idempotent no-write when correct. Added 3 Blood tests in `init_tests.blood`; documented the oracle-surface deviation in `docs/native-lifecycle.md`. | `init_tests.blood`, `blood test` 328/328 |
| F3 | High | `install_hooks.blood::install_hooks_in_git_repo` checks `.git` (dir or file) at root or any ancestor before any writes; absence emits `install_hooks_failure(root_json, "GdToolsError", 2, "Not a git repository: <root>")` with no files written. Added `.git` to existing hooks fixtures and `hooks_no_git.json` + `hooks_outside_git` vector with native-only transform; `install_hooks_tests.blood` covers exit-2 envelope/stderr and ancestor `.git`. | `install_hooks_tests.blood`, `compare-native-lifecycle` (`hooks_outside_git`, `hooks_all`, `hooks_repeat`), 37/37 |
| F4 | Medium | `doctor.blood::doctor_fix_issues` pushes `DoctorFixAction` only after a successful addon install; `AddonError.Message` goes only to `errors`. Added a `doctor_tests.blood` failure-path test blocking `coverage_core.gd` with a directory and asserting `"Coverage Addon: unable to read ..."` in `errors` and no `"Coverage Addon"` in `fixed`; documented in `docs/native-lifecycle.md`. | `doctor_tests.blood`, `blood test` 328/328 |
| F5 | Medium | `pre_commit.blood` introduces `PreCommitError.MalformedConfig` and parses existing `.pre-commit-config.yaml` before writing `.pre-commit-hooks.yaml`; `run_install_hooks_command` emits structured exit-2 `GdToolsError("Malformed .pre-commit-config.yaml")` with no files written. Added `hooks_bad_config.json` + `hooks_malformed_config` vector with native-only transform and `install_hooks_tests.blood` assertions (config byte-unchanged, no hooks file). | `install_hooks_tests.blood`, `compare-native-lifecycle` (`hooks_malformed_config`), 37/37 |
| F6 | Medium | `lifecycle_compare.py::_run_vector` collects actual files with `_collect_files` and compares sorted union of expected/actual/untouched fixture files; extra files emit `file:<rel>` with `expected: None`. `"__all__"` vectors treat captured `expected_files` as authoritative; non-`__all__` vectors use preexisting fixture files as untouched fallback. Added `test_extra_file_mismatch_reported` (`mode="extra"`). | `unittest compat.tests.test_lifecycle_compare` 7/7, `compare-native-lifecycle` 37/37, `--profile python` wrapper self-verification 37/37 |
| F7 | Medium | `doctor.blood::doctor_legacy_gut_check` sorts directory/suite entries, recurses into nested directories, reports `addons/gut (GUT addon)`, joins artifact groups with `"; "`, caps `GutTest suites:` at 5 with `(+N more)`. Added `doctor_gut_suites.json` (7 nested `GutTest` suites, `.gutconfig.json`, `addons/gut/plugin.cfg`, non-GUT `.gd`) and `doctor_json_gut_legacy` vector; regenerated goldens. Fixed 3 `warning lint[clone_in_loop]` findings in the new helpers. | `blood lint` 0 warnings, `compare-native-lifecycle` (`doctor_json_gut_legacy`), 37/37 |
| F8 | Low | Documented root `--help` omission of the five later lifecycle commands as a compatibility mapping for Phase-1 golden stability (debt F8 / RM-28) in `docs/cli-contract.md` and `docs/native-lifecycle.md`; contract golden vectors unchanged. | `compare-native` 98/98, doc review |
| F9 | Low | Documented `addons status` human header `CLI version: 1.0.0` as an upstream compatibility mapping of native `0.1.0`, while rows and `--json` report `0.1.0` (debt F9 / RM-28) in `docs/native-lifecycle.md`. | `compare-native` 98/98, `compare-native-lifecycle` addons suite |
| F10 | Low | Corrected the inaccurate "intentionally frozen to the contract golden" claim in `docs/cli-contract.md`; documented `_GD_TOOLS_COMPLETE=<shell>_complete` deferred-protocol scope (RM-15, debt F10 / RM-28) in `docs/native-lifecycle.md`. | `compare-native` 98/98, `compare-native-lifecycle` completion suite |

## Acceptance criteria evidence

| AC | Evidence |
| --- | --- |
| AC-1 | `compare-native` 98/98; `compare-native-lifecycle` version suite |
| AC-2 | F1: 8 native checks in and outside a project (`doctor_tests.blood`, `doctor_missing_project`), no `GD Toolkit` name anywhere in `blood/packages` |
| AC-3 | F4 accurate fix accounting + `doctor_json_fix_repeat` idempotency; `doctor_tests.blood` failure path |
| AC-4 | `compare-native-lifecycle` init suite (`init_non_interactive`, `init_skill_dir`, `init_missing_project`) |
| AC-5 | `compare-native-lifecycle` addons suite |
| AC-6 | `compare-native-lifecycle` clean suite (`clean_dry_run`, `clean_artifacts`, `clean_baselines`, `clean_all`) |
| AC-7 | F3 + F5: structured exit-2 `GdToolsError` envelopes outside git and on malformed config, zero writes; `hooks_repeat` idempotency |
| AC-8 | `compare-native-lifecycle` completion suite (4 shells + invalid shell) |
| AC-9 | F2: `init_tests.blood` first-position autoload, no `[autoload]` creation, non-first/wrong-path reordering, idempotent byte-unchanged repeat; `clean --coverage` vector |
| AC-10 | `compare-native-lifecycle` 37/37 native profile; all six comparators + `addon-assets --check` pass; docs corrected (F8–F10) |
| AC-11 | Blood check/lint/test/build + full oracle comparator suite + 141 compat tests with pinned Godot 4.8 pass |

## Deviations

- **D1 (corrected verification command, not a product deviation):** The corrected brief's `--profile python` step targets the pinned oracle wrapper `.conductor/evidence/oracle_gdtools_wrapper` rather than the native binary. `profile="python"` intentionally disables native divergence transforms so raw pinned Oracle expectations (`1.0.0`, `GD Toolkit`, pre-guard `install-hooks` behavior) are preserved for self-verification (`test_python_profile_keeps_raw_expectations`, `test_committed_baseline_self_verifies_against_python_oracle`); applying those raw expectations to the native binary would report the documented divergences. With the corrected brief, `compare-native-lifecycle --binary .conductor/evidence/oracle_gdtools_wrapper --profile python` → exit 0, `checked: 37`, `mismatches: []`, and the native binary's `compare-native-lifecycle --binary blood/.blood/bin/gdtools` → exit 0, `checked: 37`, `mismatches: []`.
- **D2 (oracle surface):** `gd-tools` exposes no `--register-autoload` CLI flag, so F2 autoload semantics are covered by three Blood unit tests in `init_tests.blood` and documented in `docs/native-lifecycle.md`; no lifecycle vector or golden changes for that flag.
- **D3 (native-only expectation transforms):** F3 (`hooks_outside_git`) and F5 (`hooks_malformed_config`) apply documented transforms only when `profile="native"` in `apply_lifecycle_expectations`; raw `profile="python"` captures remain unchanged. Existing install-hooks fixtures include an empty `.git` directory so pinned oracle vectors stay valid; `.git` is not collected as a golden file.
- **D4 (documented debt, non-blocking):** F8/F9/F10 are resolved by documentation/consistency notes without changing contract golden vectors, leaving root `--help`, `addons status` header mapping, and `_GD_TOOLS_COMPLETE` deferred protocol tracked under RM-28 / RM-15.

## Blockers

- None (no permission denials; full corrected verification chain exits 0).
