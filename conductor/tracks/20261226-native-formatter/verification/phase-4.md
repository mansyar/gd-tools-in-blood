# Phase 4 Verification — Native Formatter Probe and Strict Parity Comparator

- **Track:** 20261226-native-formatter — Implement native formatter with byte parity and safety gates
- **Phase:** 4 — Native probe and strict formatter parity comparator
- **Date:** 2026-12-27
- **Branch:** `feat/20261226-native-formatter`
- **Base commit:** `f201355`
- **Head commit:** `1c00bef`
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood static | `cd blood && blood check` | 0 | `ok: check` |
| Blood lint | `cd blood && blood lint` | 0 | Pre-existing `advice` diagnostics only; zero `warning`/`error` diagnostics |
| Blood tests | `cd blood && blood test` | 0 | `ok listed=0 picked=311 executed=134 passed=311 failed=0 skipped=0 refused=0 cached=177` |
| Probe build | `cd blood && blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | `ok: built formatprobe.main -> .blood/bin/formatprobe` |
| CLI build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Compat tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 129 tests in 327.866s — OK (skipped=16)` |
| Oracle verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `status: ok`, `checked: 481`, `mismatches: []` |
| Manifest check | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, `total: 487` (`gd-tools: 107`, `upstream-gdtoolkit-4.8.0: 380`) |
| Formatter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 490`, `mismatches: []` |
| Full sequence | Exact command from the brief (all steps above chained with `&&`) | 0 | Completed synchronously in the foreground; every step exit 0 |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | 487 corpus observations: 460 exact UTF-8 outputs and 27 structured errors | `compare-native-formatter`: `status: ok`, `checked: 490`, `mismatches: []`; 460/460 exact UTF-8 outputs, 27/27 structured errors (26 `UnexpectedToken`, 1 `IndexError` with null location) | pass |
| AC-5 | 3/3 runner goldens (`format`, `check`, `diff`) and compat tests for probe/comparator behavior | `compare-native-formatter` runner modes 3/3 pass (normalized result fields, stderr, diffs, resulting file bytes, no-write in `check`/`diff`); `test_formatter_compare.py` 8/8 plus full compat suite 129 tests | pass |
| FR-10 | Dev-only pure-Blood `formatprobe` and `compare-native-formatter --probe PATH --binary PATH` | `blood/packages/formatprobe/{package.blood,main.blood}`, `blood/workspace.blood`, `compat/src/gdtools_oracle/{formatter_compare.py,cli.py}`; batch JSON probe calls `gdtoolkit.format_code` directly with no Python/sidecar; structured `OracleError` handling for missing/invalid binaries, malformed child output, missing baseline, mismatches | pass |
| NFR-1 | Native and standalone runtime in pure Blood | `formatprobe` is pure Blood; product formatter changes are confined to `blood/packages/gdtoolkit/formatter*.blood`; no product Python/compat dependency added | pass |
| NFR-2 | Strict byte/error/runner compatibility | 0 mismatches across 460 outputs, 27 structured errors, and 3 runner modes; goldens and corpus unmodified | pass |
| NFR-4 | Robust failure handling | Deterministic `SyntaxErrorInfo` (`IndexError "list index out of range"` for empty statement block), structured comparator/probe failures, no panics/hangs/partial writes | pass |
| NFR-5 | Scope and resource discipline | Single batch probe invocation for 487 corpus paths; serial runner execution; builds scoped to `blood/` and `compat/` | pass |
| NFR-6 | Verification and evidence | Full verification sequence exit 0; `gd-tools/`, `compat/goldens/`, and `compat/corpus/` unchanged (`git diff --stat f201355..HEAD` empty for those paths) | pass |

## Tasks and commits

| Task | Commits |
| --- | --- |
| P4.T1 | `42e8c89` |
| P4.T2 | `50488af` |
| P4.T3 | `fcb4d78` |
| P4.T4 | `2c51fcf`, `efeb28f`, `e3b9913`, `e204a7a`, `33cabe1`, `b36cc47`, `79ad05e`, `5df25b5`, `34335cd`, `302aaf7`, `a854023`, `86367dc`, `fdeb813`, `4933d0d`, `4b96eba`, `277de7a`, `bb59b06`, `eb0d4b9`, `1d0af31`, `0896ccb`, `9001473`, `b261e14`, `1a3529a`, `7801945`, `2c49556`, `9b18130`, `9dfb07e`, `d165732`, `fb50108`, `c1ca2ad`, `d925642`, `73baa29`, `2697982`, `1c00bef` |

## Evidence paths

- `blood/packages/formatprobe/package.blood`, `blood/packages/formatprobe/main.blood`
- `blood/workspace.blood`
- `compat/src/gdtools_oracle/formatter_compare.py`, `compat/src/gdtools_oracle/cli.py`
- `compat/tests/test_formatter_compare.py`
- `blood/packages/gdtoolkit/formatter.blood`, `formatter_expr.blood`, `formatter_view.blood`, `formatter_wrap.blood`
- Built binaries: `blood/.blood/bin/formatprobe`, `blood/.blood/bin/gdtools`
- Pinned baseline: `compat/goldens/formatter/baseline.json` (read-only)

## Deviations

Allowed parity-reconciliation fixes to `blood/packages/gdtoolkit/formatter*.blood` (no changes were needed in `blood/packages/gdtools/format_*.blood`):

- `formatter_view.blood`: select earliest/latest real token spans by source offset (CST leaf preorder is not source order); skip trivia leaves when finding the next real token; add `fmt_empty_block_error` mirroring upstream `IndexError` for empty statement blocks.
- `formatter_expr.blood`: preserve raw string `r` prefixes; raw quote style for multiline literals; canonical `not in` / `is not` across trivia; type-hint colon deduplication; inline lambda colon spacing; strip outer parens in subscript indices; raw first-atom string helper.
- `formatter_wrap.blood`: preserve trailing commas in folded comma lists and suppress single-line shortcut when trailing comma is present; align foldable match patterns and pattern dict-entry splitting; flatten same-precedence operator chains and parenthesize nested ternary chains; dot-chain bottom-up/operator-style selection including lambda-containing and negated chains; subscript and call-segment folding; function-argument default-value folding; lambda continuation forcing and named/return-type headers; annotation argument folding (including trailing comma and scope-dependent `@warning_ignore`); standalone comments inside folded expressions; assignment-expression RHS handling; prefix-operator and parenthesized-expression indentation; lint warning cleanup.
- `formatter.blood`: emit `class ... extends ...` as its own line; property accessor headers (`get:` / `set(value):`); inline class bodies and inline semicolon statement flattening; deferred annotation application and clearing; source-depth indentation of property-body standalone comments; empty delimited expression comment placement; upstream empty-block `IndexError` propagation via sentinel.

No other files outside the phase touches were modified. `gd-tools/**`, `compat/goldens/**`, `compat/corpus/**`, pinned site-packages, and Conductor state files remain unchanged.

## Notes

- Phase 2 baseline: 282/460 exact outputs, 26/27 structured errors (179 residual output mismatches). Phase 4 reconciled all 179 residual output mismatches and the `empty_func.gd` `IndexError` mismatch to 100% parity without changing goldens or weakening the comparator.
- Final direct corpus counts: **460/460 exact UTF-8 formatted outputs**, **27/27 structured errors** (26 `UnexpectedToken` + 1 `IndexError` on `compat/corpus/upstream-gdtoolkit-4.8.0/tests/invalid-gd-scripts/empty_func.gd`), **487/487 corpus observations**, **3/3 runner goldens** (`format`, `check`, `diff`), `checked: 490`, `mismatches: []`.
- `blood lint` reports only pre-existing `advice` diagnostics (0 warnings, 0 errors); no new lint advice was introduced by `formatprobe`.

## Primary verification (orchestrator)

- Command: `cd blood && blood check && blood lint && blood test && blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools && cd .. && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools`
- Exit code: 0
- Result: `ok: check`; `blood lint` advice only; `blood test` `311 passed, 0 failed, 0 refused`; both builds `ok`; compat suite `Ran 129 tests ... OK (skipped=16)`; oracle `verify` `checked: 481, mismatches: []`; `manifest --check` `total: 487`; `compare-native-formatter` `checked: 490, mismatches: []`.
- AC-1 and AC-5 confirmed on the exact phase tree; `gd-tools/`, `compat/goldens/`, and `compat/corpus/` unchanged.
