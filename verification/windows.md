# Windows Release Build and Portable Packaging Evidence

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: 4 (Covers FR-6, NFR-4, NFR-6, AC-6)
- Date: 2027-01-02
- Branch: `chore/20270101-first-release-parity-sweep-and-packaging`
- Phase base: `eeaef7c` (fix-round: Windows `doctor` Godot executable detection + `8/8` enforcement; pinned Blood `0.0.23` after user-directed upgrade in `c93afa6` / `4da661e`)
- Environment: linked `MSI` Windows x86_64 host, native PowerShell 5.1
- Toolchain: official Blood `0.0.23` (`blood 0.0.23 (#5451f8f8, store vintage #ce5d0f30)`), from SHA256-verified `blood-0.0.23-windows-x86_64.zip` (official release SHA256 `5db3eb5c56217271f373b0000e5e6f8943a2eb22bf043af9d9da8aa95a2869dc`)
- Result: **verified**

## Historical toolchain note

Phase 1–3 evidence (`verification/parity-sweep.md`, `verification/notices.md`, `verification/linux.md`) was gathered under Blood `0.0.19` before the user-directed toolchain upgrade to `0.0.23` in commit `c93afa6`. Phase 4 validates natively on Windows with pinned Blood `0.0.23` and the committed `refs/tags/v0.0.23` lock (`blood/package.lock` unchanged by Phase 4).

