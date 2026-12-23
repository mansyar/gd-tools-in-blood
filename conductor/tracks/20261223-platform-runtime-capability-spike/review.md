# Review: Spike platform runtime capabilities and record go/no-go findings

- **Track:** `20261223-platform-runtime-capability-spike`
- **Type:** `chore`
- **Branch:** `chore/20261223-platform-runtime-capability-spike`
- **Range:** `c77fd48d226dc14bc081b8cec1fb448e8315bc7d..8f44252`
- **Date:** `2026-12-23T12:52:18+07:00`
- **Verdict:** `PASS`

## Summary

Round 1 findings F1-F6 are resolved. Real YAML and watch probes execute, the
probe harness separates assertion failures from expected gaps and returns
nonzero on failures, dotfile fixture gating is fixed, and the report/evidence
wording and commands are corrected.

Round 2 Low findings L1-L3 are resolved by Phase R2 at checkpoint `569ecf4`:
the watch shutdown output uses the accurate `in_process_watch` /
`no_child_processes_spawned` invariant, the durable report matches the captured
Phase R1 test summary with fresh R2 runs labelled separately, and the shared
`probe_exit_code` helper is covered by failure and gap-only tests. Round 3
delta re-review confirmed all three resolved with no new findings.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `cd blood && blood test` | pass | 20 passed (3 executed, 17 cached) at `3e5494c` |
| coverage | `echo 'coverage gate disabled until Blood tooling exists'` | disabled | `conductor/workflow.md` |
| lint | `cd blood && blood lint` | pass | exit 0; advice only (third-party walk/watch and ProbeHarness unmarked_copy), at `3e5494c` |
| typecheck | `cd blood && blood check` | pass | `ok: check`, at `3e5494c` |
| build | `cd blood && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass | built; `gdtools-dev-smoke-ok`, at `3e5494c` |
| probes | `.blood/bin/runtimeprobes process && ... fs && ... data && ... cli && ... assets && ... watch` | pass | process 20 PASS; fs 25 PASS/3 GAP; data 21 PASS; cli 21 PASS; assets 1 PASS/1 GAP; watch 4 PASS; 0 FAIL |

Primary verification command at checkpoint `3e5494c`:

```sh
(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml
```

Exit 0. Only `conductor/` changed after `3e5494c`, so the product verification
remains fresh. Contract-layer verification remains partial until `compat/`
exists; live CI is pending because no git remote is configured; Windows remains
`Unverified` deferred to RM-18.

## Round 1 findings resolution

| Finding | Status | Evidence |
| --- | --- | --- |
| F1 — watch probe hardcoded GAP stubs | Resolved | Real TempDir `pkg/watch` probe covering recursive events, coalescing, ignored paths, clean shutdown; `main.blood:1250-1414`; deps/grant/lock in `package.blood`, `workspace.blood`, `package.lock`; tests at `main.blood:3898-3929` |
| F2 — YAML round-trip/invalid input not probed | Resolved | Real `pkg/yaml` parse/emit/Unicode/empty/partial/invalid-input/duplicate-key probes (`data` 5 YAML PASS); `main.blood:875-1166`, `main.blood:3848-3879` |
| F3 — false assertions mapped to GAP, always exit 0 | Resolved in behavior (test gap L3) | `ProbeHarness`/`probe_observe`/`probe_fail`/`probe_gap`; suites return 1 when failures > 0; test at `main.blood:3881-3896` |
| F4 — non-existent Blood 0.0.25 cited | Resolved | Report uses Blood 0.0.19 throughout; historical corrections at `verification/phase-3.md:157-159`, `verification/phase-4.md:115-117` |
| F5 — dotfile hidden-flag PASS without fixtures | Resolved | Fixture-gated checks emit FAIL when `.env`/`.hidden` are missing; `main.blood:3029-3074` |
| F6 — ellipsized commands / abbreviated paths | Resolved | Full exact commands and paths in `docs/runtime-capabilities.md` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1, P1.T2 | workspace check/lint/test, dependency test `main.blood:3727-3745` | covered |
| FR-2 | P2.T1 | `runtimeprobes process` 20 PASS | covered |
| FR-3 | P2.T2, R1.T3 | `runtimeprobes fs` 25 PASS / 3 documented GAP; dotfile gating `main.blood:3029-3074` | covered |
| FR-4 | P3.T1, R1.T1 | `runtimeprobes data` 21 PASS (JSON 6, TOML 10, YAML 5) | covered |
| FR-5 | P4.T1, R1.T2 | `runtimeprobes watch` 4 PASS; L1 wording issue | covered |
| FR-6 | P3.T2 | `cli` 21 PASS; `assets` 1 PASS / 1 GAP | covered |
| FR-7 | P3.T2, P4.T2 | diagnostics probes + measurements report | covered |
| FR-8 | P4.T1, R1.T3 | report matrix/commands/workarounds/gate; L2 count mismatch | covered |
| FR-9 | P4.T2 | `gdtools --smoke`, scope guard, product packages unchanged | covered |
| NFR-1 | P1.T2, P3.T1, R1.T1 | pure Blood sources/deps, no Python/sidecar | covered |
| NFR-2 | P4.T1 | Windows `Unverified`/RM-18 in report and historical correction | covered |
| NFR-3 | P2.T1, P2.T2, R1.T2 | bounded waits, TempDir cleanup, temp-gone check; L1 child count wording | covered |
| NFR-4 | P1-P4, R1.T3 | PASS/GAP/FAIL separation, nonzero exit; L3 test gap | covered |
| NFR-5 | P1.T1, P4.T2, R1 | scope guard, dev-only member, no CI/gd-tools edits | covered |
| NFR-6 | P1.T1, P1.T2, R1 | explicit capabilities/grants, ignored artifacts | covered |
| AC-1 | P1.T1-P1.T2 | check/lint/test, dependency test | covered |
| AC-2 | P2.T1 | process suite 20 PASS | covered |
| AC-3 | P2.T2, R1.T3 | fs suite + fixture-gated dotfile check | covered |
| AC-4 | P3.T1, R1.T1 | data suite YAML/JSON/TOML probes | covered |
| AC-5 | P4.T1, R1.T2 | watch suite 4 PASS | covered |
| AC-6 | P3.T2 | cli/assets suites | covered |
| AC-7 | P3.T2, P4.T2 | diagnostics, measurements, Phase R1 sizes | covered |
| AC-8 | P4.T1, R1.T3 | capability report (L2 consistency nit) | covered |
| AC-9 | P4.T2 | smoke marker, unchanged CI/gd-tools | covered |

## Findings

### Critical

- none

### High

- none

### Medium

- none

### Low

- **L1 — Watch clean-shutdown output claims `child_processes=0` without measuring it**
  - **File:** `blood/packages/runtimeprobes/main.blood:1406-1412` (also `docs/runtime-capabilities.md:71,101`, `verification/phase-R1.md:14,72`)
  - **What:** The boolean only checks `watcher_closed && temp_closed && temp_gone`; no child-process census exists and `pkg/watch` is in-process.
  - **Why:** Presents an unverified claim as observed evidence and partially covers `R1.T2.2`/NFR-3 by assertion.
  - **Fix:** Remove `child_processes=0`, or replace with an accurate invariant (e.g. `no_child_processes_spawned=true` because the probe never spawns children), or implement a real count; update docs/evidence to match.
  - **Requirement:** FR-5, NFR-3

- **L2 — Report and Phase R1 evidence disagree on test summary**
  - **File:** `docs/runtime-capabilities.md:72,119`
  - **What:** Report says Phase R1 `blood test` ran `executed=4 ... cached=16`; `verification/phase-R1.md:33,105` records `executed=3 ... cached=17`.
  - **Why:** Durable report and evidence disagree on a recorded summary, weakening FR-8/NFR-4 reproducibility.
  - **Fix:** Align the report to the captured evidence run, or record a separately labelled fresh run with command/output.
  - **Requirement:** FR-8, NFR-4

- **L3 — Harness failure test does not assert nonzero-exit mapping**
  - **File:** `blood/packages/runtimeprobes/main.blood:3881-3896`
  - **What:** Test verifies failure counts but not that a suite maps failures to a nonzero exit; the inline `if h.failures > 0 { 1 } else { 0 }` branch is repeated in each suite.
  - **Why:** Regression in failure-to-exit mapping could pass current tests.
  - **Fix:** Extract `probe_exit_code(h) -> u8` used by all suites and assert it returns 1 with failures and 0 with GAP-only observations.
  - **Requirement:** NFR-4
  - **Test gap:** Add test for `probe_exit_code` failure and gap-only cases.

## Round 3 re-review

- **Verdict:** `PASS`
- **Delta reviewed:** `ce042f0..569ecf4` plus state-only commits through `8f44252`.
- **L1 resolved:** `main.blood:1411` emits `in_process_watch=true no_child_processes_spawned=true`; watch suite requires no `std.sys.Process` and spawns no children; report updated consistently.
- **L2 resolved:** `docs/runtime-capabilities.md` records the captured Phase R1 summary (`executed=3 ... cached=17`), matching `verification/phase-R1.md`; fresh R2 runs are labelled separately.
- **L3 resolved:** shared `probe_exit_code(h)` is used by all suites; harness test asserts `0` for pass/gap-only and `1` for failures.
- **New findings:** none. Post-review doc sync was the only remaining requirement.

## Overrides

- none

## Plan compliance

Phase R1 is verified at `3e5494c` and Phase R2 at `569ecf4`, both with matching
touches and evidence. All phases and tasks claimed in the plan have evidence.
Only the normal post-review doc sync remains before completion/archive.

## Out of scope

- Live GitHub Actions CI and Windows validation remain deferred under RM-18.
- Contract-layer oracle harness remains future work.

## Debt

- None yet; if any capability remains limited after Phase R2, track it separately.

## Doc sync

`updated` — `conductor/tech-stack.md` now records proven YAML/watch packages and lock/grant details; historical `verification/phase-R1.md` notes the Phase R2 watch-field correction. No product or API documentation gaps remain.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 2 | 1 | 3 | 0 |
| 2 | PASS WITH FINDINGS | 0 | 0 | 0 | 3 | 6 |
| 3 | PASS | 0 | 0 | 0 | 0 | 3 |
