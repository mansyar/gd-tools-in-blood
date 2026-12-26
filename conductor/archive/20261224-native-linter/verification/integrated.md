# Integrated Verification — 20261224-native-linter

- Track: `20261224-native-linter` — Implement native linter with pinned gdtoolkit parity
- Date: 2026-12-26
- Branch: `feat/20261224-native-linter`
- Final code checkpoint: `409cd0b` (Phase R2 review fixes)
- Base: `372c86840b769e7f007903630fa052091806fa7d`
- Status: **pass**

## Freshness and reuse

Phases 1–4 and review fix Phase R1 were verified on their code trees; Phase R2
fixed Low findings F3/F4 and re-ran the exact full verification command on the
final code tree (`409cd0b` plus its evidence), exit 0. Subsequent commits only
updated Conductor review/metadata/integration documents. Prior integrated
evidence (`908e29e`) recorded the earlier Phase 4 tree; this refresh records the
post-review verification.

## Commands

| Layer | Command | Exit | Source / result |
| --- | --- | --- | --- |
| Static | `cd blood && blood check && blood lint` | 0 | Phase R2 / R1 primary verification; `ok: check`, advice-only lint diagnostics |
| Unit | `cd blood && blood test` | 0 | Phase R2 / R1 primary verification; 274 tests passed, 0 failed |
| Build | `cd blood && blood build lintprobe.main -o .blood/bin/lintprobe && blood build gdtools.main -o .blood/bin/gdtools` | 0 | Phase R2 / R1 primary verification; both binaries built |
| Contract | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | Phase R2 / R1 primary verification; 121 tests OK, 16 skipped |
| Contract | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | Phase R1 primary verification; `checked: 481`, `status: ok` |
| Contract | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | Phase R1 primary verification; 487 corpus files, `status: ok` |
| Contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | Phase R2 / R1 primary verification; `checked: 994`, `mismatches: []`, `status: ok` |
| Static | `compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))"` | 0 | Phase 4 primary verification; CI YAML parses (unchanged by review fixes) |
| Scope | `git diff --exit-code origin/main -- gd-tools compat/goldens` | 0 | Phase R2 / R1 primary verification; upstream snapshot and goldens unchanged |

## Evidence

- Phase R2 review-fix evidence: `conductor/tracks/20261224-native-linter/verification/phase-R2.md` (checkpoint `409cd0b`)
- Phase R1 review-fix evidence: `conductor/tracks/20261224-native-linter/verification/phase-R1.md` (checkpoint `da50412`)
- Phase 4 primary verification: `conductor/tracks/20261224-native-linter/verification/phase-4.md` (checkpoint `26f3ce2`)
- Phase 3 parity evidence: `conductor/tracks/20261224-native-linter/verification/phase-3.md` (checkpoint `5582909`)
- Phase 2 CLI evidence: `conductor/tracks/20261224-native-linter/verification/phase-2.md` (checkpoint `9425a7b`)
- Phase 1 engine evidence: `conductor/tracks/20261224-native-linter/verification/phase-1.md` (checkpoint `e2ac825`)

## Summary

All configured verification layers are green on the final code tree. Native
linter parity is enforced by 994 comparisons with zero mismatches, all 274 Blood
tests and 121 compat tests pass, and the pinned upstream snapshot and goldens are
unchanged.
