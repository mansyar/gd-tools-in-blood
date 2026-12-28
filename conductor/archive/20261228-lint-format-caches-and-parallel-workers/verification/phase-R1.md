# Phase R1: Review Fixes — 20261228-lint-format-caches-and-parallel-workers

- Track: `20261228-lint-format-caches-and-parallel-workers`
- Branch: `feat/20261228-lint-format-caches-and-parallel-workers`
- Date: 2026-12-28
- Strategy: Trivial-fix fast path (2 Low mechanical documentation findings, no code/behavior change)
- Result: **verified**

## Findings resolved

| ID | Severity | File | Resolution |
| --- | --- | --- | --- |
| F1 | Low | `docs/native-formatter.md:139-147` | Replaced "format mode" with `"format"` tool tag, "and the formatted result" with "and a `clean: true` verdict", and "refreshes the stored stat/digest/payload" with "refreshes the stored stat/digest". |
| F2 | Low | `docs/cli-contract.md:61-68,198,202`, `docs/native-linter.md:192,214`, `docs/native-formatter.md:51,60,152` | Reworded all "capped at 8" / "caps the worker count at 8" phrasing to state that only the default is capped at 8 and an explicit `-j/--jobs` value may dispatch up to the uncached file count. |

## Checks

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| check | `cd blood && blood check` | 0 | `ok: check` |
| lint | `cd blood && blood lint` | 0 | Advisory-only baseline notes; zero warnings in touched files |
| test | `cd blood && blood test` | 0 | `ok listed=0 picked=374 executed=167 passed=374 failed=0 skipped=0 refused=0 cached=207` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |

No Blood source, test, fixture, golden, or oracle code changed; the full oracle/compat layers recorded in `verification/integrated.md` at `acc576d` remain valid by freshness reuse.

## Conclusion

Both Low documentation inaccuracies are corrected; affected checks pass; no new findings introduced.
