# Review: Fix shared-CLI repr Unicode escaping and resolve discovery order divergence (RM-19 + RM-21)

- **Track:** `20261229-shared-cli-repr-and-discovery-parity`
- **Type:** bug
- **Branch:** `fix/20261229-shared-cli-repr-and-discovery-parity`
- **Range:** `f65120b33f6ac4798ef88b3c32cd4c445980f02b..19308c2`
- **Date:** `2026-12-29`
- **Verdict:** `PASS`

## Summary

The core RM-19/RM-21 implementation is sound: pure-Blood `.chars()`-based `python_str_repr` with a generated 700-range table, exhaustive CLI parity over all 1,112,064 Unicode scalar values (zero mismatches), red/green additive proof, and a documented RM-21 sorted-order divergence with additive vectors. Round 1 found one High opt-in unittest assertion defect (F1) and four Low findings (F2–F5); all five were fixed in Phase R1 (`3ab173c`) with an independent primary verification run (`GDTOOLS_NATIVE_COMPARE=1` full unittest discovery passing, 174 tests OK), and round-2 delta re-review confirmed no new findings and full FR/NFR/AC coverage. Volume strategy: large diff (60 files), reviewed per-phase code checkpoints plus the cross-phase non-generated diff, excluding generated fixtures/goldens from code review.

## Verification

Freshness reuse per `conductor-review` §3.1: `verification/integrated.md` at `ca415a8` passed all required layers for the pre-R1 code; the R1 non-conductor delta (`3ab173c`) is covered by the exact Phase R1 verification chain (primary-run), and round-2 delta re-review confirmed the delta behavior-preserving.

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `cd blood && blood test` | pass | `verification/integrated.md` (`402` Blood tests passed, `0` failed); `verification/phase-R1.md` (`402` passed) |
| coverage | `echo 'coverage gate disabled until Blood tooling exists'` | pass | `conductor/workflow.md` (`coverage.gate: 0`) |
| lint | `cd blood && blood lint` | pass | `verification/integrated.md` (advice-only, zero new findings) |
| typecheck | `cd blood && blood check` | pass | `verification/integrated.md` (`ok: check`); `verification/phase-R1.md` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | `verification/integrated.md`, `verification/phase-R1.md` |
| contract | Full exact Phase 4 command (9 oracle comparators + `addon-assets --check` + both unittest discovery layers + immutable-source diff) | pass | `verification/integrated.md`, `/tmp/opencode/phase4-primary.log`, `/tmp/opencode/phase4-primary.exit` |
| opt-in additive | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python compat/tests/test_config_repr_vectors.py --exhaustive` | pass | `.conductor/evidence/phase-2-exhaustive-codepoints.json` (`1,112,064` codepoints, `0` mismatches) |
| opt-in additive unittest | Exact Phase R1 chain including `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass | `verification/phase-R1.md`; `Ran 174 tests in 483.340s — OK (skipped=17)`; `compare-native` 98 / `[]`; immutable-source diff clean; `/tmp/opencode/phaseR1-primary.log`, `/tmp/opencode/phaseR1-primary.exit` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T2 (`config.blood:368-417`) | `config_repr_tests.blood`; `.conductor/evidence/phase-2-exhaustive-codepoints.json` | covered |
| FR-2 | P1.T1, R1.T3 (`config_unicode.blood`) | `config_repr_tests.blood`; Phase 1 range check; `verification/phase-R1.md` | covered |
| FR-3 | P1.T2.3 (`config.blood` `value_repr`/`make_issue`) | `config_repr_tests.blood`; 57 additive vectors | covered |
| FR-4 | P2.T1, P2.T2, R1.T1 | 19 fixtures, 57 goldens; `test_config_repr_vectors.py`; red/green proof | covered |
| FR-5 | P3.T2, R1.T4 | `docs/cli-contract.md:395-407`; `test_discovery_order_vectors.py` (3/3 byte-exact); `discovery_order_tests.blood` | covered |
| FR-6 | P3.T1, P4.T1 | `docs/cli-contract.md`; `conductor/roadmap.md:48-49` | covered |
| FR-7 | P1.T3, P3.T2.2 | `config_repr_tests.blood`; `discovery_order_tests.blood`; `blood test` 402 passed | covered |
| NFR-1 | P1.T1/T2, P3.T2.2, R1.T3 | pure-Blood sources; `blood check`/`blood test` | covered |
| NFR-2 | P4.T3, Phase R1 | `verification/integrated.md` P4.T3 (69 files, zero RM-10 overlaps); R1 delta within Touches | covered |
| NFR-3 | P2.T1/T2, P4.T2, R1.T1/T5 | `compare-native` 98/0, `verify` 482/0, immutable-source diff clean | covered |
| NFR-4 | P1.T3.2, P2.T2, P3.T2.3, P4.T2, R1.T1/T5 | `verification/phase-{1,2,3,4,R1}.md`, `integrated.md` | covered |
| NFR-5 | P4.T2, Phase R1 | full comparator suite zero mismatches; exhaustive 1,112,064 scalars zero mismatches | covered |
| AC-1 | P1.T1/T2, P2.T2.3, R1.T1 | exhaustive CLI check `1,112,064`/0; `test_config_repr_vectors.py` scalar-count pin and opt-in exhaustive unittest OK | covered |
| AC-2 | P1.T2.3, P2.T1.2, R1.T2 | 57 vectors across `root_show`, `local_show`, `root_validate`; `spec.md:63` aligned with pinned design | covered |
| AC-3 | P1.T2.2, P1.T3, R1.T2 | `config_repr_tests.blood`; `docs/cli-contract.md:229-241`; `spec.md:64` `repr('\xa0') = '\\xa0'` | covered |
| AC-4 | P2.T2, P4.T2, R1.T5 | `compare-native` 98 / `[]`; `verify` 482 / `[]` | covered |
| AC-5 | P2.T2.2 | `.conductor/evidence/phase-2-red-proof.json`; 57/57 green | covered |
| AC-6 | P3.T2, R1.T4 | `test_discovery_order_vectors.py` 3/3 byte-exact; strict committed-golden existence; `discovery_order_tests.blood` | covered |
| AC-7 | P3.T1, P4.T1 | `docs/cli-contract.md`; `conductor/roadmap.md:48-49` | covered |
| AC-8 | P1-P4, R1.T5 | `verification/integrated.md` (402 Blood tests); `verification/phase-R1.md` | covered |
| AC-9 | P4.T2 | all 9 oracle commands `status: ok`, `mismatches: []` | covered |
| AC-10 | P4.T2 | Godot 4.8 `unittest discover` 172 tests OK (skipped=5); R1 174 compat tests OK | covered |
| AC-11 | P4.T2/P4.T3, R1.T5 | immutable-source `git diff --exit-code` clean; P4.T3 audit | covered |
| AC-12 | P1-P4, Phase R1 | four phase gates + Phase R1 + integrated evidence; round-2 delta review PASS | covered |

