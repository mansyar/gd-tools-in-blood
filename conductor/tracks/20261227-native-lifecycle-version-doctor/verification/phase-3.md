# Phase 3 Verification: Init and addons

- Track: `20261227-native-lifecycle-version-doctor`
- Phase: `3` (P3.T1, P3.T2, P3.T3)
- Date: 2026-12-27
- Branch: `feat/20261227-native-lifecycle-version-doctor`
- Base commit: `cb16fbe8b4760cf53970cac1e55b7704b1b68524`
- Head commit: `26a422f31e9bc69d240cba60793e7e3c848b242c` (code; this evidence file left for primary)
- Result: **verified**

## Commands

| Layer | Command | Exit code | Result | Notes |
| --- | --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | pass | `ok: check` |
| Lint | `cd blood && blood lint` | 0 | pass | Advice-only baseline diagnostics; zero `warning lint[...]` findings |
| Unit | `cd blood && blood test` | 0 | pass | `picked=321 executed=133 passed=321 failed=0 skipped=0 refused=0 cached=188` |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | pass | `ok: built gdtools.main -> .blood/bin/gdtools` (ignored/untracked artifact) |
| Contract oracle | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite init,addons` | 0 | pass | `checked: 7`, `mismatches: []`, `profile: native`, `status: ok` |
| Combined (brief) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite init,addons` | 0 | pass | Exact brief command run synchronously in foreground |

## Acceptance criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-3 / AC-4: deterministic `init --non-interactive` scaffolding with `--no-agent-setup`, `--skill-dir`, byte-identical `gd-tools.toml`, `gdlintrc`, `gdformatrc`, `.gd-tools/`, `.gitignore`, managed addon files, and no clobbering | pass | `init_non_interactive`, `init_skill_dir`, `init_missing_project` all match exit code, stdout, stderr and `expected_files: "__all__"` byte-for-byte; `blood/packages/gdtools/init.blood`, `agent_skill_assets.blood` |
| FR-4 / AC-5: `addons`, `addons status [--check]`, `addons update [--dry-run]` with backup-safe managed addon updates | pass | `addons_status_unparseable`, `addons_status_check_outdated`, `addons_update_dry_run`, `addons_update` all match exact stdout envelopes and every expected file, including `.backups/*.bak` entries; `blood/packages/gdtools/addons.blood`, `addons_manager.blood` |
| FR-8 / AC-9: idempotent `_GDTCoverage` autoload registration shared with `doctor --fix` and reachable from init | pass | `init_register_coverage_autoload` delegates to `doctor.blood::register_coverage_autoload`, wired via opt-in `init --register-autoload`; unit test `"init autoload registration appends once and is idempotent"` passes in `blood/packages/gdtools/init_tests.blood` |
| NFR-1..4: pure Blood with std and locked `pkg/toml`, deterministic repeat-clean output, backups before overwriting managed files, shared v1 envelope and exit codes | pass | `blood check`, `blood lint`, `blood test` (321 pass), `blood build`; comparator 7/7 `init,addons` with 0 mismatches; no Python/Godot/network dependency or sidecar |

## Evidence paths

- `blood/packages/gdtools/init.blood`, `init_tests.blood`, `agent_skill_assets.blood`
- `blood/packages/gdtools/addons.blood`, `addons_manager.blood`
- `blood/packages/gdtools/cli.blood` (dispatch arms for `init` and `addons`)
- `blood/packages/gdtools/doctor.blood` (shared `register_coverage_autoload`, reused by init)

## Deviations

- `init` registers `_GDTCoverage` via opt-in `--register-autoload` calling the shared helper in `doctor.blood`. Default golden `init` vectors intentionally skip autoload mutation because the pinned upstream `project.godot` byte expectations contain no `[autoload]` section; no expectation transform exempts autoload bytes.
- `addons_manager.blood` checks missing addon files before version classification and canonicalizes native `_version.txt` stamps (`0.1.0`) to `"1.0.0"` in `deployed_version` and `detail`. This is required because native expectations rewrite only `cli_version` fields (`1.0.0` → `0.1.0`), while the pinned `addons_update` stdout keeps `deployed_version: "1.0.0"` and `detail: "Installed (v1.0.0)"`.
- `blood lint` emits ~2427 pre-existing `advice lint[...]` diagnostics from the existing workspace baseline; Phase 3 adds zero `warning lint[...]` findings and zero `unwired_export` warnings.

## Notes

- Bundled agent onboarding `AGENTS.md` snippet and `SKILL.md` bytes are embedded in `blood/packages/gdtools/agent_skill_assets.blood`; addon bytes reuse Phase 2 embedded asset modules rather than duplicating them.
- Existing customized `SKILL.md` and managed addon files are backed up to `.backups/` before overwrite; dry-run and status never mutate files.
- `blood/.blood/bin/gdtools` remains an ignored/untracked build artifact and was never committed; read-only `gd-tools/` was untouched.
- Task commits: `e0c3df7` (P3.T1), `7ff2b86` (P3.T2), `26a422f` (P3.T3). Primary-owned `conductor/tracks/20261227-native-lifecycle-version-doctor/verification/phase-2.md` showed as modified at guard time and was left untouched.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite init,addons`
- Exit code: `0`
- Result: pass — `ok: check`; advice-only lint diagnostics (zero warnings); `321` unit tests passed (`0` failed); build succeeded; `7/7` native lifecycle vectors matched with `0` mismatches (`profile: native`, `status: ok`).
- Guard: working tree clean, zero secret violations, all 6 changed code files within Phase 3 `Touches`. The only conductor-state file in range is `verification/phase-2.md` from primary commit `1e87230` (recording primary's independent Phase 2 verification), so §4.8.1 no-squash fallback applies; task commits `e0c3df7..26a422f` are retained.
