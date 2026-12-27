# Phase 3 Verification — Doc sync, full contract gate and roadmap retirement

- Track: `20261227-doctor-gut-fidelity-and-doc-sync`
- Phase: 3 — Doc sync, full contract gate and roadmap retirement
- Date: 2026-12-27
- Branch: `fix/20261227-doctor-gut-fidelity-and-doc-sync`
- Phase base: `c6857ff` (branch base: `main` @ `33a9695`)
- Head commit: `fe3aeda` (live doc sync); evidence commit follows
- Result: **verified**

## Summary

Reconciled the three live docs with shipped behavior without rewriting any
historical dated status note or archived review: `conductor/tech-stack.md`
now records the native formatter, `formatprobe`, `compare-native-formatter`,
selected style guides (`general.md`, `python.md`), accurate 482-file golden /
37-vector + 6-additive-vector counts, and a new dated status note for the
F11/F12 fix and RM-31 retirement; `README.md` keeps the coverage planner as
the remaining product work and adds doctor's legacy-GUT fidelity clause plus
the 37-vector count; `docs/native-lifecycle.md` documents the legacy-GUT
fidelity rule and additive oracle-vector coverage.

The full CI-equivalent verification gate (Blood static/lint/test/four builds,
manifest, golden verify, all six comparators, addon-assets check, real Godot
4.8 `unittest discover -s compat/tests`, and the read-only boundary check)
passed with exit 0. RM-31 was already dropped by the primary through
`conductor-roadmap` in `c6857ff` (`conductor/roadmap.md` Dropped row). No new
review findings were introduced.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood static | `cd blood && blood check` | 0 | `ok: check` |
| Blood lint | `blood lint` (from `blood/`) | 0 | Advice-only `lint` notes (pre-existing `needless_clone`, `clone_then_clear`, `shadowed_param`, `unmarked_copy`, `swappable_str_params`); zero warnings/errors. |
| Blood unit | `blood test` (from `blood/`) | 0 | `ok listed=0 picked=337 executed=142 passed=337 failed=0 skipped=0 refused=0 cached=195` |
| Blood probe build | `blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` | 0 | `ok: built gdscriptprobe.main -> .blood/bin/gdscriptprobe` |
| Blood probe build | `blood build lintprobe.main -o .blood/bin/lintprobe` | 0 | `ok: built lintprobe.main -> .blood/bin/lintprobe` |
| Blood probe build | `blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | `ok: built formatprobe.main -> .blood/bin/formatprobe` |
| Blood product build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, `total: 487` (107 `gd-tools` + 380 upstream gdtoolkit 4.8.0). |
| Golden verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `status: ok`, `checked: 482`, `mismatches: []`. |
| Parser comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `status: ok`, `checked: 499`, `mismatches: []`. |
| Linter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 994`, `mismatches: []`. |
| Formatter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 490`, `mismatches: []`. |
| CLI contract comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 98`, `mismatches: []`. |
| Test-runner comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 20`, `mismatches: []`. |
| Lifecycle comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 37`, `mismatches: []`, `profile: native`, 7 suites (`version`, `doctor`, `init`, `addons`, `clean`, `install-hooks`, `completion`). |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`; 2 coverage + 9 test addon `.gd` files pinned byte-for-byte. |
| Real-Godot compat suite | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 151 tests in 530.728s — OK` (includes real Godot 4.8 integration and 4 additive `doctor_legacy_gut` tests with `expect_native_mismatches: false` / 0 additive mismatches). |
| Read-only boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` | 0 | No changes to pinned upstream snapshot or oracle modules. |
| Exact Phase 3 gate | Full chained command in `## Primary verification` | 0 | Every command in the gate exited 0; total wall time ~10 min (real-Godot suite 530.728 s). |
| Boundary proof (supporting) | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens blood/packages/gdtools/test_*.blood` | 0 | Same clean read-only boundary plus byte-stable goldens and zero overlap with RM-9a surfaces. |

## Acceptance criteria and requirement checks

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-6 | Full CI contract command set passes: all six comparators, `addon-assets --check`, `manifest --check`, `verify`, and real Godot 4.8 `unittest discover -s compat/tests` | Exact gate exit 0; comparator counts 499/994/490/98/20/37 with 0 mismatches; `addon-assets --check` `errors: []`; `verify` 482/0; `manifest --check` 487; `Ran 151 tests in 530.728s — OK` | verified |
| AC-7 | `conductor/tech-stack.md`, `README.md`, and `docs/native-lifecycle.md` contain no contradicted claims and document the legacy-GUT fidelity rule | `fe3aeda` diff: native formatter/`formatprobe`/`compare-native-formatter` and selected style guides; 482 goldens / 37 committed + 6 additive vectors; new dated status note; `README.md` legacy-GUT clause and 37-vector count; `docs/native-lifecycle.md` regex + `is_dir()` + additive-vector note; historical dated notes and archived reviews untouched | verified |
| AC-8 | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` is clean; RM-31 is retired via `conductor-roadmap` and linked verification evidence is committed | Exact boundary command exit 0 (also clean across `compat/goldens` and RM-9a `test_*.blood`); `c6857ff` `chore(conductor): drop roadmap item RM-31` with `conductor/roadmap.md` Dropped row citing `doctor_is_dir`, `doctor_legacy_gut_plain_file`, checkpoint `fec031c`; this `verification/integrated.md` committed with links to `phase-1.md` and `phase-2.md` | verified |
| FR-6 | Live docs reconciled across the three touch files | `fe3aeda` | verified |
| FR-7 | Full contract/CI gate green (`blood check/lint/test/build`, six comparators, addon-assets, manifest, verify, real Godot 4.8) | Commands table | verified |
| FR-8 | Completion retires RM-31 with linked verification evidence; no new review findings | `c6857ff`; no new Blood warnings/errors, 0 comparator mismatches, 151 compat tests OK | verified |
| NFR-1 | Strict disjoint touch boundary; zero overlap with RM-9a | Checkout boundary proof below | verified |
| NFR-2 | `gd-tools/` and `compat/src/gdtools_oracle/*` read-only; pinned Python oracle authoritative | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` exit 0 | verified |
| NFR-3 | Archived `conductor/archive/*/review.md` immutable; roadmap cleanup only via `conductor-roadmap` | No `conductor/archive/**` paths in `git diff --name-only main`; `c6857ff` roadmap drop by primary | verified |

## Checkout boundary proof

`git diff --stat main` at head `fe3aeda` lists 21 changed files, all within
this track's touch boundary and Conductor state:

- Product/test code: `blood/packages/gdtools/doctor.blood`,
  `blood/packages/gdtools/doctor_tests.blood`.
- Additive compat surface: `compat/fixtures/lifecycle/additive/` (6 fixtures +
  `doctor_legacy_gut_vectors.json`), `compat/tests/test_doctor_legacy_gut_vectors.py`.
- Live docs: `README.md`, `conductor/tech-stack.md`, `docs/native-lifecycle.md`.
- Conductor state owned by primary/track artifacts: `conductor/roadmap.md`,
  `conductor/tracks.md`, `conductor/index.md`, `conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/{metadata.json,plan.md,spec.md,verification/phase-1.md,verification/phase-2.md}`.

Disjointness checks (all exit 0):

- `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` — pinned
  upstream snapshot and oracle modules untouched.
- `git diff --exit-code main -- compat/goldens` — all 482 golden files and the
  37-vector `compat/goldens/lifecycle/baseline.json` (sha256
  `d7d23e2975d3763bb282d9496dbdad7f49c3f6047a5111437a5ecaef9df47e45`) byte-stable.
- `git diff --exit-code main -- blood/packages/gdtools/test_*.blood` — no
  RM-9a `test_*.blood` surface touched; `compat/goldens/test_runner/` also
  unchanged, so this checkout is disjoint from RM-9a.

## Evidence paths

- `conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/phase-1.md` (additive vectors and red proof)
- `conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/phase-2.md` (F11/F12 fix and green proof)
- `conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/integrated.md` (this report)
- `.conductor/evidence/doctor-legacy-gut-proof.json` (gitignored; regenerated by additive unittest with `mismatches: []`)
- `compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json`
- `conductor/roadmap.md` (RM-31 Dropped row, `c6857ff`)

## Deviations

- None in Phase 3. All edits stayed within Touches: `conductor/tech-stack.md`,
  `README.md`, `docs/native-lifecycle.md`, and this evidence file. Phase 1's
  additive-vectors-under-`additive/` deviation is recorded in `verification/phase-1.md`.
- Runtime note: the exact Phase 3 gate took ~10 min (real Godot 4.8 unittest
  suite 530.728 s) and the shell harness moved it to background after its
  600 s foreground cap; it was allowed to run to completion synchronously with
  no concurrent copy started, and finished with exit 0 before this report was
  written.

## Notes

- `conductor/tech-stack.md` historical dated status notes were preserved verbatim;
  the new 2026-12-27 status note appends the F11/F12 and RM-31 outcome.
- `conductor/roadmap.md`, `conductor/archive/**`, `plan.md`, `spec.md`,
  `metadata.json`, `tracks.md`, and `conductor/index.md` were not edited by this
  phase; RM-31 retirement was executed earlier by the primary as `c6857ff`.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`
- Output (2026-12-27, exit 0): `ok: check`; `blood lint` advice-only (0 warnings/errors); `ok listed=0 picked=337 executed=142 passed=337 failed=0 skipped=0 refused=0 cached=195`; four `ok: built ...` lines; `manifest` `status: ok`, `total: 487`; `verify` `checked: 482`, `mismatches: []`; `compare-native-parser` `checked: 499`, `compare-native-linter` `checked: 994`, `compare-native-formatter` `checked: 490`, `compare-native` `checked: 98`, `compare-native-test-runner` `checked: 20`, `compare-native-lifecycle` `checked: 37`, all `status: ok` with `mismatches: []`; `addon-assets` `status: ok`, `errors: []`; `Ran 151 tests in 530.728s — OK`; `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` clean.
- AC check: AC-6, AC-7, AC-8 and FR-6/FR-7/FR-8/NFR-1/NFR-2/NFR-3 all evidenced; touch boundary clean.
- Verdict: verified.

## Primary verification (independent re-run)

- Command: exact Phase 3 gate command (identical to the section above).
- Result (2026-12-27, exit 0): `ok: check`; `blood lint` advice-only notes, zero warnings/errors; `ok listed=0 picked=337 executed=142 passed=337 failed=0 skipped=0 refused=0 cached=195`; four builds `ok: built ...`; `manifest --check` `status: ok`, `total: 487`; `verify` `checked: 482`, `mismatches: []`; six comparators `499 / 994 / 490 / 98 / 20 / 37` all `status: ok`, `mismatches: []`; `addon-assets --check` `status: ok`, `errors: []`; `Ran 151 tests in 570.014s — OK`; `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` clean.
- Runtime note: the harness moved this >600 s foreground command to background after its cap; it completed with exit 0 with no concurrent copy started.
- Deterministic guard note: `phase_guard.py` confirmed clean tree, `outside_touches: []`, `secret_violations: []`, `can_squash: true`; its two reported blockers are known false positives for this phase (`conductor/tech-stack.md` is an explicitly authorized live doc under Touches, and this phase's evidence file is `verification/integrated.md` rather than `phase-3.md`).
- Verdict: verified — integrated-verification pass.
