# Phase 2 Verification — Native Config Model, Project Root, and Config Command Handlers

- **Track:** `20261223-shared-cli-contract`
- **Phase:** `2` — Native Config Model, Project Root, and Config Command Handlers
- **Date:** 2026-12-23
- **Branch:** `feat/20261223-shared-cli-contract`
- **Base commit:** `fedea4a58eb7924d47d046fb51ebe06ebc3dec4d`
- **Head commit:** `88c12816c46c1af4bc81e7f42d16e5a860513ed0`
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static / check | `cd blood && blood check` | 0 | `ok: check` |
| Static / lint | `cd blood && blood lint` | 0 | Passed with advice-only diagnostics (no warnings/errors) |
| Unit | `cd blood && blood test` | 0 | `27 passed, 0 failed` (`executed=6`, `cached=21`; full workspace tests) |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | Built `gdtools.main` |
| Smoke | `cd blood && .blood/bin/gdtools --smoke` | 0 | `gdtools-dev-smoke-ok` |
| Contract goldens | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked=478`, `status=ok`, no mismatches |
| Compatibility oracle tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 68 tests ... OK` |

The exact combined verification command was run synchronously in the foreground:

```text
cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke
```

It exited `0`.

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | Explicit valid `--project`, explicit invalid/missing `project.godot`, upward discovery, and missing-root errors match oracle goldens and exit codes. | `project_root.blood` (`find_project_root`, `ConfigError`, path helpers), project-root tests in `blood test`; implementation follows pinned Python `project_root.py` semantics and messages. | Verified |
| AC-2 | Defaults, valid/partial/invalid TOML, unknown keys, `$schema`, coercion edges, `test.runtime="gut"`, coverage format/min/max rules, path warnings, and source exit codes match pinned Python oracle. | `config.blood` (`parse_config_text`, `load_config`, validation/coercion issues, `validate_paths`, `format_pydantic_issues`), `config_tests.blood`; 27 Blood tests passing; goldens unchanged and verified. | Verified |
| AC-3 | `config show`, `config validate`, and `config schema` (including `--output`/`-o`) exact JSON/TOML/schema bytes, data payloads, file effects, and exit codes match goldens; human output is meaning-equivalent. | `config_handlers.blood` (`ConfigShowResult`, `ConfigValidateResult`, `ConfigSchemaResult`, handler functions), `config_schema.blood` exact 8621-byte schema text, handler tests in `config_handler_tests.blood`; 27 Blood tests passing. | Verified |
| NFR-1 | Shipped product code is pure Blood with no Python, subprocess, network, or telemetry. | All new modules under `blood/packages/gdtools/` are pure Blood using `std.*` and `pkg/toml`. | Verified |
| NFR-2 | Minimal explicit Blood capabilities; config/discovery commands do not mutate project files except explicit `config schema --output`. | Only `needs { std.sys.Fs }` for filesystem access; config show/validate read-only; schema handler writes only when an output path is given. | Verified |
| NFR-4 | Avoid Unix-only path assumptions and preserve Windows-compatible path handling. | Uses `std.path.join`, `parent`, `resolve`, `is_abs`, and path-kind checks instead of shell/Unix-only commands. | Verified |
| FR-1 | Resolve project root from explicit `--project` or upward walk; invalid/missing root produces `ConfigError`. | `project_root.blood`; project-root tests in `blood test`. | Verified |
| FR-2 | Load `gd-tools.toml` with exact defaults, missing-file defaults, unknown-key/extra-field rejection, `$schema`, Pydantic-compatible coercions/messages, `test.runtime="gut"`, and coverage rules. | `config.blood`; `config_tests.blood`; `pkg/toml` dependency declared with `source: .Blood`; lock already pinned. | Verified |
| FR-3 | Advisory path warnings in source-compatible order and payloads, with fatal schema errors and advisory warnings separated. | `validate_paths`, `validate_issue_message`, `validate_config_text`; path warning tests. | Verified |
| FR-4 | `config show` exact JSON/TOML bytes, human output, and mutually exclusive `--format`/`--json` failure behavior. | `config_handlers.blood` and `format_config_json`/`format_config_toml`/`format_config_table`; handler and serializer tests. | Verified |
| FR-5 | `config schema` deterministic JSON Schema matching pinned Pydantic output; `--output`/`-o` creates parent directories and writes exact schema text; write failures exit 2 with source-compatible message. | `config_schema.blood` exact 8621-byte schema, `config_schema_handler`, handler tests including write success/failure. | Verified |

## Evidence Paths

- `blood/packages/gdtools/package.blood` — adds `Dep { name: "toml", source: .Blood }`
- `blood/packages/gdtools/config.blood`
- `blood/packages/gdtools/config_schema.blood`
- `blood/packages/gdtools/config_tests.blood`
- `blood/packages/gdtools/project_root.blood`
- `blood/packages/gdtools/config_handlers.blood`
- `blood/packages/gdtools/config_handler_tests.blood`
- `compat/goldens/contract/baseline.json` — unchanged oracle baseline (478 goldens verified)
- `compat/goldens/contract/schema.json` — unchanged exact schema golden

## Deviations

- Split handler-specific tests into `blood/packages/gdtools/config_handler_tests.blood` so the `P2.T1` model/serializer/schema commit can build without the `P2.T2` handler module. Path is within `config*.blood`.
- Placed shared `path_is_file`/`path_is_dir` helpers in `config.blood` (within the `config*.blood` touch) so `P2.T1` is self-contained; `project_root.blood` in `P2.T2` reuses them via the shared namespace.
- `blood/package.lock` was not modified because `pkg/toml` was already pinned and present in the lock; no lockfile changes were needed.
- `blood/packages/gdtools/main.blood` was intentionally not wired in Phase 2; CLI dispatch/envelope finalization remains Phase 4.

## Notes

- `blood lint` exits `0`; its output contains advisory diagnostics only (including pre-existing dependency advice), with no lint warnings on the new package code after fixes.
- Existing 68 compatibility oracle tests and 478 goldens remain green and unmodified.
- The temporary `config_probe.blood` file used during parser investigation was removed before commits.
- Evidence file is left uncommitted for the primary agent's state commit.

## Primary verification

- **Verified by:** primary agent, 2026-12-23T15:57:46+07:00
- **Commands:** `phase_guard.py --track 20261223-shared-cli-contract --phase 2 --reported-commits 7aabf3a,88c1281` returned `ok: true` with only in-touches files (`config*.blood`, `project_root.blood`, `package.blood`), no state violations, and reported commits squashable (`7aabf3a`, `88c1281`).
- **Verification rerun:** `cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` exited `0` (`ok: check`; lint advice-only; `27 passed, 0 failed`; build succeeded; `gdtools-dev-smoke-ok`).
- **Scope review:** reviewed `package.blood`, `config.blood`, `config_schema.blood`, `config_handlers.blood`, `project_root.blood`, and both test files. Product code is pure Blood with `std.*` + locked `pkg/toml`, no Python/subprocess/network; package lock unchanged because `pkg/toml` was already pinned. Config handlers expose result structs/functions for Phase 4 CLI wiring; `main.blood` remains untouched as planned.
- **Evidence:** `compat/goldens/contract/{baseline,schema}.json` unchanged; subagent also reported oracle verify `checked=478`, no mismatches, and 68 compat tests passing.
