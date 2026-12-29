# Review — 20261229-native-coverage-planner-and-reporters

- **Track:** 20261229-native-coverage-planner-and-reporters
- **Type:** feature
- **Branch:** feat/20261229-native-coverage-planner-and-reporters
- **Range:** f65120b..5975f7b
- **Date:** 2026-12-30
- **Verdict:** PASS
- **Review rounds:** 1 (1 BLOCK -> 1 fix round -> delta PASS)

## Summary

Full pure-Blood native coverage surface delivered: [coverage] config and flag validation, PLAN_VERSION=10 static planner with content-keyed caches, coverage JSON data model and six report formats, test/check runtime collection, coverage report/merge/show/save-baseline/diff/diff --patch/run command group, clean/root-help parity, 39 additive oracle vectors and pinned goldens, and synced documentation. All CUPT/verification layers pass with zero comparator mismatches and clean pinned upstream/oracle/golden/addon diffs.

All 1 High, 3 Medium, and 1 Low findings from review round 1 were resolved in the fix delta (d1ead93, e5da034, 5975f7b) and confirmed by an independent read-only delta re-review (PASS, no new findings).

## Verification table

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| Static + unit + builds | cd blood && blood check && blood lint && blood test && blood build (x4) | ok; 449 passed / 0 failed / 0 warnings (3762 baseline advice) | verification/integrated.md; delta re-review round 1 |
| Corpus | compat/.venv/bin/python -m gdtools_oracle manifest --check && ... verify | 487 ok; 482/482, mismatches [] | verification/integrated.md |
| Native comparators | compare-native-parser (499), -linter (994), -formatter (490), compare-native (98), -test-runner (19), -lifecycle (37), addon-assets --check (11 .gd) | all mismatches [] | verification/integrated.md; review fix round 1 |
| Compat unittest (native comparison) | GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests | 205 tests OK (skipped=22) at 257a4d5; -k coverage 53 OK (skipped=5) at e5da034 | verification/integrated.md; review fix round 1 |
| Compat unittest (live Godot 4.8) | GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests | 205 tests OK (skipped=1) | verification/integrated.md |
| Upstream Click contract | PYTHONPATH=gd-tools/src compat/.venv/bin/python -m gd_tools coverage report --format xml (and 5 further invalid/conflict cases) vs blood/.blood/bin/gdtools | stdout/stderr/exit 2 exact match on all cases | delta re-review round 1 |
| Pinned diffs | git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/coverage compat/addons | clean (exit 0) | verification/integrated.md |

## Requirements table

All FR-1..FR-12, NFR-1..NFR-6, and AC-1..AC-12 are covered with Blood unit tests and/or pinned additive comparators; see the full requirement-by-requirement mapping in the round 1 reviewer report (archived at .conductor/runs/20261229-native-coverage-planner-and-reporters/review-brief.md scope and verification/phase-1.md..phase-8.md, verification/integrated.md). Post-fix status:

| ID | Status | Evidence |
| --- | --- | --- |
| FR-1, FR-6..FR-12 | Covered | config/validation tests, additive goldens, live Godot 205 OK, docs sync |
| FR-2, NFR-1 | Covered after M1 | raw sha256 instrumented-cache comparison + unit test; 13 pinned plans byte-stable |
| FR-3, FR-9 | Covered after L1 | PEP 440 prerelease ranking in addon gate + unit tests; addon gate refusal goldens |
| FR-4, FR-5, AC-2, AC-5 | Covered after H1/M3 | six byte-identical report formats; exact Click --format error/precedence; documented --html-open CI gate approximation |
| NFR-2..NFR-6, AC-1, AC-3, AC-4, AC-6..AC-11 | Covered | verification/integrated.md full matrix |

## Findings by severity (round 1; all resolved)

| ID | Severity | File:line | What / Why | Fix | Test gap closed |
| --- | --- | --- | --- | --- | --- |
| H1 | High | blood/packages/gdtools/coverage_report.blood:96-119; coverage_command.blood:270-300 | Deprecated --format invalid value emitted wrong error text and wrong precedence (mutual exclusion/config load before Click choice validation), breaking AC-2 exact upstream parity | validate_report_format_args emits Click exact 'Invalid value for --format: ... is not one of ...' and runs before mutual exclusion and cov_resolve_config | unit tests for wording, precedence, casing, conflict + 6-case direct upstream comparison |
| M1 | Medium | blood/packages/gdtools/coverage_plan.blood:3403-3407 | instrumented_cache_miss_reason checked only mtime_ns/size; same-size same-mtime rewrite could reuse stale instrumented source | compare entry.raw_sha256 against sha256 of current source | behavioral unit test forging matching mtime/size with mismatched raw digest |
| M2 | Medium | conductor/tracks/20261229-native-coverage-planner-and-reporters/plan.md | all phases Status: pending with template Result/Checkpoint/Evidence lines | all 8 phases set to verified with exact checkpoint SHAs and evidence paths; 72 tasks [x] | N/A (Conductor state) |
| M3 | Medium | docs/native-coverage.md:142-147 | claimed --html-open gated on interactive stdout while Blood gates on CI env | documented Blood 0.0.19 std.sys.Stdio lacks isatty; CI-env approximation stated explicitly | N/A (docs) |
| L1 | Low | blood/packages/gdtools/test_validation.blood:459-585 | addon version parser ignored PEP 440 prerelease suffix, accepting older prereleases | rank dev < a < b < rc/c/pre/preview < final for three-part versions | unit tests for triples and 8 orderings cross-checked against packaging.version.parse |

## Plan compliance

8 phases verified with Result/Checkpoint/Evidence in plan.md; 72/72 tasks [x]; final diff within union of phase Touches plus documented deviations in verification/phase-2.md, phase-3.md, phase-5.md, phase-7.md, and integrated.md; pinned gd-tools/, compat/src/gdtools_oracle/*, compat/goldens/coverage/*, and addon .gd files untouched.

## Out of scope

RM-11 watch/changed, RM-13+ packaging, root --help omissions (F8/RM-28), ANSI styling, standalone gdlint/gdformat.

## Debt

- Residual (out-of-scope, non-blocking): --html-open uses CI env as an approximation of upstream sys.stdout.isatty() until Blood exposes isatty in std.sys.Stdio (documented in docs/native-coverage.md).
- Residual (out-of-scope, non-blocking): PEP 440 prerelease ranking handles X.Y.Z<tag>[N] stamps; epochs, post-releases, and two-component prereleases remain treated as final (documented in review fix round 1 notes).

## History

| Round | Verdict | Findings | Fixed |
| --- | --- | --- | --- |
| 1 | BLOCK | 1 High, 3 Medium, 1 Low | H1, M1, M2, M3, L1 (commits d1ead93, e5da034, 5975f7b) |
| 1 delta re-review | PASS | 0 new findings | all prior findings confirmed resolved |

## Doc sync

updated
