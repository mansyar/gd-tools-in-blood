# Phase 4 Verification — Pattern context dimensions, integrated verification, and issue closure

- Track: `20261227-parser-expected-set-parity`
- Phase: 4 — Pattern context dimensions, integrated verification, and issue closure
- Date: 2026-12-27
- Branch: `fix/20261227-parser-expected-set-parity`
- Base commit: `69c9ea7`
- Head commit: `772a1ca` (phase evidence `phase-4.md` and `integrated.md` left uncommitted for the primary's state commit)
- Result: **verified**

## Tasks and commits

| Task | Scope | Commit | Status |
| --- | --- | --- | --- |
| P4.T1 | `PatternAtomContext.allow_plus` / `allow_tilde` and propagation | `52024d1` | done |
| P4.T2 | Exact Blood pattern diagnostic tests (AC-4) | `2ab0cd0` | done |
| P4.T3 | Docs sync, integrated verification record, issues #1–#4 closure | `772a1ca` | done |

## Primary verification

Exact command:

```sh
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools
```

Exit code: `0`

Result: `ok: check`; 319 Blood tests passed, 0 failed; both binaries built; 487 corpus manifest ok; 481 goldens verify with 0 mismatches; `compare-native-parser` checked=499 mismatches=0; 135 compat/Godot integration tests OK; `gd-tools` byte-identical to `main`.

## Commands table

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood static | `cd blood && blood check` | 0 | `ok: check` |
| Blood lint | `cd blood && blood lint` | 0 | pre-existing advice warnings only |
| Blood unit | `cd blood && blood test` | 0 | 319 passed, 0 failed (includes 2 new AC-4 exact pattern tests) |
| Blood build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` | 0 | both binaries built |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | 487 corpus manifest ok |
| Golden verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | 481 goldens, 0 mismatches |
| Native parser parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | 499 checks, 0 mismatches |
| Compat + Godot integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | 135 tests OK |
| Upstream untouched | `git diff --exit-code main -- gd-tools` | 0 | reference snapshot unchanged |
| Vector drift proof (rebuilt probe) | `(cd blood && blood build gdscriptprobe.main -o ../.conductor/evidence/gdscriptprobe) && compat/.venv/bin/python .conductor/evidence/phase1_red_proof.py` | 0 | baseline: checked=499 mismatches=0; vectors: checked=7 mismatches=0 (0/7 drift; Phase 3 had 2/7, strictly issue #4) |
| Parser vector unittest | `compat/.venv/bin/python -m unittest discover -s compat/tests -k parser` | 0 | 10 tests OK |
| Golden baseline integrity | `sha256sum compat/goldens/parser/baseline.json` | 0 | `fe979170f4f332a7b8a2afcb9b94fdecbb9e54818d4dff335c9ec5e4138b3815` (byte-identical) |
| Issue closure | `gh issue close 1..4 --comment "<verification evidence and commit SHA>"` | 0 | issues #1, #2, #3, #4 closed as `mansyar/gd-tools-in-blood#1`–`#4` |

## Acceptance criteria table

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | Exact oracle tests for `pass; g() = 1` and `pass; return g() = 1` expect `_DEDENT, _NL`; inline/lambda `_NL` guards exact | Phase 2 evidence; 319 Blood tests; 7/7 exact vectors; 499/0 parity | pass |
| AC-2 | Exact rejection test `pass; return and` asserts `_DEDENT, _NL` and token `AND` | Phase 2 evidence; 319 Blood tests; 7/7 exact vectors | pass |
| AC-3 | Exact oracle-diagnostic tests for inline lambda `return if` and `return if = 1` | Phase 3 evidence; 319 Blood tests; 7/7 exact vectors | pass |
| AC-4 | Exact pattern diagnostic tests for `1 < :` (`PLUS, MINUS`, no `BANG`, 20 names) and `a. :` (17 names without `TILDE`); existing pattern tests exact | `52024d1`, `2ab0cd0`; `parser_tests.blood` AC-4 tests; `phase1_red_proof.py` vectors 7/7; 319 Blood tests | pass |
| AC-5 | `compare-native-parser` 0 mismatches on 499 checks + 7 exact vectors; all Blood/compat/Godot checks green; issues #1–#4 closed with evidence | `## Primary verification`; `integrated.md`; `gh issue close 1..4` | pass |

## Implementation details (FR-4 / NFR-2 / NFR-3)

- `PatternAtomContext` in `blood/packages/gdscript/parser.blood` adds
  `allow_plus` and `allow_tilde`; `pattern_operator_context` takes all four
  boolean dimensions (`allow_bang`, `allow_minus`, `allow_plus`, `allow_tilde`).
- `expected_pattern_atom` removes `"TILDE"` from its unconditional base and
  appends `"TILDE"` only when `ctx.allow_tilde` and `"PLUS"` only when
  `ctx.allow_plus`.
- Propagation: comparison binary operators set `allow_plus` (Lark's shared
  `_comp_op` merges pattern and expression grammar where unary `+` leaks into
  comparison RHS sets); unary prefixes and ternary contexts preserve
  `allow_tilde`; postfix `.` RHS passes `(false, false, false, false)` because
  `attr_pattern`'s RHS is `call_pattern` and cannot begin with `~`.
- `docs/parser-contract.md` records the verified strict diagnostic parity for
  issues #1–#4 and the additive exact vector suite.

## Evidence paths

- `conductor/tracks/20261227-parser-expected-set-parity/verification/phase-1.md`
- `conductor/tracks/20261227-parser-expected-set-parity/verification/phase-2.md`
- `conductor/tracks/20261227-parser-expected-set-parity/verification/phase-3.md`
- `conductor/tracks/20261227-parser-expected-set-parity/verification/phase-4.md`
- `conductor/tracks/20261227-parser-expected-set-parity/verification/integrated.md` (left uncommitted for the primary's separate `test(conductor): Record integrated verification` commit)
- `.conductor/evidence/phase1_red_proof.py`, `.conductor/evidence/phase-1-red-proof.json`, `.conductor/evidence/gdscriptprobe`
- `.conductor/evidence/phase4_pattern_probe.py` (scratch comparator: 27/30 exact, 3 pre-existing out-of-corpus divergences `1 < ! :`, `1 < + :`, `1 < 2 < :` unchanged by this track)
- `compat/fixtures/parser/diagnostic_vectors.json` (7 exact oracle vectors, additive only)
- `compat/goldens/parser/baseline.json` (unchanged, 499 checks)

## Deviations

- None. All edits stayed within the `Touches` paths; no golden files were added or modified, and `gd-tools/`, `compat/src/gdtools_oracle/*`, and lifecycle track files were untouched.

## Notes

- `blood/packages/gdscript/parser_tests.blood` is this workspace's actual Blood parser test location (not `tests/*`), as recorded in the brief.
- `blood lint` emits pre-existing advice warnings but exits 0; no new lint issues were introduced.
- The two evidence files (`phase-4.md`, `integrated.md`) are intentionally left uncommitted so the primary can make the state commits with the exact intended messages and head SHA.
