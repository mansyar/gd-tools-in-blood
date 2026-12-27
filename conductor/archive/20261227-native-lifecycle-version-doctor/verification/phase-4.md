# Phase 4 Verification: Clean, install-hooks, and completion

- Track: `20261227-native-lifecycle-version-doctor`
- Phase: `4` (P4.T1, P4.T2, P4.T3)
- Date: 2026-12-27
- Branch: `feat/20261227-native-lifecycle-version-doctor`
- Base commit: `7c4e9f2f5096aec44426e50f314045309bd064d3`
- Head commit: `b761b2b` (code and docs; this evidence file left for primary)
- Result: **verified**

## Commands

| Layer | Command | Exit code | Result | Notes |
| --- | --- | --- | --- | --- |
| Static | `cd blood && blood check` | 0 | pass | `ok: check` |
| Lint | `cd blood && blood lint` | 0 | pass | Advice-only baseline diagnostics; zero `warning lint[...]` findings in Phase 4 modules |
| Unit | `cd blood && blood test` | 0 | pass | `picked=321 executed=133 passed=321 failed=0 skipped=0 refused=0 cached=188` |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | pass | `ok: built gdtools.main -> .blood/bin/gdtools` (ignored/untracked artifact) |
| Contract oracle | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite clean,install-hooks,completion` | 0 | pass | `checked: 16`, `mismatches: []`, `profile: native`, `status: ok` (5 clean + 6 install-hooks + 5 completion vectors; brief's "17" was approximate) |
| Combined (brief) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite clean,install-hooks,completion` | 0 | pass | Exact brief command run synchronously in foreground |
| Extra regression | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | pass | Full lifecycle suite `checked: 34`, `mismatches: []` across all 7 suites |
| Extra regression | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | pass | Contract vectors `checked: 98`, `mismatches: []` |

## Acceptance criteria

| Criterion | Status | Evidence |
| --- | --- | --- |
| FR-5 / AC-6: `clean` inventory, targeted removal flags (`--coverage`, `--artifacts`, `--baselines`, `--cache`, `--snapshots`, `--all`), `--dry-run`, deterministic order, strict `.gd-tools/` scope | pass | `clean_inventory`, `clean_dry_run`, `clean_artifacts`, `clean_baselines`, `clean_all` match exact stdout envelopes and `expected_files: "__all__"`; `blood/packages/gdtools/clean.blood` |
| FR-6 / AC-7: idempotent `install-hooks` writing `.pre-commit-hooks.yaml` and merging `.pre-commit-config.yaml` with backups and foreign-repo preservation | pass | `hooks_all`, `hooks_repeat`, `hooks_selected`, `hooks_default`, `hooks_empty_selection`, `hooks_unknown_hook` match exact exit codes, envelopes, stderr and expected files; `blood/packages/gdtools/install_hooks.blood`, `pre_commit.blood` |
| FR-7 / AC-8: `completion` scripts for `bash`, `zsh`, `fish`, `powershell` plus `BadParameter` invalid-shell envelope | pass | `completion_bash`, `completion_zsh`, `completion_fish`, `completion_powershell` match exact stdout and empty stderr; `completion_invalid` matches exit 2 and BadParameter envelope; `blood/packages/gdtools/completion.blood` |
| FR-8 / AC-9: legacy `REMOVED_COVERAGE_FILES` (`pre_run_hook.gd`, `post_run_hook.gd`) backed up and removed by `clean --coverage` | pass | `clean_removed_coverage_files` in `blood/packages/gdtools/clean.blood` copies each stale file to `addons/gd-tools-coverage/.backups/<file>.bak` before removal via `std.sys.Fs.copy_file`/`remove`; no golden fixture contains those files, so goldens are unaffected |
| NFR-1, NFR-3, NFR-4: pure Blood with std and locked `pkg/toml`/`pkg/yaml`, backups before overwrite, no mutation from inventory/`--dry-run`, shared v1 JSON envelope and exit codes | pass | `blood check`, `blood lint`, `blood test` (321 pass), `blood build`; 16/16 Phase 4 vectors, 34/34 full lifecycle vectors, 98/98 contract vectors; no Python/FFI/network/subprocess in shipped code |

## Evidence paths

- `blood/packages/gdtools/clean.blood` (P4.T1 + FR-8)
- `blood/packages/gdtools/install_hooks.blood`, `pre_commit.blood` (P4.T2)
- `blood/packages/gdtools/completion.blood` (P4.T3)
- `blood/packages/gdtools/cli.blood` (dispatch arms and `parse_error_command` updates)
- `blood/packages/gdtools/package.blood` (locked `pkg/yaml` dependency alongside `pkg/toml`)
- `docs/cli-contract.md` (Phase 4 command surface, options, envelope payloads, exit codes, divergences, lifecycle comparator)

## Deviations

- `docs/cli-contract.md` was updated to include the implemented lifecycle surface and the intentional freeze of root `--help` text (which omits lifecycle commands to preserve Phase 1 contract golden bytes). CI workflow reconciliation remains Phase 5's scope.
- `blood lint` emits ~2427 pre-existing `advice lint[...]` diagnostics from the existing workspace baseline; Phase 4 adds zero `warning lint[...]` findings and zero `unwired_export` warnings.
- The brief estimated 17 oracle vectors; the `clean,install-hooks,completion` suites define 16 vectors total, all 16 checked with 0 mismatches.

## Notes

- `pre_commit.blood` uses the pure-Blood `pkg/yaml` parser for reading existing `.pre-commit-config.yaml` and a canonical PyYAML-style emitter matching `yaml.safe_dump(..., sort_keys=False, default_flow_style=False)` byte-for-byte; it preserves foreign repos/hooks and reports `Updated ...` warnings on repeat installs.
- `clean.blood` implements manual recursive tree measurement/removal with `std.sys.Fs.list`/`exists`/`remove` and avoids modifying anything outside `.gd-tools/` (the legacy coverage-file cleanup is scoped to `addons/gd-tools-coverage/`).
- `blood/.blood/bin/gdtools` remains an ignored/untracked build artifact and was never committed; read-only `gd-tools/` was untouched.
- Task commits: `b761b2b` (P4.T1, P4.T2, P4.T3 combined in one conventional commit; dispatch and documentation changes span all three tasks).

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite clean,install-hooks,completion`
- Exit code: `0`
- Result: pass — `ok: check`; advice-only lint diagnostics (zero warnings); `321` unit tests passed (`0` failed); build succeeded; `16/16` Phase 4 native lifecycle vectors matched with `0` mismatches (`profile: native`, `status: ok`).

## Primary independent verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools --suite clean,install-hooks,completion`
- Exit code: `0`
- Result: pass — `ok: check`; advice-only lint findings (zero warnings); `321` unit tests passed (`0` failed, `188` cached); build succeeded; comparator `checked: 16`, `mismatches: []`, `profile: native`, `status: ok`.
- Scope: phase guard `ok: true`, no state or secret violations, working tree clean before evidence append; all changed files within Phase 4 `Touches` (`docs/cli-contract.md` is listed in plan). Primary appended this section and folded evidence into the single Phase 4 conventional commit.
