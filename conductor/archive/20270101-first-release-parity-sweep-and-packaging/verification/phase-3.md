# Phase 3 Verification — Linux Release Build and Portable Packaging

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: 3
- Date: 2027-01-01
- Branch: `chore/20270101-first-release-parity-sweep-and-packaging`
- Phase base: `e6ee9e7`
- Head commit: `2464458` (task commits `f1af8d1`, `3411237`, `c1cca77`, `2464458`; evidence commit follows)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact phase verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && bash scripts/release.sh linux && bash scripts/release-verify.sh linux` | 0 | All Blood layers, Linux `--release` build, packaging, checksum verification, and extracted-binary smoke/CLI checks passed |
| Static (Blood) | `(cd blood && blood check)` | 0 | `ok: check` |
| Lint (Blood) | `(cd blood && blood lint)` | 0 | 4157 advice-only diagnostics; no errors |
| Unit (Blood) | `(cd blood && blood test)` | 0 | `ok listed=0 picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276` |
| Build (dev) | `(cd blood && blood build gdtools.main -o .blood/bin/gdtools)` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Toolchain pin + package fetch | `blood --version` (contains `0.0.19`); `(cd blood && blood pkg fetch)` | 0 | `blood 0.0.19 (#5e13f0cd, store vintage #c0ae8ad1)`; `pkg: 4 verified dependencies` (`walk`, `watch`) |
| Build (release) | `(cd blood && blood build gdtools.main --release -o .release/linux/gdtools-0.1.0-linux-x86_64/gdtools)` | 0 | `ok: built gdtools.main -> .../gdtools` (5,308,272 bytes, mode 0755) |
| Smoke / hidden flag / CLI basics | `<dist>/gdtools --smoke`, `--help`, `--version`, `version`, `doctor` | 0 | `--smoke` single line `gdtools-dev-smoke-ok`; `--help` does not contain `--smoke`; `--version` and `version` ok; `doctor` reports `8/8 checks passed` in a healthy fixture with stub Godot |
| Checksums + archive | `(cd .release/linux && sha256sum -c SHA256SUMS)` | 0 | 6/6 OK (archive, binary, LICENSE, THIRD-PARTY-NOTICES.md, README.md, dist SHA256SUMS) |
| Extract + verify + smoke | `bash scripts/release-verify.sh linux` | 0 | Extracted `.tar.gz` into clean `mktemp -d`; 4/4 extracted `sha256sum -c SHA256SUMS` OK; `--smoke` == `gdtools-dev-smoke-ok`; `--help`/`version`/`doctor` ok |
| Script syntax and platform rejection | `bash -n scripts/release.sh scripts/release-verify.sh`; missing/unsupported/macos platform invocations | 0 / 1 | Syntax ok; required platform argument and unsupported platforms rejected with exit 1 (windows points to `scripts/release.ps1`) |

Exact combined verification output: `/tmp/opencode/phase3-verify.log`
(inlined verbatim from the release/verify portion in `verification/linux.md`).

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-4 / AC-4 | Linux `--release` binary prints exactly `gdtools-dev-smoke-ok` for `--smoke`, hidden `--smoke` absent from `--help`, and `--help`/`version`/`doctor` succeed | `scripts/release.sh` `check_cli`/`check_smoke` assertions; exact verification output `[release] --smoke: gdtools-dev-smoke-ok`, `--help: ok (hidden --smoke absent)`, `version / --version: ok`, `doctor: 8/8 checks passed`; extracted binary repeats all checks | Pass |
| FR-5 / AC-5 | Linux distribution directory and `.tar.gz` contain binary, `LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.md`, and `SHA256SUMS`; extraction and `sha256sum -c SHA256SUMS` succeed | `.release/linux/gdtools-0.1.0-linux-x86_64/` and `.release/linux/gdtools-0.1.0-linux-x86_64.tar.gz` (2,440,731 bytes, normalized owner/group/mtime, `gzip -n`); `.release/linux/SHA256SUMS` (6 entries incl. archive) and bundled dist `SHA256SUMS` (4 entries); `scripts/release-verify.sh linux` exit 0; names and checksums recorded in `verification/linux.md` | Pass |
| NFR-1 | Pinned Blood `0.0.19` and Clang/LLD 18 conventions | `blood --version` pin check in `scripts/release.sh` (`0.0.19`); `(cd blood && blood pkg fetch)`; local Ubuntu clang 18.1.8 matches `.github/workflows/ci.yml` | Pass |
| NFR-4 | Determinism and verifiability: `SHA256SUMS` generated inside distribution layout and verified with `sha256sum -c` | Deterministic archive name `gdtools-0.1.0-linux-x86_64.tar.gz`; `tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='UTC 1970-01-01' ... \| gzip -n`; both release-root and extracted-dir `sha256sum -c SHA256SUMS` pass | Pass |
| NFR-5 | No numeric performance target; correctness parity and clean release validation are the gates | Exact phase verification exit 0; 501/501 Blood tests passed; smoke/CLI/checksum gates enforced in scripts | Pass |
| AC-11 | `blood check`, `blood lint`, `blood test`, `blood build gdtools.main -o .blood/bin/gdtools` pass on the track branch | Exact combined command exit 0; `ok: check`; 4157 advice-only lint lines; `passed=501 failed=0`; `ok: built gdtools.main -> .blood/bin/gdtools` | Pass |

## Evidence Paths

- `scripts/release.sh`
- `scripts/release-verify.sh`
- `.gitignore` (`.release/` ignored; verified with `git check-ignore -v`)
- `verification/linux.md` (exact command output, artifact names, layout, SHA256 checksums)
- `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-3.md`
- `/tmp/opencode/phase3-verify.log` (full exact-chain output including 4157 advice-only lint lines)

## Deviations

- No files outside the phase `Touches` were modified. `scripts/release.sh` and `scripts/release-verify.sh` are new files inside `scripts/` (the previously absent script directory named in `Touches`).
- `doctor`'s exit code reflects project and Godot readiness (`1` in an uninitialized directory), so both release scripts validate `doctor` by running `init` + `doctor` in a self-contained temporary healthy project with a stub `fake_godot` returning `4.8.0 --version`; this yields `8/8 checks passed` and exit `0` without requiring Godot or `compat/` at release time.
- Two `SHA256SUMS` files exist by design: `.release/linux/gdtools-0.1.0-linux-x86_64/SHA256SUMS` is bundled inside the archive and covers the four bundled files (so `sha256sum -c SHA256SUMS` succeeds after extraction), while `.release/linux/SHA256SUMS` covers the `.tar.gz` archive plus all distribution files, including the binary and bundled `SHA256SUMS`. This avoids the archive-checksum self-reference while satisfying both checksum requirements.
- `blood lint` emits 4157 pre-existing advice-only diagnostics and exits `0`; no advice cleanup was attempted.

## Notes

- Artifact names for Phase 5: `.release/linux/gdtools-0.1.0-linux-x86_64.tar.gz`, `.release/linux/SHA256SUMS`, and dist directory `.release/linux/gdtools-0.1.0-linux-x86_64/`. Binary SHA-256: `fa84799bb8387943239923b57f4219295bd19afa4c1748e7c458256107945140`; archive SHA-256: `6fd7a341612faf6f32aff3a70174cdcdd7d5b93eae2aaf7f5ac1d64a9c8469b3`.
- `scripts/release.sh` requires a platform argument and rejects unsupported platforms; `windows` is explicitly rejected with a pointer to `scripts/release.ps1 -Platform windows` (Phase 4, native Windows only).
- Task commits: `f1af8d1` (Linux release build/packaging), `3411237` (`.release/` gitignore), `c1cca77` (Linux release-verify script), `2464458` (`verification/linux.md`), plus this evidence commit.

## Primary verification

- Orchestrator-run command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && bash scripts/release.sh linux && bash scripts/release-verify.sh linux`
- Exit code: `0`
- Output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d1674339001g3EJWuqaw1bkA0.out`
- Summary: `ok: check`; 4157 pre-existing advice-only lint lines; `ok listed=0 picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276`; `ok: built gdtools.main -> .blood/bin/gdtools`; pinned Blood `0.0.19`; `--smoke: gdtools-dev-smoke-ok`; `--help: ok (hidden --smoke absent)`; `version / --version: ok`; `doctor: 8/8 checks passed`; release-root SHA256SUMS 6/6 OK; extracted SHA256SUMS 4/4 OK; `[release-verify] linux release verification passed`.
