# Integrated Verification — Spike platform runtime capabilities and record go/no-go findings

- **Track:** `20261223-platform-runtime-capability-spike`
- **Branch:** `chore/20261223-platform-runtime-capability-spike`
- **Date:** 2026-12-23
- **Final phase checkpoint:** `fc6aa8d`

## Freshness reuse check

`git diff --name-only fc6aa8d..HEAD -- . ':!conductor'` produced no output: only
`conductor/` state files changed since the Phase 4 implementation checkpoint.
The integrated verification therefore reuses the Phase 4 primary verification
layers from `verification/phase-4.md`.

## Verification layers

| Layer | Status | Command / source | Exit | Summary |
| --- | --- | --- | ---: | --- |
| Static | Pass | Reused from Phase 4 (`verification/phase-4.md`, checkpoint `fc6aa8d`): `blood check`, `blood lint` inside `blood/` | 0 | `ok: check`; `ok: 0 lint findings` |
| Unit | Pass | Reused from Phase 4: `blood test` inside `blood/` | 0 | `ok listed=0 picked=16 executed=2 passed=16 failed=0 skipped=0 refused=0 cached=14` |
| Contract (partial) | Partial | Probe suites `runtimeprobes process`, `fs`, `data`, `cli`, `assets`, `watch` and Phase 4 combined command (`verification/phase-4.md`) | 0 | Process 20 PASS/0 GAP, fs 25 PASS/3 GAP, data 16 PASS/2 GAP, cli 21 PASS/0 GAP, assets 1 PASS/1 GAP, watch 0 PASS/5 GAP; all recorded gaps are documented offline-package or platform limitations, not harness failures. `compat/` oracle harness does not exist yet, so the contract layer remains partial per `workflow.md`. |
| Build and smoke | Pass | Reused from Phase 4: `blood build runtimeprobes.main -o .blood/bin/runtimeprobes`, `blood build gdtools.main -o .blood/bin/gdtools`, `.blood/bin/gdtools --smoke` | 0 | Both binaries built; smoke printed `gdtools-dev-smoke-ok` |
| Scope guard | Pass | Reused from Phase 4: `git diff --exit-code main -- gd-tools .github/workflows/ci.yml` | 0 | No diff in `gd-tools/` or `.github/workflows/ci.yml` |

## Remaining configured layers

No configured verification layer remained unrun: static and unit were covered in
Phase 4, and the contract layer is partial pending the future `compat/` harness.
Coverage gate is disabled. Live GitHub Actions CI remains pending because the
repository has no git remote.

## Result

Integrated verification **passes** for the Linux-only scope of this track. The
durable capability report is at `docs/runtime-capabilities.md` with overall gate
`GO with workarounds`; Windows remains `Unverified` and deferred to RM-18.
