# Phase R1 verification — Review fixes F1, F2, F4 (`--` reparse project validation and style)

- Track: `20270102-cli-dashdash-reparse-and-root-help-parity`
- Phase: `R1` — Review Fixes
- Date: `2027-01-02`
- Branch: `fix/20270102-cli-dashdash-reparse-and-root-help-parity`
- Base commit: `2de95cc`
- Head commit: `299e277` (task commits `53c0aba`, `299e277`; evidence committed separately)
- Result: **verified**

## Summary

Resolves review findings F1 (High), F2 (Medium), and F4 (Low) without expanding
the strict touch boundary (F3 docs remain out of scope).

- **F1** — `blood/packages/gdtools/cli.blood` now validates `--project`/`-p`
  values during Click's two-pass root parse (`root_first_pass_project_error`
  and `root_reparse_project_error` via `validate_project_option`, coordinated
  by `apply_root_project_validation`). Nonexistent paths produce
  `BadParameter` with `Directory '<path>' does not exist.`; file paths produce
  `Directory '<path>' is a file.` in root `--json` envelopes (`"command": "cli"`)
  and human `Error: ...` stderr before `NoSuchCommand`. Click's priority order
  is preserved: parser errors > eager help/version of the active pass >
  `BadParameter` > `NoSuchCommand`.
- **F2** — `eager_after_dashdash` and `reparse_triggered` now skip the token
  consumed as a `--project`/`-p` value (mirroring `has_root_json_flag`), using
  the shared `unconsumed_dashdash_index` scan. Only an unconsumed `--` enables
  after-dashdash routing, and `first_pass_eager` / `unframed_reparse_help`
  preserve `GdToolsGroup.invoke`'s `--help` framing. Consequently
  `--json --project -- --help` prints root help on stdout with an empty stderr,
  while `--json --project -- -- --help` reports `BadParameter: Directory '--'
  does not exist.`.
- **F4** — The five >80-character lines in
  `compat/tests/test_contract_additive_dashdash.py` were wrapped; the entire
  file now satisfies the 80-character limit in
  `conductor/code_styleguides/python.md:25`.

Additive coverage: `compat/fixtures/contract_additive/vectors.json` grew from
26 to 37 vectors with 11 new oracle-only goldens under
`compat/goldens/contract_additive/`, and `REQUIRED_VECTOR_IDS` now pins the
seven required review cases. `blood/packages/gdtools/cli_tests.blood` gained
two unit tests (510 total Blood tests pass).

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | 0 | `ok: check` |
| static | `cd blood && blood lint` | 0 | Advice-only workspace-wide lints, no blocking errors |
| unit | `cd blood && blood test` | 0 | `ok listed=0 picked=510 executed=232 passed=510 failed=0 skipped=0 refused=0 cached=278` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| corpus | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`; 487 files (`gd-tools`: 107, `upstream-gdtoolkit-4.8.0`: 380) |
| corpus | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482`, `mismatches: []`, `status: ok` |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499`, `mismatches: []`, `status: ok` |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 994`, `mismatches: []`, `status: ok` |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490`, `mismatches: []`, `status: ok` |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []`, `status: ok` (frozen CLI contract vectors) |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 19`, `mismatches: []`, `status: ok` |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked: 37`, `mismatches: []`, `status: ok`, `profile: native`, 7 lifecycle suites |
| assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`, 11 pinned addon `.gd` assets verified |
| compat tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 440 tests in 513.402s — OK (skipped=26)` (includes 39 additive dashdash tests) |
| compat tests (live Godot 4.8) | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 440 tests in 631.184s — OK (skipped=10)` |
| invariance | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` | 0 | Clean; frozen oracle, reference snapshot, and 98-vector baseline untouched |
| full chain | Exact Phase R1 verification command from `phase-R1-brief.md` (all of the above chained) | 0 | Every command passed synchronously in one chain |

## Findings resolved

