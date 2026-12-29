# Phase R1 Verification: Review Fixes (round 1)

- **Track:** `20261229-shared-cli-repr-and-discovery-parity` (RM-19 + RM-21)
- **Phase:** R1 — Review Fixes (subagent scope: F1, F4, F5)
- **Date:** 2026-12-29
- **Branch:** `fix/20261229-shared-cli-repr-and-discovery-parity`
- **Phase base:** `384158e`
- **Head (subagent commits):** `4daee7c`
- **Result:** verified (subagent allowlisted checks pass; full opt-in `GDTOOLS_NATIVE_COMPARE=1` command reserved for primary)

## Primary verification

The primary agent runs the full Phase R1 command below and records its exit,
summary, and any opt-in additive results in this section (subagent permissions
deny `GDTOOLS_NATIVE_COMPARE=1 ...` shell commands; no workaround attempted):

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json
```

- **Exit code:** `0`
- **Result:** `blood check` ok; `blood lint` advice-only with zero new findings; `ok listed=0 picked=402 executed=176 passed=402 failed=0 skipped=0 refused=0 cached=226`; `blood build gdtools.main` ok; opt-in `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests` `Ran 174 tests in 483.340s — OK (skipped=17)` (F1 exhaustive comparator now passes); `gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` `"status": "ok"`, `"mismatches": []`; final `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` clean. Raw output: `/tmp/opencode/phaseR1-primary.log`, `/tmp/opencode/phaseR1-primary.exit`.

## Subagent verification

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static, unit, build | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | 0 | `ok: check`; `blood lint` advice-only (pre-existing advice, no new findings); `ok listed=0 picked=402 executed=197 passed=402 failed=0 skipped=0 refused=0 cached=205`; `ok: built gdtools.main -> .blood/bin/gdtools` |
| compat unittest | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 174 tests in 499.388s — OK (skipped=21)`; includes new always-on scalar-count regression `test_exhaustive_codepoint_universe_matches_scalar_count`, strict committed-golden existence `test_committed_goldens_exist`, and golden-vs-sorted-oracle comparison `test_goldens_derive_from_sorted_order_oracle` |

## Finding resolutions

- **F1 (High) — `compat/tests/test_config_repr_vectors.py` (`c56bb14`):**
  `test_exhaustive_codepoint_repr_parity` now compares `report["codepoints_checked"]`
  and `report["expected_codepoints"]` to `len(_codepoints_excluding_surrogates())`
  from the same codepoint universe used by `run_exhaustive_codepoint_check`, so
  the assertion and runner cannot drift. Added always-on
  `test_exhaustive_codepoint_universe_matches_scalar_count` pinning the universe
  at `1112064` (`0x110000 - 0x800`) against `CODEPOINT_LIMIT`,
  `SURROGATE_START`, and `SURROGATE_END`.
- **F4 (Low) — `blood/packages/gdtools/config_unicode.blood` (`8088c05`):**
  `is_unicode_nonprintable` derives `hi` from
  `UNICODE_NONPRINTABLE_RANGES.len() - 1` instead of hardcoded `699`, with an
  empty-table guard returning `false`; behavior is unchanged for the 700-row
  generated table and safe under regeneration.
- **F5 (Low) — `compat/tests/test_discovery_order_vectors.py` (`4daee7c`):**
  Removed self-capture from golden loading. `load_committed_golden` asserts the
  committed file exists and never writes it; `test_committed_goldens_exist`
  checks every committed golden; `test_goldens_derive_from_sorted_order_oracle`
  compares each committed golden with a freshly derived sorted-order oracle
  capture. Golden generation now lives only in `regenerate_committed_goldens`
  behind an explicit `--regenerate` CLI entry point in `main()`.

## Deviations

- **Files:** none — all changes stayed within the subagent `Touches` paths.
- **Tooling:** task commits used `git add <path> && git commit -m ...` chains;
  no permission denial occurred and only the three assigned task files were
  staged. The four `&&` chains in the allowlisted Blood verification command
  are the configured command itself.

## Notes

- F2/F3 (`spec.md`), misleading verification claims in `phase-2.md` /
  `phase-3.md`, and the full Phase R1 verification command are owned by the
  primary agent.
- Evidence file intentionally left uncommitted for the primary state commit.
