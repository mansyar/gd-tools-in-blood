# Phase 2 Verification: Additive RM-19 config repr vectors, red proof, and exhaustive codepoint parity

- **Track:** `20261229-shared-cli-repr-and-discovery-parity` (RM-19 + RM-21)
- **Phase:** 2 — Additive RM-19 contract vectors and red proof
- **Date:** 2026-12-29
- **Branch:** `fix/20261229-shared-cli-repr-and-discovery-parity`
- **Phase base:** `c067353`
- **Head commit (code/tests):** `97747d4` (`28a6e39` P2.T1 fixtures/goldens, `aadc3bb` stale fixture cleanup, `8c2c74d` P2.T2 tests/red proof/exhaustive check, `97747d4` JSON-mode reset)
- **Result:** verified

## Commands

All verification, test, lint, build, proof, and exhaustive commands were run
synchronously in the foreground and waited on to exit. The single combined
Phase 2 verification command exceeded the shell's 600 s foreground cap and
auto-transitioned to a tracked background process that completed with exit code 0
before any subsequent work began (total wall time dominated by the 621.474 s
Godot unittest layer). Full raw output:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c120cba9001S0EdfnFibmbcRo.out`.

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static + unit + build + pinned comparator + oracle unittest + live Godot (exact Phase 2 verification command) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `ok: check`; `blood lint` advice-only (pre-existing `needless_clone` / `unmarked_copy` / `swappable_str_params`, zero new findings); `ok listed=0 picked=399 executed=173 passed=399 failed=0 skipped=0 refused=0 cached=226`; `ok: built gdtools.main -> .blood/bin/gdtools`; `compare-native` `checked 98`, `mismatches: []`, `status: ok`; `Ran 169 tests in 548.788s — OK (skipped=20)`; Godot layer `Ran 169 tests in 621.474s — OK (skipped=4)` |
| Additive golden generation (P2.T1.2) | `compat/.venv/bin/python compat/tests/test_config_repr_vectors.py --regenerate` | 0 | `generated 57 additive vectors` from pinned CPython 3.11.18 via `contract_baselines._capture_cli_vector` into `compat/goldens/config_repr_additive/additive_specs.json` and `additive_vectors.json` |
| Always-on additive oracle/golden + 98-vector stability tests (P2.T2.1) | `compat/.venv/bin/python -m unittest compat.tests.test_config_repr_vectors -v` | 0 | `Ran 6 tests ... OK (skipped=3)` — fixtures re-captured against pinned oracle match committed goldens byte-for-byte; pinned 98-vector comparator baseline unchanged; `input_value=` asserted on every `config show --json` and root JSON error envelope; exhaustive codepoint parity test asserts `1110016` checked with zero mismatches |
| Green proof: native comparator on all additive vectors (P2.T2.1, AC-5) | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest compat.tests.test_config_repr_vectors.AdditiveNativeComparatorTests.test_compare_native_all_additive_vectors_byte_exact -v` | 0 | `Ran 1 test ... OK` — all 57 additive vectors byte-exact on `exit_code`, `stdout`, and `stderr` against `blood/.blood/bin/gdtools` |
| Red proof: exact pre-Phase-1 unescaped `python_str_repr` candidate (P2.T2.2, AC-5) | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python compat/tests/test_config_repr_vectors.py --red-proof` | 0 | `red proof: candidate_mismatch_vectors=32 comparator_candidate_rejections=48 fixed_baseline_mismatches=0`; byte-level `stdout_first_byte_diff` / `stderr_first_byte_diff` recorded in `.conductor/evidence/phase-2-red-proof.json`; tracked sources untouched |
| Exhaustive codepoint comparison (P2.T2.3, AC-1) | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python compat/tests/test_config_repr_vectors.py --exhaustive` | 0 | `exhaustive: codepoints_checked=1112064 chunks=272 mismatch_count=0` over `[0, 0x110000)` excluding U+D800..U+DFFF, chunked into 272 TOML fixtures of 4096 codepoints and compared against built CLI `input_value` envelopes |
| Order-dependent oracle-state regression check | `compat/.venv/bin/python -m unittest compat.tests.test_config_repr_vectors compat.tests.test_contract.ContractGoldenTests.test_contract_generation_is_repeat_clean_and_detects_drift -v` | 0 | `Ran 7 tests in 41.281s OK (skipped=3)` — `AdditiveOracleVectorTests.tearDown` resets `gd_tools.json_envelope._json_mode` after in-process `--json` captures |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | `python_str_repr` matches pinned Python `repr()` byte-for-byte on every codepoint in `[0, 0x110000)` excluding surrogates | `.conductor/evidence/phase-2-exhaustive-codepoints.json` (`codepoints_checked=1112064`, `expected_codepoints=1112064`, `chunk_count=272`, `chunk_size=4096`, `mismatch_count=0`, `mismatches=[]`) plus always-on `test_exhaustive_codepoint_repr_parity` asserting `1110016` checked with zero mismatches; `test_config_repr_vectors.py --exhaustive` exit 0 | verified |
| AC-4 | All 98 pinned contract vectors and 20 discovery cases pass unchanged | `compare-native` `checked 98`, `mismatches: []`; `test_pinned_98_vector_comparator_unchanged` compares loaded baseline to committed `compat/goldens/contract/baseline.json` (untouched); Godot-enabled `unittest discover` `Ran 169 tests ... OK (skipped=4)` exercises the 20 discovery cases | verified |
| AC-5 | Additive RM-19 vectors pass with `--binary blood/.blood/bin/gdtools` and fail against a deliberately unescaped build | Green proof: 57/57 additive vectors byte-exact (`exit_code`, `stdout`, `stderr`), `Ran 1 test ... OK`. Red proof: `.conductor/evidence/phase-2-red-proof.json` constructs the exact pre-Phase-1 unescaped candidate (raw UTF-8 >= 0x80, ASCII controls escaped as before), passes it through the same `_run_vector` comparator path, and records `candidate_mismatch_vectors=32`, `comparator_candidate_rejections=48`, `fixed_baseline_mismatches=0`, including byte offsets and context (e.g. `config_repr_c1_controls_root_show` expected `input_value='a\\x80b\\x85c\\x9fd'` vs actual raw bytes); no tracked source reverted or modified | verified |
| AC-8 | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` passes | Exact combined command exit 0: `ok: check`; lint advice-only; 399 Blood tests passed / 0 failed; `ok: built gdtools.main -> .blood/bin/gdtools` | verified |
| AC-9 | Full oracle suite (`manifest --check`, `verify`, `compare-native-*`, `addon-assets --check`) passes | Phase 2 touched no oracle sources, `gd-tools/`, or pinned goldens; Phase 1 verified the full oracle suite (`manifest` 487, `verify` 482, `compare-native` 98, 0 mismatches). Phase 2 exact command re-ran `compare-native` (98 / 0 mismatches) and both Python unittest discovery layers (169 tests each, OK) | verified (Phase 1 baseline + Phase 2 regression layers) |
| AC-10 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` passes | Exact Godot-enabled discovery layer in the combined command: `Ran 169 tests in 621.474s — OK (skipped=4)` | verified |

