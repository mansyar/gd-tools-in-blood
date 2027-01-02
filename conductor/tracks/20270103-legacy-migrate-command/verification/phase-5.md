# Phase 5 Verification — Documentation, roadmap retirement, and integrated verification

- **Track:** `20270103-legacy-migrate-command` — Implement legacy `migrate` command (RM-14)
- **Phase:** 5
- **Date:** 2027-01-02
- **Branch:** `feat/20270103-legacy-migrate-command`
- **Base commit:** `fb887c6`
- **Head commit:** Phase 5 task commits `58d02fd`, `73d906e`, `55b9fa6`, plus primary evidence commits
- **Result:** verified

## Commands

Full chained verification output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d6ac7205001EdN6vrSW73u754.out`

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood toolchain | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | 0 | `ok: check`; `blood lint` advice-only; `ok listed=0 picked=547 executed=247 passed=547 failed=0 skipped=0 refused=0 cached=300`; `ok: built gdtools.main -> .blood/bin/gdtools` |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, 487 files (107 `gd-tools` + 380 `upstream-gdtoolkit-4.8.0`) |
| Golden verification | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482, mismatches: [], status: ok` |
| Parser parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499, mismatches: [], status: ok` |
| Linter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 994, mismatches: [], status: ok` |
| Formatter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490, mismatches: [], status: ok` |
| CLI contract parity | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98, mismatches: [], status: ok` (includes 31 additive `migrate` vectors) |
| Test-runner parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 19, mismatches: [], status: ok` |
| Lifecycle parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked: 37, mismatches: [], status: ok`, 7 native suites |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, both `gd-tools-coverage` and `gd-tools-test` hashes match |
| Offline unittest | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 473 tests in 521.001s — OK (skipped=26)` |
| Live Godot 4.8 unittest | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 473 tests in 644.626s — OK (skipped=10)` |
| Frozen baseline invariance | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | no diff; frozen upstream snapshot, oracle code, and baseline JSONs unchanged |

**Exact chained verification exit code: 0** (completed synchronously in the
foreground; the harness moved it to a background shell after the 600 s timeout
and reported `state="completed"` with all steps green).

Dev-probe prerequisite builds (each exit 0, foreground):

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Probe build | `cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` | 0 | built `gdscriptprobe.main` |
| Probe build | `cd blood && blood build lintprobe.main -o .blood/bin/lintprobe` | 0 | built `lintprobe.main` |
| Probe build | `cd blood && blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | built `formatprobe.main` |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-11 | Document `migrate`, sync CLI contract, retire `(debt F8)` prose and RM-14 roadmap row | `docs/native-migrate.md`, `docs/cli-contract.md`, `docs/native-coverage.md`, `docs/native-lifecycle.md`, `conductor/roadmap.md`; commits `58d02fd`, `73d906e` | pass |
| NFR-1 | Byte-exact CLI parity with Python oracle including `migrate` | `compare-native --binary blood/.blood/bin/gdtools` 98/98, 0 mismatches; `docs/native-migrate.md` parity-limits section | pass |
| NFR-2 | No regression in parser/linter/formatter/test-runner/lifecycle comparators | 499 + 994 + 490 + 19 + 37 vectors, 0 mismatches; `addon-assets --check` ok | pass |
| NFR-3 | Corpus/golden and unittest suites stay green | `manifest --check` 487, `verify` 482, `blood test` 547, offline unittest 473 OK (521.001s), live Godot 4.8 unittest 473 OK (644.626s) | pass |
| NFR-6 | Frozen reference policy respected | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` exit 0; no out-of-boundary edits | pass |
| AC-9 | Documentation and roadmap retirement complete | `docs/native-migrate.md` created; `docs/cli-contract.md` deferred claims removed and linked; both `(debt F8)` notes removed; RM-14 row removed from `conductor/roadmap.md`; grep confirms only out-of-boundary `docs/native-test-runner.md:630` remains | pass |
| AC-10 | Full integrated verification passes | Exact Phase 5 chained command exit 0; full per-command results in table above | pass |
| AC-11 | No frozen baseline or upstream snapshot drift | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` exit 0; `git diff --stat fb887c6` shows only Touches files | pass |
| AC-12 | Touch-boundary compliance | Only Touches files plus this evidence file and `verification/integrated.md` draft edited; commits `58d02fd`, `73d906e` | pass |

## Evidence paths

- `docs/native-migrate.md`
- `docs/cli-contract.md`
- `docs/native-coverage.md`
- `docs/native-lifecycle.md`
- `conductor/roadmap.md`
- `verification/integrated.md` (draft with Phase 1–4 evidence; final integrated section reserved for primary)
- `conductor/tracks/20270103-legacy-migrate-command/verification/phase-{1,2,3,4}.md`
- Full chained verification output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d6ac7205001EdN6vrSW73u754.out`

## Deviations

- Dev-only probe binaries (`gdscriptprobe`, `lintprobe`, `formatprobe`) were not prebuilt in `blood/.blood/bin/` on this tree; built them with `blood build` (untracked build artifacts under `blood/.blood/bin/`) so the exact chained verification could run. No source/baseline files changed.

## Notes

- `docs/native-test-runner.md:630` still claims "`migrate` (RM-14) is the only deferred CLI command"; that file is explicitly outside this phase's `Touches` and is recorded as out-of-scope debt for the primary.
- The exact chained verification takes >600 s (two full `unittest discover -s compat/tests` runs), so the shell harness moved the foreground command to a background shell after 600 s; that single run completed with all steps green (exit 0) and was not duplicated.
- `verification/integrated.md` is a draft containing Phase 1–4 evidence and the observed Phase 5 command results; the primary agent must complete the final integrated sign-off there after confirming the committed tree.
