# Review: Fix shared-CLI repr Unicode escaping and resolve discovery order divergence (RM-19 + RM-21)

- **Track:** `20261229-shared-cli-repr-and-discovery-parity`
- **Type:** bug
- **Branch:** `fix/20261229-shared-cli-repr-and-discovery-parity`
- **Range:** `f65120b33f6ac4798ef88b3c32cd4c445980f02b..217b4b9876a1bfdc5de4c1f3a3d4048f21c4325a`
- **Date:** `2026-12-29`
- **Verdict:** `BLOCK`

## Summary

The core RM-19/RM-21 implementation is sound: pure-Blood `.chars()`-based `python_str_repr` with a generated 700-range table, exhaustive CLI parity over all 1,112,064 Unicode scalar values (zero mismatches), red/green additive proof, and a documented RM-21 sorted-order divergence with additive vectors. One opt-in additive exhaustive unittest asserts the wrong codepoint count (`1110016` instead of `1112064`) and fails whenever the additive comparator suite is actually enabled; four Low findings cover spec wording, a hardcoded binary-search bound, and a self-validating golden loader. Volume strategy: large diff (60 files, 5276 insertions, 47 deletions), reviewed per-phase code checkpoints plus the cross-phase non-generated diff, excluding generated fixtures/goldens from code review.

## Verification

Freshness reuse per `conductor-review` §3.1: `verification/integrated.md` at `ca415a8` passed all required layers and `git diff --name-only ca415a8..HEAD -- . ':!conductor'` is empty (only `conductor/tech-stack.md` doc sync at `217b4b9` followed).

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `cd blood && blood test` | pass | `verification/integrated.md` (`402` Blood tests passed, `0` failed) |
| coverage | `echo 'coverage gate disabled until Blood tooling exists'` | pass | `conductor/workflow.md` (`coverage.gate: 0`) |
| lint | `cd blood && blood lint` | pass | `verification/integrated.md` (advice-only, zero new findings) |
| typecheck | `cd blood && blood check` | pass | `verification/integrated.md` (`ok: check`) |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | `verification/integrated.md` |
| contract | Full exact Phase 4 command (9 oracle comparators + `addon-assets --check` + both unittest discovery layers + immutable-source diff) | pass | `verification/integrated.md`, `/tmp/opencode/phase4-primary.log`, `/tmp/opencode/phase4-primary.exit` |
| opt-in additive | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python compat/tests/test_config_repr_vectors.py --exhaustive` | pass | `.conductor/evidence/phase-2-exhaustive-codepoints.json` (`1,112,064` codepoints, `0` mismatches) |
| opt-in additive unittest | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest compat.tests.test_config_repr_vectors.AdditiveNativeComparatorTests.test_exhaustive_codepoint_repr_parity -v` | fail | Reviewer run: `AssertionError: 1112064 != 1110016` at `compat/tests/test_config_repr_vectors.py:703` (F1) |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P1.T2 (`config.blood:368-417`) | `config_repr_tests.blood`; `.conductor/evidence/phase-2-exhaustive-codepoints.json` | covered |
| FR-2 | P1.T1 (`config_unicode.blood`) | `config_repr_tests.blood`; Phase 1 range check | covered |
| FR-3 | P1.T2.3 (`config.blood` `value_repr`/`make_issue`) | `config_repr_tests.blood`; 57 additive vectors | covered |
| FR-4 | P2.T1, P2.T2 | 19 fixtures, 57 goldens; `test_config_repr_vectors.py`; red/green proof | covered |
| FR-5 | P3.T2 | `docs/cli-contract.md:395-407`; `test_discovery_order_vectors.py` (3/3 byte-exact); `discovery_order_tests.blood` | covered |
| FR-6 | P3.T1, P4.T1 | `docs/cli-contract.md`; `conductor/roadmap.md:48-49` | covered |
| FR-7 | P1.T3, P3.T2.2 | `config_repr_tests.blood`; `discovery_order_tests.blood`; `blood test` 402 passed | covered |
| NFR-1 | P1.T1/T2, P3.T2.2 | pure-Blood sources; `blood check`/`blood test` | covered |
| NFR-2 | P4.T3 | `verification/integrated.md` P4.T3 (69 files, zero RM-10 overlaps) | covered |
| NFR-3 | P2.T1/T2, P4.T2 | `compare-native` 98/0, `verify` 482/0, immutable-source diff clean | covered |
| NFR-4 | P1.T3.2, P2.T2, P3.T2.3, P4.T2 | `verification/phase-{1,2,3,4}.md`, `integrated.md` | partial (F1 opt-in suite broken) |
| NFR-5 | P4.T2 | full comparator suite zero mismatches | covered |
| AC-1 | P1.T1/T2, P2.T2.3 | exhaustive CLI check `1,112,064`/0; `test_config_repr_vectors.py --exhaustive` | partial (F1 unittest assertion) |
| AC-2 | P1.T2.3, P2.T1.2 | 57 vectors across `root_show`, `local_show`, `root_validate` | partial (F3 wording; `config validate --json` has no `input_value` by pinned design) |
| AC-3 | P1.T2.2, P1.T3 | `config_repr_tests.blood`; `docs/cli-contract.md:229-241` | partial (F2 wording; NBSP escaped per oracle) |
| AC-4 | P2.T2, P4.T2 | `compare-native` 98 / `[]`; `verify` 482 / `[]` | covered |
| AC-5 | P2.T2.2 | `.conductor/evidence/phase-2-red-proof.json`; 57/57 green | covered |
| AC-6 | P3.T2 | `test_discovery_order_vectors.py` 3/3 byte-exact; `discovery_order_tests.blood` | covered |
| AC-7 | P3.T1, P4.T1 | `docs/cli-contract.md`; `conductor/roadmap.md:48-49` | covered |
| AC-8 | P1-P4 | `verification/integrated.md` (402 Blood tests) | covered |
| AC-9 | P4.T2 | all 9 oracle commands `status: ok`, `mismatches: []` | covered |
| AC-10 | P4.T2 | Godot 4.8 `unittest discover` 172 tests OK (skipped=5) | covered |
| AC-11 | P4.T2/P4.T3 | immutable-source `git diff --exit-code` clean; P4.T3 audit | covered |
| AC-12 | P1-P4 | four phase gates + integrated evidence; review open with F1 | partial |

