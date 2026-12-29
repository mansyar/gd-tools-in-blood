# Specification: Shared-CLI repr escaping and discovery order parity (RM-19 + RM-21)

## Overview

Retire two Medium shared-CLI debt items from `conductor/roadmap.md` in one small, strictly disjoint track: RM-19 fixes Python-style `repr()` escaping of non-printable Unicode in configuration validation errors, and RM-21 resolves the discovery traversal-order divergence by formally accepting deterministic sorted-order traversal as an intentional pure-Blood divergence with additive proof.

The track runs in parallel with the in-flight RM-10 coverage track (`20261229-native-coverage-planner-and-reporters`) without editing any file in RM-10's touch boundary.

## Problem / Motivation

- `blood/packages/gdtools/config.blood` implements `python_str_repr` for Pydantic v2 `input_value` parity, but it only escapes ASCII control bytes (`b < 32`, `b == 127`) and passes every non-ASCII UTF-8 byte through unchanged. Pinned Python `repr()` also escapes non-printable Unicode (C1 controls, format characters, surrogates, private use, unassigned, line/paragraph separators) as `\xNN`, `\uNNNN`, or `\UNNNNNNNN`. Invalid config values containing those characters therefore produce non-byte-exact `input_value` strings in `config show --json`, `config validate --json`, and root config error envelopes (RM-19, review finding from `20261223-shared-cli-contract`).
- `docs/cli-contract.md` records that Blood discovery uses `std.sys.Fs.list` (name-sorted on Linux), while unmodified Python uses raw `os.walk`/`os.scandir` order. The oracle baseline already normalizes directory and file entries to sorted order, so all 20 pinned discovery cases match; the residual raw-order difference is tracked as unresolved Medium debt RM-21. Deciding it explicitly prevents recurring review flags and documents the deliberate determinism/portability trade-off.

## Goals & Success Metrics

- Byte-exact `input_value` parity with pinned Python `repr()` for all Unicode codepoints, including non-printable categories, in every config validation envelope.
- RM-21 formally resolved: sorted-order traversal documented as an intentional divergence, backed by an additive deterministic discovery-order vector; RM-19 and RM-21 retired from the roadmap.
- Zero edits to any file touched by in-flight RM-10, and zero changes to pinned baselines or upstream oracle sources.

## Scope

### In scope

- RM-19: pure-Blood Unicode-aware `python_str_repr` in `config.blood`, backed by a generated non-printable Unicode range table, covering quote selection and `\xNN` / `\uNNNN` / `\UNNNNNNNN` escaping of all non-printable categories (`Cc`, `Cf`, `Cs`, `Co`, `Cn`, `Zl`, `Zp`) while leaving printable non-ASCII raw.
- RM-19: additive contract vectors proving byte-exact `input_value` for non-printable Unicode in invalid config values, plus Blood unit tests.
- RM-21: documented decision accepting sorted-order traversal as intentional, plus an additive discovery-order vector and Blood unit tests.
- Documentation sync in `docs/cli-contract.md` and roadmap retirement of RM-19 and RM-21.

### Out of scope

- All RM-10 coverage files and plans (`config_schema.blood`, `config_tests.blood`, `test_*.blood`, `coverage_*.blood`, `cli.blood`, `clean.blood`, `cli_tests.blood`, `compat/fixtures/coverage/`, `compat/goldens/coverage*/`, `docs/native-coverage.md`).
- RM-20 (Click `--` group reparse), F8 root `--help` omissions, RM-11 watch/check, RM-13 release sweep, RM-14..RM-18, RM-28/RM-29 (complete).
- Edits to `gd-tools/`, `compat/src/gdtools_oracle/*`, pinned `compat/goldens/contract/baseline.json`, 20 pinned discovery cases, or pinned addon `.gd` assets.
- Implementing raw `os.walk`/`os.scandir` enumeration order in Blood.

## Bug Details (RM-19)

