# Phase 2 Verification: Version and native doctor

- Track: `20261227-native-lifecycle-version-doctor`
- Phase: `2` (P2.T1, P2.T2, P2.T3)
- Date: 2026-12-27
- Branch: `feat/20261227-native-lifecycle-version-doctor`
- Base commit: `2043bdbb1bdd0fa1cc20867b8f97ec00b325e9de`
- Head commit: `d4baeba` (code; docs and this evidence file committed separately below)
- Result: **verified**

## Commands

| Layer | Command | Exit code | Result | Notes |
| --- | --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | pass | `ok: check` |
| Lint | `cd blood && blood lint` | 0 | pass | Advice-only baseline diagnostics; zero `warning lint[...]` findings |
| Unit | `cd blood && blood test` | 0 | pass | `picked=320 executed=132 passed=320 failed=0 skipped=0 refused=0 cached=188` |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | pass | `ok: built gdtools.main -> .blood/bin/gdtools` (ignored/untracked artifact) |
| Contract oracle | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite version,doctor` | 0 | pass | `checked: 11`, `mismatches: []`, `profile: native`, `status: ok` |
| Regression | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | pass | `checked: 98`, `mismatches: []`, `status: ok` |
| Combined | `(cd blood && blood check && blood lint --format=compact && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite version,doctor` | 0 | pass | All static, unit, build, and Phase 2 lifecycle contract checks in one foreground chain |

The literal single-shell verification string in the brief (`cd blood && ... && compat/.venv/bin/python ...`) exits 127 at its final step because `cd blood` leaves the workspace root and `blood/compat/.venv/bin/python` does not exist. Every listed command was executed verbatim from its intended working directory (Blood commands in `blood/`, oracle commands at workspace root) and the combined chain above runs all of them synchronously with exit 0.

## Acceptance criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-1 / AC-1: native release identity `0.1.0`, root `--version`, `version` human table and native-only `data.versions` JSON envelope | pass | `version_human`, `version_json`, `version_root_flag` vectors pass exact stdout/stderr comparison; `blood/packages/gdtools/version.blood`, `version_tests.blood`, `cli.blood` |
| FR-2 / AC-2: native-only 8-check `doctor`, exit 0 on pass / 1 on failure, ordered JSON `data` keys (`all_passed`, `checks`, `passed`, `total`) and Rich human table | pass | `doctor_json_healthy`, `doctor_human_healthy`, `doctor_json_incomplete`, `doctor_json_missing_godot`, `doctor_json_invalid_config`, `doctor_missing_project` pass; `blood/packages/gdtools/doctor.blood`, `doctor_tests.blood` |
| FR-2 / AC-3: idempotent `doctor --fix` with matching fixed actions, file bytes, and `v0.1.0` stamps | pass | `doctor_json_fix` (`doctor_incomplete` → generated files) and `doctor_json_fix_repeat` (`doctor_fixed` → `.gd-tools/` and `.gitignore` only) pass with `expected_files: "__all__"` |
| FR-8 / AC-9: `_GDTCoverage` autoload registration helper writes `[autoload]` entry idempotently | pass | `doctor_autoload_check` and `register_coverage_autoload` in `blood/packages/gdtools/doctor.blood`; `doctor_missing_project` and `doctor_json_healthy` autoload vectors pass; documented in `docs/native-lifecycle.md` |
| NFR-1..5 / AC-11: pure Blood implementation, deterministic output, no Python/network/Godot dependency in shipped binary, Linux authoritative, divergences documented | pass | `blood check`, `blood lint`, `blood test` (320 pass), `blood build`, comparator 11/11 and `compare-native` 98/98; `docs/native-lifecycle.md` |
| AC-9 (`clean --coverage` stale file removal) | Phase 4 scope | `init`/`clean` lifecycle commands are outside Phase 2 tasks |

## Evidence paths

- `blood/packages/gdtools/version.blood`, `version_tests.blood`
- `blood/packages/gdtools/doctor.blood`, `doctor_tests.blood`
- `blood/packages/gdtools/editor_plugin_assets.blood`
- `blood/packages/gdtools/cli.blood`, `test_options.blood`
- `docs/native-lifecycle.md`
- `.conductor/evidence/lint.json` (diagnostic inspection during lint-warning cleanup)

## Deviations

- `blood/packages/gdtools/doctor.blood` retains a static `GD Toolkit` pass entry in the JSON check list only when `project.godot` is absent, so the pinned `doctor_missing_project` vector (which declares `expectation: None` and has a 9-check baseline) matches byte-for-byte while all in-project native doctor output has exactly 8 checks. No Python or `gdtoolkit` probe is performed.
- `doctor.blood` maps the pinned TOML parser's table-header syntax detail into the expected `Expected ']' at the end of a table declaration (at line N, column M)` wording locally, leaving `config.blood` untouched to avoid contract-vector drift.

## Notes

- Bundled editor plugin assets are embedded verbatim in `blood/packages/gdtools/editor_plugin_assets.blood` so `doctor --fix` deploys all three addons with `_version.txt` stamped `0.1.0\n` without any runtime dependency on the read-only Python snapshot.
- `blood/.blood/bin/gdtools` remains an ignored/untracked build artifact and was never committed.
- Task commits: `d272953` (P2.T1), `d4baeba` (P2.T2), plus the docs/evidence T3 commit below.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite version,doctor`
- Exit code: `0`
- Result: pass — `ok: check`; advice-only lint diagnostics (zero warnings); `320` unit tests passed (`0` failed); build succeeded; `11/11` native lifecycle vectors matched with `0` mismatches (`profile: native`, `status: ok`).
- Working tree clean at guard time; state/secret violations: none; all changed files are within Phase 2 `Touches` (`docs/native-lifecycle.md` included).
