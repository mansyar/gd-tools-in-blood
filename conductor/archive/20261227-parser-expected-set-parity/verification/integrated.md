# Integrated Verification — Parser expected-set parity (issues #1–#4)

- Track: `20261227-parser-expected-set-parity`
- Date: 2026-12-27
- Branch: `fix/20261227-parser-expected-set-parity`
- Base: `69c9ea7`
- Head: `9a9c444`

## Primary verification command

```sh
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools
```

Exit code: `0`

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood static | `cd blood && blood check` | 0 | `ok: check` |
| Blood lint | `cd blood && blood lint` | 0 | pre-existing advice warnings only |
| Blood unit | `cd blood && blood test` | 0 | 319 passed, 0 failed |
| Blood build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` | 0 | both binaries built |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | 487 corpus manifest ok |
| Golden verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | 481 goldens, 0 mismatches |
| Native parser parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | 499 checks, 0 mismatches |
| Compat + Godot integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | 135 tests OK |
| Upstream untouched | `git diff --exit-code main -- gd-tools` | 0 | reference snapshot byte-identical |

## Additional evidence checks

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Vector drift proof | `(cd blood && blood build gdscriptprobe.main -o ../.conductor/evidence/gdscriptprobe) && compat/.venv/bin/python .conductor/evidence/phase1_red_proof.py` | 0 | baseline: checked=499 mismatches=0; vectors: checked=7 mismatches=0 (0/7 drift, down from 2/7 at end of Phase 3) |
| Exact vector unittest | `compat/.venv/bin/python -m unittest discover -s compat/tests -k parser` | 0 | 10 parser tests OK |
| Golden baseline integrity | `sha256sum compat/goldens/parser/baseline.json` | 0 | `fe979170f4f332a7b8a2afcb9b94fdecbb9e54818d4dff335c9ec5e4138b3815` (byte-identical) |

## Reused layers and notes

- Reused the pinned Python/Lark oracle (`gdtoolkit 4.8.0`) and the additive
  exact diagnostic vectors under `compat/fixtures/parser/diagnostic_vectors.json`
  established in Phase 1; no golden files were added or modified.
- Reused `compat/.venv` and the Godot 4.8 stable binary at
  `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64`.
- Reused the Phase 1 red-proof harness
  `.conductor/evidence/phase1_red_proof.py` with a freshly built
  `.conductor/evidence/gdscriptprobe` to prove 0/7 vector drift.
- After the Phase R1 review-fix (Windows-portability fix in the compat test
  helper), every layer above was re-run in the foreground at head `9a9c444`
  with identical exit codes and results; see `verification/phase-R1.md`.
- All four review issues (#1–#4) are closed with linked verification evidence
  and commit SHAs.
- Scratch comparator `.conductor/evidence/phase4_pattern_probe.py` probed 30
  additional pattern contexts: 27/30 exact, with 3 pre-existing out-of-corpus
  divergences (`1 < ! :`, `1 < + :`, `1 < 2 < :`) unchanged by this track.

## Summary

All layers pass with zero regressions: 319 Blood unit tests, 487 corpus
manifest, 481 golden checks, 499 `compare-native-parser` checks, all 7 exact
additive diagnostic vectors, and 135 compat/Godot integration tests. The
strict parser diagnostic contract for issues #1–#4 is fully verified and
documented in `docs/parser-contract.md`.
