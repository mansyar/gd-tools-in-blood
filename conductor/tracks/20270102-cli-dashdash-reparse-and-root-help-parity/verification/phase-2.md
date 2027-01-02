# Phase 2 — Additive parity vectors with frozen baselines intact

- Track: `20270102-cli-dashdash-reparse-and-root-help-parity`
- Phase: `phase-2`
- Date: `2027-01-02`
- Branch: `fix/20270102-cli-dashdash-reparse-and-root-help-parity`
- Base commit: `991deb0`
- Head commit: `2dd8eca` (verification tree; evidence committed separately)
- Result: **verified**

## Summary

Added an opt-in additive CLI parity suite pinning FR-1..FR-4 against the live
pinned Python/Click oracle through 26 declarative vectors and 26 per-vector
goldens under `compat/fixtures/contract_additive/` and
`compat/goldens/contract_additive/`. `compat/tests/test_contract_additive_dashdash.py`
dynamically builds one unittest per vector: each asserts the live oracle
reproduces its committed golden byte-for-byte, then compares the built Blood
binary to the same golden via `gdtools_oracle.compare_native._run_vector`.
21 vectors compare exit code, stdout and stderr byte-exact; 5 human-error
vectors use `exit_only` for stdout/stderr to respect the already-documented
contract-allowed Click usage-preamble and fuzzy `"Did you mean"` divergences.
No frozen golden, oracle module, pinned addon, or Conductor state file was
modified; the frozen 98-vector baseline digest is asserted in the suite and
verified unchanged against `main`.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `(cd blood && blood check && ...)` → `cd blood && blood check` | 0 | `ok: check` |
| static | `cd blood && blood lint` | 0 | Advice-only workspace-wide lints, no blocking errors |
| unit | `cd blood && blood test` | 0 | `ok listed=0 picked=508 executed=230 passed=508 failed=0 skipped=0 refused=0 cached=278` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| additive | `compat/.venv/bin/python -m unittest compat/tests/test_contract_additive_dashdash.py` | 0 | `Ran 28 tests ... OK` (26 vector tests + 2 invariance tests; live oracle and native binary both compared) |
| oracle | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `{"status": "ok", "counts": {"gd-tools": 107, "upstream-gdtoolkit-4.8.0": 380, "total": 487}}` |
| oracle | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `{"checked": 482, "mismatches": [], "status": "ok"}` |
| frozen contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "mismatches": [], "status": "ok"}` |
| invariance | `git diff --exit-code main -- compat/goldens/contract/baseline.json` | 0 | No diff; all 98 frozen vectors intact |
| full chain | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m unittest compat/tests/test_contract_additive_dashdash.py && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && git diff --exit-code main -- compat/goldens/contract/baseline.json` | 0 | Every command in the exact brief chain passed synchronously |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-1 | Root after-`--` option-like tokens follow Click group reparse | Vectors `root_dashdash_json_equals`, `root_dashdash_project_long`, `root_dashdash_project_short`, `root_dashdash_verbose`, `root_dashdash_help`, `root_dashdash_bogus`, `root_dashdash_lint`, `root_dashdash_json_then_config_show`, `root_json_dashdash_project_then_config` and matching goldens; 28 tests OK | pass |
| FR-2 | `config --` option-like and unknown-command tokens follow Click reparse | Vectors `config_dashdash_dashdash`, `config_dashdash_help`, `config_dashdash_bogus`, `config_dashdash_json_option`, `root_json_config_dashdash_dashdash`, `root_json_config_dashdash_help`, `root_json_config_dashdash_bogus`; 28 tests OK | pass |
| FR-3 | Root `--json` envelope framing matches the pinned oracle on reparse paths | 12 `root_json_*` vectors with `exact` stdout/stderr/exit comparisons, including `root_json_project_dashdash_json_equals` (`BadOptionUsage` envelope) and `root_project_dashdash_json_equals_json_command`; 28 tests OK | pass |
| FR-4 | Root `--help` stdout byte-identical to pinned upstream help (14 commands incl. `migrate`) | `root_help_exact_stdout` golden + `test_catalog_covers_required_parity_groups` asserting `["--help"]` with exact stdout/stderr/exit; 28 tests OK | pass |
| FR-5 | Additive opt-in vectors pin FR-1..FR-4 against the live pinned Python oracle | `compat/fixtures/contract_additive/vectors.json` (26 specs), 26 goldens captured exclusively from `_capture_cli_vector`, `test_contract_additive_dashdash.py` asserting `_capture(spec) == _load_golden(spec)` for every vector; `Ran 28 tests ... OK` | pass |
| NFR-2 | No frozen baseline or oracle module modified; strict touch boundary | `git status --short` shows only `compat/fixtures/contract_additive/`, `compat/goldens/contract_additive/`, `compat/tests/test_contract_additive_dashdash.py`, and this evidence file; `git diff --exit-code main -- compat/goldens/contract/baseline.json` exit 0; `manifest --check` and `verify` ok | pass |
| NFR-3 | Reuse oracle comparator and registry for additive native comparison | `test_contract_additive_dashdash.py` imports `compare_native._run_vector` and `contract_baselines._capture_cli_vector`; native vs golden and live oracle vs golden both asserted for all 26 vectors with zero mismatches | pass |
| AC-7 | Additive vectors opt-in and never weaken or rewrite frozen baselines | Separate additive catalog/golden directories; `GDTOOLS_NATIVE_COMPARE=0` opt-out and `GDTOOLS_UPDATE_DASHDASH_GOLDENS=1` regeneration affect only additive files; `load_contract_baseline(ROOT)` still loads 98 vectors and SHA-256 `8da733b5...` asserted by `test_frozen_baseline_and_oracle_invariance`; `verify` checked 482 files with 0 mismatches | pass |
| AC-11 | Frozen 98-vector contract suite still passes with the built Blood binary | `compare-native --binary blood/.blood/bin/gdtools`: `{"checked": 98, "mismatches": [], "status": "ok"}`; `blood test`: 508 passed, 0 failed | pass |

