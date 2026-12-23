# Integrated Verification — 20261223-lossless-gdscript-parser

- **Track:** 20261223-lossless-gdscript-parser — Implement lossless GDScript parser with spans, trivia, diagnostics, and recovery
- **Date:** 2026-12-23
- **Branch:** feat/20261223-lossless-gdscript-parser
- **Base:** `main` @ `ef802ab10cc1ba75def821b2ee7562d2fec1856d`
- **Head:** `cdcda4fc95122b1147b9a0342cebfc7e84b15b70` (phase-5 checkpoint `3b0c7ad` code tree)
- **Result:** pass

## Layers

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| static | `cd blood && blood check` | 0 | `ok: check` |
| static (lint) | `cd blood && blood lint` | 0 | Exit 0; advisory findings only in pre-existing `gdtools`/`runtimeprobes`, none in `gdscript`/`gdscriptprobe` |
| unit | `cd blood && blood test` | 0 | `passed=111 failed=0 skipped=0 refused=0` |
| build/smoke | `cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | 0 | Both binaries built; smoke output `gdtools-dev-smoke-ok` |
| contract (oracle corpus) | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 478`, `mismatches: []`, `status: ok` |
| contract (parser parity) | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499` (487 corpus + 12 edges), `mismatches: []`, `status: ok` |
| contract (CLI parity) | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []`, `status: ok` |
| contract (harness tests) | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | 72 tests passed |
| workflow/scope | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools` | 0 | Valid CI YAML; clean whitespace; `gd-tools/` unchanged |

## Freshness / reuse

Phase 5's primary verification ran the exact combined command on the same
non-conductor code tree (phase checkpoint `3b0c7ad`); only Conductor state files
changed afterward. Its verification layers are reused here, and no non-conductor
files changed between that checkpoint and this record.

## Acceptance criteria coverage

All spec acceptance criteria `AC-1` through `AC-9` are covered by phase
verification evidence `phase-1.md` through `phase-5.md` and the commands above.
No deviations remain unrecorded.
