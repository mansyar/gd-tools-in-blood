# Phase 4 Verification — Native Windows Release Build and Validation on MSI

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: 4
- Date: 2027-01-02
- Branch: `chore/20270101-first-release-parity-sweep-and-packaging`
- Phase base: `4da661e`
- Environment: linked `MSI` Windows x86_64 host (native PowerShell 5.1, `.NET Framework 4.x`, coreutils `sha256sum`)
- Result: **verified** (with one documented upstream Windows `doctor` Godot-resolution deviation)

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact phase verification (foreground) | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows` | 0 | Pinned Blood `0.0.23` verified, `pkg fetch`, native `--release` build, `--smoke`, CLI basics, distribution + archive + `Get-FileHash` checksum verification, extracted-binary smoke/CLI checks all passed |
| Toolchain pin + package fetch | `& 'D:\Projects\bloodshot\target\win\bin\blood.exe' --version`; `(cd blood && <blood-0.0.23> pkg fetch)` | 0 / 0 | `blood 0.0.23 (#5451f8f8, store vintage #ce5d0f30)`; `pkg: 4 verified dependencies` (`walk`, `watch`) |
| Official toolchain verification | `Invoke-WebRequest` `SHA256SUMS.txt` + `blood-0.0.23-windows-x86_64.zip` from `anomalyco/blood` `v0.0.23`, `Get-FileHash -Algorithm SHA256` | 0 | `5db3eb5c56217271f373b0000e5e6f8943a2eb22bf043af9d9da8aa95a2869dc` matched official release checksum |
| Build (release) | `blood build gdtools.main --release -o <dist>\gdtools.exe` (inside `blood/`) | 0 | `ok: built gdtools.main -> ...\.release\windows\gdtools-0.1.0-windows-x86_64\gdtools.exe` (5,297,152 bytes) |
| Smoke / hidden flag / CLI basics | `<binary> --smoke`, `--help`, `--version`, `version`, `doctor --help`, `doctor` | 0 (doctor exit 1; see Deviations) | `--smoke` single line `gdtools-dev-smoke-ok`; `--help` no `--smoke`; `--version` = `gd-tools 0.1.0`; `version` component table; `doctor --help` ok; `doctor` in healthy fixture `6/8 checks passed` (all 6 non-Godot checks pass) |
| Checksums (PowerShell `Get-FileHash`) | `Assert-SumsFile` on dist `SHA256SUMS`, release-root `SHA256SUMS`, and extracted archive `SHA256SUMS` | 0 | 4/4, 6/6, 4/4 `OK` respectively; extracted `gdtools.exe` hash equals distribution binary |
| Checksums (`sha256sum -c`) | `& 'C:\Program Files\coreutils\bin\sha256sum.exe' -c SHA256SUMS` in `.release/windows` and dist dir | 0 / 0 | 6/6 `OK`, 4/4 `OK` (LF/lowercase/two-space format compatibility) |
| Platform rejection | `... -File scripts/release.ps1 -Platform linux`; `... -File scripts/release.ps1` | 1 / 1 | `unsupported platform: linux (expected: windows)`; usage error |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-6 / AC-6 | Native Windows `--release` build, `--smoke`, CLI basics, notices inclusion, archive creation, and checksum verification succeed on linked `MSI`, with evidence committed in `verification/windows.md` | `scripts/release.ps1 -Platform windows` exit 0; `blood 0.0.23`; `--smoke` == `gdtools-dev-smoke-ok` (built and extracted); `--help`/`--version`/`version`/`doctor --help` ok; `LICENSE` + `THIRD-PARTY-NOTICES.md` bundled verbatim; `gdtools-0.1.0-windows-x86_64.zip` and `SHA256SUMS` verified by `Get-FileHash` and `sha256sum -c`; `verification/windows.md` committed | Pass (with documented `doctor` Godot-probe deviation below) |
| NFR-4 | `SHA256SUMS` generated inside the distribution layout and verified with `sha256sum -c` (or Windows equivalent) on both platforms | Dist `SHA256SUMS` (4 bundled files) + release-root `SHA256SUMS` (zip + all dist files); both `Get-FileHash` assertions and `sha256sum -c` exit 0 on Windows; LF/lowercase/two-space format | Pass |
| NFR-6 | Windows validation executes natively on linked `MSI`; record blocker and stop if link unreachable | Executed natively on MSI Windows host; link reachable and full-access; no environment blocker | Pass |
| P4.T1 | Implement Windows release and verification script (`scripts/release.ps1`) | Blood version pin + `pkg fetch`, native `--release` build, smoke/CLI assertions, distribution/zip/`SHA256SUMS` assembly and extracted-archive verification, unsupported-platform rejection | Pass |
| P4.T2 | Run native validation and commit evidence | Foreground run exit 0; `verification/windows.md` and this file record exact commands, exit codes, version, smoke output, CLI checks, artifact names, checksums, and notices bundling | Pass |

## Evidence Paths

- `scripts/release.ps1` (PowerShell 5.1 compatible; `-Platform windows` only)
- `verification/windows.md` (exact commands, exit codes, Blood version, `--smoke`, CLI checks, artifact layout, SHA256 checksums, notice bundling, deviations)
- `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-4.md` (this file)
- Gitignored artifacts on `MSI`: `.release/windows/gdtools-0.1.0-windows-x86_64/`, `.release/windows/gdtools-0.1.0-windows-x86_64.zip`, `.release/windows/SHA256SUMS`; official Blood toolchain cache in `.release/toolchain/`

## Deviations

1. **Upstream Windows `doctor` Godot probe:** `doctor` in a healthy fixture with a compiled native stub `GODOT_BIN` returning `4.8.0` reports `6/8 checks passed` and exits `1`; the two failing checks are `Godot Binary` and `Godot Version` (`Godot binary not found`). Confirmed root cause via a Blood probe on Windows: `std.sys.Fs.stat_follow_os` returns `mode=33188` (`0o100644`, no execute bits) for every Windows file, while `blood/packages/gdtools/godot.blood:195` `is_executable_file` requires `(stat.mode & 73) != 0` (`0o111`), so `GODOT_BIN` can never resolve on Windows. All 6 other checks pass; `doctor --help` exits 0. Fixing this requires an upstream change in `godot.blood`, outside Phase 4 Touches. `scripts/release.ps1` asserts that no non-Godot check fails and logs this known limitation explicitly.
2. **Official Blood 0.0.23 toolchain download:** MSI PATH defaults to Blood `0.0.26` (rejects the `0.0.23` lock), and the source-built `0.0.23` at `D:\Projects\bloodshot\target\win\bin\blood.exe` lacks the 0.0.23 std store (`blood check`/`build` fail with unbound `std.*` names). The script verifies and extracts the official SHA256-checked `blood-0.0.23-windows-x86_64.zip` into gitignored `.release/toolchain/`, then requires both `--version` pin and `blood check` before building. Optional `-BloodExe` / `$env:BLOOD_EXE` override is supported.
3. **Native stub for doctor fixture:** Windows `.cmd` stubs are rejected by Blood's execute-bit check, so the script compiles a minimal C# `fake_godot.exe` with .NET Framework `csc.exe` into the temporary fixture.
4. **Phase 1–3 toolchain provenance:** Phase 1–3 evidence was gathered under Blood `0.0.19` before the user-directed upgrade to `0.0.23` (`c93afa6`, `4da661e`). `blood/package.lock` was not modified by Phase 4.

## Notes

- Artifact names for Phase 5: `.release/windows/gdtools-0.1.0-windows-x86_64.zip` (2,395,835 bytes, SHA256 `147888740635a08da5e9952f131becd866a108ac54ec50dc0452ab6d3f5f9e58`), `.release/windows/SHA256SUMS`, and dist directory `.release/windows/gdtools-0.1.0-windows-x86_64/`. Binary SHA256: `b5df07e45d7cfd54b6f12eab2c3966f13c559e3d0838ea70cdaa78145b33beff`.
- The ZIP uses explicit forward-slash entry names rooted at `gdtools-0.1.0-windows-x86_64/` for cross-platform `unzip` compatibility.
- Follow-up recommended (outside this track's Phase 4 Touches): make `is_executable_file` in `blood/packages/gdtools/godot.blood` Windows-aware so `doctor` can pass `8/8` on Windows.
