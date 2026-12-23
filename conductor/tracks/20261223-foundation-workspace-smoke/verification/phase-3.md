# Phase 3 Verification — Linux + Windows CI workflow

- **Track:** 20261223-foundation-workspace-smoke
- **Phase:** 3 — Linux + Windows CI workflow
- **Date:** 2026-12-23
- **Branch:** chore/20261223-foundation-workspace-smoke
- **Base commit:** 0215829049a12596b01c3cedd20239ef7ad5a399
- **Head commit:** 6106fc9
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check` | 0 | YAML parses and `git diff --check` reports no whitespace errors |
| static (structure check) | `grep -n "runs-on:\|blood check\|blood test\|blood build\|--smoke" .github/workflows/ci.yml` | 0 | Confirms `ubuntu-latest` and `windows-latest` jobs and all four stages (check, test, build, smoke) on both |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-3 | The CI workflow file defines pinned Blood 0.0.19 Linux and Windows jobs with check, test, build, and smoke steps. | `.github/workflows/ci.yml` pins `BLOOD_VERSION: "0.0.19"` at workflow level, asserts the installed `blood --version` matches it, and defines `ubuntu-latest` and `windows-latest` jobs each with Check, Test, Build, and Smoke steps. YAML validation and structure check passed. | pass (static); live GitHub execution pending (no remote) |

## Requirement Coverage

- **FR-6:** `.github/workflows/ci.yml` triggers on `push`, `pull_request`, and `workflow_dispatch`; pins Blood 0.0.19 for both platforms; pins Clang/LLD 18 (`clang-18`/`lld-18` on Ubuntu, LLVM `18.1.8` via Chocolatey plus MSVC dev environment on Windows); runs check, test, build, and `--smoke` on both platforms; contains no Python invocation.
- **NFR-1:** No workflow step invokes Python. The local YAML validator used by the phase verification command is not part of the workflow.
- **NFR-5:** Core steps (check, test, build, smoke) use the same `blood` commands and working directory (`blood`) on both platforms, with platform-native shells only for installation/smoke output assertion. Build output paths account for the `.exe` extension on Windows.

## Evidence

- `.github/workflows/ci.yml` — committed in `6106fc9`.
- Linux install: pinned release tag `v0.0.19` archive `blood-0.0.19-linux-x86_64.tar.gz` plus `SHA256SUMS.txt` verification, extracting to a directory containing `blood` and `std-store/`, added to `PATH`.
- Windows install: no Windows archive is published in the `v0.0.19` release assets; the workflow uses the official installer script pinned to tag `v0.0.19` (`https://raw.githubusercontent.com/anomalyco/blood/v0.0.19/tools/install/install.ps1`) with `-Version 0.0.19` and fails closed if the binary or version check is not satisfied.
- Smoke marker asserted on both platforms: `gdtools-dev-smoke-ok` (exit 0).
- Local YAML validation output: exit 0 (see commands table).

## Deviations

- None.

## Notes

- **No-remote limitation:** the repository has no git remote, so GitHub Actions cannot be executed live for this track; workflow structure was validated statically. Live CI execution remains pending until a remote exists and the branch is pushed.
- Live Windows CI depends on a published Blood 0.0.19 Windows archive (or a successfully working installer path); Windows validation for this track is proven via the linked MSI machine in Phase 5.
- The Windows job uses `ilammy/msvc-dev-cmd@v1` to load the MSVC linking environment; the LLVM install step fails closed if `clang.exe` is not present after Chocolatey installation.
- Contract-layer verification is not yet applicable (no `compat/` harness exists); static verification passed and live CI execution is unavailable in this environment.

## Primary verification

- **Command:** `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check`
- **Exit code:** 0
- **Result:** Workflow YAML parsed successfully and `git diff --check` reported no whitespace errors.
- **Scope check:** `git diff --name-only 0215829049a12596b01c3cedd20239ef7ad5a399..HEAD` showed only `.github/workflows/ci.yml` and `conductor/tracks/20261223-foundation-workspace-smoke/verification/phase-3.md`.
- **Static inspection:** Both `ubuntu-latest` and `windows-latest` jobs pin Blood `0.0.19`, install Clang/LLD 18, and run `blood check`, `blood test`, `blood build gdtools.main -o .blood/bin/gdtools` (`.exe` on Windows), and the `gdtools-dev-smoke-ok` smoke assertion without invoking Python inside workflow steps. Live GitHub Actions execution remains unavailable because the repository has no git remote.
