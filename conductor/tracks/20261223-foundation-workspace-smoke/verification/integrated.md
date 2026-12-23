# Integrated Verification

- **Track:** 20261223-foundation-workspace-smoke — Foundation Workspace, Standalone Build, and Linux CI Smoke
- **Date:** 2026-12-23
- **Branch:** chore/20261223-foundation-workspace-smoke
- **Result:** pass
- **Base branch:** main (`7858a5f15ccc71a51d85032aa9e85c27fcf5dbfc`)
- **Code checkpoint:** 984acf3 (all five phases verified; state changes follow in separate Conductor commits)

## Layers

| Layer | Command | Exit | Result |
| --- | --- | --- | --- |
| Static / typecheck / lint | `cd blood && blood check && blood lint` | 0 | `ok: check`; `ok: 0 lint findings` |
| Unit | `cd blood && blood test` | 0 | `ok listed=0 picked=4 executed=0 passed=4 failed=0 skipped=0 refused=0 cached=4` |
| Build + smoke | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools`; stdout `gdtools-dev-smoke-ok` |
| CI YAML + hygiene | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --exit-code main -- gd-tools && git diff --check` | 0 | Workflow parses; `gd-tools/` unchanged; no whitespace errors |
| Ignored artifacts | `git status --short --ignored --untracked-files=normal` | 0 | Only `.conductor/` and `blood/.blood/` ignored; working tree clean |

## Layer Status

- Static/typecheck/lint: **pass** (`blood check` + `blood lint`, 0 findings).
- Unit: **pass** (4 tests across `gdscript`, `gdtoolkit`, and `gdtools`, including cross-package tests).
- Build: **pass** (standalone Linux binary at `blood/.blood/bin/gdtools`; smoke marker verified).
- Contract: **partial** — no `compat/` compatibility-oracle harness exists yet; deferred to the oracle-harness track. This foundation track makes no gd-tools compatibility claims.
- Coverage: **not gated** per project workflow (coverage gate disabled until Blood tooling exists).

## Quality Gates

- Lint/format configuration: `blood lint` passes with 0 findings. (No separate formatter applies to Blood source yet.)
- Typecheck: `blood check` passes.
- Build: verified with the configured development target `gdtools.main`.
- NFR checks: pure Blood build/test/smoke path (no Python invoked by Blood commands); scoped workspace build; minimal capabilities; generated artifacts ignored; `gd-tools/` reference snapshot unchanged.
- CI status: workflow is structurally valid and pinned to Blood 0.0.19 on Linux; live GitHub Actions execution remains pending because the repository has no git remote. Windows CI/MSI validation is deferred to RM-18 until a Blood Windows archive exists.

## Acceptance Criteria

| ID | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| AC-1 | Check and tests pass across all three members, including cross-package tests | pass | Static + unit row above; phase 1/5 evidence |
| AC-2 | Standalone development binary builds and `--smoke` prints marker with exit 0 | pass | Build + smoke row above; phase 2 evidence |
| AC-3 | Linux CI workflow pins Blood 0.0.19 and runs check/test/build/smoke without Python | pass (static) | Valid YAML; phase 3 evidence; live run pending no remote |
| AC-4 | Windows CI/validation | withdrawn | Deferred to RM-18 |
| AC-5 | Linux timings and binary size recorded | pass | Phase 2 evidence (cold/warm timings and 121,400-byte binary) |
| AC-6 | Docs and `gd-tools/` unchanged | pass | `blood/README.md`; `git diff --exit-code main -- gd-tools` exit 0 |

## Notes

- All five phases (including Phase 5 lint cleanup discovered during integrated verification) are verified at checkpoint `984acf3`.
- No blocking findings remain for this track.
