# Phase 5 Verification — Parser Contract Docs, CI Parity, and Scope Audit

- **Track:** 20261223-lossless-gdscript-parser
- **Phase:** 5 — Parser Contract Docs, CI Parity, and Scope Audit
- **Date:** 2026-12-23
- **Branch:** feat/20261223-lossless-gdscript-parser
- **Base commit:** 66de07e2bdc507fbe55e38daf4f1014dafd7f1fb (`66de07e`)
- **Head commit:** 4788343 (`ci: verify native parser parity with pinned tooling`)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (exact) | `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools` | 0 | All Blood checks/tests/builds/smoke, oracle verify, native parser comparator, gdtools native comparator, compat unit tests, CI YAML parse, whitespace check, and unchanged `gd-tools/` check passed. |
| Blood check | `blood check` (in `blood/`) | 0 | `ok: check` |
| Blood lint | `blood lint` (in `blood/`) | 0 | Exit 0; advisory lint findings only in pre-existing `gdtools` / `runtimeprobes` code, none in `gdscript` or `gdscriptprobe`. |
| Blood tests | `blood test` (in `blood/`) | 0 | `ok listed=0 picked=111 executed=35 passed=111 failed=0 skipped=0 refused=0 cached=76` |
| Native probe build | `blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` (in `blood/`) | 0 | `ok: built gdscriptprobe.main -> .blood/bin/gdscriptprobe` |
| gdtools build + smoke | `blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` (in `blood/`) | 0 | Build ok; `gdtools-dev-smoke-ok` |
| Oracle corpus verification | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 478`, `mismatches: []`, `status: ok` |
| Native parser parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499`, `mismatches: []`, `status: ok` (487 corpus + 12 edge inputs) |
| gdtools native parity | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []`, `status: ok` |
| Compat unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 72 tests in 59.326s`, `OK` |
| CI YAML parse | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` | 0 | Valid YAML; parsed without error. |
| Git whitespace check | `git diff --check` | 0 | No whitespace errors. |
| Upstream snapshot unchanged | `git diff --exit-code main -- gd-tools` | 0 | Empty diff; `gd-tools/` unchanged relative to `main`. |
| Goldens unchanged | `git diff --exit-code main -- compat/goldens` | 0 | Empty diff; committed parser and CLI goldens/corpus unchanged relative to `main`. |
| Scope audit | `git status --short`, source/manifest inspection | 0 | Only Phase 5 touched paths plus the allowed evidence file changed; no product package imports `compat` or depends on Python. |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| P5.T1 / FR-9, NFR-6, AC-7 | Authoritative parser contract documents public API, grammar/trivia/CST model, spans/locations, strict diagnostic schema/messages, recovery/error nodes, configurable limits, parity/divergence policy, dev-only probe/comparator workflow, and Linux/RM-18 limits; project READMEs reflect the implemented parser stack. | `docs/parser-contract.md`; updated `README.md`, `blood/README.md`, `compat/README.md`; commit `e7e98e0` (tech-stack dated note deferred to primary doc sync). | verified |
| P5.T2 / FR-10, AC-8 | CI runs native parser parity with pinned Python 3.11 and pinned Blood 0.0.19 tooling; the Linux Blood job remains Python-free; existing manifest/verify/tests contract checks are preserved; workflow YAML parses. | `.github/workflows/ci.yml` `contract` job: Clang/LLD 18 install, pinned Blood 0.0.19 checksum/install, version check, `blood pkg fetch`, probe build, `compare-native-parser --binary blood/.blood/bin/gdscriptprobe`, alongside existing bootstrap, `manifest --check`, `verify`, and compat unit tests; `linux` job unchanged and Python-free; YAML parse exit 0; commit `4788343`. | verified |
| P5.T3 / FR-10, NFR-1, NFR-5, AC-8, AC-9 | Full Blood, probe/comparator, contract, CI-YAML, git-diff, and scope regression suite passes; product code has no Python/`compat` dependency; `gd-tools/` and committed goldens are unchanged; evidence recorded. | Exact verification command exit 0; `blood test` 111/111; parser parity 499 checked / no mismatches; gdtools native parity 98 checked / no mismatches; corpus verify 478 checked / no mismatches; compat tests 72/72; `git diff --exit-code main -- gd-tools` and `-- compat/goldens` empty; package manifests/source audit clean; this evidence file. | verified |

## Evidence Paths

- `docs/parser-contract.md`
- `README.md`
- `blood/README.md`
- `compat/README.md`
- `.github/workflows/ci.yml`
- `conductor/tracks/20261223-lossless-gdscript-parser/verification/phase-5.md`

## Deviations

- None. The task-commit `conductor/tech-stack.md` update was reverted from the phase commit because Conductor state files are owned by the primary agent; its dated note is recorded in primary doc sync per workflow §6.

## Notes

- Commits: `e7e98e0` (`docs(parser): document lossless GDScript parser contract`), `4788343` (`ci: verify native parser parity with pinned tooling`). The evidence file is left uncommitted for the primary state commit, following the Phase 3/4 convention.
- Scope audit confirmed `gdscript` and `gdscriptprobe` package manifests depend only on Blood workspace packages/std with no Python or `compat` dependency; source uses no `compat` import or oracle runtime. `git status --short` shows only the Phase 5 files.
- The `linux` CI job remains Python-free; pinned Blood 0.0.19 is reused in the `contract` job to build and exercise the native probe against the committed parser baseline. Existing manifest, corpus verification, and compat unit-test checks remain in place.
- Parser parity covers all 487 manifest corpus inputs (461 valid / 26 error) and 12 edge inputs (5 valid / 7 error); output: `checked: 499`, `mismatches: []`, `status: ok`.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools`
- **Exit code:** `0`
- **Result:** Blood tests 111/111; probe and gdtools built, smoke ok; oracle verify 478; parser comparator 499 checked / 0 mismatches; gdtools comparator 98 checked / 0 mismatches; compat tests 72/72; YAML valid; gd-tools unchanged.
- **Scope audit:** phase commit contains only docs/README/compat/CI changes; `conductor/tech-stack.md` change moved to primary doc sync; no product `compat`/Python dependency; goldens unchanged.
- **Checkpoint:** `3b0c7ad` (task docs/CI commits `e7e98e0`, `4788343` squashed, with the forbidden `conductor/tech-stack.md` edit reverted for primary doc sync).
