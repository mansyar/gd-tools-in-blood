# Review: Run first-release parity sweep, notices audit, and portable Linux/Windows packaging (RM-13)

- **Track:** `20270101-first-release-parity-sweep-and-packaging`
- **Type:** `chore`
- **Branch:** `chore/20270101-first-release-parity-sweep-and-packaging`
- **Range:** `c852c16b6203a8fb281cce77401516eac8464347..60880f6`
- **Date:** `2027-01-02T06:55:00Z`
- **Verdict:** `PASS`

## Summary

All five phases (50/50 tasks) and Phase R1 are verified and integrated verification passes on the final code tree with Blood `0.0.23` pinned: full comparator/unittest parity with zero mismatches, full MIT/third-party notices audit, portable Linux packaging, native Windows `MSI` validation with `doctor 8/8 checks passed`, a collision-safe `v*`/`workflow_dispatch` release workflow, and synchronized README/roadmap. Round 1 reported 0 Critical / 0 High and four objective documentation/comment/whitespace findings (F1–F4); all four were fixed in Phase R1 (checkpoint `8e20b51`, primary verification `a409217`) and confirmed resolved by the round-2 delta re-review with 0 remaining findings.

## Verification

Freshness reuse per §3.1: `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/integrated.md` (commit `9ade7d5`, checkpoint `82ef724`) passed every configured layer; `git diff --name-only 9ade7d5..HEAD -- . ':!conductor'` is empty (only a dated `conductor/tech-stack.md` note followed). All `BLOOD_TOOLCHAIN=0.0.23` commands below exited `0`.

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `BLOOD_TOOLCHAIN=0.0.23 blood test` | pass (502/502) | `verification/integrated.md`, `verification/phase-5.md` |
| lint | `BLOOD_TOOLCHAIN=0.0.23 blood lint` | pass (4158 advice-only) | `verification/integrated.md` |
| typecheck/check | `BLOOD_TOOLCHAIN=0.0.23 blood check` | pass | `verification/integrated.md` |
| build | `blood build gdtools.main/gdscriptprobe.main/lintprobe.main/formatprobe.main` | pass | `verification/integrated.md` |
| contract | `manifest --check`, `verify`, six comparators, `addon-assets --check`, 336 offline + 336 live Godot unittests | pass (zero mismatches) | `verification/parity-sweep.md`, `verification/integrated.md` |
| baseline | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | pass | `verification/integrated.md` |
| packaging | `scripts/release.sh linux && scripts/release-verify.sh linux`; native `scripts/release.ps1 -Platform windows` on `MSI` | pass (`--smoke`, `doctor 8/8`, SHA256SUMS 6/6 + 4/4) | `verification/linux.md`, `verification/windows.md` |
| workflow | YAML parse asserting `v*` and `BLOOD_VERSION: "0.0.23"` | pass | `verification/integrated.md`, `.github/workflows/release.yml` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1–P1.T3, P5.T3 | `verification/parity-sweep.md`, `verification/integrated.md` | covered |
| FR-2 | P1.T4 | `verification/parity-sweep.md` (F2 residual stale docs claims) | partial |
| FR-3 | P2.T1–P2.T3 | `verification/notices.md`, `addon-assets --check` | covered |
| FR-4 | P3.T1 | `verification/linux.md`, `scripts/release.sh` | covered |
| FR-5 | P3.T2–P3.T3 | `verification/linux.md`, `scripts/release-verify.sh` | covered |
| FR-6 | P4.T1–P4.T2 | `verification/windows.md`, native MSI run | covered |
| FR-7 | P5.T1 | `.github/workflows/release.yml`, `verification/integrated.md` | covered |
| FR-8 | P1.T2.3, P5.T3 | baseline diff exit 0 | covered |
| FR-9 | P5.T2 | `README.md`, `conductor/roadmap.md` RM-13 `Dropped` | covered |
| FR-10 | P5.T3.2 | `verification/integrated.md` | covered |
| NFR-1 | P3.T1, P5.T1 | `BLOOD_VERSION: "0.0.23"`, Clang/LLD 18 pins | covered |
| NFR-2 | P1.T3, P5.T3 | offline comparators, bundled notices | covered |
| NFR-3 | P4/upgrade sync | baseline diff, documented two-file AC-6 exception | covered |
| NFR-4 | P3.T2, P4.T1 | SHA256SUMS 6/6 + 4/4 (F1 README snippet caveat) | covered |
| NFR-5 | P5.T3 | no numeric performance target | covered |
| NFR-6 | P4.T2 | native MSI validation at `a4cebe8` | covered |
| AC-1 | P1.T1–P1.T3, P5.T3 | `verification/parity-sweep.md`, `verification/integrated.md` | covered |
| AC-2 | P1.T4 | `verification/parity-sweep.md` (F2 residual) | partial |
| AC-3 | P2.T1–P2.T3 | `LICENSE`, `THIRD-PARTY-NOTICES.md`, `verification/notices.md` | covered |
| AC-4 | P3.T1 | `scripts/release.sh`, `verification/linux.md` | covered |
| AC-5 | P3.T2–P3.T3 | `verification/linux.md` | covered |
| AC-6 | P4.T1–P4.T2 | `verification/windows.md` | covered |
| AC-7 | P5.T1 | YAML assertions, `verification/integrated.md` | covered |
| AC-8 | P1.T2.3, P5.T3 | baseline diff exit 0 | covered |
| AC-9 | P5.T2 | `README.md`, `conductor/roadmap.md` | covered |
| AC-10 | P5.T3.2 | `verification/integrated.md` | covered |
| AC-11 | P1–P5 | freshness-reused `blood check`/`lint`/`test`/`build` | covered |
| AC-12 | P5.T1, P5.T3 | baseline diff clean, offline comparators network-free | covered |

