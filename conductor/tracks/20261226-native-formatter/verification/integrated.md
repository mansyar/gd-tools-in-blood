# Integrated Verification — 20261226-native-formatter

- Track: `20261226-native-formatter` — Implement native formatter with byte parity and safety gates
- Branch: `feat/20261226-native-formatter`
- Base: `2b36678`
- Head: `c2d4a27`
- Result: **pass**

## Freshness check

`git diff --name-only 8915e0a..HEAD -- . ':!conductor'` is empty. Only Conductor
state files (`plan.md`, `metadata.json`, `verification/phase-5.md`), the
follow-up roadmap row `RM-29`, and the integrated evidence itself changed after
the final phase checkpoint `8915e0a`. All verification layers already passed on
the exact same code tree at `8915e0a` (and were re-run synchronously by the
orchestrator at `7d500c8`, whose squashed content equals `8915e0a`; see
`conductor/tracks/20261226-native-formatter/verification/phase-5.md` §
"Primary verification (orchestrator)"). No remaining configured verification
layers were uncovered.

## Reused layers (source: final phase checkpoint `8915e0a`, phase-5.md)

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static check | `cd blood && blood check` | 0 | `ok: check` across all seven workspace members |
| Lint | `blood lint` | 0 | Advisory lints only; no errors |
| Unit tests | `blood test` | 0 | `311 passed, 0 failed, 0 skipped, 0 refused` |
| Probe build | `blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | Built dev-only batch probe |
| Product build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | Built standalone native CLI |
| Compat suite | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 129 tests ... OK (skipped=16)` |
| Oracle verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 481, mismatches: []` |
| Manifest check | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `total: 487` |
| Formatter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490, mismatches: []`; 460/460 outputs, 27/27 errors, 3/3 runner goldens |
| CI YAML | `compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))"` | 0 | Valid YAML; no Python in product checks |
| Golden scope | `git diff --exit-code origin/main -- gd-tools compat/goldens` | 0 | Empty diff against `origin/main` |

## Summary

All five phases are `verified`, all 55 tasks are complete, and every configured
static, unit, contract, comparator, CI-YAML, and scope gate passes with zero
mismatches. Product binaries have no Python runtime, sidecar, or fallback.
Intentional divergences (serial no-cache/no-worker execution, structured config
errors, no standalone `gdformat`, no new indent CLI/config surface, human-mode
usage/styling differences) and deferred cache/parallel debt (captured as
`RM-29`) are documented.