## Evidence paths

- `compat/fixtures/contract_additive/vectors.json` — 26 declarative additive specs, shared fixture, and `exact`/`human` compare modes.
- `compat/goldens/contract_additive/<id>.json` — 26 committed per-vector goldens captured from the live pinned Python/Click oracle; includes `root_help_exact_stdout.json` and all P2.T1.1–P2.T1.3 cases.
- `compat/tests/test_contract_additive_dashdash.py` — opt-in runner with dynamically generated per-vector tests, catalog coverage assertions, and frozen baseline digest/count invariance assertions.
- `blood/.blood/bin/gdtools` — built native binary used by the runner and `compare-native` (ignored build artifact).
- Full verification log: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d4a3dff4001ffmWmhOOGeLAZk.out`

## Deviations

None. All authored files stay within the Phase 2 `Touches` boundary plus this evidence file; temporary diagnostic probes were placed under gitignored `.conductor/evidence/` and are not tracked.

## Notes

- Golden captures are generated solely from `gdtools_oracle.contract_baselines._capture_cli_vector` (pinned Click `CliRunner`, `COLUMNS=10000`, `NO_COLOR=1`, `GD_TOOLS_NO_UPDATE_CHECK=1`) with temporary paths normalized; the Blood binary never writes goldens.
- The 5 `human`-strictness vectors (`root_dashdash_verbose`, `root_dashdash_bogus`, `config_dashdash_dashdash`, `config_dashdash_bogus`, `config_dashdash_json_option`) assert exact exit code and `exit_only` stdout/stderr because upstream Click emits a usage preamble or fuzzy `"Did you mean ...?"` suggestion that Blood intentionally omits (already codified by the frozen contract's `human` strictness). All other 21 vectors match byte-exact on exit code, stdout, and stderr.
- `root_dashdash_lint` uses `cwd="project"` so both implementations dispatch the real `lint` command instead of diverging on missing-`project.godot` detection.
- Task commits: `c887e92` (additive fixtures and goldens), `2dd8eca` (opt-in parity runner).

## Primary verification

Independently re-ran the exact Phase 2 verification command on the squashed phase checkpoint:

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m unittest compat/tests/test_contract_additive_dashdash.py && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && git diff --exit-code main -- compat/goldens/contract/baseline.json
```

Result: exit 0 — `ok: check`; `blood lint` advice-only; `ok listed=0 picked=508 executed=230 passed=508 failed=0 skipped=0 refused=0 cached=278`; `ok: built gdtools.main -> .blood/bin/gdtools`; `Ran 28 tests ... OK`; `manifest --check` status `ok` (487 files); `verify` checked 482, 0 mismatches; `compare-native` checked 98, 0 mismatches; frozen baseline boundary diff clean. `phase_guard.py --phase 2 --reported-commits c887e92,2dd8eca,0553763` returned `ok: true` with `outside_touches: []`.
