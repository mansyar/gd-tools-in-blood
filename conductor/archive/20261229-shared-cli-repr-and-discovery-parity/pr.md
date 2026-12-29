## Summary

This track fixes RM-19 by replacing the byte-based `python_str_repr` with a pure-Blood Unicode-codepoint implementation backed by a generated 700-range table derived from pinned CPython `unicodedata`, achieving byte-exact `repr()` parity for every non-surrogate Unicode scalar (1,112,064 codepoints, zero mismatches). It resolves RM-21 by formally accepting sorted-order traversal as an intentional pure-Blood divergence, documenting both decisions in `docs/cli-contract.md`, retiring both roadmap rows, and adding additive proof vectors for repr and discovery order without touching any pinned oracle contract or RM-10 file.

## Track

- **ID:** `20261229-shared-cli-repr-and-discovery-parity`
- **Type:** `bug`
- **Spec:** [`conductor/archive/20261229-shared-cli-repr-and-discovery-parity/spec.md`](conductor/archive/20261229-shared-cli-repr-and-discovery-parity/spec.md)
- **Plan:** [`conductor/archive/20261229-shared-cli-repr-and-discovery-parity/plan.md`](conductor/archive/20261229-shared-cli-repr-and-discovery-parity/plan.md)
- **Review:** [`conductor/archive/20261229-shared-cli-repr-and-discovery-parity/review.md`](conductor/archive/20261229-shared-cli-repr-and-discovery-parity/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Unicode-aware `python_str_repr` and generated range table | Pure-Blood `.chars()`-based repr with 700 generated non-printable ranges | verified | `c067353` | U+00A0 NBSP escapes as `\xa0` per pinned `repr()`; 2,891-codepoint boundary cross-check |
| 2: Additive RM-19 contract vectors and red proof | 19 fixtures / 57 pinned goldens, red proof, exhaustive scalar parity | verified | `6224939` | 1,112,064 codepoints in 272 chunks, zero mismatches; avoided pre-existing Pydantic truncation and local validate stdout divergences |
| 3: RM-21 decision, docs, additive discovery-order proof | Accept sorted-order divergence, update docs, prove deterministic traversal | verified | `4c8ce3f` | Nested `.git` fixture materialized in isolated copies because Git cannot track nested `.git` directories |
| 4: Roadmap retirement and integrated verification | Retire RM-19/RM-21 and run full integrated chain | verified | `ca415a8` | Roadmap retirement `79b0a96`; all 9 oracle comparators, both unittest layers, immutable-source diff pass; zero RM-10 overlaps |
| R1: Review fixes | Resolve F1–F5 from round-1 `BLOCK` review | verified | `3ab173c` | Fixed opt-in exhaustive unittest assertion, AC-2/AC-3 spec wording, hardcoded binary-search bound, and self-capturing golden loader |

## Requirements

- [x] `FR-1` — Pure-Blood codepoint-aware `python_str_repr` byte-exact for arbitrary valid UTF-8 (test: `blood/packages/gdtools/config_repr_tests.blood`, `.conductor/evidence/phase-2-exhaustive-codepoints.json`)
- [x] `FR-2` — Generated `config_unicode.blood` range table from pinned `unicodedata`, no runtime Python/FFI (test: `blood/packages/gdtools/config_repr_tests.blood`, `blood test`)
- [x] `FR-3` — Corrected repr propagates through `value_repr`/`make_issue` JSON surfaces (test: 57 additive vectors)
- [x] `FR-4` — Additive RM-19 fixtures, goldens, and comparator with red proof (test: `compat/tests/test_config_repr_vectors.py`)
- [x] `FR-5` — Accepted sorted-order discovery divergence with additive vector (test: `compat/tests/test_discovery_order_vectors.py`)
- [x] `FR-6` — `docs/cli-contract.md` and `conductor/roadmap.md` synchronized
- [x] `FR-7` — New Blood unit test files covering repr and sorted discovery (test: `blood test`, 402 passed)
- [x] `NFR-1` — Pure Blood product code, no Python/FFI/subprocess fallback
- [x] `NFR-2` — Strictly disjoint touch boundary, zero RM-10 overlaps
- [x] `NFR-3` — Pinned oracle contract byte-stable (`gd-tools/`, `compat/src/gdtools_oracle/*`, `baseline.json`, 20 discovery cases, 11 addon `.gd` assets untouched)
- [x] `NFR-4` — Phase-gated static, unit, contract, and live Godot 4.8 verification layers
- [x] `NFR-5` — No regressions, deterministic output
- [x] `AC-1` — Byte-exact parity on all 1,112,064 non-surrogate scalars
- [x] `AC-2` — Exact pinned parity on `config show --json`, root JSON errors, and `config validate --json` (`loc: msg` only by pinned design)
- [x] `AC-3` — Printable non-ASCII raw, U+00A0 escaped as `\xa0` per pinned `repr()`
- [x] `AC-4` — 98 pinned contract vectors and 20 discovery cases unchanged
- [x] `AC-5` — Red proof (32 candidate-mismatching vectors, 48 comparator rejections vs 0 fixed-baseline mismatches) and 57/57 green
- [x] `AC-6` — Additive discovery-order vector 3/3 byte-exact with strict committed-golden checks
- [x] `AC-7` — Debt wording replaced and RM-19/RM-21 retired in `conductor/roadmap.md`
- [x] `AC-8` — `blood check && blood lint && blood test && blood build` passes
- [x] `AC-9` — Full oracle comparator suite passes (`status: ok`, `mismatches: []`)
- [x] `AC-10` — Godot 4.8 unittest discovery passes
- [x] `AC-11` — Immutable-source `git diff --exit-code` clean and zero RM-10 files touched
- [x] `AC-12` — All phase gates and `conductor-review` PASS with integrated evidence committed

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| unit/static/build | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | pass | `conductor/archive/20261229-shared-cli-repr-and-discovery-parity/verification/integrated.md` (402 Blood tests) |
| contract (full) | Exact Phase 4 chain: 9 oracle commands, `addon-assets --check`, both unittest layers, immutable-source diff | pass | `verification/integrated.md`, `/tmp/opencode/phase4-primary.log` |
| opt-in additive | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` | pass | `verification/phase-R1.md` (174 tests OK, 0 mismatches), `/tmp/opencode/phaseR1-primary.log` |
| Godot 4.8 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass | `verification/integrated.md` (Ran 172 — OK, skipped=5) |

## Review

- **Verdict:** `PASS`
- **Rounds:** 2
- **Fixed:** 5 findings (F1 High, F2–F5 Low)
- **Accepted/deferred:** 0 (see `review.md`)

## Deviations and risks

- Additive repr vectors use `root_show`, `local_show`, and `root_validate` surfaces with <=50-char repr fixtures to avoid pre-existing Pydantic `input_value` truncation and non-JSON local `config validate` stderr differences outside RM-19 scope; `AdditiveOracleVectorTests.tearDown` resets `_json_mode` to avoid leaking into `test_contract.py`.
- Git cannot track a nested `.git` directory, so `materialize_fixture` creates `.git/ignored_vcs.gd` in isolated copies for portable hidden-exclusion coverage (documented in `compat/fixtures/discovery_order/README.md`).
- Pinned CPython `repr()` escapes U+00A0 NBSP as `\xa0` despite the spec's initial parenthetical; oracle parity governs and AC-3 was corrected in Phase R1.

## Follow-ups

- none

## Rollback

```bash
# Merge commit
git revert --no-edit -m 1 <merge-commit>
```

No migrations, feature flags, or data changes; rollback is a plain source revert.
