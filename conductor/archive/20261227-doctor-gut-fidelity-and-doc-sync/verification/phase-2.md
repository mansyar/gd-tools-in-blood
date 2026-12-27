# Phase 2 Verification — Doctor legacy-GUT fidelity fixes

- Track: `20261227-doctor-gut-fidelity-and-doc-sync`
- Phase: 2 — Doctor legacy-GUT fidelity fixes
- Date: 2026-12-27
- Branch: `fix/20261227-doctor-gut-fidelity-and-doc-sync`
- Phase base: `be97e0c`
- Head commit: `07286c8` (code, unit tests, and green toggle); evidence commit follows
- Result: **verified**

## Summary

Fixed the two deferred doctor findings against the pinned Python oracle
(`gd-tools/src/gd_tools/doctor.py:check_legacy_gut`) with no changes to other
doctor checks, `.gutconfig.json` handling, the five-suite cap, sorted listing,
message strings, `fix_hint`, severity, or `doctor --fix`.

- **F11 — `doctor_has_gut_extends`**: replaced the single-space/tab line check
  with a pure byte-level matcher for Python's multiline
  `^\s*extends\s+GutTest(?:\s|$)` over line-anchor positions (text start and
  after each `\n`). Helpers `doctor_gut_space_len`, `doctor_has_prefix_at`, and
  `doctor_match_gut_extends_at` skip arbitrary whitespace (ASCII space/tab/LF/
  CR/VT/FF plus Unicode whitespace via `std.text.decode_char` and
  `std.text.is_whitespace`), require `extends` + one or more whitespace +
  `GutTest` + whitespace or end-of-text. Negative controls `extendsGutTest`,
  `extends GutTestHelper`, and mid-line occurrences remain non-matches.
- **F12 — `doctor_legacy_gut_check`**: replaced `doctor_file_exists` for
  `addons/gut` with `doctor_is_dir`, which calls `std.sys.Fs.list(path.clone())?`
  inside `try { ... } catch { std.sys.IoError { .. } => return false }` (Ok ⇒
  directory, Err ⇒ plain file or missing path), matching Python `Path.is_dir()`.
- Added three direct Blood unit tests covering F11 whitespace/CRLF/tab/multiline
  edges and F12 plain-file/missing/directory behavior with exact message,
  `fix_hint`, severity, sorting and `(+N more)` cap assertions.
- Flipped only `expect_native_mismatches: true` → `false` in
  `compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json` after the
  37-vector green comparator passed; all vector expectations and fixture
  contents remain byte-identical to Phase 1.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood static | `blood check` | 0 | `ok: check` |
