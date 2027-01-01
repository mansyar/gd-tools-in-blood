## Summary

Completes the RM-13 first-release gate for `gd-tools-in-blood`: a full six-comparator parity sweep and divergence audit, MIT licensing and third-party notices, portable Linux x86_64 packaging, native Windows x86_64 validation on linked `MSI`, and a tag/dispatch-safe release workflow with synchronized docs. Blood is pinned to `0.0.23` (earliest release shipping an official Windows x86_64 toolchain archive) after user-directed upgrade from `0.0.19`.

## Track

- **ID:** `20270101-first-release-parity-sweep-and-packaging`
- **Type:** `chore`
- **Spec:** [`conductor/archive/20270101-first-release-parity-sweep-and-packaging/spec.md`](conductor/archive/20270101-first-release-parity-sweep-and-packaging/spec.md)
- **Plan:** [`conductor/archive/20270101-first-release-parity-sweep-and-packaging/plan.md`](conductor/archive/20270101-first-release-parity-sweep-and-packaging/plan.md)
- **Review:** [`conductor/archive/20270101-first-release-parity-sweep-and-packaging/review.md`](conductor/archive/20270101-first-release-parity-sweep-and-packaging/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Full Parity Sweep and Divergence Audit | Run all comparators and audit divergences | verified | `dc8e980` | Retired stale divergence claims; 336 offline + 336 live Godot 4.8 tests, all zero mismatches |
| 2: MIT Licensing and Third-Party Notices Audit | Add root LICENSE and notices | verified | `06e42fd` | Root MIT `LICENSE`, `THIRD-PARTY-NOTICES.md` with verbatim Unicode V3 and toolchain Appendix A |
| 3: Linux Release Build and Portable Packaging | Build/verify Linux x86_64 distribution | verified | `36a747e` | `scripts/release.sh`, `scripts/release-verify.sh`, `SHA256SUMS`, `.tar.gz`, `--smoke` |
| 4: Native Windows Release Build and Validation on MSI | Build/verify Windows x86_64 natively | verified | `a4cebe8` | Published fallback range `eeaef7c..a4cebe8`; Blood `0.0.23` upgrade in `c93afa6`; native `doctor 8/8`, Windows Godot executable parity fix; no Linux cross-compile |
| 5: Release Workflow, Docs/Roadmap Sync, and Integrated Verification | Workflow, README, integrated evidence | verified | `82ef724` | `.github/workflows/release.yml` pinned `BLOOD_VERSION: "0.0.23"`, Clang/LLD 18, collision-safe tag/dispatch uploads |
| R1: Review Fixes | Resolve F1–F4 | verified | `8e20b51` | Published fallback range `67d306d..8e20b51`; README PS 5.1-safe snippet validated on MSI; stale doc claims/whitespace/comment fixed |

## Requirements

- [x] `FR-1` / `AC-1` — full six-comparator parity sweep and live Godot 4.8 unittests (`verification/parity-sweep.md`, `conductor/archive/20270101-first-release-parity-sweep-and-packaging/verification/phase-1.md`)
- [x] `FR-2` / `AC-2` — divergence audit retaining only genuine intentional divergences (`docs/cli-contract.md`, `docs/native-test-runner.md`, `verification/parity-sweep.md`)
- [x] `FR-3` / `AC-3` — MIT root `LICENSE`, `THIRD-PARTY-NOTICES.md`, `verification/notices.md`
- [x] `FR-4` / `FR-5` / `AC-4` / `AC-5` — Linux `--release` build, `--smoke`, distribution layout, `SHA256SUMS`, `.tar.gz`, extraction verification (`verification/linux.md`)
- [x] `FR-6` / `NFR-6` / `AC-6` — native Windows build/validation on linked `MSI`, `doctor 8/8`, zip + checksum verification (`verification/windows.md`)
- [x] `FR-7` / `AC-7` / `NFR-1` — `v*` + `workflow_dispatch` release workflow pinning Blood `0.0.23` and Clang/LLD 18 (`.github/workflows/release.yml`)
- [x] `FR-8` / `AC-8` / `AC-11` — baseline immutability `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- [x] `FR-9` / `AC-9` — README first-release docs and RM-13 retirement in `conductor/roadmap.md`
- [x] `FR-10` / `AC-10` / `AC-12` — integrated evidence with checksums, divergence/notices tables, collision-safe release uploads (`verification/integrated.md`)
- [x] `NFR-2` / `NFR-3` / `NFR-4` / `NFR-5` — pinned toolchain, documented touch boundary exception, native-platform validation, portable distributions

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| integrated static/unit/build/oracle/live Godot | exact Phase 5 chain on pinned Blood `0.0.23` (502/502 Blood tests, 4 binaries, manifest 487, verify 482, six comparators 499/994/490/98/19/37, 336 offline + 336 live Godot tests, baseline diff clean) | pass | `conductor/archive/20270101-first-release-parity-sweep-and-packaging/verification/integrated.md` |
| Linux packaging | `BLOOD_TOOLCHAIN=0.0.23 bash scripts/release.sh linux && BLOOD_TOOLCHAIN=0.0.23 bash scripts/release-verify.sh linux` | pass | `verification/linux.md`, `verification/integrated.md` |
| Windows native | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows` on `MSI` (doctor 8/8, `gdtools-dev-smoke-ok`, SHA256SUMS 6/6 and 4/4) | pass | `verification/windows.md` |
| Windows README snippet | exact README PowerShell block on Windows PowerShell `5.1.26100.10248` (0 parse errors, 4/4 checksums, archive hash OK, smoke OK) | pass | `conductor/archive/20270101-first-release-parity-sweep-and-packaging/verification/phase-R1.md` |
| review-fix checks | `git diff --check ...`, Blood `0.0.23` check/lint/test/build, stale-doc grep | pass | `conductor/archive/20270101-first-release-parity-sweep-and-packaging/verification/phase-R1.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 2
- **Fixed:** 4 findings (F1–F4 in Phase R1)
- **Accepted/deferred:** 0 (see `review.md`)

## Deviations and risks

- Blood upgraded from `0.0.19` to `0.0.23` at the user's direction because `v0.0.19` has no official Windows x86_64 toolchain archive; `0.0.26` failed `blood check` with 4 definition refusals, making `0.0.23` the earliest viable Windows-enabled pin.
- NFR-3 narrow exception for `blood/packages/gdtools/godot.blood` and `godot_tests.blood` implements Windows `.exe`/`.cmd`/`.bat` Godot executable detection so native Windows `doctor` reaches 8/8.
- Phase 3/4 checksums predate the Phase 5 `README.md` refresh (documented in `verification/integrated.md`); `.github/workflows/release.yml` regenerates `SHA256SUMS` from the current tree on every run. Final-tree Linux checksums are recorded in `verification/integrated.md`.
- Phase 4 and R1 commits were already published before acceptance, so their published fallback ranges are recorded in `plan.md` instead of rewriting shared history.
- RM-18 remains for permanent Windows CI/MSI runners; this track provides native Windows validation evidence on the linked `MSI` environment only.

## Follow-ups

- none

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>
```

No migrations, feature flags, or data changes. Track archival is confined to `conductor/**`.
