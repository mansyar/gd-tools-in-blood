# Phase 3 Verification — Linux CI workflow (Windows deferred)

- **Track:** 20261223-foundation-workspace-smoke
- **Phase:** 3 — Linux CI workflow (scope revised: Windows deferred)
- **Date:** 2026-12-23
- **Branch:** chore/20261223-foundation-workspace-smoke
- **Base commit:** 4b3a4f5 (scope-revision baseline)
- **Head commit:** 135c765 (workflow scope revision)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check` | 0 | YAML parses and `git diff --check` reports no whitespace errors |
| static (structure check) | `grep -n "runs-on:\|blood check\|blood test\|blood build\|--smoke" .github/workflows/ci.yml` | 0 | Confirms the single `ubuntu-latest` job and all four stages (check, test, build, smoke) |
| static (scope check) | `grep -n "windows\|python\|Python" .github/workflows/ci.yml` | 1 (no matches) | Confirms no Windows job and no Python invocation remain in the workflow |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-3 | The CI workflow file defines a pinned Blood 0.0.19 Linux job with check, test, build, and smoke steps. | `.github/workflows/ci.yml` pins `BLOOD_VERSION: "0.0.19"` at workflow level, asserts the installed `blood --version` matches it, and defines a single `ubuntu-latest` job with Check, Test, Build, and Smoke steps. YAML validation and structure check passed. Windows CI is deferred (RM-18). | pass (static, Linux); live GitHub execution pending (no remote) |

## Requirement Coverage

- **FR-6:** `.github/workflows/ci.yml` triggers on `push`, `pull_request`, and `workflow_dispatch`; pins Blood 0.0.19 and Clang/LLD 18 (`clang-18`/`lld-18` on Ubuntu) for `ubuntu-latest`; runs check, test, build, and `--smoke`; contains no Python invocation.
- **NFR-1:** No workflow step invokes Python. The local YAML validator used by the phase verification command is not part of the workflow.
- **NFR-5:** Core steps (check, test, build, smoke) are platform-neutral `blood` commands run from `blood/`; Windows compatibility is deferred with the rest of Windows validation (RM-18).
- **Windows CI deferral:** Per the revised Phase 3 scope, the `windows-latest` job was removed. Blood `v0.0.19` publishes no Windows archive, so Windows CI is deferred until one is available; tracked as roadmap item RM-18 ("Add Windows CI and MSI validation once a Blood Windows archive is available"). Windows validation is withdrawn from this track.

## Evidence

- `.github/workflows/ci.yml` — Linux-only pinned workflow committed on this branch.
- Linux install: pinned release tag `v0.0.19` archive `blood-0.0.19-linux-x86_64.tar.gz` plus `SHA256SUMS.txt` verification, extracting to a directory containing `blood` and `std-store/`, added to `PATH`, then `blood --version` asserted against `0.0.19`.
- Smoke marker asserted: `gdtools-dev-smoke-ok` (exit 0).
- Local YAML validation output: exit 0 (see commands table).

## Deviations

- None.

## Notes

- **No-remote limitation:** the repository has no git remote, so GitHub Actions cannot be executed live for this track; workflow structure was validated statically. Live CI execution remains pending until a remote exists and the branch is pushed.
- **Windows deferral / RM-18:** Windows CI is removed from the workflow because no Blood 0.0.19 Windows archive is published. Follow-up RM-18 tracks adding Windows CI and MSI validation once a Blood Windows archive is available; Windows validation is withdrawn from this track.
- Contract-layer verification is not yet applicable (no `compat/` harness exists); static verification passed and live CI execution is unavailable in this environment.

## Primary verification

- **Verified by:** primary agent on 2026-12-23.
- `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check` — exit 0.
- Scope check: `git diff --name-only 4b3a4f50367d67a41fc558b9d3c0dc89abe48f4b..HEAD` listed only `.github/workflows/ci.yml` and `conductor/tracks/20261223-foundation-workspace-smoke/verification/phase-3.md`.
- Structure confirmed: single `ubuntu-latest` job, pinned Blood 0.0.19 and Clang/LLD 18, check/test/build/smoke stages, no Python or Windows job; live CI remains pending because no git remote exists.
