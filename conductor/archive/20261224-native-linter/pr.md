## Summary

Adds a pure-Blood native linter with pinned gdtoolkit 4.8.0 parity: the `gdtoolkit` lint engine (all active rule families, safe YAML config, inline directives), the `gdtools lint` vertical slice (config/path discovery, deterministic serial runner, all four report formats, JSON envelopes, exit codes), a dev-only lint probe plus `compare-native-linter` oracle comparator, CI contract enforcement, and documentation. Strict parity is verified by 994 comparisons with zero mismatches; no runtime Python or `compat/` dependency is added.

## Track

- **ID:** `20261224-native-linter`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261224-native-linter/spec.md`](conductor/archive/20261224-native-linter/spec.md)
- **Plan:** [`conductor/archive/20261224-native-linter/plan.md`](conductor/archive/20261224-native-linter/plan.md)
- **Review:** [`conductor/archive/20261224-native-linter/review.md`](conductor/archive/20261224-native-linter/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Native lint engine, config, and directives | `gdtoolkit` matches pinned rule families, config, directives, ordering, and syntax errors | verified | `e2ac825` | New pure-Blood engine/config/directives modules and tests |
| 2: `gdtools lint` CLI, runner, and report formats | Exact config/path resolution, serial runner, exits, envelopes, and report bytes | verified | `9425a7b` | `--jobs`/`--no-cache` accepted and validated; serial deterministic execution |
| 3: Native probe and strict linter parity comparator | Direct observations and runner fixtures compare strictly to committed goldens | verified | `5582909` | `lintprobe` + `compare-native-linter`; parity fixes in `translate.blood` and `checks.blood` |
| 4: CI enforcement, documentation, and final verification | CI parity check, docs for behavior/limits, full semantic and scope audit | verified | `26f3ce2` | Contract job builds/runs probe and comparator beside parser parity |
| R1: Review Fixes | Resolve F1/F2 from round 1 | verified | `da50412` | Python-compatible Unicode naming regex engine; exact skipped-file warning bytes |
| R2: Review Fixes | Resolve F3/F4 Low findings via fast path | verified | `409cd0b` | Reject incompatible inline `a`/`u` flags; Python repr escaping for non-printable path code points |

## Requirements

- [x] `FR-1` — Pure-Blood `gdtoolkit` lint API with all active rule families, pinned messages/locations/severity and check-family order
- [x] `FR-2` — Pinned `DEFAULT_CONFIG`, safe YAML loading/default fill, thresholds, disabled rules, naming regexes, class order; invalid configs rejected
- [x] `FR-3` — Pinned inline `ignore`/`disable`/`enable` directive parsing and filtering
- [x] `FR-4` — `gdtools lint` root registration, options/help/errors, root flags, read-only `--fix` warning/no-op
- [x] `FR-5` — Explicit/project/cwd-walk `gdlintrc`/`.gdlintrc` resolution and structured exit-2 config errors
- [x] `FR-6` — Effective paths, recursive `.gd` discovery, excludes, deterministic de-duplication/order, validated jobs/cache flags
- [x] `FR-7` — Deterministic runner, `SYNTAX_ERROR` mapping, pinned skip warnings, ordered results, exit 0/1/2
- [x] `FR-8` — Exact text, JSON, SARIF 2.1.0, and GitHub Actions report bytes for non-TTY captures
- [x] `FR-9` — Root `--json` shared envelope routing with diagnostics on stderr
- [x] `FR-10` — Dev-only pure-Blood `lintprobe` and `compare-native-linter` with strict baseline comparison and structured failures
- [x] `FR-11` — Linter probe build and comparator wired into the CI contract job alongside parser parity
- [x] `FR-12` — Updated authoritative docs including `docs/native-linter.md`, CLI contract, READMEs, compat docs, and tech stack notes
- [x] `NFR-1` — Pure-Blood runtime; no Python/`compat/`/`gd-tools/` dependency in product code
- [x] `NFR-2` — Strict diagnostics/config/directive/syntax/runner/report parity with documented intentional divergences only
- [x] `NFR-3` — Deterministic output and path normalization
- [x] `NFR-4` — Deterministic structured failure handling without panics/tracebacks
- [x] `NFR-5` — Scoped Blood/compat builds and serial resource discipline
- [x] `NFR-6` — Static/unit/contract/CI-YAML evidence and untouched upstream/goldens
- [x] `AC-1` — 986 direct observations (487 corpus × 2 + 6 edges × 2) match with zero mismatches
- [x] `AC-2` — Engine/config/directive/edge tests cover all rule families and regex semantics
- [x] `AC-3` — CLI parsing/errors/config/fix tests and structured exit-2 paths covered
- [x] `AC-4` — Discovery/runner/skip-warning/exit tests covered, including exact Python-compatible warning bytes
- [x] `AC-5` — 8 runner/report fixture comparisons match bytes, paths, envelopes, and exits
- [x] `AC-6` — Compat tests cover comparator pass/fail/error/determinism cases; CI contract job enforces linter parity
- [x] `AC-7` — Final audit passes and docs cover delivered behavior, divergences, and follow-ups

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check && blood lint` | pass | [`verification/integrated.md`](conductor/archive/20261224-native-linter/verification/integrated.md) |
| unit | `cd blood && blood test` | pass (274 passed) | [`verification/phase-R2.md`](conductor/archive/20261224-native-linter/verification/phase-R2.md) |
| build | `cd blood && blood build lintprobe.main -o .blood/bin/lintprobe && blood build gdtools.main -o .blood/bin/gdtools` | pass | [`verification/phase-R2.md`](conductor/archive/20261224-native-linter/verification/phase-R2.md) |
| contract | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (121 OK, 16 skipped) | [`verification/integrated.md`](conductor/archive/20261224-native-linter/verification/integrated.md) |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass (481 verified; 487 manifest) | [`verification/phase-R1.md`](conductor/archive/20261224-native-linter/verification/phase-R1.md) |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | pass (994 checked, 0 mismatches) | [`verification/integrated.md`](conductor/archive/20261224-native-linter/verification/integrated.md) |
| scope | `git diff --exit-code origin/main -- gd-tools compat/goldens` | pass | [`verification/phase-R2.md`](conductor/archive/20261224-native-linter/verification/phase-R2.md) |

## Review

- **Verdict:** `PASS`
- **Rounds:** 2
- **Fixed:** 4 findings (F1/F2 phase R1, F3/F4 phase R2)
- **Accepted/deferred:** 2 documented scope limits (interactive ANSI styling not byte-matched; no standalone `gdlint` executable) plus follow-up RM-28

## Deviations and risks

- Phase 3 made minimal parity fixes outside declared Touches in `blood/packages/gdtoolkit/translate.blood` and `checks.blood` to match pinned parser naming and for-loop return counting; accepted as deviations.
- Phase R1/R2 fixes stayed within the linter regex/runner/tests/docs scope. Config errors use the shared structured exit-2 path instead of raw Python tracebacks; interactive ANSI styling is not byte-matched.
- `--jobs`, `--no-cache`, `lint.jobs`, and `lint.cache` are accepted and validated, but execution remains deterministic serial without a persistent cache or worker pool (RM-28).
- No runtime Python, compat sidecar, network, or new external dependency was added; `gd-tools/` and `compat/goldens/` remain unchanged.

## Follow-ups

- RM-28 — Add persistent lint cache and parallel worker execution.

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No data migration required. Reverting removes the native lint command, probe/comparator, CI parity step, and docs; pinned goldens and upstream snapshot are unchanged.
