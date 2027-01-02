# Integrated verification — Click `--` group reparse and root `--help` parity

- Track: `20270102-cli-dashdash-reparse-and-root-help-parity`
- Phase: `phase-3` (integrated evidence covering phases 1–3)
- Date: `2027-01-02`
- Branch: `fix/20270102-cli-dashdash-reparse-and-root-help-parity`
- Base commit: `4f90ed3`
- Head commit: `d2182a2` (verification tree; evidence committed separately)
- Result: **verified**

## Summary

Records the full integrated verification chain for the track: pure-Blood Click
`Group.resolve_command` reparse semantics for `--` followed by option-like
tokens at root and `config` (FR-1..FR-3), byte-exact root `--help` parity with
the pinned Python/Click snapshot (FR-4), opt-in additive parity vectors (FR-5),
documentation and roadmap retirement (FR-6), and invariance of every frozen
baseline, oracle module, comparator, and pinned addon asset (NFR-1..NFR-5).

The exact Phase 3 verification command passed synchronously with exit 0,
including both `compat/tests` discovery runs (the second exercising live Godot
4.8 via `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64`), all
six `gdtools_oracle` comparators, `addon-assets --check`, and the clean diff
against `main` for `gd-tools`, `compat/src/gdtools_oracle`, and
`compat/goldens/contract/baseline.json`.

### Disjointness and boundary checks

- Frozen contract vectors and additive vectors are disjoint by ID:
  `compat/goldens/contract/baseline.json` defines 98 `cli_vectors`;
  `compat/fixtures/contract_additive/vectors.json` defines 26 additive vectors;
  set intersection is empty (`[]`). Additive artifacts live only in
  `compat/fixtures/contract_additive/`, `compat/goldens/contract_additive/`
  (26 per-vector goldens), and `compat/tests/test_contract_additive_dashdash.py`.
- Frozen baseline digest asserted unchanged by the additive suite
  (`8da733b5...`), and `git diff --exit-code main -- gd-tools
  compat/src/gdtools_oracle compat/goldens/contract/baseline.json` is clean.
- `compat/.venv/bin/python -m gdtools_oracle manifest --check` reports 487
  committed corpus files (107 `gd-tools`, 380 `upstream-gdtoolkit-4.8.0`) and
  `verify` reports 482 frozen goldens checked with 0 mismatches, proving no
  pinned golden or addon `.gd` asset changed.
- Phase 3 tracked changes are strictly `docs/cli-contract.md`,
  `conductor/roadmap.md`, and this evidence file plus `phase-3.md`; no Conductor
  state file (`plan.md`, `spec.md`, `metadata.json`, `tracks.md`,
  `conductor/index.md`, `review.md`, `pr.md`) was edited by this phase.
- No standalone `migrate` command was added; `migrate` remains RM-14 and is
  advertised only in the exact pinned root help text.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | 0 | `ok: check` |