## Exact verification commands and exit codes

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows
```

- Exit code: `0`
- Blood version: `blood 0.0.23 (#5451f8f8, store vintage #ce5d0f30)` (contains pinned `0.0.23`)
- `--smoke`: `gdtools-dev-smoke-ok` (single line, exact match; repeated on extracted archive binary)
- CLI checks (built and extracted binaries): `--help` exit 0 and hidden `--smoke` absent; `--version` prints `gd-tools 0.1.0`; `version` prints the component versions table; `doctor --help` exit 0; `doctor` emits `8/8 checks passed` (exit 0) in a healthy project fixture with a native Windows Godot stub

Supporting checks:

| Command | Exit | Result |
| --- | --- | --- |
| `& 'C:\Users\Ansyar\.t3\scratch\gd-tools-in-blood-phase4\.release\toolchain\blood-0.0.23-windows-x86_64\bin\blood.exe' --version` | 0 | `blood 0.0.23 (#5451f8f8, store vintage #ce5d0f30)` |
| `(cd blood && <blood-0.0.23> pkg fetch)` | 0 | `pkg: 4 verified dependencies` (`walk`, `watch`) |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform linux` | 1 | `[release] ERROR: unsupported platform: linux (expected: windows)` |
| `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1` | 1 | `[release] ERROR: usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows` |
| `& 'C:\Program Files\coreutils\bin\sha256sum.exe' -c SHA256SUMS` (in `.release/windows`) | 0 | 6/6 `OK` (confirms `sha256sum -c` format compatibility) |
| `& 'C:\Program Files\coreutils\bin\sha256sum.exe' -c SHA256SUMS` (in dist dir) | 0 | 4/4 `OK` |

## Exact release output

```text
[release] blood --version: blood 0.0.23 (#5451f8f8, store vintage #ce5d0f30)
[release] blood check: ok
[release] pkg: 4 verified dependencies
[release]   walk: ffi (0 c_sources, 0 libs)
[release]   watch: ffi (0 c_sources, 0 libs)
[release] ok: built gdtools.main -> C:\Users\Ansyar\.t3\scratch\gd-tools-in-blood-phase4\.release\windows\gdtools-0.1.0-windows-x86_64\gdtools.exe
[release] --smoke: gdtools-dev-smoke-ok
[release] --help: ok (hidden --smoke absent)
[release] version / --version: ok
[release] doctor --help: ok
[release] doctor: 8/8 checks passed
[release] distribution SHA256SUMS:
[release] gdtools.exe : OK
[release] LICENSE : OK
[release] THIRD-PARTY-NOTICES.md : OK
[release] README.md : OK
[release] release-root SHA256SUMS:
[release] gdtools-0.1.0-windows-x86_64.zip : OK
[release] gdtools-0.1.0-windows-x86_64/gdtools.exe : OK
[release] gdtools-0.1.0-windows-x86_64/LICENSE : OK
[release] gdtools-0.1.0-windows-x86_64/THIRD-PARTY-NOTICES.md : OK
[release] gdtools-0.1.0-windows-x86_64/README.md : OK
[release] gdtools-0.1.0-windows-x86_64/SHA256SUMS : OK
[release] extracted archive SHA256SUMS:
[release] gdtools.exe : OK
[release] LICENSE : OK
[release] THIRD-PARTY-NOTICES.md : OK
[release] README.md : OK
[release] extracted --smoke: gdtools-dev-smoke-ok
[release] extracted --help: ok (hidden --smoke absent)
[release] extracted version / --version: ok
[release] extracted doctor --help: ok
[release] extracted doctor: 8/8 checks passed
[release] distribution: C:\Users\Ansyar\.t3\scratch\gd-tools-in-blood-phase4\.release\windows\gdtools-0.1.0-windows-x86_64
[release] archive: C:\Users\Ansyar\.t3\scratch\gd-tools-in-blood-phase4\.release\windows\gdtools-0.1.0-windows-x86_64.zip
[release] checksums: C:\Users\Ansyar\.t3\scratch\gd-tools-in-blood-phase4\.release\windows\SHA256SUMS
[release] archive sha256: 2b7c59839c3eaaa06001febed48d9fed68de278b51fd7199ea1087bf83e2e497
[release] binary sha256: c7706a908c17a3dbad022471be30be0795522d1717a992b6e5bbc07276173d05
[release] windows release verification passed
```

## Artifact names, layout, and checksums

All artifacts live under the gitignored `.release/windows/` directory:

```text
.release/windows/
├── SHA256SUMS                                         # 638 bytes; archive + all dist files
├── gdtools-0.1.0-windows-x86_64.zip                   # 2,397,130 bytes; 5 entries with forward-slash paths
└── gdtools-0.1.0-windows-x86_64/
    ├── gdtools.exe                                    # 5,297,152 bytes; Blood --release binary
    ├── LICENSE                                        # 1,064 bytes; root MIT License
    ├── THIRD-PARTY-NOTICES.md                         # 35,692 bytes; upstream/toolchain notices
    ├── README.md                                      # 16,581 bytes; project README
    └── SHA256SUMS                                     # 317 bytes; 4 bundled files
```

Archive entries (rooted at `gdtools-0.1.0-windows-x86_64/`, `/` separators):
`gdtools.exe`, `LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.md`, `SHA256SUMS`.

The archive was extracted into a clean temporary directory and every extracted file was verified with `Get-FileHash -Algorithm SHA256` against the extracted `SHA256SUMS` and the release-root `SHA256SUMS`; the extracted `gdtools.exe` hash additionally matched the distribution binary.

### SHA256SUMS — `.release/windows/SHA256SUMS`

```text
2b7c59839c3eaaa06001febed48d9fed68de278b51fd7199ea1087bf83e2e497  gdtools-0.1.0-windows-x86_64.zip
c7706a908c17a3dbad022471be30be0795522d1717a992b6e5bbc07276173d05  gdtools-0.1.0-windows-x86_64/gdtools.exe
b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021  gdtools-0.1.0-windows-x86_64/LICENSE
ccf07c764550424473617b4009c36d27f333ad0efef9471e7283795b93ab8c01  gdtools-0.1.0-windows-x86_64/THIRD-PARTY-NOTICES.md
54aa82153fbc2e8b9449127d66be70836e3270a87ac0d053bd303807fad0e2ba  gdtools-0.1.0-windows-x86_64/README.md
c54636038d3a817d65f531398ec994f27995cfa00656e82645d9855c73e2a836  gdtools-0.1.0-windows-x86_64/SHA256SUMS
```

### SHA256SUMS — `.release/windows/gdtools-0.1.0-windows-x86_64/SHA256SUMS` (bundled in archive)

```text
c7706a908c17a3dbad022471be30be0795522d1717a992b6e5bbc07276173d05  gdtools.exe
b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021  LICENSE
ccf07c764550424473617b4009c36d27f333ad0efef9471e7283795b93ab8c01  THIRD-PARTY-NOTICES.md
54aa82153fbc2e8b9449127d66be70836e3270a87ac0d053bd303807fad0e2ba  README.md
```

- Archive SHA256: `2b7c59839c3eaaa06001febed48d9fed68de278b51fd7199ea1087bf83e2e497`
- Binary SHA256: `c7706a908c17a3dbad022471be30be0795522d1717a992b6e5bbc07276173d05`
- `SHA256SUMS` files use lowercase hex, two spaces, LF endings, no BOM; `sha256sum -c SHA256SUMS` exits 0 in both `.release/windows/` and the distribution directory.

## Notice bundling verification

The bundled `LICENSE` and `THIRD-PARTY-NOTICES.md` are byte-identical to the repository root files (matching SHA256 `b1fe69afe...` and `ccf07c76...`):

- `LICENSE`: contains `Copyright (c) 2026 Anomaly` and full MIT grant (`Permission is hereby granted`).
- `THIRD-PARTY-NOTICES.md`: contains `Copyright (c) 2026 Anomaly`, `mansyar`, `Unicode License V3`, `Apache`, and `trademark`.

## Deviations and notes

1. **Blood binary selection:** MSI default PATH contains Blood `0.0.26`, which rejects the pinned `0.0.23` lock. A source-built `blood 0.0.23` at `D:\Projects\bloodshot\target\win\bin\blood.exe` passed `--version` and `pkg fetch` but failed `blood check`/`build` because it lacks the 0.0.23 std store. The script therefore downloads the official `blood-0.0.23-windows-x86_64.zip` into gitignored `.release/toolchain/`, verifies it against the release's `SHA256SUMS.txt`, extracts it, and prefers that binary (while also accepting an explicit `-BloodExe` / `$env:BLOOD_EXE` or PATH binary that passes both `--version` pin and `blood check`). No file outside Phase 4 Touches was modified.
2. **Windows `doctor` fix-round (`eeaef7c`):** The prior `6/8` (exit 1) limitation was resolved in `blood/packages/gdtools/godot.blood`: `is_executable_file` now recognizes Windows `.exe`/`.cmd`/`.bat` executables and `find_executable_on_path` splits `PATH` on `;` (matching Python `shutil.which`), with a Linux unit test added in `godot_tests.blood`. `scripts/release.ps1` now requires `doctor` exit 0 and `8/8 checks passed` for both the built and extracted binaries; this native Windows run confirms `8/8 checks passed` (exit 0) for both. No deviations remain for Phase 4.
3. **Stub Godot compilation:** The script compiles a tiny C# stub `.exe` with the built-in .NET Framework `csc.exe` into the temporary fixture so `doctor` exercises real `GODOT_BIN` resolution and version probing (`4.8.0`) on Windows without requiring a Godot installation.
4. **Two `SHA256SUMS` files by design:** distribution `SHA256SUMS` covers the 4 bundled files; release-root `SHA256SUMS` covers the `.zip` plus all distribution files including the bundled `SHA256SUMS`, avoiding archive self-reference.
