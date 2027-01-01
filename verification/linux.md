# Linux Release Build and Portable Packaging Evidence

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: 3 (Covers FR-4, FR-5, NFR-1, NFR-4, NFR-5, AC-4, AC-5)
- Date: 2027-01-01
- Branch: `chore/20270101-first-release-parity-sweep-and-packaging`
- Phase base: `e6ee9e7`
- Toolchain: Blood `0.0.19` (`blood 0.0.19 (#5e13f0cd, store vintage #c0ae8ad1)`), Ubuntu clang `18.1.8`, matching `.github/workflows/ci.yml` (Clang/LLD 18)
- Result: **verified**

## Exact verification command

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && bash scripts/release.sh linux && bash scripts/release-verify.sh linux
```

- Exit code: `0`
- Full combined output: `/tmp/opencode/phase3-verify.log` (4157 advice-only lint diagnostics, no errors)
- Blood layer results: `ok: check`; 4157 `advice lint[...]` lines (exit 0); `ok listed=0 picked=501 executed=225 passed=501 failed=0 skipped=0 refused=0 cached=276`; `ok: built gdtools.main -> .blood/bin/gdtools`

## Exact release and verification output

```text
[release] blood --version: blood 0.0.19 (#5e13f0cd, store vintage #c0ae8ad1)
pkg: 4 verified dependencies
  walk: ffi (0 c_sources, 0 libs)
  watch: ffi (0 c_sources, 0 libs)
ok: built gdtools.main -> /root/.t3/worktrees/gd-tools-in-blood/t3-546887d2-2f538b19543835b1/.release/linux/gdtools-0.1.0-linux-x86_64/gdtools
[release] --smoke: gdtools-dev-smoke-ok
[release] --help: ok (hidden --smoke absent)
[release] version / --version: ok
[release] doctor: 8/8 checks passed                                                
gdtools-0.1.0-linux-x86_64.tar.gz: OK
gdtools-0.1.0-linux-x86_64/gdtools: OK
gdtools-0.1.0-linux-x86_64/LICENSE: OK
gdtools-0.1.0-linux-x86_64/THIRD-PARTY-NOTICES.md: OK
gdtools-0.1.0-linux-x86_64/README.md: OK
gdtools-0.1.0-linux-x86_64/SHA256SUMS: OK
[release] distribution: /root/.t3/worktrees/gd-tools-in-blood/t3-546887d2-2f538b19543835b1/.release/linux/gdtools-0.1.0-linux-x86_64
[release] archive: /root/.t3/worktrees/gd-tools-in-blood/t3-546887d2-2f538b19543835b1/.release/linux/gdtools-0.1.0-linux-x86_64.tar.gz
[release] checksums: /root/.t3/worktrees/gd-tools-in-blood/t3-546887d2-2f538b19543835b1/.release/linux/SHA256SUMS
[release-verify] verifying release-root SHA256SUMS (archive and distribution files)
gdtools-0.1.0-linux-x86_64.tar.gz: OK
gdtools-0.1.0-linux-x86_64/gdtools: OK
gdtools-0.1.0-linux-x86_64/LICENSE: OK
gdtools-0.1.0-linux-x86_64/THIRD-PARTY-NOTICES.md: OK
gdtools-0.1.0-linux-x86_64/README.md: OK
gdtools-0.1.0-linux-x86_64/SHA256SUMS: OK
[release-verify] extracting /root/.t3/worktrees/gd-tools-in-blood/t3-546887d2-2f538b19543835b1/.release/linux/gdtools-0.1.0-linux-x86_64.tar.gz into /tmp/tmp.TyYwdWSE47
[release-verify] verifying extracted SHA256SUMS
gdtools: OK
LICENSE: OK
THIRD-PARTY-NOTICES.md: OK
README.md: OK
[release-verify] extracted --smoke: gdtools-dev-smoke-ok
[release-verify] extracted --help / version: ok
[release-verify] extracted doctor: 8/8 checks passed                                                
[release-verify] linux release verification passed
```

## Artifact names and layout

All release artifacts are written under the gitignored `.release/` directory. Names are
deterministic from `GDTOOLS_VERSION` (`0.1.0`, matching
`blood/packages/gdtools/package.blood`), platform `linux`, and `uname -m`
(`x86_64`). Phase 5 can reference these exact names:

```text
.release/
└── linux/
    ├── SHA256SUMS                              # archive + distribution files
    ├── gdtools-0.1.0-linux-x86_64.tar.gz       # release archive (root folder gdtools-0.1.0-linux-x86_64/)
    └── gdtools-0.1.0-linux-x86_64/             # distribution directory
        ├── gdtools                             # Blood --release binary (5,308,272 bytes, mode 0755)
        ├── LICENSE                             # root MIT License (1,064 bytes)
        ├── THIRD-PARTY-NOTICES.md              # verbatim upstream/toolchain notices (33,691 bytes)
        ├── README.md                           # documentation pointer / project README (16,581 bytes)
        └── SHA256SUMS                          # checksums for the four bundled files
```

Archive size: `2,440,731` bytes; tar entries use normalized owner/group `0/0`,
mtime `1970-01-01` (UTC), sorted names, and `gzip -n` (no embedded timestamp)
for reproducible packaging.

`sha256sum -c SHA256SUMS` is run twice by `scripts/release-verify.sh linux`:
once from `.release/linux/` (covering the `.tar.gz` archive and the distribution
files), and once from the clean extracted directory (covering `gdtools`,
`LICENSE`, `THIRD-PARTY-NOTICES.md`, and `README.md`). The extracted binary is
then checked for `--smoke` == `gdtools-dev-smoke-ok` (single line), `--help`
without hidden `--smoke`, `--version`/`version`, and `doctor` (8/8 checks passed
against a self-contained healthy fixture with a stub Godot binary).

## SHA256SUMS — `.release/linux/SHA256SUMS`

```text
6fd7a341612faf6f32aff3a70174cdcdd7d5b93eae2aaf7f5ac1d64a9c8469b3  gdtools-0.1.0-linux-x86_64.tar.gz
fa84799bb8387943239923b57f4219295bd19afa4c1748e7c458256107945140  gdtools-0.1.0-linux-x86_64/gdtools
b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021  gdtools-0.1.0-linux-x86_64/LICENSE
83f7ac3d6befbb9d85234ce8798812e0c70b367c8534b9ed1a6806d63cbb2cca  gdtools-0.1.0-linux-x86_64/THIRD-PARTY-NOTICES.md
54aa82153fbc2e8b9449127d66be70836e3270a87ac0d053bd303807fad0e2ba  gdtools-0.1.0-linux-x86_64/README.md
95739bba31c2339160e3d340e9472846e6e5e5537122716ff7311ca4ceb8292e  gdtools-0.1.0-linux-x86_64/SHA256SUMS
```

## SHA256SUMS — `.release/linux/gdtools-0.1.0-linux-x86_64/SHA256SUMS` (bundled in archive)

```text
fa84799bb8387943239923b57f4219295bd19afa4c1748e7c458256107945140  gdtools
b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021  LICENSE
83f7ac3d6befbb9d85234ce8798812e0c70b367c8534b9ed1a6806d63cbb2cca  THIRD-PARTY-NOTICES.md
54aa82153fbc2e8b9449127d66be70836e3270a87ac0d053bd303807fad0e2ba  README.md
```

## Platform argument handling

`scripts/release.sh` and `scripts/release-verify.sh` require exactly one platform
argument. Unsupported or missing platforms exit `1` with a usage/platform
error; `windows` is rejected with a pointer to the native
`scripts/release.ps1 -Platform windows` workflow (Phase 4, out of scope here):

```text
[release] ERROR: usage: bash scripts/release.sh <linux>                 (exit 1)
[release] ERROR: unsupported platform: macos (expected: linux)          (exit 1)
[release-verify] ERROR: unsupported platform: macos (expected: linux)   (exit 1)
```
