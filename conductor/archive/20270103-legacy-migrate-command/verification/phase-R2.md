# Phase R2: Review Fixes (Round 2 N1)

- **Track:** `20270103-legacy-migrate-command`
- **Phase:** R2
- **Base:** `5bca8a1f738c142cf8579bef2ddb7e61ec258fb6`
- **Result:** verified
- **Date:** 2027-01-02

## Scope

Resolve N1 (Medium) from the Round 2 delta re-review: root `--json` `NoSuchOption` rendering must never truncate an option name containing a suggestion phrase (e.g. `--Did you mean`).

## Changes

- `blood/packages/gdtools/migrate_command.blood`: carry `bare_failure_message` on `MigrateArgs` so `migrate_usage_failure` renders the exact `NoSuchOption` bare message (`str(exc)` semantics) in root `--json` mode instead of splitting human suggestion text on `"Did you mean"`. All parse failure branches populate the bare string; `BadParameter` call sites pass their message explicitly.
- `blood/packages/gdtools/migrate_command_tests.blood`: assert exact human and root `--json` bytes for `--Did you mean` (already added in the Round 2 brief work).
- `compat/fixtures/migrate/vectors.json` and `compat/goldens/migrate_additive/option_suggestion_phrase_json.json`: pin the oracle-captured vector `--json migrate --Did you mean` with stderr `Error: No such option '--Did you mean'.` and matching envelope message.

## Verification

| Command | Result | Evidence |
| --- | --- | --- |
| `cd blood && blood check` | pass | `ok: check` |
| `cd blood && blood lint` | pass | exit 0, advice-only (pre-existing) |
| `cd blood && blood test` | pass | `ok listed=0 picked=551 executed=251 passed=551 failed=0 skipped=0 refused=0 cached=300` |
| `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | pass | `ok: built gdtools.main -> .blood/bin/gdtools` |
| `compat/.venv/bin/python -m unittest compat/tests/test_migrate_additive.py` | pass | `Ran 46 tests in 0.720s OK` |
| `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | pass | `checked: 98, mismatches: [], status: ok` |
| `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | pass | exit 0 |

All commands run with `PATH=/root/.blood/toolchains/v0.0.23:$PATH` to match `blood/package.lock`.

## Acceptance criteria

| ID | Status | Evidence |
| --- | --- | --- |
| FR-1 / AC-1 / AC-7 | Done | `option_suggestion_phrase_json.json`, `migrate_command_tests.blood`, `compare-native` 98/0 |
| N1 (Medium) | resolved | exact bare message preserved for user-controlled option names |

## Deviations and notes

- Round 1 findings F1–F4 were verified resolved in the Round 2 delta re-review (`c377e66..5bca8a1`).
- No assertions relaxed; goldens captured from the pinned Python oracle.

## Report

```json
{
  "phase": "R2",
  "status": "verified",
  "tasks": [
    { "id": "R2.T1", "status": "done" },
    { "id": "R2.T2", "status": "done" }
  ],
  "commits": [],
  "files_changed": [
    "blood/packages/gdtools/migrate_command.blood",
    "blood/packages/gdtools/migrate_command_tests.blood",
    "compat/fixtures/migrate/vectors.json",
    "compat/goldens/migrate_additive/option_suggestion_phrase_json.json",
    "conductor/tracks/20270103-legacy-migrate-command/verification/phase-R2.md"
  ],
  "verification": {
    "command": "(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m unittest compat/tests/test_migrate_additive.py && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json",
    "exit_code": 0,
    "evidence": "conductor/tracks/20270103-legacy-migrate-command/verification/phase-R2.md"
  },
  "deviations": [],
  "blockers": [],
  "notes": "N1 fixed by carrying bare NoSuchOption message instead of string-splitting suggestion text; 46 additive unittest cases OK, 98 CLI comparator vectors 0 mismatches, 551/551 Blood tests pass."
}
```
