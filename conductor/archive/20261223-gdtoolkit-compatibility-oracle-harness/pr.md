## Summary

Adds the pinned gdtoolkit 4.8.0 compatibility oracle harness under `compat/` with an isolated Python 3.11 virtual environment, deterministic formatter/parser/linter/coverage-plan goldens over the 487-file corpus, a separate Linux `contract` CI job, provenance notices, and documentation. No Python or `compat/` dependency is added to the Blood product, `gd-tools/` remains read-only, and the existing no-Python Blood CI job is unchanged.

## Track

- **ID:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/spec.md`](conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/spec.md)
- **Plan:** [`conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/plan.md`](conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/plan.md)
- **Review:** [`conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/review.md`](conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/review.md)

## PR status

- **Created:** no — repository has no configured git remote and `pr.enabled: false`; work is completed locally on `feat/20261223-gdtoolkit-compatibility-oracle-harness`.
- **Base branch:** `main` at `474eeb9469fd2675474a7d95ad0769e9f5920e00`.

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Pinned oracle environment and corpus manifest | Python 3.11 venv, lockfile, corpus manifest, harness skeleton | verified | `a40a913` | 24 hash-pinned distributions; 107 gd-tools + 380 upstream = 487 `.gd` files |
| 2: Formatter and parser diagnostic baselines | Exact formatter outputs and parser diagnostics | verified | `006acaa` | 460 exact formatter outputs; 27 formatter failures; parser baseline + edge inputs |
| 3: Linter baselines | Ordered linter issues and runner observations | verified | `138f3d6` | Default/configured configs; JSON/SARIF/GitHub/text runner fixtures |
| 4: Coverage-plan baselines | Planner goldens and fixture cross-checks | verified | `7cf29d0` | 13 coverage files; 8 declared fixtures match expected plans |
| 5: CI contract job, documentation, scope audit | Separate contract CI job, README/NOTICE, audit | verified | `3a3d58f` | Existing Blood `linux` job unchanged; live CI pending no remote |
| R1: Review fixes | Resolve round 1 findings F1–F6 | verified | `5f6151f` | Lazy imports, manifest strictness, path boundaries, allowlist, atomic writes |
| R2: Review fixes | Resolve round 2 Low findings F7–F8 | verified | `650279c` | Enumerated allowlist; golden mode/umask preservation |

## Requirements

- [x] `FR-1` — pinned Python 3.11 oracle environment, isolated bootstrap, reproducible lock
- [x] `FR-2` — corpus manifest for 107 gd-tools + 380 vendored upstream `.gd` files
- [x] `FR-3` — deterministic golden generation, verification, drift detection, atomic writes
- [x] `FR-4` — formatter byte baselines and structured failures
- [x] `FR-5` — linter issue baselines and runner format observations
- [x] `FR-6` — coverage planner baselines and expected-plan cross-checks
- [x] `FR-7` — parser diagnostic baselines and invalid-input observations
- [x] `FR-8` — documented normalization of volatile paths/timings/output
- [x] `FR-9` — separate Linux contract CI job with no Python in Blood job
- [x] `FR-10` — README, module layout, provenance/NOTICE, scope audit
- [x] `NFR-1` through `NFR-6`
- [x] `AC-1` through `AC-9`

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check && blood lint` | pass (advice only) | `conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/verification/integrated.md` |
| unit | `cd blood && blood test` | pass (20 tests) | `conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/verification/integrated.md` |
| build/smoke | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass (`gdtools-dev-smoke-ok`) | `conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle generate && ... verify && ... unittest discover -s compat/tests` | pass (476 goldens, 61 tests) | `conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/verification/phase-R2.md` |
| workflow YAML | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` | pass | `conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/verification/phase-R2.md` |
| scope | `git diff --exit-code main -- gd-tools blood`; `git diff --exit-code -- compat/goldens`; `git diff --check` | pass | `conductor/archive/20261223-gdtoolkit-compatibility-oracle-harness/verification/integrated.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 3
- **Fixed:** 8 findings (F1–F8)
- **Accepted/deferred:** 0

## Deviations and risks

- Live GitHub Actions CI remains unexecuted because no git remote is configured; workflow YAML and both job definitions were validated locally.
- Windows validation remains deferred to RM-18 until a Blood Windows release archive exists.
- Coverage baselines currently cover planner generation/serialization/reading only; runtime instrumentation, playtest, cache, and CLI subcommands are outside the approved scope.
- `gdtoolkit` is unpinned in the upstream `gd-tools` snapshot; the oracle pins `gdtoolkit==4.8.0` (commit `79bd258d3c048e842403088708f82365e8fefd8f`) as the compatibility reference.
- Subagent shell allowlist for oracle Python was narrowed to enumerated `gdtools_oracle` and unittest commands after review findings F5/F7.

## Follow-ups

- Use the committed formatter/parser/linter/coverage-plan goldens as the compatibility oracle for future native Blood parser, linter, formatter, and coverage tracks (RM-6, RM-7, RM-8, RM-10).
- Live CI execution and PR creation require configuring a git remote and enabling PRs.

## Rollback

```bash
git revert --no-edit <completion-commit>
```

The track adds only the dev/CI-only `compat/` harness, contract CI job, `.gitignore` entries, agent allowlist narrowing, and Conductor artifacts; no product Blood package depends on it.
