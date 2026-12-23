# Phase 4 Verification — Workspace documentation

- **Track:** 20261223-foundation-workspace-smoke
- **Phase:** 4 — Workspace documentation
- **Date:** 2026-12-23
- **Branch:** chore/20261223-foundation-workspace-smoke
- **Base commit:** 73b3aad303877bf3b65d962def00719ea9c17590
- **Head commit:** f78a6cc (phase commits: e9168eb, f78a6cc)
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static + unit + hygiene | `cd blood && blood check && blood test && git diff --exit-code main -- gd-tools` | 0 | `ok: check`; `ok listed=0 picked=4 executed=0 passed=4 failed=0 skipped=0 refused=0 cached=4`; no git diff output |
| hygiene (independent) | `git diff --exit-code main -- gd-tools` (run from repository root) | 0 | No changes to the `gd-tools/` reference snapshot |
| hygiene (independent) | `git status --short --ignored --untracked-files=normal` | 0 | Only ignored directories shown: `.conductor/` and `blood/.blood/`; working tree clean |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-6 | Documentation covers layout, commands, toolchain pin, CI status, and limitations, and `git diff` confirms no `gd-tools/` changes. | `blood/README.md` documents the three packages, dependency direction, minimal capabilities, local commands, build output path (`blood/.blood/bin/gdtools`), Blood 0.0.19 + Clang/LLD 18 pin, Linux-only CI status and no-remote limitation, temporary `--smoke` binary, out-of-scope behaviours, ignored artifacts, and the read-only `gd-tools/` snapshot. `git diff --exit-code main -- gd-tools` exited 0. | pass |

## Requirement Coverage

- **FR-9:** `blood/README.md` explains package layout, dependency rules
  (`gdscript` ← `gdtoolkit` ← `gdtools`), minimal capabilities
  (`std.sys.Env`, `std.sys.Stdio` only in `gdtools.main`), local commands,
  build output path, toolchain pin, CI workflow/status, and the temporary nature
  of the development binary.
- **NFR-2:** README states builds stay scoped to this workspace and recommends
  `blood check` / `blood test`, with no full Blood compiler checkout or heavy
  build.
- **NFR-4:** README records that generated artifacts (`blood/.blood/`,
  `.conductor/`) stay gitignored and that `gd-tools/` is unchanged; confirmed
  with `git diff --exit-code main -- gd-tools`.

## Evidence

- `blood/README.md` — contributor documentation (commits `e9168eb`, `f78a6cc`).
- Verification command output recorded in the commands table above.
- Ignored-path check output: `.conductor/` and `blood/.blood/` only.

## Deviations

- None.

## Notes

- The phase verification command runs `git diff --exit-code main -- gd-tools`
  after `cd blood`, where the `gd-tools` pathspec does not match the
  repository-root snapshot path. It exited 0; the same check was additionally
  run from the repository root (`git diff --exit-code main -- gd-tools`, exit 0)
  to confirm `gd-tools/` is unchanged.
- Contract-layer verification is not yet applicable (no `compat/` harness
  exists); static and unit layers passed.

## Primary verification

- **Verified by:** primary agent on 2026-12-23.
- `(cd blood && blood check && blood test) && git diff --exit-code main -- gd-tools` — exit 0; `ok: check`, 4 cached/passed tests, no `gd-tools/` diff.
- Confirmed `blood/README.md` is the only non-evidence file changed against base `73b3aad303877bf3b65d962def00719ea9c17590`, and working tree was clean before primary verification.
