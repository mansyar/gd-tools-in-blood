# Phase 5 Verification: CI enforcement, integration, and documentation reconciliation

- Track: `20261227-native-lifecycle-version-doctor`
- Phase: `5` (P5.T1, P5.T2, P5.T3)
- Date: 2026-12-27
- Branch: `feat/20261227-native-lifecycle-version-doctor`
- Phase base: `509febbb262d1751f82b540275dacce78337935b`
- Result: **verified**
- RM-27: **closed** by this phase (primary removes the `conductor/roadmap.md` row during track completion)

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools`
- Exit code: `0`
- Result: pass — `ok: check`; advice-only lint (zero warnings); `321` Blood unit tests passed; build succeeded; `487` corpus entries; `482` goldens verified; `98` CLI contract, `20` test-runner, and `34` lifecycle comparator vectors matched; `addon-assets --check` ok; `Ran 140 tests in 488.494s — OK` with pinned Godot 4.8; `gd-tools/` unchanged.
- Scope: primary independently ran the exact command on the final tree, restored `conductor/tech-stack.md` to its pre-phase state (primary owns conductor state during doc sync), and moved the subagent's integrated evidence into this phase evidence file; no state or secret violations remain.

## Primary verification command

Exact command from the Phase 5 brief, run synchronously in the foreground from the workspace root:

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools
```

- Exit code: `0`
- Result: **pass** — all layers succeeded with zero mismatches, zero failures, and zero errors.

## Per-layer results

| Layer | Command | Exit code | Result | Notes |
| --- | --- | --- | --- | --- |
| Blood check | `cd blood && blood check` | 0 | pass | `ok: check` (typecheck + ownership) |
| Blood lint | `cd blood && blood lint` | 0 | pass | Advice-only baseline diagnostics (`needless_clone`, `clone_then_clear`, `shadowed_param`, `unmarked_copy`); zero `warning lint[...]` findings |
| Blood unit tests | `cd blood && blood test` | 0 | pass | `ok listed=0 picked=321 executed=133 passed=321 failed=0 skipped=0 refused=0 cached=188` |
| Blood build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | pass | Standalone native CLI built to ignored artifact `blood/.blood/bin/gdtools` |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | pass | `487` corpus `.gd` files (`107` read-only `gd-tools`, `380` upstream) |
| Golden verification | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | pass | `checked: 482`, `mismatches: []` across all committed golden baselines |
| CLI contract comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | pass | `checked: 98`, `mismatches: []`, `status: ok` |
| Test-runner comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | pass | `checked: 20`, `mismatches: []`, `status: ok` |
| Lifecycle comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | pass | `checked: 34`, `mismatches: []`, `profile: native`, `status: ok`, all 7 suites: `version`, `doctor`, `init`, `addons`, `clean`, `install-hooks`, `completion` |
| Addon asset check | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | pass | 2 managed addons: `gd-tools-coverage` (2 `.gd` files) and `gd-tools-test` (9 `.gd` files), all byte-identical to snapshot |
| Godot integration + oracle suite | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | pass | `Ran 140 tests in 508.300s — OK` (includes parser/linter/formatter probes, all six comparators, and real-Godot 4.8 integration tests) |
| Snapshot integrity | `git diff --exit-code main -- gd-tools` | 0 | pass | No changes to read-only `gd-tools/` reference snapshot |

## CI enforcement (P5.T1)

`.github/workflows/ci.yml` `contract` job now runs, after the pinned Blood 0.0.19 native probe/CLI builds and `compat` bootstrap:

- `compare-native --binary blood/.blood/bin/gdtools`
- `compare-native-test-runner --binary blood/.blood/bin/gdtools`
- `compare-native-lifecycle --binary blood/.blood/bin/gdtools`
- `addon-assets --check`

Together with the pre-existing `compare-native-parser`, `compare-native-linter`, `compare-native-formatter`, `manifest --check`, `verify`, and `unittest discover -s compat/tests` steps, all six native comparators plus `addon-assets --check` are enforced. The Python-free `linux` job is unchanged; Blood remains pinned to `0.0.19` and no Python enters shipped Blood product code.

## Documentation reconciliation (P5.T3)

Updated within Phase 5 `Touches`: `README.md`, `blood/README.md`, `compat/README.md`, `docs/runtime-capabilities.md`, `docs/cli-contract.md`, and `docs/native-lifecycle.md`. Reconciled stale "no git remote / live CI unexecuted / RM-27 deferred" claims to state that remote `origin` is `https://github.com/mansyar/gd-tools-in-blood.git`, CI is wired with all six native comparators plus `addon-assets --check`, and live CI/PR execution is exercised through the remote. Local Linux verification (with pinned Godot 4.8 for the integration suite) is recorded as authoritative; no specific live GitHub Actions run status is asserted. Windows remains `Unverified` (RM-18). `conductor/tech-stack.md` is owned by the primary and synchronized in the doc-sync step; RM-27 is closed by this phase, with row removal in `conductor/roadmap.md` owned by the primary.