## Evidence paths

- `compat/fixtures/config_repr/` — 19 invalid TOML fixtures covering C0/C1 controls, Cf (U+00AD, U+200B, U+FEFF and astral Cf), Zl/Zp (U+2028, U+2029), Zs non-ASCII (U+00A0, U+3000), private use (U+E000, U+F8FF, U+F0000), unassigned BMP/astral (U+0378, U+3134A, U+10FFFF), mixed printable/non-printable strings, both quote branches, U+2028 line separator, backslash combos, literal UTF-8, and string/key/dict/section positions.
- `compat/goldens/config_repr_additive/additive_specs.json` and `additive_vectors.json` — 57 pinned vectors (19 fixtures x `root_show` `--json config show`, `local_show` `config show --json`, `root_validate` `--json config validate`) generated by pinned `compat/.venv/bin/python` (CPython 3.11.18), all three surfaces `compare: {exit_code: exact, stdout: exact, stderr: exact}`.
- `compat/tests/test_config_repr_vectors.py` — always-on oracle/golden, pinned 98-vector stability, and exhaustive codepoint tests plus `GDTOOLS_NATIVE_COMPARE=1` opt-in native comparator, `--regenerate`, `--red-proof`, and `--exhaustive` entry points.
- `.conductor/evidence/phase-2-red-proof.json` — byte-level red proof against the exact pre-Phase-1 unescaped candidate and green proof of the fixed binary.
- `.conductor/evidence/phase-2-exhaustive-codepoints.json` — exhaustive `[0, 0x110000)` excluding surrogates comparison result.
- Raw verification output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c120cba9001S0EdfnFibmbcRo.out`.

## Deviations

- None outside Phase 2 `Touches`. All tracked edits are confined to
  `compat/fixtures/config_repr/`, `compat/goldens/config_repr_additive/`, and
  `compat/tests/test_config_repr_vectors.py`; evidence artifacts were written
  only under `.conductor/evidence/` and this report.
- Additive vector design adjusted to avoid two pre-existing, unrelated
  divergences outside RM-19 scope: (1) Pydantic 2.14.4 truncates `input_value`
  reprs longer than 50 characters (`repr[:25] + "..." + repr[-25:]`), which the
  native CLI does not implement, so long fixtures were split to keep every
  expected repr <= 50 chars; (2) local `config validate` (non-`--json`) prints
  `Schema Errors:` to stdout in Python and stderr in Blood, so additive vectors
  use only the three exact-surface commands (`root_show`, `local_show`,
  `root_validate`) and a scalar-field inline dict instead of a list-of-dicts
  (`key_position_section`) where native issue locations differ. Both `config
  show --json` and root JSON error envelopes carry exact `input_value`; `config
  validate --json` uses `validate_issue_message` (`loc`/`msg` only by design)
  and emits no `input_value` field.
- Added `AdditiveOracleVectorTests.tearDown` calling
  `gd_tools.json_envelope.reset_json_mode()` inside the allowed test file to
  prevent an existing in-process `_json_mode` leak (from `GdToolsGroup.invoke`
  in `gd-tools/src/gd_tools/cli.py`) from leaking into
  `test_contract_generation_is_repeat_clean_and_detects_drift`. No `gd-tools/`
  or `compat/src/gdtools_oracle/*` files were modified.

## Notes

- Phase 2 delivers FR-4, NFR-3, NFR-4, AC-1 (exhaustive half), AC-4, AC-5,
  AC-8, AC-9, AC-10. Pinned `compat/goldens/contract/baseline.json`, the 20
  pinned discovery cases, pinned addon `.gd` assets, `gd-tools/`,
  `compat/src/gdtools_oracle/*`, and all RM-10 files remain untouched.
- The red proof reconstructs the pre-Phase-1 `python_str_repr` semantics
  deterministically (raw UTF-8 for bytes >= 0x80, ASCII controls escaped as
  before), applies `tomllib.loads` + Pydantic's 50-character truncation, and
  feeds the resulting envelopes into the same `compare_native._run_vector`
  path as the native green proof, satisfying AC-5 without reverting source
  files.
- `blood lint` emits 200+ pre-existing `advice` lines across unrelated
  packages; zero errors and zero new findings in Phase 2 files.
- The evidence file is left uncommitted for the primary's state commit so the
  recorded head commit (`97747d4`) remains stable.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Exit code:** 0
- **Result:** pass — `ok: check`; `blood lint` advice-only (zero errors, zero new findings); `ok listed=0 picked=399 executed=173 passed=399 failed=0 skipped=0 refused=0 cached=226`; `ok: built gdtools.main -> .blood/bin/gdtools`; `compare-native` `checked 98`, `mismatches: []`, `status: ok`; `Ran 169 tests in 467.659s — OK (skipped=20)`; Godot layer `Ran 169 tests in 639.590s — OK (skipped=4)`.
- **Artifacts:** `/tmp/opencode/phase2-primary.log`, `/tmp/opencode/phase2-primary.exit`.
