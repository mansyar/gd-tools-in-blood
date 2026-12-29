## Summary

Ports the upstream gd-tools coverage subsystem to pure Blood: [coverage] configuration and flag validation, PLAN_VERSION=10 static GDScript planner with content-keyed caches, coverage JSON data model with six byte-identical report formats, test/check runtime collection, the full gdtools coverage command group (report, merge, show, save-baseline, diff, diff --patch, run), clean/root-help parity, additive oracle vectors and pinned goldens, and synchronized documentation.

## Track

- **ID:** `20261229-native-coverage-planner-and-reporters`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261229-native-coverage-planner-and-reporters/spec.md`](conductor/archive/20261229-native-coverage-planner-and-reporters/spec.md)
- **Plan:** [`conductor/archive/20261229-native-coverage-planner-and-reporters/plan.md`](conductor/archive/20261229-native-coverage-planner-and-reporters/plan.md)
- **Review:** [`conductor/archive/20261229-native-coverage-planner-and-reporters/review.md`](conductor/archive/20261229-native-coverage-planner-and-reporters/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Frozen Coverage Baselines & Additive Oracle Vectors | Freeze upstream baselines, 39 additive fixtures/vectors and 39 pinned oracle goldens | verified | `ebf216f` | 13 pinned coverage goldens unchanged |
| 2: [coverage] config, CLI flags & validation | Add [coverage] config schema, flag surface and validation parity | verified | `901788f` | --no-coverage-cache alias; minimal addon gate refusal wiring |
| 3: Static Coverage Plan Generator & Instrument Cache | PLAN_VERSION=10 planner, GDScript anchors, content-keyed caches | verified | `47fc6ad` | 4-line config_handlers stdout/stderr routing fix; bounded scoped tasks instead of ProcessPoolExecutor |
| 4: Coverage Data Model & Six Report Formats | Parsing/merging/summary and html, lcov, cobertura, text, json, github-actions renderers | verified | `1da9634` | verbatim embedded HTML templates |
| 5: Test & Check Stage Runtime Coverage Collection | Runtime shard collection, addon gating, threshold enforcement | verified | `abcdf70` | retired 2 stale Phase 1 deferred-option sentinel vectors; minimal check dispatch |
| 6: gdtools coverage Command Group & Diff/Patch | Full coverage CLI group, diff, --patch and patch annotations | verified | `b7581a0` | 22 pinned additive vectors byte-identical |
| 7: Playtest Runner & Clean/Help Parity | coverage run windowed playtest, clean cache inventory, root help | verified | `f107389` | rework fixed discovery order, and_right span, assert point ordering, summary border |
| 8: Integrated Verification & Doc Sync | Full verification matrix and coverage documentation | verified | `1f2a78b` | docs/native-coverage.md added; deferred notices retired |

## Requirements

- [x] `FR-1`..`FR-12`, `NFR-1`..`NFR-6`, `AC-1`..`AC-12` — all covered; see [`review.md`](conductor/archive/20261229-native-coverage-planner-and-reporters/review.md) requirements table and [`verification/integrated.md`](conductor/archive/20261229-native-coverage-planner-and-reporters/verification/integrated.md).

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| Blood check / lint / test / 4 builds | `cd blood && blood check && blood lint && blood test && blood build ...` | pass (449/449, 0 warnings, 3762 baseline advice) | `verification/integrated.md` |
| Corpus & comparators | `compat/.venv/bin/python -m gdtools_oracle ...` | pass (manifest 487, verify 482, parser 499, linter 994, formatter 490, CLI 98, test-runner 19, lifecycle 37, addon-assets 11; all 0 mismatches) | `verification/integrated.md` |
| Compat unittests | `GDTOOLS_NATIVE_COMPARE=1 ... unittest discover -s compat/tests` and `GODOT_BIN=... unittest discover -s compat/tests` | pass (205 OK each; skipped=22 / skipped=1) | `verification/integrated.md` |
| Pinned diffs | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/coverage compat/addons` | clean | `verification/integrated.md` |

## Review

- **Verdict:** `PASS`
- **Rounds:** 1 (round 1 BLOCK -> 1 fix round -> delta PASS)
- **Fixed:** 5 findings (H1 deprecated --format exact Click wording/precedence; M1 raw sha256 instrumented-cache invalidation; M2 plan evidence metadata; M3 --html-open doc accuracy; L1 PEP 440 prerelease addon version ranking)
- **Accepted/deferred:** 0 blocking findings; 2 non-blocking residual notes documented in `review.md`

## Deviations and risks

- Coverage discovery uses deterministic reverse-file / sorted-directory listing over Blood Host `std.sys.Fs.list` (no raw readdir FFI); matches pinned Linux fixtures and all 8 planner goldens.
- `--html-open` is gated on the `CI` env var as an approximation of upstream `sys.stdout.isatty()` until Blood exposes isatty in `std.sys.Stdio` (documented in `docs/native-coverage.md`).
- Prerelease addon version ranking covers `X.Y.Z<tag>[N]` stamps; epochs/post-releases/two-component prereleases remain outside the minimal change.
- Single chained exact Phase 8 command exceeded the harness 600 s foreground cap; identical stages ran individually with no skips.

## Follow-ups

- none

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migrations or feature flags; new coverage artifacts are confined to .gd-tools/coverage and cleared by `gdtools clean --cache` / `--all`.