## Findings

### Critical

- <none>

### High

- **F1 — Failing opt-in exhaustive unittest assertion**
  - **File:** `compat/tests/test_config_repr_vectors.py:699-705`
  - **What:** `test_exhaustive_codepoint_repr_parity` asserts `report["codepoints_checked"] == 1110016`, but `run_exhaustive_codepoint_check` (lines 455-559) iterates `0x110000 - 0x800 = 1,112,064` scalars in 272 chunks. Running `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest compat.tests.test_config_repr_vectors.AdditiveNativeComparatorTests.test_exhaustive_codepoint_repr_parity -v` fails with `AssertionError: 1112064 != 1110016`.
  - **Why:** The AC-1 opt-in exhaustive unittest fails whenever the additive comparator suite is enabled; Phase 2 ran only the `--exhaustive` CLI path and `verification/phase-3.md:26` does not reflect the env var, so the failure was masked.
  - **Fix:** Change line 703 to `1112064` (or `len(_codepoints_excluding_surrogates())`), add `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests` to verification, and correct `verification/phase-2.md:25,35` and `verification/phase-3.md:26`.
  - **Requirement:** AC-1, NFR-4
  - **Test gap:** Run the full `GDTOOLS_NATIVE_COMPARE=1` unittest discovery in Phase R1 and integrated verification.

### Medium

- <none>

### Low

- **F2 — AC-3 spec/implementation inconsistency (U+00A0 NBSP)**
  - **File:** `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/spec.md:64`
  - **What:** AC-3 lists U+00A0 NBSP among printable non-ASCII characters that "remain raw UTF-8", but pinned CPython 3.11 `repr('\xa0')` is `'\\xa0'`; the implementation and `docs/cli-contract.md:229-241` correctly escape it.
  - **Why:** Literal AC-3 wording contradicts FR-1/AC-1 oracle parity and shipped behavior.
  - **Fix:** Amend AC-3 to exclude U+00A0 from the raw-printable list and state it escapes as `\xa0` per pinned `repr()`.
  - **Requirement:** AC-3
  - **Test gap:** none

- **F3 — AC-2 surface wording**
  - **File:** `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/spec.md:63`
  - **What:** AC-2 requires `input_value` in `config validate --json`, but pinned `gd-tools/src/gd_tools/commands/config.py:233-246` and Blood `config.blood:1158-1163` emit only `loc: msg` in `schema_errors` for that surface.
  - **Why:** Spec criterion names a field that neither oracle nor native emits; byte parity is verified by the 19 `root_validate` additive vectors.
  - **Fix:** Amend AC-2 to note `config validate --json` carries no `input_value` field by pinned design and exact parity is proven on `config show --json` and root JSON error envelopes.
  - **Requirement:** AC-2
  - **Test gap:** none

- **F4 — Hardcoded binary-search upper bound**
  - **File:** `blood/packages/gdtools/config_unicode.blood:713-715`
  - **What:** `is_unicode_nonprintable` hardcodes `let hi: u64 = 699` for a 700-row generated table.
  - **Why:** Regenerating the table for a different pinned `unicodedata` version would silently truncate binary search if the row count changes.
  - **Fix:** Derive `hi` from `UNICODE_NONPRINTABLE_RANGES.len() - 1`.
  - **Requirement:** FR-2
  - **Test gap:** none

- **F5 — Self-validating missing golden**
  - **File:** `compat/tests/test_discovery_order_vectors.py:141-160`
  - **What:** `load_or_capture_golden` writes a derived golden when the committed file is absent, before `test_goldens_derive_from_sorted_order_oracle` compares it.
  - **Why:** A deleted or missing additive golden passes the always-on golden test by construction.
  - **Fix:** Assert the committed golden file exists before comparing, and move generation to an explicit `--regenerate` entry point.
  - **Requirement:** AC-6
  - **Test gap:** Check that all three committed goldens in `compat/goldens/discovery_order_additive/` are present.

## Overrides

- <none>

## Plan compliance

All four planned phases have `Result: verified`, `Checkpoint`, and `Evidence`; all 27 planned tasks/subtasks are marked `[x]` and implemented. The final diff stays within the union of phase `Touches` plus the reported `.git` nested-fixture materialization deviation and doc sync. Phase R1 review fixes will be appended for F1–F5.

## Out of scope

Pre-existing Pydantic 50-character `input_value` truncation, non-JSON local `config validate` stdout/stderr differences, and RM-10 coverage work are outside this track and were avoided.

## Debt

- <none>

## Doc sync

`pending` — to be resolved after review fixes and post-review sync.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 1 | 0 | 4 | 0 |
