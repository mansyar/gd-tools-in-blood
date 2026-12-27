# Phase R1 Verification — Review Fixes for 20261226-native-formatter

- Track: `20261226-native-formatter` — Implement native formatter with byte parity and safety gates
- Phase: `R1` — Review fixes F1–F4 with behavioral tests
- Date: 2026-12-27
- Branch: `feat/20261226-native-formatter`
- Base: `8634985`
- Head: `5330c4a`
- Result: **verified**

## Task commits

| Task | Finding | Commit | Summary |
| --- | --- | --- | --- |
| R1.T1 | F1 | `c21870f` | `fix(formatter): measure visual line width in Unicode code points` |
| R1.T2 | F2 | `bac4129` | `fix(format): suppress no-files message and warning under -q` |
| R1.T3 | F3, F4 | `5330c4a` | `docs(format): clarify no-PATHS discovery and no-files message routing` |

## Verification commands (exact chain, synchronous foreground)

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static check | `cd blood && blood check` | 0 | `ok: check` across all workspace members |
| Lint | `blood lint` | 0 | Advisory lints only; no errors |
| Unit tests | `blood test` | 0 | `ok listed=0 picked=313 executed=136 passed=313 failed=0 skipped=0 refused=0 cached=177` |
| Probe build | `blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | Built dev-only `formatprobe` |
| Product build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | Built standalone native `gdtools` |
| Compat suite | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 129 tests ... OK (skipped=16)` |
| Oracle verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 481, mismatches: [], status: ok` |
| Manifest check | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `total: 487, status: ok` |
| Formatter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490, mismatches: [], status: ok` |
| CI YAML | `compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))"` | 0 | Valid YAML |
| Golden scope | `git diff --exit-code origin/main -- gd-tools compat/goldens` | 0 | Empty diff against `origin/main` |

Full command as executed in one foreground chain:

```
cd blood && blood check && blood lint && blood test && blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))" && git diff --exit-code origin/main -- gd-tools compat/goldens
```

## F1–F4 resolution

### F1 (Medium) — Visual width counts UTF-8 bytes instead of Unicode code points
- Root cause: `fmt_visual_length` in `blood/packages/gdtoolkit/formatter.blood` looped over `text.len()` bytes and added one column per non-tab byte, diverging from pinned `gdtoolkit/formatter/expression.py:119` (`len(line.replace('\t', '    '))` in code points).
- Fix: replaced the byte loop with `for c: u32 in text.chars()` so every Unicode scalar counts as 1 column and `\t` as 4. All ~15 wrapping/width call sites share this helper, so parity now holds for multibyte lines near `max_line_length`.
- Behavioral test (`blood/packages/gdtoolkit/formatter_phase2_tests.blood`, `"phase2 wrapping boundary counts unicode code points not utf8 bytes"`): pinned gdtoolkit 4.8.0 expectations at the exact code-point boundary for both 2-byte (`é`, 27 code points / 37 UTF-8 bytes) and 4-byte (`😀`, 23 code points / 41 UTF-8 bytes / 29 UTF-16 units) string literals; asserts single-line at boundary and folded at boundary − 1.
- Manual reproduction before fix: `gdtools format --check` with `max_line_length = 27` folded `func f():\n\tprint("ééééé", "ééééé")`, while the pinned Python oracle kept it on one line. After fix, both keep it on one line; rebuilt binary confirms `[OK] All 1 file(s) are formatted.`

### F2 (Medium) — `-q` does not suppress `No .gd files found.`
- Root cause: `FormatCommandOptions.quiet` was never read; `format_human_output` and the root-`--json` envelope warnings block emitted `No .gd files found.` unconditionally.
- Fix: added `quiet: bool` to `format_human_output` and threaded `options.quiet` from `run_format_pipeline` into both the human line and the envelope `warnings` push. Skip warnings emitted by `run_format_files` (upstream `click.echo(..., err=True)`) remain on stderr under `-q`, matching upstream `gd-tools/src/gd_tools/format_runner.py:575` and confirmed against the pinned Python CLI.
- Tests (`blood/packages/gdtools/format_tests.blood`): extended `"format human output covers all pinned messages and exit codes"` for quiet human and root-json cases; added `"format -q suppresses no-files message and envelope warning but keeps skip warnings"` invoking `run_cli` with `-p <project> -q format <empty>` and `-p <project> -q --json format <empty>`, asserting empty stdout/stderr, `"warnings": []`, and that a syntax-error skip warning still reaches stderr with exit 1.

### F3 (Low) — `docs/native-formatter.md:64-79`
- Documented that with no `PATHS`, discovery starts at the project root when known, else cwd.
- Clarified `No .gd files found.` routing: stdout in human mode; stderr plus envelope `warnings` under root `--json`; suppressed by root `-q`/`--quiet` along with the envelope warning, while per-file skip warnings still go to stderr.

### F4 (Low) — `docs/cli-contract.md:256-259,299-303`
- Updated the generic `warnings` field description: empty for most root envelopes, populated by `format` with `No .gd files found.` when no files are discovered and root `-q` is not set.
- Aligned the `format` root-`--json` paragraph with human-mode stdout routing, `-q` suppression, and stderr routing of human diagnostics and skip warnings.

## Tests added (summary)

- `blood/packages/gdtoolkit/formatter_phase2_tests.blood`: 1 new behavioral test with two exact-boundary non-ASCII wrapping cases (2-byte and 4-byte scalars), expectations derived from the read-only pinned gdtoolkit 4.8.0 Python oracle.
- `blood/packages/gdtools/format_tests.blood`: updated 9 existing `format_human_output` call sites for the new `quiet` parameter, added quiet assertions to the existing human-output test, and added 1 new end-to-end `-q` test covering human mode, `--json` envelope warnings, and continued skip-warning emission.

## Evidence paths

- `conductor/tracks/20261226-native-formatter/verification/phase-R1.md` (this report; intentionally uncommitted for the primary's state commit)
- `blood/.blood/bin/formatprobe`, `blood/.blood/bin/gdtools` (rebuilt dev/probe binaries; gitignored)
- Task commits `c21870f`, `bac4129`, `5330c4a` on `feat/20261226-native-formatter`

## Deviations

None. Only files listed in the phase `Touches` were modified; no Conductor state files, `gd-tools/`, `compat/goldens/`, or `compat/corpus/` were touched.

## Notes

- No Python was added to product code; the pinned Python oracle was used read-only to compute expected formatter output and verify upstream `-q` semantics.
- The full verification chain was run once, synchronously, after all edits and passed every gate with exit 0.

## Primary verification (orchestrator)

- `phase_guard.py --track 20261226-native-formatter --phase R1 --phase-base 8634985 --reported-commits c21870f,bac4129,5330c4a` → `ok: true`, clean tree, zero state/secret/outside-Touches violations, `squash_guard.can_squash: true`.
- Full exact verification chain re-run in the primary workspace → exit 0: `ok: check`; `blood lint` advisory lints only; `blood test` `ok listed=0 picked=313 executed=132 passed=313 failed=0 skipped=0 refused=0 cached=181`; both builds ok; compat suite `Ran 129 tests ... OK (skipped=16)`; `verify checked: 481 mismatches: []`; `manifest total: 487`; `compare-native-formatter checked: 490 mismatches: []`; CI YAML valid; `git diff --exit-code origin/main -- gd-tools compat/goldens` empty.
- Audited F1 (`text.chars()` code-point loop), F2 (`options.quiet` threaded into `format_human_output` and envelope `warnings`), F3/F4 doc corrections, and all added tests; accepted with no deviations.
