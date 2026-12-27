# Phase 1 Verification — Additive regression vectors and red proof

- Track: `20261227-doctor-gut-fidelity-and-doc-sync`
- Phase: 1
- Date: 2026-12-27
- Branch: `fix/20261227-doctor-gut-fidelity-and-doc-sync`
- Base commit: `0e3187e`
- Head commit: `b6a59ca` (code); evidence commit follows
- Result: **verified** (Phase 1 red proof: 37-vector comparator green; additive comparator red on 4 new F11/F12 vectors only)

## Summary

Six additive lifecycle fixtures and six exact oracle vectors were added under
`compat/fixtures/lifecycle/additive/` without modifying any existing fixture,
golden, vector, oracle module, or product code. The committed 37-vector
`compat/goldens/lifecycle/baseline.json` (sha256
`d7d23e2975d3763bb282d9496dbdad7f49c3f6047a5111437a5ecaef9df47e45`) is
byte-identical to base; `compare-native-lifecycle` checks 37 vectors with 0
mismatches. The additive comparator checks 6 new vectors against
`blood/.blood/bin/gdtools` and records 4 `stdout` mismatches on the `Legacy GUT`
check — exactly the F11 whitespace/multiline and F12 directory-kind defects —
with zero mismatches outside the new vectors. No product code was changed before
the red proof was captured.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Contract (exact brief verification) | `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests -k doctor_legacy_gut` | 0 | `manifest ok` (487 corpus files); `verify ok` (482 goldens, 0 mismatches); `compare-native-lifecycle ok` (37 vectors, 0 mismatches, profile `native`); 4 additive unittest cases OK, red proof written. |
| Contract (full compat suite) | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 151 tests ... OK (skipped=16)`. |
| Immutability | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/lifecycle && git status --short` | 0 | No changes to pinned oracle, upstream snapshot, or 37-vector lifecycle golden. |
| Existing-path stability | `git diff --exit-code HEAD -- compat/goldens/lifecycle compat/fixtures/lifecycle` | 0 | No pre-existing lifecycle fixtures or goldens altered. |

## Additive vectors and oracle expectations

All six vectors use `argv: ["--json", "doctor"]`, `cwd: "."`,
`compare: {"stdout": "exact", "stderr": "ignore"}`, `expectation: "doctor-json"`,
and were captured from `compat/.venv/bin/python -m gd_tools --json doctor`.

| Vector ID | Finding | Fixture | Expected `Legacy GUT` message |
| --- | --- | --- | --- |
| `doctor_legacy_gut_whitespace` | F11 | `doctor_gut_whitespace` | `...: addons/gut (GUT addon); .gutconfig.json; GutTest suites: tests/unit/a_multi_space_test.gd, tests/unit/b_leading_tab_test.gd, tests/unit/c_crlf_test.gd, tests/unit/d_multiline_test.gd` |
| `doctor_legacy_gut_plain_file` | F12 | `doctor_gut_plain_file` | `...: .gutconfig.json; GutTest suites: tests/unit/a_test.gd` |
| `doctor_legacy_gut_plain_file_no_config` | F12 | `doctor_gut_plain_file_no_config` | `...: GutTest suites: tests/unit/a_test.gd` |
| `doctor_legacy_gut_missing_dir` | F12 | `doctor_gut_missing_dir` | `No legacy GUT artifacts found` |
| `doctor_legacy_gut_config_no_suites` | F12 | `doctor_gut_config_no_suites` | `...: .gutconfig.json` |
| `doctor_legacy_gut_suites_many` | F11 | `doctor_gut_suites_many` | `...: addons/gut (GUT addon); .gutconfig.json; GutTest suites: tests/unit/a_multi_space_test.gd, tests/unit/b_tab_comment_test.gd, tests/unit/c_crlf_test.gd, tests/unit/d_multiline_test.gd, tests/unit/e_leading_space_test.gd (+2 more)` |

`...` denotes the fixed prefix
`Legacy GUT artifacts found (unused since the v0.6.0 bridge removal):`.
The whitespace fixture covers `extends   GutTest`, `\textends\tGutTest # comment`,
CRLF `extends GutTest\r\n`, multiline `extends\n\tGutTest`, and negative controls
`extends GutTestHelper` and `extendsGutTest`. The suites-many fixture has seven
F11 suites plus negative controls to pin sorted listing and the `(+2 more)` cap.

## Exact red-proof mismatch list

Source: `.conductor/evidence/doctor-legacy-gut-proof.json` (written by
`test_doctor_legacy_gut_native_red_proof`; `status: "mismatch"`, `checked: 6`,
`expect_native_mismatches: true`). Every mismatch is on `surface: "stdout"` and
is confined to the `Legacy GUT` check message; all other checks, exit codes, and
fields match.

1. `doctor_legacy_gut_plain_file` (F12, `stdout`) — native actual:
   `...: addons/gut (GUT addon); .gutconfig.json`; oracle expected:
   `...: .gutconfig.json; GutTest suites: tests/unit/a_test.gd`. A regular file
   at `addons/gut` is mislabeled `addons/gut (GUT addon)`.
2. `doctor_legacy_gut_plain_file_no_config` (F12, `stdout`) — native actual:
   `...: addons/gut (GUT addon)`; oracle expected:
   `...: GutTest suites: tests/unit/a_test.gd`. Same directory-kind defect.
