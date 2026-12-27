# Phase R1 — Resolve review finding F1

- Track: 20261227-parser-expected-set-parity
- Phase: R1 (trivial-fix fast path)
- Date: 2026-12-27
- Branch: fix/20261227-parser-expected-set-parity
- Base: b03ece8
- Head: (see commit `fix(conductor): Resolve review findings F1 for track '20261227-parser-expected-set-parity'`)
- Result: verified

## Finding resolved

- **F1 (Low)** `compat/tests/test_parser_diagnostic_vectors.py:287`: dummy probe used POSIX-only `path.rsplit('/', 1)[-1][:-3]` and relied on a shebang executable (`#!{sys.executable}`), which breaks the comparator drift test on Windows.
- **Root-cause fix:** probe now derives vector IDs with `Path(path).stem`; `compare_vector_observations` accepts either a `Path` or an explicit command sequence via `_run_vector_probe`, preserving the existing `_run_probe` path for the native probe; the drift test invokes `[sys.executable, str(probe)]` without chmod or shebang.

## Primary verification

`(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m unittest discover -s compat/tests -k parser && compat/.venv/bin/python .conductor/evidence/phase1_red_proof.py && git diff --exit-code main -- gd-tools`

Exit code: 0

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | 0 | ok: check |
| lint | `cd blood && blood lint` | 0 | pre-existing advice warnings only |
| unit | `cd blood && blood test` | 0 | 319 passed, 0 failed |
| build | `blood build gdtools.main` + `gdscriptprobe.main` | 0 | both built |
| contract | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | 487 corpus files ok |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | 481 checked, 0 mismatches |
| contract | `compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | 499 checked, 0 mismatches |
| compat parser | `unittest discover -s compat/tests -k parser` | 0 | 10 tests OK (incl. `test_vector_comparator_reports_exact_drift`) |
| vector drift | `compat/.venv/bin/python .conductor/evidence/phase1_red_proof.py` | 0 | baseline 499/0; vectors 7/0 |
| integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | 135 tests OK (474s) |
| upstream | `git diff --exit-code main -- gd-tools` | 0 | byte-identical |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| F1 | Remove POSIX-only path splitting and shebang execution from comparator drift test | `Path(path).stem` + `[sys.executable, str(probe)]` + `_run_vector_probe`; 10 parser tests pass | pass |
| NFR-3 | Full verification passes with no regressions | all layers above exit 0 | pass |

## Evidence paths

- `compat/tests/test_parser_diagnostic_vectors.py`
- `conductor/tracks/20261227-parser-expected-set-parity/review.md`
- `conductor/tracks/20261227-parser-expected-set-parity/verification/integrated.md`

## Deviations

None.

## Notes

Post-fix verification re-ran every layer (no freshness reuse) to keep `integrated.md` valid after the test change.
