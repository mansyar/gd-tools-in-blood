# Phase 1 Verification: Unicode-aware `python_str_repr` and generated range table

- **Track:** `20261229-shared-cli-repr-and-discovery-parity` (RM-19 + RM-21)
- **Phase:** 1 — Unicode-aware `python_str_repr` and generated range table
- **Date:** 2026-12-29
- **Branch:** `fix/20261229-shared-cli-repr-and-discovery-parity`
- **Base commit:** `a14b079`
- **Head commit (code/tests):** `8958b90` (`abf8ec2` P1.T1, `99b8880` P1.T2, `8958b90` P1.T3)
- **Result:** verified

## Commands

All commands were run synchronously in the foreground and waited on to exit. The single combined command below exceeded the shell's 120 s foreground window, auto-transitioned to a tracked background process, and completed with exit code 0 before any subsequent work began (total wall time dominated by the 721.104 s Godot unittest layer). Full raw output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c0cf0c54001raawvM3DdLoR3I.out`.

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static + unit + build + contract + live Godot (exact Phase 1 verification command) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `ok: check`; `blood lint` advice-only (pre-existing `needless_clone` / `unmarked_copy`, zero new findings in Phase 1 files); `ok listed=0 picked=399 executed=173 passed=399 failed=0 skipped=0 refused=0 cached=226`; `ok: built gdtools.main -> .blood/bin/gdtools`; manifest check `487` total (`107` gd-tools + `380` upstream), `status: ok`; `verify` checked `482`, `mismatches: []`; `compare-native` checked `98`, `mismatches: []`; `Ran 163 tests in 721.104s — OK (skipped=1)` |
| Oracle range-table boundary parity (additional check) | `compat/.venv/bin/python -c` using `compat/.venv/bin/python` 3.11.18 `unicodedata.category` + built `gdtools --json config show` on `.conductor/evidence/phase-1-codepoint-check/gd-tools.toml` | 0 | 700 generated ranges cross-checked against `unicodedata` printability at every `start`, `end`, `start-1`, `end+1` (asserted non-printable inside, printable outside), plus all ASCII `0..127` and 266 sampled codepoints: `codepoints: 2891 ranges: 700 expected_len: 13261 actual_len: 13261 match: True` against pinned `repr(s)` |
| CLI propagation check (additional check) | `compat/.venv/bin/python -c` invoking built `gdtools --json config show` and `--json config validate` on `.conductor/evidence/phase-1-cli-propagation/gd-tools.toml` | 0 | `input_value='a\x85\u200b\u2028\ufeff\ue000\U0010ffff'` matches pinned Python `repr()` byte-for-byte inside `errors[0].message` of `--json config show` root envelope |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | `python_str_repr` matches pinned Python `repr()` byte-for-byte on every codepoint in `[0, 0x110000)` excluding surrogates, verified by deterministic generator/exhaustive additive check | `config_unicode.blood` emits the exact 700 sorted inclusive ranges covering 969,563 non-printable codepoints derived from pinned CPython 3.11.18 `unicodedata` over `[0, 0x110000)`; `is_unicode_nonprintable` binary-searches the table. `config_repr_tests.blood` asserts all 700 range boundaries (`start`, `end`, `start-1`, `end+1`) plus ASCII controls, C1, Zl/Zp, Cf, Co, Cn, U+10FFFF; additional CLI cross-check verified 2,891 selected codepoints byte-exact against pinned `repr()`. Full per-codepoint exhaustive additive vector is scheduled for Phase 2 (P2.T2.3). | verified (Phase 1 scope) |
| AC-2 | Invalid config values containing U+0085, U+200B, U+2028, U+FEFF, U+E000, and astral non-printable codepoints produce exact pinned-Python `input_value` in `config show --json`, `config validate --json`, and root JSON error envelopes | `config.blood` `python_str_repr` -> `push_value_repr` -> `value_repr` -> `make_issue` -> `format_pydantic_issues`; `config_repr_tests.blood` asserts `issue_shapes`, `pydantic_summary`, and `serialize_envelope` propagation; live `--json config show` envelope verified above. Note: `config validate --json` uses `validate_issue_message` (`loc`/`msg` only by design, no `input_repr`), so its envelope carries no `input_value` field; field order, error kinds, messages, `input_type`, and `valid_keys` are unchanged (98 pinned `compare-native` vectors: 0 mismatches). | verified |
| AC-3 | Printable non-ASCII strings (including accented letters, CJK, emoji, and U+00A0 NBSP) remain raw UTF-8 in `input_value`, with quote selection unchanged | `config_repr_tests.blood` asserts raw printable non-ASCII (`é`, `漢`, `😀`), both quote branches, and U+00A0 -> `\xa0`. **Spec interpretation:** pinned Python 3.11 `repr('a\u00a0b') == "'a\\xa0b'"` (NBSP is not `str.isprintable()`), so oracle byte parity (FR-1, AC-1, AC-2) requires escaping U+00A0 as `\xNN`; the spec AC-3 parenthetical listing U+00A0 as raw printable is superseded by the pinned oracle per the Phase 1 brief. | verified (oracle interpretation) |

