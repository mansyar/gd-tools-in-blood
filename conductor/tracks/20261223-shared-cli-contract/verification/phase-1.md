# Phase 1 Verification — Contract Oracle Baselines and Native Compare Command

- Track: `20261223-shared-cli-contract`
- Phase: `1`
- Date: 2026-12-23
- Branch: `feat/20261223-shared-cli-contract`
- Base commit: `d121b96b647224b5f8e36ce825bee4e4b31db363`
- Head commit: `e416cb9` (`e416cb9` compare-native; prior `e99823e` contract baseline)
- Result: verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Generator | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `status: ok`, 478 goldens total, `written: 0` on committed tree; contract generator registered first-class with formatter/parser/linter/coverage |
| Verification | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `status: ok`, `checked: 478`, `mismatches: []` |
| Unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | 68 tests passed (existing 61 plus contract and compare-native coverage) |
| Golden drift check | `git diff --exit-code -- compat/goldens` | 0 | No changes after repeat generation; existing 476 goldens unchanged |

Verification command executed exactly as specified in the phase brief:
`compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens`

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-9 | Deterministic full-matrix contract oracle goldens for config, discovery, CLI/envelope/exit, and schema; repeat-clean generation, drift detection, and dev-only native compare command with documented normalization | `compat/goldens/contract/baseline.json` (23 config, 4 project-root, 20 discovery, 56 CLI vectors), `compat/goldens/contract/schema.json`, `compat/src/gdtools_oracle/contract_baselines.py`, `compat/src/gdtools_oracle/compare_native.py`, `compat/tests/test_contract.py`, `compat/tests/test_compare_native.py`, `compat/README.md` | satisfied |
| AC-7 | `generate` writes zero changes on repeat, `verify` passes all goldens, drift tests pass, and native compare reports zero mismatches against the built binary | `generate` `written: 0`, `verify` `checked: 478`/`mismatches: []`, drift/missing/altered/unexpected tests in `test_contract.py`, dummy-executable compare pass/mismatch/missing tests in `test_compare_native.py` | partial for phase 1: dev-only command and comparison semantics verified against dummy executables; comparison against the final built Blood binary belongs to a later Blood CLI phase |
| NFR-3 | Contract goldens are deterministic, committed, and offline-verifiable; only documented volatile fields are normalized | `compat/goldens/contract/*` committed; `compat/README.md` documents vector strictness and `<TEMP_DIR>`-only normalization; repeat-clean and exact-byte assertions in `test_contract.py` | satisfied |
| NFR-6 | Preserve MIT provenance/notices and scope boundaries; do not edit `gd-tools/` or add Python to the Blood product | `git status` clean; no changes under `gd-tools/` or `blood/`; all changes confined to `compat/src/gdtools_oracle/**`, `compat/tests/**`, `compat/goldens/contract/**`, and `compat/README.md` | satisfied |

## Commits

- `e99823e` — `feat(compat): add contract oracle golden baseline`
- `e416cb9` — `feat(compat): add compare-native contract command`

## Evidence paths

- `compat/goldens/contract/baseline.json`
- `compat/goldens/contract/schema.json`
- `compat/src/gdtools_oracle/contract_baselines.py`
- `compat/src/gdtools_oracle/compare_native.py`
- `compat/src/gdtools_oracle/cli.py`
- `compat/src/gdtools_oracle/goldens.py`
- `compat/src/gdtools_oracle/paths.py`
- `compat/src/gdtools_oracle/pipeline.py`
- `compat/tests/test_contract.py`
- `compat/tests/test_compare_native.py`
- `compat/tests/test_goldens.py`
- `compat/tests/test_cli.py`
- `compat/README.md`

## Deviations

None. All changes stayed within the phase `Touches` paths.

## Notes

- `compare-native --binary PATH` is dev-only and currently verified against dummy Python executables for pass, mismatch, missing-binary, and non-executable-binary behavior; it reports `checked`/`mismatches` JSON and fails nonzero on mismatches or invalid/missing binaries.
- Contract CLI vectors are captured in-process with Click `CliRunner` under `GD_TOOLS_NO_UPDATE_CHECK=1`, `NO_COLOR=1`, and pinned 10000-column output, avoiding network update/addon checks and terminal-width drift.
- Existing golden corpus and all 476 pre-existing golden files remain byte-for-byte unchanged; `generate` prunes only under the added `compat/goldens/contract` root.
- This evidence file is intentionally left uncommitted for the primary agent's state commit.

## Primary verification

Verified independently by the primary agent on 2026-12-23:

- Re-ran the exact phase verification command:
  `compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens`
  - Exit `0`.
  - `generate`: `status: ok`, `total: 478`, `written: 0`.
  - `verify`: `status: ok`, `checked: 478`, `mismatches: []`.
  - Tests: `Ran 68 tests ... OK`.
  - `git diff --exit-code -- compat/goldens`: clean; all 476 pre-existing goldens unchanged.
- Confirmed reported commits `e99823e` and `e416cb9` are the only phase commits above base `d121b96b647224b5f8e36ce825bee4e4b31db363`.
- Confirmed all changed paths stay within the Phase 1 `Touches` scope and no changes touch `gd-tools/` or `blood/`.
- Reviewed `compare_native.py`, contract vector capture, tests, and `compat/README.md` documentation; the native-binary comparison is dev-only and tested with dummy executables.
- Phase guard result recorded during phase acceptance.