3. `doctor_legacy_gut_suites_many` (F11, `stdout`) — native actual:
   `...: addons/gut (GUT addon); .gutconfig.json; GutTest suites: tests/unit/c_crlf_test.gd, tests/unit/e_leading_space_test.gd, tests/unit/f_eof_test.gd, tests/unit/g_plain_test.gd`;
   oracle expected:
   `...: addons/gut (GUT addon); .gutconfig.json; GutTest suites: tests/unit/a_multi_space_test.gd, tests/unit/b_tab_comment_test.gd, tests/unit/c_crlf_test.gd, tests/unit/d_multiline_test.gd, tests/unit/e_leading_space_test.gd (+2 more)`.
   Missing multi-space, tab, and multiline suites; incorrect tail instead of
   `(+2 more)`.
4. `doctor_legacy_gut_whitespace` (F11, `stdout`) — native actual:
   `...: addons/gut (GUT addon); .gutconfig.json; GutTest suites: tests/unit/c_crlf_test.gd`;
   oracle expected:
   `...: addons/gut (GUT addon); .gutconfig.json; GutTest suites: tests/unit/a_multi_space_test.gd, tests/unit/b_leading_tab_test.gd, tests/unit/c_crlf_test.gd, tests/unit/d_multiline_test.gd`.

Green additive vectors (no mismatch): `doctor_legacy_gut_missing_dir`,
`doctor_legacy_gut_config_no_suites`.

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | `doctor_has_gut_extends` becomes oracle-equivalent for F11 whitespace and multiline edges | Red proof mismatches 1–3 pin exact oracle suite sets including `a_multi_space_test.gd`, `b_leading_tab_test.gd`, `b_tab_comment_test.gd`, `d_multiline_test.gd`, and `(+2 more)` cap; oracle captures asserted by `test_doctor_legacy_gut_vectors_match_pinned_oracle` | verified (red proof) |
| AC-2 | `doctor_legacy_gut_check` becomes oracle-equivalent for F12 regular-file/missing `addons/gut` edges | Red proof mismatches 1–2 pin `is_dir()` behavior; `doctor_legacy_gut_missing_dir` and `doctor_legacy_gut_config_no_suites` green | verified (red proof) |
| AC-3 | Existing 37 lifecycle vectors and goldens stay byte-identical | `verify` 0 mismatches; `compare-native-lifecycle` 37 checked / 0 mismatches; baseline sha256 `d7d23e29...` asserted by `test_doctor_legacy_gut_baseline_is_byte_stable`; `git diff --exit-code` clean | verified |
| AC-4 | Red comparator proof recorded before any product-code fix | `.conductor/evidence/doctor-legacy-gut-proof.json` committed-state red proof with 4 mismatches; `blood/packages/gdtools/doctor.blood` untouched | verified |

## Evidence paths

- `compat/fixtures/lifecycle/additive/doctor_gut_whitespace.json`
- `compat/fixtures/lifecycle/additive/doctor_gut_plain_file.json`
- `compat/fixtures/lifecycle/additive/doctor_gut_plain_file_no_config.json`
- `compat/fixtures/lifecycle/additive/doctor_gut_missing_dir.json`
- `compat/fixtures/lifecycle/additive/doctor_gut_config_no_suites.json`
- `compat/fixtures/lifecycle/additive/doctor_gut_suites_many.json`
- `compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json`
- `compat/tests/test_doctor_legacy_gut_vectors.py`
- `.conductor/evidence/doctor-legacy-gut-proof.json`
- `conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/phase-1.md`

## Deviations

- `compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json` (and the
  six additive fixtures) live in the `additive/` subdirectory instead of the
  brief's suggested root path `compat/fixtures/lifecycle/doctor_legacy_gut_vectors.json`.
  `gdtools_oracle.lifecycle_baselines.load_lifecycle_fixtures` globs every
  `*.json` directly under `compat/fixtures/lifecycle/` and embeds them in
  `compat/goldens/lifecycle/baseline.json`; a root-level vector document would
  alter the 37-vector baseline and make `verify` fail with `golden_altered`.
  Keeping all additive JSON in `additive/` satisfies the byte-stability
  requirement while staying inside Touches.

## Notes

Follows the primary's option (a) parser-track precedent: the pinned oracle and
37-vector baseline remain immutable (NFR-2, AC-8); `compare-native-lifecycle`
stays green, and the additive comparator `-k doctor_legacy_gut` supplies the
red proof. The vector document carries `expect_native_mismatches: true`; Phase 2
must flip it to `false` after fixing `doctor_has_gut_extends` and
`doctor_legacy_gut_check`. `.conductor/evidence/doctor-legacy-gut-proof.json` is
gitignored and regenerated by the additive red-proof test.

## Primary verification

- Command: `compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests -k doctor_legacy_gut` (2026-12-27, exit 0).
- Output: `manifest ok` (487 files); `verify ok` (482 goldens, 0 mismatches); `compare-native-lifecycle ok` (37 vectors, 0 mismatches); additive comparator `Ran 4 tests ... OK` with red proof of 4 F11/F12 mismatches recorded.
- AC check: AC-1, AC-2, AC-3, AC-4 all evidenced; tree clean outside conductor state; touch boundary clean (`outside_touches: []`).
- Verdict: verified.
