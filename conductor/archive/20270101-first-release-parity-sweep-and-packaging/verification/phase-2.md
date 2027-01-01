# Phase 2 Verification — MIT Licensing and Third-Party Notices Audit

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: 2
- Date: 2027-01-01
- Branch: `chore/20270101-first-release-parity-sweep-and-packaging`
- Phase base: `9874d5a`
- Head commit: `7a7098e` (task commits `b88c1b9`, `7a7098e`; evidence commit follows)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && test -f LICENSE && test -f THIRD-PARTY-NOTICES.md && grep -Fq "Copyright (c) 2026 Anomaly" LICENSE && grep -Fq "mansyar" THIRD-PARTY-NOTICES.md && grep -Fq "Unicode License V3" THIRD-PARTY-NOTICES.md && grep -Fq "Apache" THIRD-PARTY-NOTICES.md && grep -Fiq "trademark" THIRD-PARTY-NOTICES.md` | 0 | All Blood layers and all six notice assertions passed |
| Static (Blood) | `(cd blood && blood check)` | 0 | `ok: check` |
| Lint (Blood) | `(cd blood && blood lint)` | 0 | 4157 advice-only diagnostics; no errors |
| Unit (Blood) | `(cd blood && blood test)` | 0 | `ok listed=0 picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276` |
| Build | `(cd blood && blood build gdtools.main -o .blood/bin/gdtools)` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Verbatim notice provenance | `cmp -s /root/.blood/toolchains/v0.0.19/LICENSE LICENSE`; Python substring comparison against `/root/.blood/toolchains/v0.0.19/UNICODE-LICENSE.txt` and `/root/.blood/toolchains/v0.0.19/THIRD-PARTY-NOTICES.md` | 0 | `LICENSE` byte-identical to pinned MIT; Unicode License V3 block verbatim; Appendix A byte-identical to pinned toolchain notices |
| Pinned addon asset check | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`; all 11 pinned `.gd` addon assets byte-identical to `gd-tools/` |

Exact combined verification output:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d15f8c43001G7Knukrw70iuDf.out`

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-3 / AC-3 | Root `LICENSE` and `THIRD-PARTY-NOTICES.md` preserve all required copyright/licence notices for the shipped binary and bundled assets | `LICENSE` (21-line MIT, `Copyright (c) 2026 Anomaly`, byte-identical to pinned toolchain); `THIRD-PARTY-NOTICES.md` (683 lines) attributing Blood/Anomaly, `mansyar`/gd-tools, gdtoolkit 4.8.0 (`Copyright (c) 2019 Pawel Lampe`, MIT), Unicode License V3, Apache 2.0 notcurses, 11 pinned addon `.gd` files, editor plugin/agent skill assets, coverage HTML templates, and explicit no-trademark statement; verbatim pinned toolchain notices in Appendix A; exact verification grep assertions all exit 0 | Pass |
| NFR-3 | Notices audit maps every bundled asset to its licence and notice file | `verification/notices.md` table mapping shipped runtime components, all 11 pinned addon `.gd` files, four editor plugin assets, `SKILL.md`, both coverage HTML templates, and non-shipped development/CI references; `addon-assets --check` `status: ok` | Pass |
| AC-11 | Blood toolchain pinned at `0.0.19`; `blood check`, `blood lint`, `blood test`, `blood build gdtools.main` pass | Exact combined command exit 0; 501/501 Blood tests passed; build ok; lint advice-only exit 0 | Pass |

## Evidence Paths

- `LICENSE`
- `THIRD-PARTY-NOTICES.md`
- `verification/notices.md`
- `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-2.md`
- `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-1.md` (pinned addon asset hashes)
- `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d15f1212001JWFr2EIUCFHubJ.out` (first exact-chain run with explicit `VERIFY_EXIT=0` echo)
- `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d15f8c43001G7Knukrw70iuDf.out` (exact verbatim verification command)

## Deviations

- `THIRD-PARTY-NOTICES.md` reproduces the entire pinned Blood 0.0.19 `THIRD-PARTY-NOTICES.md` (496 lines) verbatim as Appendix A, plus the verbatim 39-line `UNICODE-LICENSE.txt`, rather than excerpting; this preserves complete Apache 2.0, Unicode License V3, and MIT notice text and all component attributions required by the pinned toolchain.
- `blood lint` emits 4157 pre-existing advice-only diagnostics and exits `0`; no advice cleanup was attempted.
- No file outside the phase Touches was modified. `blood check`/`test`/`build` auto-sync left the working tree clean apart from the new `verification/notices.md` and this evidence file before commit.

## Notes

- Upstream `gd-tools/` (`mansyar/gd-tools@1d8cbac3a9b11d8de90f8b698a460575f3c0800d`) declares MIT in `gd-tools/pyproject.toml` (`license = {text = "MIT"}`, author `mansyar <m.ansyarafi@gmail.com>`) and `gd-tools/README.md` ("11. License: MIT") but ships no standalone `LICENSE` file; attribution is preserved with the exact metadata and upstream URL in `THIRD-PARTY-NOTICES.md`.
- `compat/NOTICE` and `compat/corpus/upstream-gdtoolkit-4.8.0/LICENSE` are development/CI-only and are not shipped in the release archive; they are mapped in `verification/notices.md` for completeness.
- Task commits: `b88c1b9` (root MIT `LICENSE`), `7a7098e` (`THIRD-PARTY-NOTICES.md`), plus the evidence commit for `verification/notices.md` and this report.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && test -f LICENSE && test -f THIRD-PARTY-NOTICES.md && grep -Fq "Copyright (c) 2026 Anomaly" LICENSE && grep -Fq "mansyar" THIRD-PARTY-NOTICES.md && grep -Fq "Unicode License V3" THIRD-PARTY-NOTICES.md && grep -Fq "Apache" THIRD-PARTY-NOTICES.md && grep -Fiq "trademark" THIRD-PARTY-NOTICES.md`
- Exit code: `0`
- Output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d15f8c43001G7Knukrw70iuDf.out`
- Summary: `ok: check`; 4157 advice-only lint lines; `passed=501 failed=0`; `ok: built gdtools.main -> .blood/bin/gdtools`; both notice files present and all six notice grep assertions satisfied.
- Orchestrator independent re-run: same exact command, exit `0`, output `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d1605882001Zt5hWTbFsFg81d.out` (`ok: check`, 4157 advice-only lint lines, `passed=501 failed=0`, build ok, all notice assertions pass).
