# Integrated Verification — Implement legacy `migrate` command (RM-14)

- **Track:** `20270103-legacy-migrate-command` (Implement legacy `migrate` command, RM-14)
- **Phase:** 5 (Covers FR-11, NFR-1, NFR-2, NFR-3, NFR-6, AC-9, AC-10, AC-11, AC-12)
- **Date:** 2027-01-02
- **Branch:** `feat/20270103-legacy-migrate-command`
- **Phase base:** `fb887c6`
- **Toolchain:** pinned Blood `0.0.23` via `PATH=/root/.blood/toolchains/v0.0.23:$PATH` (`blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)`)
- **Godot:** `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64`
- **Oracle venv:** `compat/.venv/bin/python` (Python 3.11, `gdtoolkit 4.8.0`)
- **Result:** **verified**

## Exact Phase 5 verification command

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json
```

Dev-only probe binaries `blood/.blood/bin/gdscriptprobe`, `lintprobe`, and
`formatprobe` must be built before running the chained command:

```bash
cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe
cd blood && blood build lintprobe.main -o .blood/bin/lintprobe
cd blood && blood build formatprobe.main -o .blood/bin/formatprobe
```

## Verified phase evidence (Phases 1–4)

| Phase | Evidence | Verified result |
| --- | --- | --- |
| 1 — Static scan & rewrite | `conductor/tracks/20270103-legacy-migrate-command/verification/phase-1.md` (`c121f9c`) | `blood check`/`lint`/`test`/`build` exit 0; 528/528 Blood tests; 15 scanner/report/rewrite/diff unit tests |
| 2 — `.gutconfig.json` & ANSI report | `conductor/tracks/20270103-legacy-migrate-command/verification/phase-2.md` (`ff49a39`) | 536/536 Blood tests; 7 exact-oracle inventory/translation/ANSI tests |
| 3 — CLI, atomic apply & root wiring | `conductor/tracks/20270103-legacy-migrate-command/verification/phase-3.md` (`cc3c108`) | 547/547 Blood tests; `compare-native` 98 vectors, 0 mismatches; 10 command/apply tests |
| 4 — Additive oracle vectors | `conductor/tracks/20270103-legacy-migrate-command/verification/phase-4.md` (`0ceeaa9`, evidence `fb887c6`) | 31 additive vectors / 14 fixtures / 31 goldens; 33/33 unittest cases byte-exact; `manifest --check`, `verify` (482), `compare-native` (98), frozen-baseline diff all exit 0 |

## Observed Phase 5 exact chained verification (exit 0)

Both the phase executor run and the primary's independent final-tree replay of
the exact chained command above exited `0`. Primary replay output:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d6c0e92c001JbMtxKbOXg3DmT.out`.
Phase executor output:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d6ac7205001EdN6vrSW73u754.out`.

| Layer | Command | Exit | Result summary (primary replay) |
| --- | --- | --- | --- |
| Blood toolchain | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | 0 | `ok: check`; lint advice-only; `ok listed=0 picked=547 executed=247 passed=547 failed=0 skipped=0 refused=0 cached=300`; built `gdtools.main` |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, 487 files (107 `gd-tools` + 380 `upstream-gdtoolkit-4.8.0`) |
| Golden verification | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482, mismatches: []` |
| Parser parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499, mismatches: []` |
| Linter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 994, mismatches: []` |
| Formatter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490, mismatches: []` |
| CLI contract parity | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98, mismatches: []` (incl. 31 additive `migrate` vectors) |
| Test-runner parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 19, mismatches: []` |
| Lifecycle parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked: 37, mismatches: []`, 7 native suites |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`, 11 pinned `.gd` assets byte-identical |
| Offline unittest | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 473 tests in 503.137s — OK (skipped=26)` |
| Live Godot 4.8 unittest | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 473 tests in 623.569s — OK (skipped=10)` |
| Frozen baseline invariance | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | no diff |

## Final integrated sign-off

## Final-tree replay after review fixes (R1/R2, exit 0)

After the R1 and R2 review-fix phases (final app code `7e4ab66`), the primary
replayed the exact Phase 5 chained command above with
`PATH=/root/.blood/toolchains/v0.0.23:$PATH` and it exited `0`. Output:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d70c8e43001qhakMiRnIzuDdP.out`.

| Layer | Result summary (final-tree replay) |
| --- | --- |
| Blood toolchain | `ok: check`; lint advice-only; `ok listed=0 picked=551 executed=248 passed=551 failed=0 skipped=0 refused=0 cached=303`; built `gdtools.main` |
| Corpus manifest / golden verify | `status: ok` 487 files; `checked: 482, mismatches: []` |
| Six comparators | 499 / 994 / 490 / 98 / 19 / 37 checked, all `mismatches: []` |
| Addon assets | `status: ok`, 11 pinned `.gd` assets byte-identical |
| Additive migrate suite | `compat/tests/test_migrate_additive.py`: 46 tests OK, 46 oracle goldens |
| Offline unittest | `Ran 486 tests in 572.404s — OK (skipped=26)` |
| Live Godot 4.8 unittest | `Ran 486 tests in 644.468s — OK (skipped=10)` |
| Frozen baseline invariance | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` exit 0 |

Review-fix evidence: `conductor/tracks/20270103-legacy-migrate-command/verification/phase-R1.md`
(F1–F4) and `verification/phase-R2.md` (N1).

## Final integrated sign-off

- [x] Final-tree freshness: primary replay of the exact Phase 5 chained
  verification passed after all app/test commits (`7e4ab66`); only Conductor
  state, docs, and archive commits follow.
- [x] Touch-boundary and no-regression sign-off (AC-10, AC-11, AC-12):
  `git diff --stat main` touches only `blood/packages/gdtools/migrate_*.blood`,
  minimal `cli.blood`/`cli_tests.blood` wiring, `compat/fixtures/migrate/`,
  `compat/goldens/migrate_additive/`, `compat/tests/test_migrate_additive.py`,
  the four allowed docs, `conductor/roadmap.md`, and Conductor state.
  `gd-tools/`, `compat/src/gdtools_oracle/*`, `compat/goldens/*/baseline.json`,
  and pinned addon `.gd` files are unchanged; both repeated full runs produced
  deterministic bytes with 0 comparator mismatches.
- [x] Prior RM-13 integrated report archive: the first-release parity sweep
  report from `main:verification/integrated.md` (Blood 0.0.23, six comparators,
  offline/live Godot unittest suites, Linux/Windows release checksums, and
  release workflow verification) is preserved verbatim in git history and its
  supporting evidence remains in `verification/{parity-sweep,linux,windows,notices}.md`.

## Notes

- `docs/native-test-runner.md:630` still says `migrate` (RM-14) is the only
  deferred CLI command; that file is outside this phase's `Touches` and is
  recorded as out-of-scope debt for the primary.