| Blood lint | `blood lint` | 0 | Pre-existing `advice lint` notes only; zero `warning`/`error` lints (an initial `warning lint[needless_clone]` in a new test was removed). |
| Blood unit | `blood test` | 0 | `ok listed=0 picked=337 executed=337 passed=337 failed=0 skipped=0 refused=0` |
| Blood build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Lifecycle comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 37`, `mismatches: []`, `profile: native` |
| Additive comparator | `compat/.venv/bin/python -m unittest discover -s compat/tests -k doctor_legacy_gut` | 0 | `Ran 4 tests ... OK`; `expect_native_mismatches: false` with 0 additive mismatches. |
| Exact brief verification | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests -k doctor_legacy_gut` | 0 | All checks green; `blood test` `executed=142 passed=337 failed=0 cached=195`; comparator 37/37 with 0 mismatches; 4 additive tests OK. |
| Pre-flip diagnostic | `compat/.venv/bin/python -m unittest discover -s compat/tests -k doctor_legacy_gut` (before toggle) | 1 | `AssertionError: 0 not greater than 0` in `test_doctor_legacy_gut_native_red_proof`, confirming all 4 Phase 1 red mismatches were eliminated before flipping the expectation. |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | `extends   GutTest` produces the same `Legacy GUT` message as the pinned oracle (red before fix, green after) | Phase 1 red proof mismatch 1–3 (`verification/phase-1.md`); additive `doctor_legacy_gut_whitespace` and `doctor_legacy_gut_suites_many` now green (0 additive mismatches); direct unit case `doctor has gut extends matches arbitrary whitespace at line anchors` | verified |
| AC-2 | Plain file at `addons/gut` produces no `(GUT addon)` label | Additive `doctor_legacy_gut_plain_file` and `doctor_legacy_gut_plain_file_no_config` green; direct unit case `doctor legacy GUT check requires addons/gut to be a directory` asserts exact messages for plain file, missing path, and real directory | verified |
| AC-3 | Extra whitespace/tabs, leading whitespace, CRLF, multiline suites match oracle; missing `addons/gut` and `.gutconfig.json` unchanged | Additive `doctor_legacy_gut_whitespace`, `doctor_legacy_gut_suites_many`, `doctor_legacy_gut_missing_dir`, `doctor_legacy_gut_config_no_suites` green; Blood unit tests assert CRLF, tab, multiline, EOF, negative controls, `fix_hint`, severity, sorted listing and `(+1 more)` cap | verified |
| AC-4 | All 37 pre-existing lifecycle vectors and goldens byte-identical; comparator zero mismatches | `compare-native-lifecycle` `checked: 37`, `mismatches: []`; no edits to `compat/goldens/lifecycle/` or pre-existing fixtures | verified |
| AC-5 | `blood check`, `blood lint`, `blood test` pass; direct unit cases for both functions pass | Exact brief verification exit 0; 337 Blood tests passed; three new tests in `blood/packages/gdtools/doctor_tests.blood` cover `doctor_has_gut_extends` and `doctor_legacy_gut_check` directly | verified |

## Evidence paths

- `blood/packages/gdtools/doctor.blood`
- `blood/packages/gdtools/doctor_tests.blood`
- `compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json`
- `conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/phase-1.md`
- `.conductor/evidence/doctor-legacy-gut-proof.json` (regenerated by the additive unittest with `mismatches: []`)
- `conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/phase-2.md`

## Deviations

- None. All edits stayed within Phase 2 Touches: `blood/packages/gdtools/doctor.blood`,
  `blood/packages/gdtools/doctor_tests.blood`, the single-field
  `expect_native_mismatches` toggle in
  `compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json`, and this
  evidence file.

## Notes

- `blood/packages/gdtools/doctor.blood` and `blood/packages/gdtools/doctor_tests.blood`
  were committed as `72a9469`; tests plus the green toggle were committed as
  `07286c8`.
- `conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/plan.md` shows as
  modified in `git status` by the primary agent; it was not touched by this phase.
- Phase 3 (live doc sync, full CI comparators, roadmap retirement) belongs to the primary.

## Primary verification

- Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests -k doctor_legacy_gut` (2026-12-27, exit 0).
- Output: `ok: check`; `blood lint` exit 0 (advice-only); `ok listed=0 picked=337 executed=142 passed=337 failed=0 skipped=0 refused=0 cached=195`; `ok: built gdtools.main -> .blood/bin/gdtools`; compare-native-lifecycle `checked: 37`, `mismatches: []`; `Ran 4 tests ... OK`.
- AC check: AC-1, AC-2, AC-3, AC-4, AC-5 all evidenced; touch boundary clean.
- Verdict: verified.

- Primary independent re-run (2026-12-27, exit 0): exact verification command executed by the primary after subagent completion; `ok: check`; `blood lint` advice-only (0 warnings/errors); `ok listed=0 picked=337 executed=142 passed=337 failed=0 skipped=0 refused=0 cached=195`; `ok: built gdtools.main -> .blood/bin/gdtools`; `compare-native-lifecycle` `checked: 37`, `mismatches: []`, `status: ok`; `Ran 4 tests ... OK`. Guard reported `state_violations: []`, `secret_violations: []`, `outside_touches: []`, `can_squash: true`; AC-1 through AC-5 verified.
