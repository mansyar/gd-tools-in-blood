# Phase R1 Verification — Review Fixes

- Track: `20261224-native-linter`
- Phase: `R1` (Review Fixes)
- Date: 2026-12-26
- Branch: `feat/20261224-native-linter`
- Base commit: `1d7285bd3fd92addaf848397b1e5b2c8d1fc93d2`
- Head commit (before evidence commit): `0dc6d7f`
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact verification | `cd blood && blood check && blood lint && blood test && blood build lintprobe.main -o .blood/bin/lintprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && git diff --exit-code origin/main -- gd-tools compat/goldens` | 0 | Passed end-to-end: check ok; lint ok (advice only); tests 274 passed, 0 failed, 0 refused; both binaries built; compat 121 run, OK (16 skipped); comparator 994 checked, 0 mismatches; upstream/goldens unchanged. |
| Unit tests (inner loop) | `blood test` | 0 | 274 passed, 0 failed, 0 skipped, 0 refused (174 cached). |
| Focused R1 test | `blood test 'gdtools.root json lint routes skip warnings to stderr and keeps stdout envelope only' --engine native` | 0 | 1 picked, 1 passed. |

## Findings / Acceptance Criteria

| Item | Affected IDs | Evidence | Status |
| --- | --- | --- | --- |
| F1 — Python-compatible Unicode naming regexes | FR-2, NFR-2, AC-2 | Rewrote `blood/packages/gdtoolkit/regex.blood` as a code-point/UTF-8 regex parser and matcher. Supports literals, `.`/dotall, classes/negated classes/ranges including non-ASCII, `\w\W\d\D\s\S` (Unicode decimal/space tables, `\w` alphanumeric + `_`), `\b\B`, `\A\Z`, `^$`, escapes including `\xHH`/`\uHHHH`/`\UHHHHHHHH`, groups, alternation, greedy/lazy/counted repetition, global `(?imsau)` and scoped flags. Unsupported constructs (lookarounds, named groups/backrefs, digit/octal escapes, verbose/locale flags, conditionals, atomic/possessive, malformed syntax) are rejected as invalid regex config. Added tests in `blood/packages/gdtoolkit/tests.blood`; documented exact surface/limits in `docs/native-linter.md`. | done |
| F2 — Pinned skipped-file warning bytes | FR-7, NFR-2, AC-4 | Replaced `read_lint_source` text read with stat + raw `std.sys.Fs.read` + custom UTF-8 validator in `blood/packages/gdtools/lint_runner.blood`, reproducing Python `OSError` (`[Errno N] strerror: '<display_path>'`) and exact `UnicodeDecodeError` byte/position spans and wording after `Warning: Skipping <display_path>: `. Preserved `files_checked` exclusion and exit semantics; warnings route to stderr including root `--json`. Added exact-byte tests in `blood/packages/gdtools/lint_tests.blood`; documented in `docs/native-linter.md`. | done |

## Evidence Paths

- `blood/packages/gdtoolkit/regex.blood`
- `blood/packages/gdtoolkit/tests.blood`
- `blood/packages/gdtools/lint_runner.blood`
- `blood/packages/gdtools/lint_tests.blood`
- `docs/native-linter.md`
- This evidence file: `conductor/tracks/20261224-native-linter/verification/phase-R1.md`

## Deviations

- None.

## Notes

- `gd-tools/` and `compat/goldens/` were not modified; `git diff --exit-code origin/main -- gd-tools compat/goldens` exited 0.
- `blood lint` reported advice-only diagnostics (existing `needless_clone`, etc.) and exited 0; no errors.
- Task commits: `144abd8` (R1.T1 regex+tests), `4c3ac19` (R1.T2 runner+tests), `0dc6d7f` (documentation).

## Primary verification

Primary independently ran the exact R1 verification command on the accepted tree before squashing the task commits. Exit code 0.

| Check | Result |
| --- | --- |
| `blood check` | `ok: check` |
| `blood lint` | exit 0; advice-only diagnostics |
| `blood test` | 274 picked, 274 passed, 0 failed, 0 skipped, 0 refused (174 cached) |
| `blood build lintprobe.main -o .blood/bin/lintprobe` | built |
| `blood build gdtools.main -o .blood/bin/gdtools` | built |
| `compat` unittest discovery | Ran 121 tests in 391.421s — OK (skipped=16) |
| `compare-native-linter` | `checked: 994`, `mismatches: []`, `status: ok` |
| `git diff --exit-code origin/main -- gd-tools compat/goldens` | exit 0, unchanged |

`phase_guard.py` reported `ok: true`, all changed source/docs within R1 Touches, no state or secret violations, and only the Phase R1 evidence file as expected non-code output. Primary inspected the commits: F1 and F2 are resolved with regression tests and updated `docs/native-linter.md`; no new dependencies or runtime divergence were introduced.