| static | `cd blood && blood lint` | 0 | Advice-only workspace-wide lints, no blocking errors |
| unit | `cd blood && blood test` | 0 | `ok listed=0 picked=508 executed=230 passed=508 failed=0 skipped=0 refused=0 cached=278` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| corpus | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`; 487 files (`gd-tools`: 107, `upstream-gdtoolkit-4.8.0`: 380) |
| corpus | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482`, `mismatches: []`, `status: ok` |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499`, `mismatches: []`, `status: ok` |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 994`, `mismatches: []`, `status: ok` |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490`, `mismatches: []`, `status: ok` |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []`, `status: ok` (all frozen CLI contract vectors) |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 19`, `mismatches: []`, `status: ok` |
| comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 37`, `mismatches: []`, `status: ok`, `profile: native`, 7 lifecycle suites |
| assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`, 11 pinned addon `.gd` assets verified |
| compat tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 429 tests in 530.087s — OK (skipped=26)` (includes 28 additive dashdash tests) |
| compat tests (live Godot 4.8) | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 429 tests in 653.428s — OK (skipped=10)` |
| invariance | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` | 0 | Clean; frozen oracle, reference snapshot, and 98-vector baseline untouched |
| full chain | Exact Phase 3 verification command from `plan.md` (all of the above chained) | 0 | Every command passed synchronously in one chain |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-6 | Docs and roadmap retirement | `docs/cli-contract.md` pins exact 14-command root help, documents Click group reparse for `--`, retires F8/F6 as open divergences, states `migrate` stays RM-14; `conductor/roadmap.md` moves RM-20 to `Dropped` with shipped reason linking this track and checkpoint `0e60bab`; Later rows RM-14..RM-18 intact | pass |
| NFR-1 | Verification layers | Full Phase 3 chain exit 0: `blood check`, `blood lint`, `blood test` (508 passed), `blood build`, 6 comparators (499 + 994 + 490 + 98 + 19 + 37 checked), `manifest --check` (487), `verify` (482), `addon-assets --check`, both `compat/tests` discoveries (429 tests each, live Godot 4.8 second run), frozen-boundary diff | pass |
| NFR-2 | Touch boundary | Phase 3 commits touch only `docs/cli-contract.md`, `conductor/roadmap.md`, and verification evidence; `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` exit 0; no pinned golden or Conductor state file edited | pass |
| NFR-3 | No regressions; no `migrate` command | 98/98 frozen CLI vectors, 482/482 frozen goldens, all 6 comparators, 429+429 compat tests, 508 Blood unit tests green with 0 mismatches; `migrate` remains unimplemented under RM-14 and is only advertised by the pinned root help text | pass |
| NFR-5 | Informational docs accuracy | `docs/cli-contract.md` root help block matches `blood/packages/gdtools/root_help.blood` and `compat/goldens/contract_additive/root_help_exact_stdout.json` verbatim; after-`--` description matches `parse_root_args_with_reparse` and `dispatch_config`/`config_reparse_tokens` in `blood/packages/gdtools/cli.blood` | pass |
| AC-8 | `docs/cli-contract.md` no longer lists F8 or F6 as open divergences and shows exact root help block | Commit `b3fdaa5`; exact 14-command block at `docs/cli-contract.md:39-71`; F8/F6 appear only in a "retired" sentence at line 509 | pass |
| AC-9 | `conductor/roadmap.md` RM-20 row moved to `Dropped` with shipped reason; Later rows intact | Commit `d2182a2`; `conductor/roadmap.md:39` in `Dropped`, `Next` empty, `Later` rows RM-14..RM-18 unchanged at lines 29-33 | pass |
| AC-10 | Full verification chain passes including live Godot 4.8 and all comparators | Exact Phase 3 command exit 0; `GODOT_BIN=...` discovery `Ran 429 tests in 653.428s — OK (skipped=10)`; comparator results listed above | pass |
| AC-11 | Clean `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` | Exit 0, no diff; additive vector IDs disjoint from the 98 frozen IDs (intersection `[]`) | pass |

## Evidence paths

- `conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/phase-1.md` — Phase 1 static/unit/build/frozen-contract evidence.
- `conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/phase-2.md` — Phase 2 additive catalog, goldens, and opt-in runner evidence.
- `conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/phase-3.md` — Phase 3 report.
- `docs/cli-contract.md` — exact root help block and retired-divergence documentation.
- `conductor/roadmap.md` — RM-20 `Dropped` row and intact `Later` rows.
- `blood/packages/gdtools/root_help.blood`, `blood/packages/gdtools/cli.blood` — authoritative pinned root help text and reparse implementation.
- `compat/goldens/contract_additive/root_help_exact_stdout.json` — byte-exact root `--help` golden.
- Full Phase 3 verification log: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d4ab5850001Bv11aWPjmQS10u.out`

## Deviations

None. Every tracked file changed by Phase 3 is inside its `Touches` boundary plus its two evidence files.

## Notes

- The exact Phase 3 chain invokes `blood/.blood/bin/gdscriptprobe`, `lintprobe`,
  and `formatprobe` but builds only `gdtools.main`; the three probe binaries
  were built beforehand into gitignored `blood/.blood/bin/` via `blood build
  <probe>.main -o .blood/bin/<probe>` so the exact chain could run unmodified.
  These are ignored build artifacts, not tracked file changes.
- Phase 1/2 checkpoints: `1b5e4bb` (Phase 1, base `fa4f3e4`, head `300bfaa`),
  `0e60bab` (Phase 2, base `991deb0`, head `2dd8eca`). Phase 3 base `4f90ed3`;
  task commits `b3fdaa5` (docs) and `d2182a2` (roadmap), with evidence
  committed separately.
- Remaining out-of-scope stale F8 prose in two informational docs outside this
  phase's `Touches` — `docs/native-coverage.md:218-220` and
  `docs/native-lifecycle.md:138-140` — should be synced by the primary in a
  separate docs commit; they were deliberately not edited here to honor the
  strict touch boundary.

## Phase R1 final chain re-verification

The exact Phase R1 verification command (see `phase-R1.md`) subsequently passed
synchronously with exit 0 on head `299e277` + evidence commit: Blood check,
lint, 510 unit tests, build, manifest (487), verify (482), six comparators
(499 parser, 994 linter, 490 formatter, 98 CLI vectors, 19 test runner, 37
lifecycle; all `mismatches: []`), addon assets, both `compat/tests` discoveries
(440 tests each; `OK (skipped=26)` default and `OK (skipped=10)` with live Godot
4.8), and the clean frozen-boundary diff. Final evidence: `phase-R1.md`.