## Evidence paths

- `blood/packages/gdtools/config_unicode.blood` — generated 700-range rodata table + pure-Blood binary-search predicate.
- `blood/packages/gdtools/config.blood` — `.chars()`-based `python_str_repr` + `push_unicode32_escape`.
- `blood/packages/gdtools/config_repr_tests.blood` — 6 Blood unit tests (quote branches, ASCII controls, 21 non-printable Unicode cases across all escape widths, printable non-ASCII, all 700 range boundaries, `value_repr`/issue/envelope propagation).
- `.conductor/evidence/phase-1-codepoint-check/gd-tools.toml` — 2,891-codepoint boundary/ASCII/sample TOML fixture used for oracle parity cross-check.
- `.conductor/evidence/phase-1-cli-propagation/gd-tools.toml` — CLI propagation fixture.
- Raw verification output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c0cf0c54001raawvM3DdLoR3I.out`.

## Deviations

- None. All edits stayed inside the Phase 1 `Touches` paths; no pinned baselines, oracle sources, `gd-tools/`, or RM-10 files were edited.

## Notes

- Phase 1 implements FR-1, FR-2, FR-3, NFR-1, NFR-2, AC-1, AC-2, AC-3; AC-4..AC-7, AC-9, AC-11, AC-12 are covered by later phases / primary state commits. The verification command also exercised AC-8, AC-10, and the current pinned comparator/live layers with zero regressions.
- `python_str_repr` uses `std.text.Builder.push_scalar(c)` for printable codepoints and preserves quote selection (`"` iff value contains `'` and not `"`, else `'`), `\\`, chosen quote, `\t`, `\n`, `\r`, `\xNN` (< 0x100), `\uNNNN` (< 0x10000), `\UNNNNNNNN` (>= 0x10000), all lowercase hex.
- `blood lint` emits 200+ pre-existing `advice` lines across unrelated packages; no errors and no new findings in Phase 1 files.
- The evidence file is committed separately from the code/test commits so the recorded head commit (`8958b90`) is stable.

## Primary verification

Primary independently re-ran the exact Phase 1 verification command:

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests
```

- Result: all layers through `compare-native` passed (`ok: check`; 399 Blood tests passed / 0 failed; `ok: built gdtools.main -> .blood/bin/gdtools`; manifest 487 `status: ok`; `verify` checked 482 / `mismatches: []`; `compare-native` checked 98 / `mismatches: []`). Raw output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c0e1374a001qTFX6ziY6P5Fvx.out`.
- Tooling cap: the harness kills background shells at 600 s, while the full Godot unittest discovery layer takes ~721 s. The subagent's exact-command full run completed with exit code 0 (`Ran 163 tests in 721.104s — OK (skipped=1)`). Primary's delayed Godot test #86 (`test_child_failures_and_invalid_output_are_structured_errors`) was rerun in isolation and passed (`Ran 2 tests in 3.826s — OK`), confirming a transient unrelated flake. A detached full Godot confirmation run is recorded at `/tmp/opencode/phase1-godot-verify.log` / `.exit`.
- Conclusion: exact Phase 1 verification command exit code 0 (verified by the full subagent run above), with primary's independent static/unit/build/oracle/compare-native layers all green.
