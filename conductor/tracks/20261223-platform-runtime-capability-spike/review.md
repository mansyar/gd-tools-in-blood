# Review: Spike platform runtime capabilities and record go/no-go findings

- **Track:** `20261223-platform-runtime-capability-spike`
- **Type:** `chore`
- **Branch:** `chore/20261223-platform-runtime-capability-spike`
- **Range:** `c77fd48d226dc14bc081b8cec1fb448e8315bc7d..a8a05c6856b673f5b92f10acd33ee45204213258`
- **Date:** `2026-12-23T12:20:56+07:00`
- **Verdict:** `BLOCK`

## Summary

The process, filesystem, JSON/TOML, CLI, assets, and measurements work is solid, but two required
acceptance criteria are not met: `AC-5`/`FR-5` (watch behaviour) and `AC-4`/`FR-4` (YAML
round-trip/invalid-input behaviour). The probe harness also hides failed assertions behind
exit-0 `GAP` output, weakening future revalidation evidence. Live GitHub Actions and Windows
remain deferred for previously approved reasons.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `cd blood && blood test` | pass | 16 passed (2 executed, 14 cached), reused from `fc6aa8d` |
| coverage | `echo 'coverage gate disabled until Blood tooling exists'` | disabled | `conductor/workflow.md` |
| lint | `cd blood && blood lint` | pass | 0 findings, reused from `fc6aa8d` |
| typecheck | `cd blood && blood check` | pass | ok, reused from `fc6aa8d` |
| build | `cd blood && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass | reused; `gdtools-dev-smoke-ok` |

Freshness checks confirmed only `conductor/` changed after `fc6aa8d` and `6d32937`. Contract-layer
verification remains partial until `compat/` exists; live CI is pending because no git remote is
configured; `git diff --exit-code main -- gd-tools .github/workflows/ci.yml` exited 0.

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T1, P1.T2 | workspace check/lint/test, dependency test, `verification/phase-1.md` | covered |
| FR-2 | P2.T1 | `runtimeprobes process` 20 PASS, `verification/phase-2.md` | covered |
| FR-3 | P2.T2 | `runtimeprobes fs` 25 PASS / 3 GAP, `verification/phase-2.md` | partial |
| FR-4 | P3.T1 | `runtimeprobes data` JSON/TOML PASS; YAML GAP only | partial |
| FR-5 | P4.T1 | `runtimeprobes watch` 0 PASS / 5 GAP | missing |
| FR-6 | P3.T2 | `runtimeprobes cli` 21 PASS / 0 GAP; `assets` 1 PASS / 1 GAP | covered |
| FR-7 | P3.T2, P4.T2 | diagnostics and measurements in `docs/runtime-capabilities.md` | covered |
| FR-8 | P4.T1 | `docs/runtime-capabilities.md` | covered |
| FR-9 | P4.T2 | smoke output, scope guard, unit tests | covered |
| NFR-1 | P1.T2, P3.T1 | pure Blood source, package dependency | covered |
| NFR-2 | P4.T1 | report Windows deferral/RM-18 | covered |
| NFR-3 | P2.T1, P2.T2, P4.T1 | marker scans, TempDir cleanup | covered |
| NFR-4 | P1-P4 | probe harness assertions always exit 0 | partial |
| NFR-5 | P1.T1, P4.T2 | changed-file/scope checks | covered |
| NFR-6 | P1.T1, P1.T2 | explicit capabilities, ignored `.blood/` | covered |
| AC-1 | P1.T1-P1.T2 | check/lint/test | covered |
| AC-2 | P2.T1 | process suite | covered |
| AC-3 | P2.T2 | fs suite | covered |
| AC-4 | P3.T1 | YAML evidence missing | partial |
| AC-5 | P4.T1 | watch scenarios not exercised | missing |
| AC-6 | P3.T2 | CLI/assets probes | covered |
| AC-7 | P3.T2, P4.T2 | diagnostics and measurements | covered |
| AC-8 | P4.T1 | capability report | covered |
| AC-9 | P4.T2 | smoke and scope guard | covered |

## Findings

### Critical

- <none>

### High

- **F1 — Watch probe is only hardcoded GAP stubs; no watch behaviour is exercised (AC-5 / FR-5)**
  - **File:** `blood/packages/runtimeprobes/main.blood:888-920`
  - **What:** `run_watch_probe()` emits five hardcoded `GAP` lines and does not create a watcher or generate events, measure coalescing, test ignored paths, or verify shutdown.
  - **Why:** AC-5 requires watch probe evidence covering recursive events, coalescing/debounce observations, and clean shutdown.
  - **Fix:** Add `pkg/watch` dependency/grant/lock entry and replace `run_watch_probe()` with a bounded TempDir probe covering recursive create/modify/delete/rename, coalescing/debounce, ignored paths, and clean close.
  - **Requirement:** FR-5, AC-5
  - **Test gap:** Add watch probe assertions/outputs for those behaviours.

- **F2 — YAML round-trip and invalid-input behaviour was not probed (AC-4 / FR-4)**
  - **File:** `blood/packages/runtimeprobes/main.blood:866-880`
  - **What:** `run_data_probe()` hardcodes two YAML `GAP` observations; no YAML parse/emit or invalid-input evidence exists.
  - **Why:** AC-4 requires JSON/TOML/YAML round-trip and invalid-input behaviour.
  - **Fix:** Add `pkg/yaml` dependency/lock entry and implement YAML round-trip, Unicode/empty/partial, and invalid-input observations.
  - **Requirement:** FR-4, AC-4
  - **Test gap:** Add YAML parse/emit and invalid-input probe assertions.

### Medium

- **F3 — Probe harness treats failed assertions like expected GAPs and always exits 0**
  - **File:** `blood/packages/runtimeprobes/main.blood:1493-1500`
  - **What:** `probe_observe()` maps any false check to `GAP`, and every probe suite returns 0 regardless of failed checks.
  - **Why:** A regression in process/fs/JSON/TOML/CLI checks would still look like successful evidence.
  - **Fix:** Separate expected-gap emission (`probe_gap`) from assertion checks (`probe_fail`), track failure counts per suite, and return nonzero when an assertion fails while allowing exit 0 for documented expected gaps; add a test that injects a failure and expects nonzero status.
  - **Requirement:** NFR-4
  - **Test gap:** Add a probe-harness test proving a failed assertion produces nonzero exit.

### Low

- **F4 — Report/evidence cite non-existent Blood version `0.0.25`**
  - **File:** `docs/runtime-capabilities.md:70` (also `verification/phase-4.md:40,103`)
  - **What:** Windows row says `Blood 0.0.25/0.0.19`; all evidence is Blood `0.0.19`.
  - **Why:** Factually inaccurate durable report.
  - **Fix:** Replace with `Blood 0.0.19 (Linux-only evidence)` and correct phase-4 evidence wording.
  - **Requirement:** FR-8, NFR-2
  - **Test gap:** none

- **F5 — Dotfile hidden-flag observation can pass when fixture files are absent**
  - **File:** `blood/packages/runtimeprobes/main.blood:2516-2529`
  - **What:** `dot_hidden_flag` starts `true` and only flips if the files are seen; missing fixtures can still yield PASS.
  - **Why:** Fixture failure could produce misleading PASS evidence.
  - **Fix:** Track `seen_env`/`seen_hidden` and require both entries before evaluating; otherwise emit a failed observation.
  - **Requirement:** FR-3, AC-3
  - **Test gap:** none

- **F6 — Watch row evidence command uses ellipses instead of an exact command**
  - **File:** `docs/runtime-capabilities.md:68`
  - **What:** Watch matrix row cites `cd blood && ... && ... watch ...` and abbreviated evidence paths.
  - **Why:** FR-8 requires exact reproducible evidence commands.
  - **Fix:** Inline the exact Phase 4 command or explicitly reference the full command below; use full relative evidence paths.
  - **Requirement:** FR-8
  - **Test gap:** none

## Overrides

- <none>

## Plan compliance

Checkpoints and touches match the plan, but Phases 3 and 4 and tasks `P3.T1.2`/`P4.T1.1` were marked
verified/done while required YAML and watch behaviour probes were not executed. Those omissions must
be resolved through a review-fix phase.

## Out of scope

- Live GitHub Actions CI and Windows validation remain deferred under RM-18.
- Contract-layer oracle harness remains future work.

## Debt

- None yet; if any YAML/watch capability remains unavailable after rework, a tracked follow-up is required.

## Doc sync

`pending`

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 2 | 1 | 3 | 0 |
