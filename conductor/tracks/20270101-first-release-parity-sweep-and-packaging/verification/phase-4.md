# Phase 4 Verification — Native Windows Release Build and Validation on MSI

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: 4 (fix-round)
- Date: 2027-01-02
- Branch: `chore/20270101-first-release-parity-sweep-and-packaging`
- Phase base: `8b2029a` (`refactor(godot): Remove clone_in_loop warnings in Windows PATH lookup`; Windows `doctor` detection fix in `eeaef7c`, `8/8` enforcement in `53fba06`; toolchain pinned Blood `0.0.23` in `c93afa6` / `4da661e`)
- Environment: linked `MSI` Windows x86_64 host (native PowerShell 5.1, `.NET Framework 4.x`, coreutils `sha256sum`)
- Result: **verified**

## Fix-round summary

The prior Windows `doctor` deviation (`6/8 checks passed`, exit 1) was resolved in `eeaef7c`: `blood/packages/gdtools/godot.blood` now recognizes Windows `.exe`/`.cmd`/`.bat` executables in `is_executable_file` and splits `PATH` on `;` in `find_executable_on_path` (matching Python `shutil.which`), with a Linux unit test in `godot_tests.blood`. `53fba06` required `doctor` exit 0 and `8/8 checks passed` in `scripts/release.ps1`, and `8b2029a` removed two `clone_in_loop` warnings in `find_executable_on_path` with no behavior change. This final native Windows revalidation on `8b2029a` confirms `8/8 checks passed` (exit 0) for both built and extracted binaries, with all hashes/sizes in `verification/windows.md` matching this exact HEAD; no Phase 4 deviations remain.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact phase verification (foreground) | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows` | 0 | Pinned Blood `0.0.23` verified, `pkg fetch`, native `--release` build, `--smoke`, CLI basics, `doctor` `8/8 checks passed` (exit 0) on built and extracted binaries, distribution + archive + `Get-FileHash` checksum verification all passed |
| Toolchain pin + package fetch | `& '.release\toolchain\blood-0.0.23-windows-x86_64\bin\blood.exe' --version`; `(cd blood && <blood-0.0.23> pkg fetch)` | 0 / 0 | `blood 0.0.23 (#5451f8f8, store vintage #ce5d0f30)`; `pkg: 4 verified dependencies` (`walk`, `watch`) |
| Official toolchain verification | `Invoke-WebRequest` `SHA256SUMS.txt` + `blood-0.0.23-windows-x86_64.zip` from `anomalyco/blood` `v0.0.23`, `Get-FileHash -Algorithm SHA256` | 0 | `5db3eb5c56217271f373b0000e5e6f8943a2eb22bf043af9d9da8aa95a2869dc` matched official release checksum |
| Build (release) | `blood build gdtools.main --release -o <dist>\gdtools.exe` (inside `blood/`) | 0 | `ok: built gdtools.main -> ...\.release\windows\gdtools-0.1.0-windows-x86_64\gdtools.exe` (5,298,688 bytes) |
| Smoke / hidden flag / CLI basics | `<binary> --smoke`, `--help`, `--version`, `version`, `doctor --help`, `doctor` | 0 / 0 (built and extracted) | `--smoke` single line `gdtools-dev-smoke-ok`; `--help` no `--smoke`; `--version` = `gd-tools 0.1.0`; `version` component table; `doctor --help` ok; `doctor` in healthy fixture `8/8 checks passed` (exit 0) for both binaries |
| Checksums (PowerShell `Get-FileHash`) | `Assert-SumsFile` on dist `SHA256SUMS`, release-root `SHA256SUMS`, and extracted archive `SHA256SUMS` | 0 | 4/4, 6/6, 4/4 `OK` respectively; extracted `gdtools.exe` hash equals distribution binary |
| Checksums (`sha256sum -c`) | `& 'C:\Program Files\coreutils\bin\sha256sum.exe' -c SHA256SUMS` in `.release/windows` and dist dir | 0 / 0 | 6/6 `OK`, 4/4 `OK` (LF/lowercase/two-space format compatibility) |
| Platform rejection | `... -File scripts/release.ps1 -Platform linux`; `... -File scripts/release.ps1` | 1 / 1 | `unsupported platform: linux (expected: windows)`; usage error |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-6 / AC-6 | Native Windows `--release` build, `--smoke`, CLI basics, notices inclusion, archive creation, and checksum verification succeed on linked `MSI`, with evidence committed in `verification/windows.md` | `scripts/release.ps1 -Platform windows` exit 0; `blood 0.0.23`; `--smoke` == `gdtools-dev-smoke-ok` (built and extracted); `--help`/`--version`/`version`/`doctor --help` ok; `doctor` `8/8 checks passed` (exit 0) for built and extracted binaries; `LICENSE` + `THIRD-PARTY-NOTICES.md` bundled verbatim; `gdtools-0.1.0-windows-x86_64.zip` and `SHA256SUMS` verified by `Get-FileHash` and `sha256sum -c`; `verification/windows.md` committed | Pass |
| NFR-4 | `SHA256SUMS` generated inside the distribution layout and verified with `sha256sum -c` (or Windows equivalent) on both platforms | Dist `SHA256SUMS` (4 bundled files) + release-root `SHA256SUMS` (zip + all dist files); both `Get-FileHash` assertions and `sha256sum -c` exit 0 on Windows; LF/lowercase/two-space format | Pass |
| NFR-6 | Windows validation executes natively on linked `MSI`; record blocker and stop if link unreachable | Executed natively on MSI Windows host; link reachable and full-access; no environment blocker | Pass |
| P4.T1 | Implement Windows release and verification script (`scripts/release.ps1`) | Blood version pin + `pkg fetch`, native `--release` build, smoke/CLI/doctor assertions, distribution/zip/`SHA256SUMS` assembly and extracted-archive verification, unsupported-platform rejection | Pass |
| P4.T2 | Run native validation and commit evidence | Foreground run exit 0; `verification/windows.md` and this file record exact commands, exit codes, version, smoke output, CLI checks, `doctor 8/8`, artifact names, checksums, and notices bundling | Pass |

## Evidence Paths

- `scripts/release.ps1` (PowerShell 5.1 compatible; `-Platform windows` only)
- `verification/windows.md` (exact commands, exit codes, Blood version, `--smoke`, CLI checks, `doctor 8/8`, artifact layout, SHA256 checksums, notice bundling, notes)
- `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-4.md` (this file)
- Gitignored artifacts on `MSI`: `.release/windows/gdtools-0.1.0-windows-x86_64/`, `.release/windows/gdtools-0.1.0-windows-x86_64.zip`, `.release/windows/SHA256SUMS`; official Blood toolchain cache in `.release/toolchain/`

## Deviations

None for Phase 4.

## Notes

1. **Official Blood 0.0.23 toolchain download:** MSI PATH defaults to Blood `0.0.26` (rejects the `0.0.23` lock), and the source-built `0.0.23` at `D:\Projects\bloodshot\target\win\bin\blood.exe` lacks the 0.0.23 std store (`blood check`/`build` fail with unbound `std.*` names). The script verifies and extracts the official SHA256-checked `blood-0.0.23-windows-x86_64.zip` (`5db3eb5c56217271f373b0000e5e6f8943a2eb22bf043af9d9da8aa95a2869dc`) into gitignored `.release/toolchain/`, then requires both `--version` pin and `blood check` before building. Optional `-BloodExe` / `$env:BLOOD_EXE` override is supported.
2. **Native stub for doctor fixture:** The script compiles a minimal C# `fake_godot.exe` with .NET Framework `csc.exe` into the temporary fixture so `doctor` exercises real `GODOT_BIN` resolution and version probing (`4.8.0`) on Windows without a Godot installation.
3. **Phase 1–3 toolchain provenance:** Phase 1–3 evidence was gathered under Blood `0.0.19` before the user-directed upgrade to `0.0.23` (`c93afa6`, `4da661e`). `blood/package.lock` was not modified by Phase 4.
4. **Artifact names for Phase 5 (final HEAD `8b2029a`):** `.release/windows/gdtools-0.1.0-windows-x86_64.zip` (2,396,712 bytes, SHA256 `9e72a95982251e49e8161263d3e35d64b71cbdb463100b5de72cabdfd049d5fc`), `.release/windows/SHA256SUMS`, and dist directory `.release/windows/gdtools-0.1.0-windows-x86_64/`. Binary SHA256: `72928e72985a2ba54392e3c79c49d89652834ae835c3bcf41c99f1148a3a4572`.
5. The ZIP uses explicit forward-slash entry names rooted at `gdtools-0.1.0-windows-x86_64/` for cross-platform `unzip` compatibility.

## Primary verification

- Command (orchestrator, Linux primary check on final HEAD `a4cebe8`): `(cd blood && BLOOD_TOOLCHAIN=0.0.23 blood check && BLOOD_TOOLCHAIN=0.0.23 blood lint && BLOOD_TOOLCHAIN=0.0.23 blood test && BLOOD_TOOLCHAIN=0.0.23 blood build gdtools.main -o .blood/bin/gdtools) && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- Exit code: `0`
- Output: `/tmp/opencode/p4-verify.out` (and initial foreground run `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d33a0223001OQVnFaEy5hx6nw.out`)
- Summary: `ok: check`; `blood lint` 4158 advice-only lines, 0 warnings, exit 0; `ok listed=0 picked=502 executed=228 passed=502 failed=0 skipped=0 refused=0 cached=274`; `ok: built gdtools.main -> .blood/bin/gdtools`; baseline diff clean.
- Native Windows primary verification: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows` on linked `MSI` at final code HEAD `8b2029a` (evidence commit `a4cebe8`), exit `0`, `doctor` `8/8 checks passed`; full native output and checksums recorded above and in `verification/windows.md`.
