# Phase 3 — Documentation, roadmap retirement, and integrated verification

- Track: `20270102-cli-dashdash-reparse-and-root-help-parity`
- Phase: `phase-3`
- Date: `2027-01-02`
- Branch: `fix/20270102-cli-dashdash-reparse-and-root-help-parity`
- Base commit: `4f90ed3`
- Head commit: `d2182a2` (verification tree; evidence committed separately)
- Result: **verified**

## Summary

Replaced the abbreviated root help block in `docs/cli-contract.md` with the
exact 14-command upstream text from `blood/packages/gdtools/root_help.blood`
and `compat/goldens/contract_additive/root_help_exact_stdout.json`, documented
Click `Group.resolve_command` reparse for `--` followed by option-like tokens,
and retired F8 and F6 as open divergences while stating `migrate` stays RM-14
and unimplemented. Moved RM-20 from `Next` to `Dropped` in `conductor/roadmap.md`
with a shipped reason linking this track and the Phase 2 checkpoint `0e60bab`,
leaving all `Later` rows intact. Ran the exact Phase 3 integrated verification
chain synchronously; every layer passed with exit 0, proving full parity,
disjointness of additive vectors from the 98 frozen vectors, and untouched
frozen baselines/oracle/addon assets. Full details are in
[`integrated.md`](integrated.md).

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `(cd blood && blood check && ...)` → `cd blood && blood check` | 0 | `ok: check` |
| static | `cd blood && blood lint` | 0 | Advice-only workspace-wide lints, no blocking errors |
| unit | `cd blood && blood test` | 0 | `ok listed=0 picked=508 executed=230 passed=508 failed=0 skipped=0 refused=0 cached=278` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| probe build (prerequisite) | `cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | Built the three ignored probe binaries the exact chain invokes |
| corpus | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`; 487 files (`gd-tools`: 107, `upstream-gdtoolkit-4.8.0`: 380) |
| corpus | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482`, `mismatches: []`, `status: ok` |
| comparator | `compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499`, `mismatches: []`, `status: ok` |
| comparator | `compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 994`, `mismatches: []`, `status: ok` |
| comparator | `compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490`, `mismatches: []`, `status: ok` |
| comparator | `compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []`, `status: ok` |
| comparator | `compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 19`, `mismatches: []`, `status: ok` |
| comparator | `compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked: 37`, `mismatches: []`, `status: ok`, 7 lifecycle suites |
| assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`, 11 pinned addon `.gd` assets |
| compat tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 429 tests in 530.087s — OK (skipped=26)` |
| compat tests (Godot 4.8) | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 429 tests in 653.428s — OK (skipped=10)` |
| invariance | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` | 0 | Clean; no frozen/oracle/reference changes |
| full chain | Exact Phase 3 verification command from the phase brief / `plan.md` | 0 | Every command in the chain passed synchronously |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-6 | Docs and roadmap retirement | `docs/cli-contract.md` (`b3fdaa5`), `conductor/roadmap.md` (`d2182a2`); exact root help, reparse description, F8/F6 retired, RM-20 in `Dropped` with track + `0e60bab` checkpoint | pass |
| NFR-1 | Verification layers | Exact Phase 3 chain exit 0; full per-layer table above and in `integrated.md` | pass |
| NFR-2 | Strict touch boundary | Only `docs/cli-contract.md`, `conductor/roadmap.md`, `verification/integrated.md`, `verification/phase-3.md` changed in Phase 3; frozen-boundary diff exit 0 | pass |
| NFR-3 | No regressions; no `migrate` command | 98/98 frozen CLI vectors, 482/482 frozen goldens, all six comparators, 508 Blood unit tests, 429+429 compat tests green; `migrate` remains RM-14 | pass |
| NFR-5 | Informational docs accuracy | Docs root help block matches `root_help.blood` and `root_help_exact_stdout.json` verbatim; reparse description matches `cli.blood` | pass |
| AC-8 | No F8/F6 open divergences; exact root help block | `docs/cli-contract.md:39-71` exact 14-command text; F8/F6 only mentioned as retired at line 509 | pass |
| AC-9 | RM-20 in `Dropped` with shipped reason; Later rows intact | `conductor/roadmap.md:39` `Dropped`; `Next` empty; `Later` RM-14..RM-18 unchanged (`lines 29-33`) | pass |
| AC-10 | Full verification chain incl. live Godot 4.8 and all comparators | Exact chain exit 0; `GODOT_BIN=...` run `OK (skipped=10)`; all six comparators 0 mismatches | pass |
| AC-11 | Clean frozen-boundary `git diff --exit-code main` | Exit 0; 26 additive vector IDs disjoint from 98 frozen IDs (intersection `[]`) | pass |

## Evidence paths

- `conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/integrated.md` — integrated verification and disjointness/boundary evidence.
- `conductor/tracks/20270102-cli-dashdash-reparse-and-root-help-parity/verification/phase-1.md`, `phase-2.md` — prior phase evidence.
- `docs/cli-contract.md`, `conductor/roadmap.md` — updated documentation and roadmap.
- `blood/packages/gdtools/root_help.blood`, `compat/goldens/contract_additive/root_help_exact_stdout.json` — authoritative root help text.
- Full Phase 3 verification log: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d4ab5850001Bv11aWPjmQS10u.out`

## Deviations

None. All Phase 3 tracked files stay within `Touches` plus the two verification evidence files.

## Notes

- Task commits: `b3fdaa5` (`docs(cli): pin exact root help and retire F8/F6 divergences`), `d2182a2` (`chore(roadmap): retire RM-20 as shipped`). Evidence files are committed separately.
- The exact chain expects three probe binaries that it does not build; they were built into gitignored `blood/.blood/bin/` before running the exact command.
- Two informational docs outside `Touches` still carry stale "(debt F8)" statements (`docs/native-coverage.md:218-220`, `docs/native-lifecycle.md:138-140`); left untouched to honor the strict touch boundary and flagged for the primary's follow-up.

## Primary verification

Independently re-ran the exact Phase 3 verification command on the phase tree:

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json
```

Result: exit 0 — `ok: check`; advice-only lint; `blood test` 508 passed / 0 failed; `gdtools.main` built; `manifest --check` 487 files `ok`; `verify` 482 checked / 0 mismatches; all six comparators `ok` with 0 mismatches (parser 499, linter 994, formatter 490, contract 98, test-runner 19, lifecycle 37); `addon-assets --check` `ok`; `unittest discover -s compat/tests` `Ran 429 tests in 585.042s — OK (skipped=26)`; live Godot 4.8 `GODOT_BIN=... unittest discover -s compat/tests` `Ran 429 tests in 671.239s — OK (skipped=10)`; frozen-boundary `git diff --exit-code` clean.

### Guard scope note

The generic phase guard treats every `conductor/**` path except `phase-<n>.md` as a state violation and matches `Touches` from the repository root. For Phase 3, the approved `plan.md` explicitly lists `conductor/roadmap.md` and `verification/integrated.md` (track-relative `conductor/tracks/<id>/verification/integrated.md`) as `Touches`, and the track instruction explicitly authorizes `conductor/roadmap.md` and Conductor state within the strict touch boundary. Thus those two reported paths are approved deliverables (FR-6, AC-9, AC-10), not state-ownership violations; no protected state file (`plan.md`, `spec.md`, `metadata.json`, `tracks.md`, `conductor/index.md`, `review.md`, `pr.md`) was touched by the phase. `squash_guard.can_squash` was `true` with `outside_touches: []` once the plan's track-relative evidence path is resolved.