- **Location:** `blood/packages/gdtools/config.blood`, `python_str_repr(value: str) -> str`, used by `push_value_repr` / `value_repr` / `make_issue` for `input_repr` in validation issues.
- **Observed:** multibyte non-printable characters (for example U+0085 NEXT LINE, U+200B ZERO WIDTH SPACE, U+2028 LINE SEPARATOR, U+FEFF BOM, U+E000 private use, U+10FFFF unassigned, and astral format characters) are emitted verbatim in `input_value`.
- **Expected:** pinned Python `repr()` escaping with lowercase hex: `\xNN` for codepoints `< 0x100`, `\uNNNN` for `< 0x10000`, `\UNNNNNNNN` otherwise; printable characters (letters, marks, numbers, punctuation, symbols, and U+0020 space) remain raw UTF-8. Quote selection remains `'` unless the value contains `'` and does not contain `"`, in which case `"`.

## Functional Requirements

- **FR-1:** Implement a pure-Blood, Unicode-codepoint-aware `python_str_repr` in `config.blood` that iterates `.chars()` (`u32` codepoints) and emits byte-exact pinned-Python `repr()` for arbitrary valid UTF-8 strings: quote selection, `\\`, chosen quote, `\t`, `\n`, `\r`, `\xNN` for other `Cc` controls, and `\xNN` / `\uNNNN` / `\UNNNNNNNN` for all other non-printable codepoints (`Cc`, `Cf`, `Cs`, `Co`, `Cn`, `Zl`, `Zp`).
- **FR-2:** Generate or encode the non-printable Unicode range table from the pinned oracle Python's `unicodedata` printability rules into a dedicated pure-Blood module (`config_unicode.blood`), so repr escaping does not depend on host locale, runtime Python, or FFI.
- **FR-3:** Ensure `value_repr` / `make_issue` propagate the corrected repr through `config show --json`, `config validate --json`, and root JSON config error envelopes without altering field order, error kinds, messages, `input_type`, or `valid_keys`.
- **FR-4:** Add additive RM-19 contract vectors under new paths (`compat/fixtures/config_repr/`, `compat/goldens/config_repr_additive/`, `compat/tests/test_config_repr_vectors.py`) covering C0/C1 controls, format characters, Zl/Zp, private use, unassigned BMP and astral codepoints, mixed printable/non-printable strings, and both quote branches, with no edits to pinned `compat/goldens/contract/baseline.json` or `compat/src/gdtools_oracle/*`.
- **FR-5:** Formally accept deterministic per-directory sorted-order traversal as the intended pure-Blood discovery behaviour (RM-21) and add an additive discovery-order vector under `compat/fixtures/discovery_order/`, `compat/goldens/discovery_order_additive/`, and `compat/tests/test_discovery_order_vectors.py` proving sorted order matches the pinned oracle's normalized baseline for mixed-case names, nested directories, and hidden/ignored entries.
- **FR-6:** Sync `docs/cli-contract.md`: update the `input_value` repr note with Unicode-category escaping, replace all "tracked as Medium debt (RM-21)" / "may still differ" wording with the accepted intentional-divergence decision, and retire RM-19 and RM-21 in `conductor/roadmap.md`.
- **FR-7:** Add Blood unit tests in new files `config_repr_tests.blood` and `discovery_order_tests.blood` covering RM-19 repr edge cases and RM-21 sorted traversal, without modifying `config_tests.blood` or `discovery_tests.blood`.

## Non-Functional Requirements

- **NFR-1 (Pure Blood):** Product code remains pure Blood using only existing workspace capabilities; no Python, FFI, or subprocess fallback for repr or discovery.
- **NFR-2 (Strictly disjoint touch boundary):** Only `blood/packages/gdtools/config.blood`, new `config_unicode.blood`, new `config_repr_tests.blood` / `discovery_order_tests.blood`, new additive `compat/fixtures/*`, `compat/goldens/*_additive/`, `compat/tests/test_config_repr_vectors.py` / `test_discovery_order_vectors.py`, `docs/cli-contract.md` (repr and divergence sections only), `conductor/roadmap.md`, and this track's `verification/` may be edited. No edits to any RM-10 file listed in Out of scope.
- **NFR-3 (Oracle contract):** All 98 pinned contract CLI vectors, 20 pinned discovery cases, and all other comparator goldens stay byte-stable; `gd-tools/`, `compat/src/gdtools_oracle/*`, and pinned addon `.gd` assets are untouched. Additive vectors follow the existing `GDTOOLS_NATIVE_COMPARE=1` opt-in additive pattern.
- **NFR-4 (Verification layers):** Phase-gated static (`blood check && blood lint`), unit (`blood test && blood build gdtools.main -o .blood/bin/gdtools`), contract (full oracle comparator suite and additive vectors), and live Godot 4.8 unittest discovery.
- **NFR-5 (No regressions & determinism):** No numeric performance target; correctness parity and deterministic output are the gates.

