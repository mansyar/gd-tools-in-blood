# Phase R2 Verification — Review Fixes

- Track: `20261224-native-linter`
- Phase: `R2` (Review Fixes, trivial fast path)
- Date: 2026-12-26
- Branch: `feat/20261224-native-linter`
- Base commit: `0d97810`
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact verification | `cd blood && blood check && blood lint && blood test && blood build lintprobe.main -o .blood/bin/lintprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && git diff --exit-code origin/main -- gd-tools compat/goldens` | 0 | Passed end-to-end: check ok; lint ok (advice only); 274 Blood tests passed; both binaries built; compat 121 run, OK (16 skipped); comparator 994 checked, 0 mismatches; upstream/goldens unchanged. |

## Findings / Acceptance Criteria

| Item | Affected IDs | Evidence | Status |
| --- | --- | --- | --- |
| F3 — Reject incompatible `re` inline `a`/`u` flag combinations | FR-2, NFR-2, AC-2 | Added explicit Unicode-flag tracking to `RFlags`/`flag_apply` in `blood/packages/gdtoolkit/regex.blood`: `a` and `u` cannot be combined (global or scoped), neither can be turned off, repeated same flags remain valid, and scoped flags restore after `)`. Added regression tests in `blood/packages/gdtoolkit/tests.blood`; updated `docs/native-linter.md`. | done |
| F4 — Python repr escaping for non-printable path code points | FR-7, NFR-2, AC-4 | Updated `python_path_repr` in `blood/packages/gdtools/lint_runner.blood` to decode UTF-8 code points and escape non-printable controls/separators/format/private-use code points as `\xNN`, `\uNNNN`, or `\UNNNNNNNN` with lowercase hex (preserving `\n`/`\r`/`\t`, quote/backslash escapes, and ASCII space). Added exact-byte warning tests for U+00A0, U+200B, and U+1D173 in `blood/packages/gdtools/lint_tests.blood`; updated `docs/native-linter.md`. | done |

## Evidence Paths

- `blood/packages/gdtoolkit/regex.blood`
- `blood/packages/gdtoolkit/tests.blood`
- `blood/packages/gdtools/lint_runner.blood`
- `blood/packages/gdtools/lint_tests.blood`
- `docs/native-linter.md`
- `conductor/tracks/20261224-native-linter/verification/phase-R2.md`

## Deviations

- None. Changes are confined to Phase R1 Touches (`blood/packages/gdtoolkit/**`, `blood/packages/gdtools/**`, `docs/native-linter.md`).

## Notes

- `gd-tools/` and `compat/goldens/` were not modified; `git diff --exit-code origin/main -- gd-tools compat/goldens` exited 0.
- `blood lint` reported advice-only diagnostics (existing `needless_clone`, etc.) and exited 0; no errors.