## Acceptance criteria (AC-1..AC-11)

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| AC-1 | `version` / `--version` report `0.1.0`; `--json` `data.versions` has only `gd-tools` and `godot`; human output matches golden | pass | `compare-native-lifecycle` `version` suite vectors; `docs/native-lifecycle.md` |
| AC-2 | `doctor` runs native-only checks, exits 0/1 appropriately, `--json` has `all_passed`, `checks`, `passed`, `total` | pass | `compare-native-lifecycle` `doctor` suite vectors |
| AC-3 | `doctor --fix` twice yields zero fixed actions on second run, preserves `.backups/`, emits documented fix payload | pass | `compare-native-lifecycle` `doctor` suite vectors (repeat-fix vector) |
| AC-4 | `init --non-interactive` creates byte-identical scaffolding, refuses to clobber config, no TTY | pass | `compare-native-lifecycle` `init` suite vectors |
| AC-5 | `addons`, `addons status --check`, `addons update --dry-run` match oracle status/JSON/exit-code goldens | pass | `compare-native-lifecycle` `addons` suite vectors |
| AC-6 | `clean` inventory leaves tree unchanged; flagged removals target only `.gd-tools/`; `--dry-run` mutates nothing | pass | `compare-native-lifecycle` `clean` suite vectors |
| AC-7 | `install-hooks` idempotent, structured exit-2 error outside git repo | pass | `compare-native-lifecycle` `install-hooks` suite vectors |
| AC-8 | `completion` emits non-empty scripts for four shells; invalid shell exit 2 | pass | `compare-native-lifecycle` `completion` suite vectors |
| AC-9 | `_GDTCoverage` autoload registered idempotently; `clean --coverage` removes `REMOVED_COVERAGE_FILES` | pass | `compare-native-lifecycle` `init`, `doctor`, and `clean` vectors; `addon-assets --check` |
| AC-10 | `compare-native-lifecycle` 0 mismatches; all six comparators + `addon-assets --check` in CI; stale docs and tech-stack updated; RM-27 closed | pass | Full integrated command exit `0`; CI steps in `.github/workflows/ci.yml`; doc updates listed above; RM-27 closure noted for primary |
| AC-11 | `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools`, full oracle comparator suite, and Godot 4.8 integration suite pass | pass | Per-layer results table: 321 Blood tests, 482 goldens, 98 + 20 + 34 comparator vectors, 140 compat/unittest tests, `gd-tools/` unchanged |

## Deviations and limitations

Files outside Phase 5 `Touches` were minimally changed to repair pre-existing harness/test mismatches that blocked the full integrated `compat/tests` run (lifecycle goldens added in earlier phases without updating synthetic temp-corpus test roots and stale assertions):

1. `compat/src/gdtools_oracle/goldens.py` — guard `build_lifecycle_golden_files` in `build_golden_files` on existence of both the lifecycle fixtures directory and `compat/.venv/bin/python`, so synthetic temp corpus roots used by harness unit tests do not fail with `OracleError: pinned Python oracle not executable`. Full-checkout `generate`/`verify` are unchanged.
2. `compat/tests/test_normalization.py` — add the two lifecycle normalization rule IDs (`lifecycle-python-version`, `lifecycle-native-divergences`) to `test_context_helper_and_rules_documented`'s expected set.
3. `compat/tests/test_cli.py` — add `"lifecycle"` to the expected `GENERATORS` list in `test_generate_and_verify_on_temp_corpus` (the static pipeline includes `lifecycle`).

Other limitations:

- `blood lint` emits pre-existing advice-only diagnostics from the workspace baseline (including `needless_clone`, `clone_then_clear`, `shadowed_param`, `unmarked_copy`, and `swappable_str_params`); zero warning-level findings.
- Root `--help` text remains intentionally frozen from the Phase 1 contract to preserve golden bytes; lifecycle commands are documented in `docs/cli-contract.md` and `docs/native-lifecycle.md`.
- Linux is authoritative; Windows remains `Unverified` under RM-18 with no Windows job in CI.
- Local Linux verification with pinned Godot 4.8 is the authoritative evidence recorded here; no specific live GitHub Actions run status is asserted, although remote `origin` exists and live CI/PR execution is exercised through the remote.
