## Summary

Implements a pure-Blood GDScript formatter with pinned `gdtoolkit` 4.8.0 byte
parity, comment/region preservation, three safety gates, and a native
`gdtools format` command. The dev-only `formatprobe` and strict
`compare-native-formatter` comparator enforce parity in CI alongside exact
unified diffs, structured JSON envelopes, and authoritative docs.

## Track

- **ID:** `20261226-native-formatter`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261226-native-formatter/spec.md`](conductor/archive/20261226-native-formatter/spec.md)
- **Plan:** [`conductor/archive/20261226-native-formatter/plan.md`](conductor/archive/20261226-native-formatter/plan.md)
- **Review:** [`conductor/archive/20261226-native-formatter/review.md`](conductor/archive/20261226-native-formatter/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Native formatter engine, AST view, and core rendering | Core rendering over the lossless CST with pinned blank-line/indent tables and structured syntax errors | verified | `a6d5fe6` | Wrapping, comments, and safety gates deferred to Phase 2 |
| 2: Wrapping, comments, untouched regions, and safety gates | Long-line folding, comment attachment, `# gdformat: off/on`, and typed safety checks | verified | `bc91a98` | Full-corpus reconciliation deferred to Phase 4 |
| 3: `gdtools format` CLI, runner, diffs, and JSON envelope | Pinned CLI options, config/discovery, exact unified diffs, skip warnings, exit codes, JSON envelope | verified | `b9872ed` | Approved serial/no-cache execution and human-mode styling divergences |
| 4: Native probe and strict formatter parity comparator | `formatprobe`, comparator, and full 487-entry corpus reconciliation | verified | `a0c4ff1` | 460/460 outputs, 27/27 structured errors, 3/3 runner goldens |
| 5: CI enforcement, documentation, and final verification | CI contract job, authoritative docs, final parity and scope audit | verified | `8915e0a` | Captured `RM-29` for deferred cache/parallel work |
| R1: Review Fixes | Resolve F1–F4 from round-1 review | verified | `a8062be` | Unicode code-point width, `-q` suppression, and doc corrections |

## Requirements

- [x] `FR-1`–`FR-4` — Native pure-Blood formatter engine, syntax diagnostics, wrapping/comments/regions, and typed safety gates (`blood/packages/gdtoolkit/formatter*.blood`, `formatter_tests.blood`, `formatter_phase2_tests.blood`)
- [x] `FR-5`–`FR-9` — `gdtools format` CLI, shared config/discovery, deterministic runner, exact diffs/messages/warnings, and v1 JSON envelope (`blood/packages/gdtools/{cli,format_command,format_runner,format_tests}.blood`)
- [x] `FR-10`–`FR-12` — `formatprobe`, `compare-native-formatter`, CI contract enforcement, and authoritative docs (`blood/packages/formatprobe/`, `compat/src/gdtools_oracle/`, `.github/workflows/ci.yml`, `docs/`)
- [x] `NFR-1`–`NFR-6` — Native independence, pinned compatibility, determinism/idempotence, robust failures, scope discipline, and full evidence
- [x] `AC-1`–`AC-7` — Byte parity, safety gates, CLI contract, comparator/CI, docs, and scope audit; see `review.md` for the full FR/NFR/AC coverage table

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | pass | `conductor/archive/20261226-native-formatter/verification/integrated.md` |
| lint | `blood lint` | pass (advisory only) | `conductor/archive/20261226-native-formatter/verification/integrated.md` |
| unit | `cd blood && blood test` | pass (313 passed, 0 failed) | `conductor/archive/20261226-native-formatter/verification/integrated.md` |
| build | `cd blood && blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools` | pass | `conductor/archive/20261226-native-formatter/verification/integrated.md` |
| contract | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (129 tests, 16 skipped) | `conductor/archive/20261226-native-formatter/verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass (481 / 487) | `conductor/archive/20261226-native-formatter/verification/integrated.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | pass (490 checked, 0 mismatches) | `conductor/archive/20261226-native-formatter/verification/integrated.md` |
| contract | `compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))" && git diff --exit-code origin/main -- gd-tools compat/goldens` | pass (empty golden diff) | `conductor/archive/20261226-native-formatter/verification/integrated.md` |

## Review

- **Verdict:** `PASS` (round 2; round 1 was `PASS WITH FINDINGS`)
- **Rounds:** 2
- **Fixed:** 4 findings (F1 Unicode code-point wrapping width, F2 `-q` no-files suppression, F3/F4 doc corrections)
- **Accepted/deferred:** 0 blocking findings (see `review.md`)

## Deviations and risks

- Approved: serial execution with no persistent cache or worker side effects while accepting/validating `--jobs`/`-j`, `--no-cache`, `format.jobs`, and `format.cache`; tracked as `RM-29`.
- Approved: clean structured config errors, no standalone `gdformat` binary, `spaces_for_indent` API only (no new CLI/config surface).
- Approved: human-mode `Usage:`/`Try` blocks, root help program name/command list, Python startup addon warnings, cache-file creation, and ANSI styling may differ; JSON envelopes, error codes/messages, data payloads, and runner observations match.
- Fixed during review: non-ASCII lines now measure visual width in Unicode code points (tab = 4), matching pinned `gdtoolkit` 4.8.0.

## Follow-ups

- `RM-29` — Add persistent format cache and parallel worker execution (`conductor/roadmap.md`).

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>

# Squash commit
git revert --no-edit <squash-commit>
```

No migrations, feature flags, or data changes; restore the previous `gdtools` CLI/docs/CI workflow state on revert.
