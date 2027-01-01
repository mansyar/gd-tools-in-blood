# Phase R1 Verification — Review Fixes (F1–F4)

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: R1
- Date: 2027-01-02
- Branch: `chore/20270101-first-release-parity-sweep-and-packaging`
- Phase base: `67d306d`
- Toolchain: pinned Blood `0.0.23` (`BLOOD_TOOLCHAIN=0.0.23 blood` on Linux)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact phase verification (foreground, synchronous) | `git diff --check c852c16b6203a8fb281cce77401516eac8464347..HEAD -- . ':!conductor' && (cd blood && BLOOD_TOOLCHAIN=0.0.23 blood check && BLOOD_TOOLCHAIN=0.0.23 blood lint && BLOOD_TOOLCHAIN=0.0.23 blood test && BLOOD_TOOLCHAIN=0.0.23 blood build gdtools.main -o .blood/bin/gdtools) && ! grep -En 'Blood 0\.0\.19\|pinned Blood 0\.0\.19\|Windows.*Unverified' docs/*.md` | 0 | `git diff --check` clean; `ok: check`; 4158 advice-only lint lines (exit 0); `ok listed=0 picked=502 executed=228 passed=502 failed=0 skipped=0 refused=0 cached=274`; `ok: built gdtools.main -> .blood/bin/gdtools`; zero stale docs matches |
| Working-tree whitespace check | `git diff --check` | 0 | No whitespace errors in Phase R1 changes |
| Stale docs claim check | `! grep -En 'Blood 0\.0\.19\|pinned Blood 0\.0\.19\|Windows.*Unverified' docs/*.md` | 0 | No `Blood 0.0.19` CI/pinned claims or Windows `Unverified` statements remain in `docs/*.md` |

Full Blood output was captured during the exact chain above; `blood lint` emitted 4158 `advice lint[...]` lines with exit 0.

## Findings

| ID | Severity | File / line | Fix |
| --- | --- | --- | --- |
| F1 | Medium | `README.md:95` | Replaced `$h, $f = $_.Split('  ', 2)` with `$h, $f = $_ -split '  ', 2` so PowerShell splits on the double-space separator (regex `-split`) instead of binding the `char[]` `String.Split` overload and leaving a leading space in `$f`. Surrounding PowerShell snippet unchanged. |
| F2 | Medium | `docs/cli-contract.md:609-610,620`; `docs/parser-contract.md:483`; `docs/runtime-capabilities.md:73` (plus historical lines `1,5,24,115,174`) | Updated `linux` CI job to Blood `0.0.23` (matching `.github/workflows/ci.yml`) and `contract` job in `docs/parser-contract.md` to pinned Blood `0.0.23`; replaced Windows `Unverified` statements with pointers to `verification/windows.md` (native Windows x86_64 validation, pinned Blood `0.0.23`, `doctor 8/8 checks passed`) and clarified RM-18 covers permanent Windows CI/MSI only. Preserved the 2026-12-23 Linux-only Blood `0.0.19` spike observation and all historical evidence paths in `docs/runtime-capabilities.md`, with the historical version string wrapped in a code span to avoid implying a current CI pin. |
| F3 | Low | `verification/linux.md:32,57` | Trimmed only the trailing spaces on the two `doctor: 8/8 checks passed` lines; all other evidence bytes unchanged. |
| F4 | Low | `blood/packages/gdtools/godot.blood:194` | Rewrote the doc comment above `is_windows_executable_name`/`is_executable_file` to state POSIX checks a regular file (following symlinks) with an execute bit while Windows checks standard `.exe`/`.cmd`/`.bat` executable extensions (matching Python's `shutil.which`), with no code change. |

## Notes

1. F1's PowerShell 5.1 runtime check (executing the corrected README checksum snippet against an extracted `gdtools-0.1.0-windows-x86_64` directory on the linked `MSI` environment) is performed separately by the orchestrator; no Windows work was attempted in this phase.
2. One additional minimal, in-category F2 edit was made in `docs/native-coverage.md:143` (outside the listed phase touch set): the stale "Blood 0.0.19 has no `isatty` capability" wording was de-versioned to "The pinned Blood toolchain has no `isatty` capability" so the exact verification grep over `docs/*.md` exits 0 while preserving the documented rationale. `BLOOD_TOOLCHAIN=0.0.23 blood guide std` confirms no `isatty` in `std.sys.Stdio`, so the statement remains accurate on the pinned toolchain.
3. Historical version mentions in `docs/runtime-capabilities.md` retain `0.0.19` inside code spans and explicitly describe the 2026-12-23 Linux-only spike; they do not claim a current CI pin or Windows `Unverified` status.
4. No `## Primary verification` section was included in the phase commit; the orchestrator appends it after independent verification.