## Findings

### Critical

- <none>

### High

- <none>

### Medium

- **F1 — Broken PowerShell checksum-splitting snippet in README**
  - **File:** `README.md:95`
  - **What:** `$h, $f = $_.Split('  ', 2)` binds the `char[]` overload and splits at the first space, leaving a leading space in `$f` (e.g. `' gdtools.exe'`), so `Get-FileHash $f` fails.
  - **Why:** Users following the documented Windows verification procedure cannot verify bundled `SHA256SUMS`, weakening NFR-4 despite `scripts/release.ps1` validating correctly.
  - **Fix:** Use `$h, $f = $_ -split '  ', 2` and verify against an extracted Windows release on PowerShell 5.1.
  - **Requirement:** FR-9, NFR-4
  - **Test gap:** Execute the README snippet on a Windows host against an extracted `gdtools-0.1.0-windows-x86_64` directory and assert exit 0 with all hashes matched.

- **F2 — Stale Blood `0.0.19` and Windows `Unverified` claims in docs**
  - **File:** `docs/cli-contract.md:610`, `docs/cli-contract.md:620`, `docs/parser-contract.md:483`, `docs/runtime-capabilities.md:73`
  - **What:** After upgrading to Blood `0.0.23` and validating Windows natively on `MSI`, these lines still claim CI pins `0.0.19` and Windows remains `Unverified` pending a Blood Windows archive.
  - **Why:** Directly contradicts `.github/workflows/ci.yml` (`BLOOD_VERSION: "0.0.23"`), `verification/windows.md` (native `doctor 8/8`), and `docs/cli-contract.md:463-468`; violates FR-2/AC-2's stale-claim removal requirement.
  - **Fix:** Update CI version references to `0.0.23`; replace Windows `Unverified` statements with a pointer to `verification/windows.md` and note RM-18 now covers permanent Windows CI/MSI only. Keep historical spike evidence references intact.
  - **Requirement:** FR-2, AC-2
  - **Test gap:** Documentation consistency check asserting no `docs/*.md` claims pinned Blood `0.0.19` for CI or Windows `Unverified` while `verification/windows.md` records native validation.

### Low

- **F3 — Trailing whitespace in `verification/linux.md`**
  - **File:** `verification/linux.md:32`, `verification/linux.md:57`
  - **What:** Two captured `[release] doctor: 8/8 checks passed` lines carry trailing spaces; `git diff --check` fails with exit 2 on those lines only.
  - **Why:** Introduces whitespace errors into the committed diff.
  - **Fix:** Trim trailing spaces and confirm `git diff --check c852c16b6203a8fb281cce77401516eac8464347..HEAD -- . ':!conductor'` exits 0.
  - **Requirement:** none
  - **Test gap:** `git diff --check` exits 0.

- **F4 — Stale doc comment on `is_executable_file`**
  - **File:** `blood/packages/gdtools/godot.blood:194`
  - **What:** Comment says "`path` is a regular file (following symlinks) with an execute bit" while the Windows branch decides by `.exe`/`.cmd`/`.bat` extensions.
  - **Why:** Misleading documentation for the new Windows parity logic (NFR-3/AC-6 exception).
  - **Fix:** State POSIX execute bit vs. Windows standard executable extensions (matching `shutil.which`).
  - **Requirement:** AC-6, NFR-3
  - **Test gap:** none

## Overrides

- <none>

## Plan compliance

All 5 phases verified at checkpoints `dc8e980`, `06e42fd`, `36a747e`, `a4cebe8`, and `82ef724`; 50/50 tasks checked. Phase 4's Blood `0.0.23` retry and two-file Windows Godot parity exception are documented in `plan.md:92-95` and `spec.md:116`. P5.T2.2's PR link is deferred until PR creation (`pr_url` is currently `null`), matching the repository's `Dropped`-row convention.

## Out of scope

RM-14 legacy `migrate`, RM-15 polish, RM-16 macOS, RM-17 installer/code-signing, RM-18 permanent Windows CI/MSI, RM-20 Click `--` reparse, F8 root help omission, ANSI styling, standalone `gdlint`/`gdformat` wrappers, numeric performance targets, and any edits to `gd-tools/`, `compat/src/gdtools_oracle/*`, pinned baselines, or pinned addon `.gd` files.

## Debt

- <none — F1–F4 resolved in Phase R1 and confirmed by round-2 delta re-review>

## Doc sync

`updated` — pre-review sync (`a183b0f`) updated `conductor/tech-stack.md` with the dated Blood `0.0.23` status note; post-review sync determined no additional spec/product/guideline/tech-stack changes are needed after Phase R1's documentation fixes.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 2 | 2 | 0 (R1 scheduled) |
| 2 | PASS | 0 | 0 | 0 | 0 | 4 (F1–F4 fixed and verified) |
