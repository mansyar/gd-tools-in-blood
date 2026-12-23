# Phase R1 Verification — Review Fixes (F1–F10)

- **Track:** `20261223-shared-cli-contract`
- **Phase:** R1 (R1.T1, R1.T2, R1.T3)
- **Branch:** `feat/20261223-shared-cli-contract`
- **Base:** `fb0f9b6` (`conductor(review): Add review fixes phase for track '20261223-shared-cli-contract'`)
- **Commits:**
  - `fd6df87` — `fix(config): match pydantic validation, repr, escaping, and symlink path parity`
  - `a2e36ca` — `fix(cli): match click option forms and end-of-options behavior`
  - `604a1a1` — `test(discovery): assert sorted production order and refresh contract docs`
- **Result:** verified (full verification command exited 0)
- **Uncommitted evidence:** this file (left for the primary agent)

## Verification command

Run synchronously from repository root exactly as specified in the phase brief:

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml
```

Overall exit code: **0**

| Check | Exit | Summary |
| --- | --- | --- |
| `blood check` | 0 | `ok: check` |
| `blood lint` | 0 | Advice-only `needless_clone` lints; no warnings/errors. |
| `blood test` | 0 | `ok listed=0 picked=73 executed=47 passed=73 failed=0 skipped=0 refused=0 cached=26` |
| `blood build gdtools.main -o .blood/bin/gdtools` | 0 | Built native binary. |
| `.blood/bin/gdtools --smoke` | 0 | `gdtools-dev-smoke-ok` |
| `gdtools_oracle generate` | 0 | `status: ok`, `total: 478`, `written: 0` after committed goldens; only `compat/goldens/contract/baseline.json` regenerated for this phase (`schema.json` unchanged). |
| `gdtools_oracle verify` | 0 | `{"checked": 478, "command": "verify", "mismatches": [], "status": "ok"}` |
| `unittest discover -s compat/tests` | 0 | `Ran 68 tests` — `OK` |
| `compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "command": "compare-native", "mismatches": [], "status": "ok"}` |
| YAML parse of `.github/workflows/ci.yml` | 0 | Workflow YAML parses. |
| `git diff --check` | 0 | No whitespace errors. |
| Protected-path diff vs `main` | 0 | `gd-tools/`, `blood/packages/gdscript`, `blood/packages/gdtoolkit`, and `.github/workflows/ci.yml` unchanged. |

## Matrix counts

- Blood tests: **73 passed, 0 failed** (47 executed, 26 cached); added/extended F1–F8 pure-Blood tests.
- Contract oracle goldens: **478** (`generate` written 0, `verify` mismatches 0).
- CLI contract vectors: **98** (was 56; all 56 existing vectors preserved):
  - `config_show`: 27
  - `config_validate`: 30
  - `config_schema`: 10
  - `root_cli`: 31
  - strict stdout: 73; exit-only stdout: 25; expected-files vectors: 4.
- Config baseline cases: **32** (was 23; full original 23-case matrix retained plus F1/F3/F4/F5/F2 additions).
- Project-root cases: **6** (was 4; original 4 retained plus F2 symlinked `project.godot` cases).
- Discovery cases: **20** (unchanged; F7 divergence test is a production-API pure-Blood test and docs update, not a new raw-order golden).
- Schema bytes: **8621**, SHA-256 unchanged.

## Findings disposition

| Finding | Disposition | Evidence |
| --- | --- | --- |
| F1 | **Fixed** | `config.blood` validates every non-`native` `test.runtime` value (string and non-string) with Pydantic `literal_error` at loc `test.runtime` (`Input should be 'native'`), preserving issue order and gut special case. Pure-Blood tests cover string/non-string/order/gut; oracle config-load and CLI show/validate vectors cover `"python"` string and `5` int. |
| F2 | **Fixed** | `path_is_file`/`path_is_dir` use symlink-following `std.sys.Fs.stat_follow_os` with IoError→false. Fixes symlinked `gd-tools.toml`, `project.godot` (explicit/upward), `--project` dirs, configured binary/dirs, and schema output parent checks. Discovery keeps no symlink-directory recursion. Added pure-Blood TempDir+symlink tests and oracle symlink vectors/cases (config, project root, validate_paths, CLI project/config/paths, schema blocker). |
| F3 | **Fixed** | Shared `json_escape` now escapes all C0 controls per Python (`\b`, `\f`, `\n`, `\r`, `\t`, `\u00xx`), envelope uses `ensure_ascii=False` raw UTF-8, config JSON uses `json_escape_ascii` matching Python `format_config_json` (`ensure_ascii=True`), and `toml_escape` matches `tomli_w` (raw tab, short escapes, `\u00xx`, DEL, raw UTF-8). Byte tests and oracle format cases cover quote/backslash/newline/`\b`/`\f`/`\u0001` and unicode. |
| F4 | **Fixed** | `ensure_table` separates lowercase location key from model class name; all five sections (`godot`, `test`, `lint`, `format`, `coverage`) report `model_type` at lowercase loc with `instance of <ModelClass>` message in Pydantic field order. Tests and oracle config/CLI vectors cover all five non-table sections. |
| F5 | **Fixed** | `python_str_repr` now implements Python quote choice and escapes; recursive `push_value_repr` handles nested dicts/lists and Python float exponent spelling (`python_float_text`) used in repr, config JSON, and TOML. Tests and oracle repr/float cases cover quote selection, controls, nested values, and exponent formatting. |
| F6 | **Fixed** | `cli.blood` supports long `=` forms, attached short values, combined short clusters, `--` end-of-options at root/config/leaf levels, removes `-h`, updates root JSON/command scanning, and matches Click error/exit behavior (including `UsageError`→exit 2). `envelope.blood` source exit map updated. Existing 56 vectors preserved; 42 new oracle vectors and pure-Blood cli tests cover human and root-JSON modes. |
| F7 | **Fixed (frozen decision)** | No capabilities/FFI/Libc expansion. Production discovery remains `std.sys.Fs.list` name-sorted; added public `discover_gd_files` production-API test asserting deterministic sorted order on non-lexicographic creation fixture. `docs/cli-contract.md` explicitly documents sorted production order and why raw-order oracle goldens use injected order, tracking FR-6/AC-4 partial as Medium debt. |
| F8 | **Fixed** | Ported full committed baseline config matrix (23 original + 9 new = 32 cases) and project-root matrix (4 original + 2 symlink = 6 cases) into `config_tests.blood`/`project_root.blood`, including representative config/error payloads, exact Pydantic summaries, path warnings, and F1/F4/F5 edges. |
| F9 | **Fixed** | `blood/README.md` now states `config show` accepts `--format toml` or `--json` (mutually exclusive) and `--format` only accepts `toml`. |
| F10 | **Fixed** | `docs/cli-contract.md` documents missing option value as `Option '<option>' requires an argument.` with both `--project` and `-p` spellings and covers `--format`, `--output`, `-o`; option syntax/error docs updated for F6. |

## Scope, capability, and product-boundary audit

- **Touches compliance:** changed files are limited to allowed paths: `blood/packages/gdtools/{config,config_tests,config_handler_tests,project_root,envelope,cli,cli_tests,discovery_tests}.blood`, `compat/src/gdtools_oracle/contract_baselines.py`, `compat/tests/test_contract.py`, `compat/goldens/contract/baseline.json`, `docs/cli-contract.md`, `blood/README.md`, `compat/README.md`, plus this uncommitted evidence file.
- **Unchanged protected state/content:** no edits to Conductor state (`plan.md`, `metadata.json`, `review.md`, `spec.md`, etc.), `gd-tools/`, `blood/packages/gdscript/`, `blood/packages/gdtoolkit/`, `.github/workflows/ci.yml`, or `blood/packages/gdtools/package.blood`.
- **No capability/FFI expansion:** product code remains pure Blood using existing `std.sys.Fs`; no FFI, Libc, Python, subprocess, or network mechanisms introduced. `ensure_table`/config/CLI changes do not add dependencies; discovery API remains minimal.
- **Goldens generated, not hand-edited:** `compat/goldens/contract/baseline.json` was regenerated via `compat/.venv/bin/python -m gdtools_oracle generate`; `schema.json` unchanged.
- **Oracle behavior checks:** `generate` `written: 0`, `verify` 0 mismatches, compat unit tests 68 OK, native `compare-native` 98/98 vectors 0 mismatches.

## Deviations

- None in file scope. Note: F3 shared `json_escape` leaves non-ASCII raw UTF-8 (`ensure_ascii=False`, used by envelope), while `format_config_json` uses a separate `json_escape_ascii` helper to match the pinned Python oracle's default `json.dumps` (`ensure_ascii=True`); both behaviors are covered by oracle cases.

## Notes

- All work stayed on `feat/20261223-shared-cli-contract`; no push/reset/switch/merge/tag operations.
- Evidence file intentionally left uncommitted.

## Primary verification

Primary independently ran `phase_guard.py --track 20261223-shared-cli-contract --phase R1 --reported-commits fd6df87,a2e36ca,604a1a1`:
- `ok: true`, phase base `fb0f9b6`, head `604a1a1`, all 14 changed files in Touches, no state/secret violations, `can_squash: true`.
- Scope review confirmed no product capability/FFI changes and no protected-path edits.

Primary reran the exact Phase R1 verification command from repository root:
```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml
```
Exit code: **0**.
- `blood check`: `ok: check`.
- `blood lint`: exit 0, advice-only `needless_clone` diagnostics.
- `blood test`: 73 passed, 0 failed.
- Build succeeded; `--smoke` printed `gdtools-dev-smoke-ok`.
- Oracle `generate`: `total: 478`, `written: 0`.
- Oracle `verify`: `checked: 478`, `mismatches: []`.
- Compat unittest: `Ran 68 tests`, `OK`.
- `compare-native`: `checked: 98`, `mismatches: []`.
- Workflow YAML parse, `git diff --check`, and protected-path diff all exited 0.

Disposition: all findings F1–F10 addressed per evidence; F7 retains the documented sorted-order divergence with explicit production-API test and Medium debt tracking by the primary. Phase R1 accepted for delta re-review.
