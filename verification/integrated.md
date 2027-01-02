# Integrated Verification — Implement legacy `migrate` command (RM-14)

> **Draft (Phase 5):** Phase 1–4 evidence is verified and recorded below. The
> final integrated verification section is reserved for the primary agent after
> the exact Phase 5 chained command passes on the final track tree; do not treat
> this draft as final sign-off.

- **Track:** `20270103-legacy-migrate-command` (Implement legacy `migrate` command, RM-14)
- **Phase:** 5 (Covers FR-11, NFR-1, NFR-2, NFR-3, NFR-6, AC-9, AC-10, AC-11, AC-12)
- **Date:** 2027-01-02
- **Branch:** `feat/20270103-legacy-migrate-command`
- **Phase base:** `fb887c6`
- **Result:** pending primary final integrated sign-off (Phase 1–4 verified)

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

## Observed Phase 5 exact chained verification (draft, exit 0)

Command output:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d6ac7205001EdN6vrSW73u754.out`

| Layer | Command | Exit | Result summary |
| --- | --- | --- | --- |
| Blood toolchain | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | 0 | `ok: check`; lint advice-only; `passed=547 failed=0 cached=300`; built `gdtools.main` |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, 487 files |
| Golden verification | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482, mismatches: []` |
| Parser parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499, mismatches: []` |
| Linter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 994, mismatches: []` |
| Formatter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490, mismatches: []` |
| CLI contract parity | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98, mismatches: []` (incl. 31 additive `migrate` vectors) |
| Test-runner parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 19, mismatches: []` |
| Lifecycle parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked: 37, mismatches: []`, 7 native suites |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []` |
| Offline unittest | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 473 tests in 521.001s — OK (skipped=26)` |
| Live Godot 4.8 unittest | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 473 tests in 644.626s — OK (skipped=10)` |
| Frozen baseline invariance | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | no diff |

## Final integrated verification (primary to complete)

- [ ] Confirm head commit and final-tree freshness after Phase 5 commits.
- [ ] Confirm touch-boundary and no-regression sign-off (AC-10, AC-11, AC-12).
- [ ] Archive the previous RM-13 `verification/integrated.md` and replace this
  draft with the final integrated report owned by the primary.

## Notes

- `docs/native-test-runner.md:630` still says `migrate` (RM-14) is the only
  deferred CLI command; that file is outside this phase's `Touches` and is
  recorded as out-of-scope debt for the primary.
