# Integrated Verification — RM-3 Compatibility Oracle Harness

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Date:** 2026-12-23
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Base commit (main):** `474eeb9469fd2675474a7d95ad0769e9f5920e00`
- **Final phase checkpoint:** `3a3d58f`
- **State HEAD:** `2355544`
- **Result:** pass

## Freshness reuse

```text
git diff --name-only 3a3d58f..HEAD -- . ':!conductor'
```

Exit code: 0, empty output. Only `conductor/` state files changed after the final Phase 5 checkpoint, so Phase 5's primary verification layers at checkpoint `3a3d58f` (`verification/phase-5.md`) were reused for the contract/oracle layer, workflow YAML validation, whitespace check, and read-only/product scope audit.

## Configured verification layers

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static | `cd blood && blood check && blood lint` | 0 | `ok: check`; lint completed with advice-only diagnostics from pinned third-party packages and existing `runtimeprobes.ProbeHarness`; no product changes. |
| Unit | `cd blood && blood test` | 0 | `picked=20 executed=3 passed=20 failed=0 skipped=0 refused=0 cached=17`. |
| Contract — reused | `compat/.venv/bin/python -m gdtools_oracle verify` (Phase 5 primary verification, checkpoint `3a3d58f`) | 0 | 476 goldens checked, `mismatches: []`, `status: ok`; offline. |
| Contract unit — reused | `compat/.venv/bin/python -m unittest discover -s compat/tests` (Phase 5 primary verification, checkpoint `3a3d58f`) | 0 | 53 tests OK. |
| CI workflow YAML — reused | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` (Phase 5 primary verification) | 0 | Valid YAML with unchanged no-Python `linux` job and separate Python 3.11 `contract` job. |
| Scope — reused | `git diff --exit-code main -- gd-tools blood` and `git diff --check` (Phase 5 primary verification) | 0 | No changes to `gd-tools/` or `blood/` relative to `main`; no whitespace errors. |
| Coverage gate | Disabled by project workflow config (gate 0; Blood coverage tooling not yet present) | — | Not applicable. |

## Summary

All configured verification layers pass on the integrated tree. Fresh static and unit Blood checks were executed against the final code tree; contract/oracle verification, workflow YAML validation, and scope checks were freshly proven in Phase 5 on the identical non-Conductor tree and are reused per the freshness rule. No contract regressions or product-scope changes were found.

## Limitations

- No git remote is configured, so the GitHub Actions `linux` and `contract` jobs have not executed live; local Linux execution and YAML validation are complete.
- Windows remains deferred to RM-18 until a Blood Windows release archive is available.

## Post-review verification (after Phase R1/R2)

- **Date:** 2026-12-23
- **Tree verified:** `e1fbb9e` (subsequent review-record commit `5f264ab` changes only `conductor/` state)
- **Commands and results:**
  - `cd blood && blood check && blood lint`: exit 0; `ok: check`, advice-only lint diagnostics.
  - `cd blood && blood test`: exit 0; `picked=20 executed=3 passed=20 failed=0 skipped=0 refused=0 cached=17`.
  - `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke`: exit 0; `gdtools-dev-smoke-ok`.
  - `compat/.venv/bin/python -m gdtools_oracle generate`: exit 0; `status: ok`, `total: 476`, `written: 0`.
  - `compat/.venv/bin/python -m gdtools_oracle verify`: exit 0; `checked: 476`, `mismatches: []`, `status: ok`.
  - `compat/.venv/bin/python -m unittest discover -s compat/tests`: exit 0; 61 tests OK.
  - `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"`: exit 0.
  - `git diff --check`, `git diff --exit-code main -- gd-tools blood`, `git diff --exit-code -- compat/goldens`: all exit 0.
- **Review fixes covered:** F1–F6 (Phase R1, checkpoint `5f6151f`) and F7–F8 (Phase R2, checkpoint `650279c`); final re-review round 3 verdict `PASS` with no findings.
