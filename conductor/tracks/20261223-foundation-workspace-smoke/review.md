# Review: Foundation Workspace, Standalone Build, and Linux CI Smoke

- **Track:** `20261223-foundation-workspace-smoke`
- **Type:** `chore`
- **Branch:** `chore/20261223-foundation-workspace-smoke`
- **Range:** `7858a5f15ccc71a51d85032aa9e85c27fcf5dbfc..2c3a9fcb064051d0e1029310685c0a9f5f20aa18`
- **Date:** `2026-12-23T11:15:00+07:00`
- **Verdict:** `PASS` (after trivial fast-path fixes to F1/F2)

## Summary

The foundation workspace, temporary smoke binary, pinned Linux CI workflow, and documentation satisfy the track spec. Review found two Low documentation issues in `blood/README.md` (section placement and a missing `blood lint` command); there are no Critical, High, or Medium findings. Contract-layer verification is partial by design because the `compat/` oracle harness does not exist yet.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static / typecheck / lint | `cd blood && blood check && blood lint` | pass (reused) | `verification/integrated.md` at `9aaaf30`; `ok: check`, `ok: 0 lint findings` |
| unit | `cd blood && blood test` | pass (reused) | `verification/integrated.md` at `9aaaf30`; 4 tests passed |
| build + smoke | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass (reused) | `verification/integrated.md` at `9aaaf30`; `gdtools-dev-smoke-ok` |
| CI YAML | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` | pass (reused) | `verification/integrated.md` at `9aaaf30` |
| hygiene | `git diff --exit-code main -- gd-tools` | pass (reviewer-run) | No changes to reference snapshot |
| whitespace | `git diff --check 7858a5f15ccc71a51d85032aa9e85c27fcf5dbfc..HEAD` | pass (reviewer-run) | No whitespace errors |
| contract | — | partial (by design) | No `compat/` harness exists; deferred to oracle-harness track |

Since `9aaaf30`, only `conductor/tech-stack.md` changed; no application or test code changed, so the reused checks are valid for HEAD.

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1 | `blood/workspace.blood`, package manifests, phase-1 evidence | covered |
| FR-2 | P1.T2, P5.T1 | Package tests, `main.blood` smoke test, phase-1/5 evidence | covered |
| FR-3 | P1, P2, P5 | Phase-1/5 verification, `integrated.md` | covered |
| FR-4 | P2.T1 | `gdtools/package.blood` entry, build evidence | covered |
| FR-5 | P2.T1/T2 | `main.blood` `--smoke`, phase-2/integrated smoke run | covered |
| FR-6 | P3.T1 | `.github/workflows/ci.yml`, phase-3 static validation; live CI pending no remote | covered (static) |
| FR-7 | — | Withdrawn by user decision; tracked RM-18 | n/a (withdrawn) |
| FR-8 | P2.T3 | `phase-2.md` measurements (cold/warm timings, 121,400-byte binary) | covered |
| FR-9 | P4.T1/T2 | `blood/README.md` | covered (Low findings F1/F2) |
| NFR-1 | P1, P2, P3, P5 | Pure Blood source/tests/workflow; no Python invocation | covered |
| NFR-2 | P4.T1 | `blood/README.md` | covered |
| NFR-3 | P1, P2, P4 | Only `std.sys.Env`/`std.sys.Stdio` in `gdtools.main`; verified by `blood check` | covered |
| NFR-4 | P4.T2 | `.gitignore` files, `git diff` hygiene check | covered |
| NFR-5 | P3, P4 | Single Linux job; Windows deferred and documented | covered |
| AC-1 | P1, P5 | 4 tests across 3 members; check/lint clean | covered |
| AC-2 | P2, P5 | Built binary `--smoke` exits 0 with exact marker | covered |
| AC-3 | P3 | Valid YAML, pinned `BLOOD_VERSION: "0.0.19"`, four stages | covered (static) |
| AC-4 | — | Withdrawn (Windows deferred, RM-18) | n/a (withdrawn) |
| AC-5 | P2.T3 | Linux timings and size recorded in `phase-2.md` | covered |
| AC-6 | P4 | `blood/README.md`; `gd-tools/` unchanged | covered |

## Findings

### Critical

- none

### High

- none

### Medium

- none

### Low

- **F1 — Misplaced/mis-split README bullets**
  - **File:** `blood/README.md:74-79`
  - **What:** The build-scope (NFR-2) and pure-Blood (NFR-1) bullets sit under the "Linux CI status" heading, split into a second list by a stray blank line at line 73.
  - **Why:** Readers may mistake general build/runtime constraints for CI-specific statements.
  - **Fix:** Move lines 74-79 into their own "Build scope and runtime constraints" subsection (or under Development workflow) and remove the stray blank line.
  - **Requirement:** FR-9, NFR-1, NFR-2
  - **Test gap:** none
  - **Status:** resolved (fast-path fix; see `verification/phase-R1.md`)

- **F2 — README command block omits `blood lint`**
  - **File:** `blood/README.md:33-40`
  - **What:** The local command list omits `blood lint`, though it is the configured lint gate and part of the static verification layer.
  - **Why:** Contributor docs are incomplete for the configured workflow.
  - **Fix:** Add `blood lint # lint findings` to the command block in the Development workflow section.
  - **Requirement:** FR-9
  - **Test gap:** none
  - **Status:** resolved (fast-path fix; see `verification/phase-R1.md`)

## Overrides

- none

## Plan compliance

All five phases are verified, all 12 tasks are checked, and checkpoints `a4e5a0f`, `b0ff8be`, `f6d5906`, `d6c0a0c`, `984acf3` exist in the branch log. Changed files match the union of phase `Touches` scopes with no deviations. Historical `verification/phase-2.md` still contains pre-Windows-deferral wording (noting Windows measurements as Phase 5); annotate during doc sync so it does not imply an unmet Windows obligation.

## Out of scope

- RM-18: Windows CI and MSI validation deferred until a Blood Windows release archive exists.
- Compatibility oracle harness (`compat/`) and contract-layer parity deferred to the compatibility track.
- Live GitHub Actions execution pending a git remote; workflow is statically validated only.

## Debt

- None deferred beyond the tracked RM-18 follow-up and future oracle/CI work above.

## Doc sync

`updated` — `verification/phase-2.md` historical Windows references annotated for the Windows deferral (RM-18); tech-stack status was synced before review.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | PASS WITH FINDINGS | 0 | 0 | 0 | 2 | 0 |
| 2 | PASS (fast-path fix) | 0 | 0 | 0 | 0 | 2 |