## Acceptance Criteria

- **AC-1:** `python_str_repr` matches pinned Python `repr()` byte-for-byte on every codepoint in `[0, 0x110000)` excluding surrogates, verified by a deterministic generator/exhaustive additive check against `compat/.venv/bin/python`.
- **AC-2:** Invalid config values containing U+0085, U+200B, U+2028, U+FEFF, U+E000, and astral non-printable codepoints produce exact pinned-Python `input_value` in `config show --json` and root JSON error envelopes; `config validate --json` emits only `loc: msg` in `schema_errors` by pinned design (no `input_value` field) and is verified for exact byte parity on the same additive vectors.
- **AC-3:** Printable non-ASCII strings (including accented letters, CJK, and emoji) remain raw UTF-8 in `input_value`, with quote selection unchanged; U+00A0 NBSP is non-printable under pinned Python `str.isprintable()` and escapes as `\xa0` per pinned `repr()`.
- **AC-4:** All 98 pinned contract vectors and 20 discovery cases pass unchanged.
- **AC-5:** Additive RM-19 vectors pass with `--binary blood/.blood/bin/gdtools` and fail against a deliberately unescaped build (red proof recorded in `verification/`).
- **AC-6:** Additive RM-21 discovery-order vector passes against sorted deterministic output and does not require raw `os.walk` order.
- **AC-7:** `docs/cli-contract.md` no longer labels RM-19 or RM-21 as open debt, and `conductor/roadmap.md` retires both rows.
- **AC-8:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` passes.
- **AC-9:** Full oracle suite (`manifest --check`, `verify`, `compare-native-parser`, `compare-native-linter`, `compare-native-formatter`, `compare-native`, `compare-native-test-runner`, `compare-native-lifecycle`, `addon-assets --check`) passes.
- **AC-10:** `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` passes.
- **AC-11:** `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` passes and no RM-10 file appears in this track's diff.
- **AC-12:** `conductor-implement` phase gates and `conductor-review` PASS (or documented overrides) complete the track with integrated evidence committed.

## Edge Cases

- Empty string, single quote only, double quote only, both quotes, backslash before chosen quote, embedded `\t` / `\n` / `\r` controls.
- C0 controls (`0x00`..`0x1F`), DEL (`0x7F`), C1 controls (`0x80`..`0x9F`), zero-width format characters, BOM, Zl/Zp, private use, unassigned BMP and astral, U+10FFFF.
- Invalid UTF-8 input must never reach `python_str_repr` (TOML parse rejects it first); all valid UTF-8 codepoints must be handled without panics or byte-boundary slicing.
- Discovery with mixed-case names, nested directories, symlinked directories (not followed), hidden directories, and `.gdignore` / `.gitignore` exclusions.

## Dependencies

- `20261223-shared-cli-contract` (complete, PR merged): shared config model, error envelope, and discovery baseline.
- Independent of, and strictly disjoint from, in-flight `20261229-native-coverage-planner-and-reporters` (RM-10).

## Open Questions & Assumptions

- **A-1:** The pinned oracle Python version in `compat/.venv` defines `unicodedata` printability; the generated range table targets that exact version so exhaustive parity is achievable without host-Python dependence.
- **A-2:** RM-21's decision accepts deterministic sorted-order traversal as intentional and closes the debt by documentation plus additive proof, rather than simulating platform-dependent `os.walk` order.
- **A-3:** No numeric performance target; correctness parity and deterministic output are the gates per `conductor/product.md`.

## References

- `conductor/roadmap.md` (RM-19, RM-21)
- `docs/cli-contract.md` (`input_value` repr note, traversal-order note, intentional divergences)
- `blood/packages/gdtools/config.blood` (`python_str_repr`, `push_value_repr`, `value_repr`, `make_issue`)
- `blood/packages/gdtools/discovery.blood` (`fs_list_entries`, `walk_discovery_with`)
- `compat/goldens/contract/baseline.json`, `compat/src/gdtools_oracle/`, `compat/tests/test_contract.py`
- `/tmp/opencode/rm10-plan.md` (RM-10 touch boundary to avoid)
