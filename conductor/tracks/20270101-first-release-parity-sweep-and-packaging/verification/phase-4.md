# Phase 4 Evidence — Native Windows Release Build and Validation on MSI Environment

- **Track:** 20270101-first-release-parity-sweep-and-packaging
- **Phase:** 4
- **Date:** 2027-01-02
- **Branch:** `chore/20270101-first-release-parity-sweep-and-packaging`
- **Phase base:** `9a95d7d`
- **Environment:** linked `MSI` (`environmentId: 512bcbe5-ab17-47ed-ab1f-eb057d85059d`, reachable, full-access); T3 thread `mcp:5bbfa465-2e99-4aae-b7d7-6a4b4da2e7c4`
- **Result:** blocked

## Primary verification

No passing primary verification exists for this phase; the native Windows release script was never run because the pinned Blood 0.0.19 Windows toolchain is unavailable on `MSI`.

## Commands and results

| Environment | Command | Exit | Result |
| --- | --- | --- | --- |
| MSI (Windows) | `blood --version` | 0 | `blood 0.0.26 (#2be6ca2d, store vintage #33f2e756)` — not pinned 0.0.19 |
| MSI (Windows) | `cd blood && blood pkg fetch` | 1 | `pkg: package.lock: 'toml' exceeds its package.blood edge: the ref pin (expected refs/tags/v0.0.26 for toolchain 0.0.26; run blood pkg update)` |
| MSI (Windows) | `blood toolchain install 0.0.19` | 1 | `blood: automatic install is not yet supported on Windows; use tools/install/install.ps1 with -InstallRoot to preserve .blood-proof-mtimes` |
| MSI (Windows) | `blood toolchain list` | 0 | `no toolchains installed` |
| MSI (Windows) | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows` | not run | Blocked by unpinned toolchain; no script, artifact, checksum, or `verification/windows.md` produced |
| Linux (orchestrator) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | `ok: check`; 4157 pre-existing advice-only lint lines; `passed=501 failed=0`; `ok: built gdtools.main -> .blood/bin/gdtools`; baseline diff clean |

## Acceptance criteria

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| FR-6 / NFR-6 / AC-6 | Native Windows `--release` build, `--smoke` = `gdtools-dev-smoke-ok`, `--help`/`version`/`doctor`, Windows distribution + `SHA256SUMS`, committed `verification/windows.md` | Blocked | Pinned Blood 0.0.19 Windows toolchain unavailable on `MSI`; no Windows validation claimed |
| NFR-4 | No unverified Windows parity claim | Met | No `verification/windows.md`, no Windows artifact, no commits from MSI; Linux cross-compile forbidden and not attempted |

## Blockers

1. `MSI` has Blood `0.0.26` at `C:\Users\Ansyar\AppData\Local\Programs\Blood\bin\blood.exe` (and `0.0.23` at `D:\Projects\bloodshot\target\win\bin\blood.exe`), not the pinned `0.0.19` required by NFR-1 / `BLOOD_VERSION: "0.0.19"`.
2. Upstream GitHub release `v0.0.19` assets contain only Linux and macOS builds plus `SHA256SUMS`/`UPGRADE`/api files; release notes state: "Windows x86_64 is experimental in 0.x and is not included in this release".
3. The v0.0.19 Windows Native CI workflow run (`51185889642`) failed in the Linux IR stage and produced no downloadable Windows compiler artifact.
4. `blood toolchain install 0.0.19` is unsupported on Windows; `blood toolchain list` reports no installed toolchains.
5. `blood pkg fetch` under Blood 0.0.26 exits 1 because `package.lock` is pinned to `refs/tags/v0.0.19` while toolchain 0.0.26 requires `refs/tags/v0.0.26`; updating the lock would violate the pinned-toolchain requirement and was not done.
6. No native Windows `--release` build, `--smoke` check, archive, or SHA256 verification was performed; Linux cross-compilation (`blood build --target x86_64-pc-windows-gnu` fails with `cannot resolve native inputs for gdtools.main`) and fabricated results were excluded.

## Deviations

- The `MSI` default project checkout was `mansyar/gd-tools` (no track branch); the track branch was inspected in a fresh clone of `mansyar/gd-tools-in-blood` at `origin/chore/20270101-first-release-parity-sweep-and-packaging` (`9a95d7d42fb2ce55c3cb9818cd80c7b9dab5191c`).

## Notes

- The `MSI` link was reachable and full-access; the block is the missing pinned Windows toolchain upstream, not link availability.
- The track branch remains unchanged at `9a95d7d` from this phase; `scripts/release.ps1` and `verification/windows.md` were not created.