| Finding | Severity | Fix | Test evidence |
| --- | --- | --- | --- |
| F1 | High | `apply_root_project_validation` validates `--project`/`-p` via `validate_project_option` across both root parse passes with Click's priority order (parser errors > eager > `BadParameter` > `NoSuchCommand`), emitting the oracle `BadParameter` envelope in `--json` and `Error: ...` in human mode | Vectors `root_json_dashdash_project_eq_missing`, `root_json_dashdash_project_missing`, `root_json_dashdash_short_project_missing`, `root_json_dashdash_project_file`, `human_dashdash_project_eq_missing`, `human_dashdash_project_missing`; Blood tests `reparse project validation surfaces BadParameter before NoSuchCommand` and `root reparse BadParameter envelope framing matches pinned oracle` |
| F2 | Medium | `skip_next` for `--project`/`-p` in `eager_after_dashdash`, `reparse_triggered`, and shared `unconsumed_dashdash_index`; `first_pass_eager` and `unframed_reparse_help` match `GdToolsGroup.invoke` help framing | Vectors `root_json_project_eq_dashdash_help`, `root_json_project_dashdash_dashdash_help`, `root_json_short_project_dashdash_help`, `root_json_dashdash_project_then_help`, `root_json_dashdash_missing_project_then_help`; Blood assertions on `eager_after_dashdash` and `reparse_triggered` plus `run_cli` checks |
| F4 | Low | Wrapped the five >80-character lines in `compat/tests/test_contract_additive_dashdash.py`; verified zero lines >80 characters | `compat/.venv/bin/python -m unittest discover -s compat/tests` and full Phase R1 chain |
| F3 | Low (out of scope) | Not touched (`docs/native-coverage.md`, `docs/native-lifecycle.md` remain for the primary) | N/A |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-3 | Root JSON envelope parity incl. `-p`/`--project` values and root-position `--json` detection | `BadParameter` envelopes (`"command": "cli"`) for missing/file project values; `root_json_project_eq_dashdash_help` and `root_json_project_dashdash_dashdash_help` exact goldens; 98/98 frozen CLI vectors unchanged | pass |
| NFR-2 | Strict touch boundary | Task commits touch only `blood/packages/gdtools/cli.blood`, `blood/packages/gdtools/cli_tests.blood`, `compat/fixtures/contract_additive/vectors.json`, 11 new `compat/goldens/contract_additive/*.json`, `compat/tests/test_contract_additive_dashdash.py`, and evidence; frozen-boundary diff exit 0; no Conductor state, `gd-tools/`, oracle, frozen golden, or addon `.gd` file edited | pass |
| NFR-4 | Determinism | Goldens captured exclusively from `_capture_cli_vector`; 37/37 additive vector tests assert live oracle == committed golden byte-for-byte; deterministic JSON (`sort_keys=True`) and unit tests with isolated TempDir paths | pass |
| AC-5 | Root `--json` envelopes/exit codes match pinned oracle | All required review cases pinned as exact-comparison vectors (`exact` on `exit_code`, `stdout`, `stderr`) except the two human-mode cases (`human`, exit-code exact) per contract; all 440 compat tests pass | pass |

## Evidence paths

- `conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/phase-R1.md` — this report.
- `conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/phase-1.md`, `phase-2.md`, `phase-3.md`, `integrated.md` — prior phase evidence.
- `blood/packages/gdtools/cli.blood`, `blood/packages/gdtools/cli_tests.blood` — implementation and Blood unit tests.
- `compat/fixtures/contract_additive/vectors.json`, `compat/goldens/contract_additive/*.json`, `compat/tests/test_contract_additive_dashdash.py` — 37 additive vectors, oracle-only goldens, and opt-in runner.
- Full Phase R1 verification log: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d4e7ad31001IS6eM86v8G1q7L.out`.

## Deviations

None. All tracked changes stay inside the Phase R1 `Touches` boundary plus this evidence file.

## Notes

- Diagnostic scripts used during investigation (`probe_R1.py`, `probe_R1c.py`,
  `probe_R1d.py`, `compare_R1.py`, `generate_R1_goldens.py`) are untracked under
  `.conductor/evidence/` and are not part of any commit.
- The exact Phase R1 chain invokes `blood/.blood/bin/gdscriptprobe`,
  `lintprobe`, and `formatprobe` but builds only `gdtools.main`; those three
  probe binaries were built beforehand into gitignored `blood/.blood/bin/`.
- Phase R1 task commits: `53c0aba` (F1/F2 implementation), `299e277`
  (tests, goldens, F4 wrapping).
- Remaining out-of-scope stale F8 prose in `docs/native-coverage.md:218-220`
  and `docs/native-lifecycle.md:138-140` (F3) was deliberately left untouched.

## Primary verification

Ran the exact Phase R1 verification command independently on branch `fix/20270102-cli-dashdash-reparse-and-root-help-parity`:

`(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json`

- Exit code: 0
- `blood check` `ok: check`; `blood lint` advice-only, exit 0; `blood test` 510 passed / 0 failed; `gdtools.main` built.
- `manifest --check` 487 files; `verify` 482 / 0 mismatches.
- Six comparators 0 mismatches: parser 499, linter 994, formatter 490, contract 98, test-runner 19, lifecycle 37.
- `addon-assets --check` ok (11 pinned addon `.gd` assets).
- `unittest discover -s compat/tests`: `Ran 440 tests in 517.201s — OK (skipped=26)`; live Godot 4.8 (`GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64`): `Ran 440 tests in 667.003s — OK (skipped=10)`.
- Frozen-boundary `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json`: clean.
- Full log: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d4fb65b8001pCW7yoD5y2o9tS.out`.

### Guard scope note

The generic phase guard reports `state_violations` for
`conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/integrated.md`
because it recognizes only `verification/phase-<n>.md` under `conductor/**`.
That file is track verification evidence (authorized by the strict touch
boundary and required as committed terminal proof), not protected Conductor
state (`plan.md`, `spec.md`, `metadata.json`, `tracks.md`, `conductor/index.md`,
`review.md`, `pr.md`, `roadmap.md`). `working_tree.clean=true`,
`squash_guard.can_squash=true`, `secret_violations=[]`, and all reported
`Touches` files are within the Phase R1 boundary.