## Findings

### Critical

- <none>

### High

- <none>

### Medium

- <none>

### Low

- <none>

## Round 1 findings (all resolved in Phase R1, `3ab173c`)

| ID | Severity | Location | Resolution |
| --- | --- | --- | --- |
| F1 | High | `compat/tests/test_config_repr_vectors.py:699-705` | Assertion now uses `len(_codepoints_excluding_surrogates())` = `1112064`; always-on scalar-count regression added; `phase-2.md` and `phase-3.md` claims corrected; full `GDTOOLS_NATIVE_COMPARE=1` discovery passes. |
| F2 | Low | `spec.md:64` | AC-3 now states U+00A0 NBSP is non-printable under pinned `str.isprintable()` and escapes as `\xa0`. |
| F3 | Low | `spec.md:63` | AC-2 now notes `config validate --json` emits only `loc: msg` by pinned design. |
| F4 | Low | `blood/packages/gdtools/config_unicode.blood:713-715` | `hi` derived from `UNICODE_NONPRINTABLE_RANGES.len() - 1` with empty-table guard. |
| F5 | Low | `compat/tests/test_discovery_order_vectors.py:141-160` | `load_committed_golden` asserts file exists and never writes; `test_committed_goldens_exist` added; generation restricted to explicit `--regenerate` CLI. |

## Overrides

- <none>

## Plan compliance

All four planned phases plus Phase R1 have `Result: verified`, `Checkpoint`, and `Evidence`; all 27 planned tasks/subtasks and all 5 Phase R1 tasks are marked `[x]` and implemented. The final diff stays within the union of phase `Touches` plus the reported `.git` nested-fixture materialization deviation and doc sync.

## Out of scope

Pre-existing Pydantic 50-character `input_value` truncation, non-JSON local `config validate` stdout/stderr differences, and RM-10 coverage work are outside this track and were avoided.

## Debt

- <none>

## Doc sync

`none` — no further product, guidelines, tech-stack, or CLI-contract doc changes were required by the review fixes; `spec.md` AC-2/AC-3 wording was corrected in Phase R1 (`240e3da`), and `conductor/tech-stack.md` already records RM-19/RM-21 resolution (`217b4b9`).

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 1 | 0 | 4 | 0 |
| 2 | PASS | 0 | 0 | 0 | 0 | 5 |
