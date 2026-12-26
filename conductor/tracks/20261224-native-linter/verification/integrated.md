# Integrated Verification — 20261224-native-linter

- Track: `20261224-native-linter` — Implement native linter with pinned gdtoolkit parity
- Date: 2026-12-26
- Branch: `feat/20261224-native-linter`
- Final phase code checkpoint: `26f3ce279aa623c5b0d76c36992504ed8bd88abb` (Phase 4)
- HEAD at integrated verification: `6d46645` (Phase 4 acceptance state commit)
- Status: **pass**

## Freshness and reuse

`git diff --name-only 26f3ce2..HEAD -- . ':!conductor'` returned no paths. Only Conductor phase state/evidence files changed after the Phase 4 code checkpoint, so the Phase 4 primary verification applies to the exact current code tree. All configured verification layers (static, unit, build, contract/oracle, comparator, YAML validation, and immutability scope check) were already executed and passed in Phase 4's primary verification.

## Commands

| Layer | Command | Exit | Source / result |
| --- | --- | --- | --- |
| Static | `cd blood && blood check && blood lint` | 0 | Phase 4 primary verification on `26f3ce2`; `ok: check`, advice-only lint diagnostics |
| Unit | `cd blood && blood test` | 0 | Phase 4 primary verification; 271 tests passed, 0 failed |
| Build | `cd blood && blood build lintprobe.main -o .blood/bin/lintprobe && blood build gdtools.main -o .blood/bin/gdtools` | 0 | Phase 4 primary verification; both binaries built |
| Contract | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | Phase 4 primary verification; 121 tests OK, 16 skipped |
| Contract | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | Phase 4 primary verification; `checked: 481`, `status: ok` |
| Contract | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | Phase 4 primary verification; 487 corpus files, `status: ok` |
| Contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | Phase 4 primary verification; `checked: 994`, `mismatches: []`, `status: ok` |
| Static | `compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))"` | 0 | Phase 4 primary verification; CI YAML parses |
| Scope | `git diff --exit-code origin/main -- gd-tools compat/goldens` | 0 | Phase 4 primary verification; upstream snapshot and goldens unchanged |

## Evidence

- Phase 4 primary verification: `conductor/tracks/20261224-native-linter/verification/phase-4.md` (checkpoint `26f3ce2`)
- Phase 3 parity evidence: `conductor/tracks/20261224-native-linter/verification/phase-3.md` (checkpoint `5582909`)
- Phase 2 CLI evidence: `conductor/tracks/20261224-native-linter/verification/phase-2.md` (checkpoint `9425a7b`)
- Phase 1 engine evidence: `conductor/tracks/20261224-native-linter/verification/phase-1.md` (checkpoint `e2ac825`)

## Summary

All configured verification layers are green on the current code tree. Native linter parity is enforced by 986 direct observation comparisons across both configs plus 8 runner/report comparisons (994 total, zero mismatches). No files outside `conductor/` changed since the verified Phase 4 checkpoint.
