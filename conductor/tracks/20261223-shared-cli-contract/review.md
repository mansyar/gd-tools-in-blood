# Review: Implement Shared CLI Contract for Config, Discovery, Exclusions, JSON Envelopes, and Exit Codes

- **Track:** `20261223-shared-cli-contract`
- **Type:** `feature`
- **Branch:** `feat/20261223-shared-cli-contract`
- **Range:** `80fa19ffe41407c4152c69f9259e32cd7fd87795..7869f8564383011622f815630cd9cf1ecb62e578`
- **Date:** `2026-12-23T16:50:41+07:00`
- **Verdict:** `BLOCK`

## Summary

The track implements the shared CLI/config/discovery/envelope contract with strong oracle-backed coverage, but two High parity defects block completion: invalid `test.runtime` values other than `"gut"` are accepted instead of rejected, and `lstat`-based path checks mishandle symlinked config/project paths. Medium findings cover control-character escaping, Pydantic error-location/repr fidelity, incomplete Click-style option syntax, the documented discovery traversal-order divergence, and missing pure-Blood coverage of the committed config matrix. Two Low documentation inaccuracies are recorded.

## Verification

Checks were reused from `verification/integrated.md` because no application or test code changed after integrated verification; the only post-checkpoint changes were under `conductor/`.

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (68 tests) | `verification/integrated.md`, Phase 5 checkpoint `0f64d5c` |
| coverage | n/a (not configured) | n/a | `conductor/workflow.md` |
| lint | `cd blood && blood lint` | pass (advice-only) | `verification/integrated.md`, Phase 5 checkpoint `0f64d5c` |
| typecheck | `cd blood && blood check` | pass | `verification/integrated.md`, Phase 5 checkpoint `0f64d5c` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass | `verification/integrated.md`, Phase 5 checkpoint `0f64d5c` |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | pass (478 goldens, 56 CLI vectors, 0 mismatches) | `verification/integrated.md`, Phase 5 checkpoint `0f64d5c` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P2.T2 | `project_root.blood`, `compat/goldens/contract/baseline.json`, compare-native | partial |
| FR-2 | P2.T1, P2.T2 | `config_tests.blood`, `config_handler_tests.blood`, baseline vectors | partial |
| FR-3 | P2.T1, P2.T2 | `config_tests.blood`, `config_handler_tests.blood`, baseline vectors | partial |
| FR-4 | P2.T1, P2.T2 | `config_tests.blood`, `config_command_tests.blood`, compare-native | partial |
| FR-5 | P2.T1, P2.T2 | `config_handler_tests.blood`, schema golden, compare-native | covered |
| FR-6 | P3.T1 | `discovery_tests.blood`, baseline discovery vectors, `docs/cli-contract.md` | partial |
| FR-7 | P4.T1, P4.T2 | `envelope_tests.blood`, `cli_tests.blood`, compare-native | partial |
| FR-8 | P4.T2 | `cli_tests.blood`, `main.blood`, compare-native | partial |
| FR-9 | P1.T1, P1.T2 | contract harness/tests, oracle verify, compare-native | covered |
| FR-10 | P5.T1, P5.T2 | `docs/cli-contract.md`, READMEs, boundary checks | partial |
| NFR-1 | P2.T1, P4.T2 | `blood check`, `package.blood`, README | covered |
| NFR-2 | P2.T1, P3.T1, P4.T2 | `main.blood`, `blood check`, `blood test` | covered |
| NFR-3 | P1.T1, P1.T2 | contract tests, oracle verify | covered |
| NFR-4 | P2.T1, P3.T1 | `discovery.blood`, `docs/cli-contract.md` | covered |
| NFR-5 | P1.T2, P5.T2 | Blood test/build, YAML check, verification docs | covered |
| NFR-6 | P1.T2, P5.T2 | oracle manifest check, boundary diff checks | covered |
| AC-1 | P2.T2 | `project_root.blood`, baseline vectors, compare-native | partial |
| AC-2 | P2.T1, P2.T2 | `config_tests.blood`, `config_handler_tests.blood`, baseline vectors | partial |
| AC-3 | P2.T1, P2.T2, P4.T2 | `config_handler_tests.blood`, compare-native, schema golden | partial |
| AC-4 | P3.T1 | `discovery_tests.blood`, baseline discovery vectors | partial |
| AC-5 | P4.T1, P4.T2 | `envelope_tests.blood`, `cli_tests.blood`, compare-native | partial |
| AC-6 | P4.T2 | `cli_tests.blood`, compare-native, smoke | partial |
| AC-7 | P1.T1, P1.T2 | contract tests, oracle verify, compare-native | covered |
| AC-8 | P5.T1, P5.T2 | Blood checks/build/smoke, workflow YAML/boundary checks | covered |

## Findings

### Critical

- <none>

### High

- **F1 — Arbitrary `test.runtime` strings are accepted**
  - **File:** `blood/packages/gdtools/config.blood:612-616, 804-817`
  - **What:** `parse_test_table` reads `test.runtime` with generic `str_field`, and `parse_config_text` only special-cases `runtime == "gut"`; any other value (for example `"python"`) is accepted as valid.
  - **Why:** Upstream `TestConfig.runtime` is `Literal["native"]`; Python rejects other values with a Pydantic `literal_error` (exit 1 from `config validate`, load failure from `config show`), while native accepts and renders them, violating FR-2 and AC-2.
  - **Fix:** After the GUT special case, reject non-`"native"` runtime values with a `literal_error` issue at `test.runtime` using Pydantic's message `Input should be 'native'`, value repr/input type, and preserved issue ordering.
  - **Requirement:** FR-2, AC-2
  - **Test gap:** Add pure-Blood tests and contract/oracle vectors for non-GUT invalid runtime values (string and non-string) covering `config show` error and `config validate` exit 1/data.

- **F2 — Path existence checks use `lstat` and reject symlinks**
  - **File:** `blood/packages/gdtools/config.blood:3-23, 843, 1165-1191`
  - **What:** `path_is_file` and `path_is_dir` use `std.sys.Fs.lstat` and compare `kind` directly, so symlinks are never treated as files or directories. Callers include `load_config`, `find_project_root`, `validate_paths`, `cli.validate_project_option`, and `config_schema_handler`.
  - **Why:** Upstream `Path.is_file()`/`is_dir()` follow symlinks. A symlinked `gd-tools.toml` is silently ignored (defaults loaded), and symlinked project roots or `project.godot` are rejected, violating FR-1, FR-2, FR-3 and AC-1..AC-3.
  - **Fix:** Implement `path_is_file`/`path_is_dir` with symlink-following stat (e.g., `std.sys.Fs.stat_follow_os` as discovery already does). Keep `lstat` only where discovery's no-symlink-directory-recursion rule needs it.
  - **Requirement:** FR-1, FR-2, FR-3
  - **Test gap:** Add pure-Blood tests for symlinked `gd-tools.toml`, `project.godot`, `--project` directory, and symlinked binary/test_dirs warning behavior; ideally matching contract vectors.

### Medium

- **F3 — JSON/TOML serializers do not escape all C0 control characters**
  - **File:** `blood/packages/gdtools/config.blood:166-173, 1029-1033` (also `envelope.blood:31-38`)
  - **What:** `json_escape` only escapes backslash, double quote, newline, CR, and tab; other control characters such as `\b`, `\f`, and U+0000..U+001F are emitted raw.
  - **Why:** Python `json.dumps(ensure_ascii=False)` escapes all C0 controls, and `tomli_w` escapes them in TOML basic strings; native output becomes invalid or byte-divergent for valid TOML inputs containing escapes such as `\b` or `\u0008`.
  - **Fix:** Extend the shared JSON escape helper (reused by `envelope.blood`) to encode all bytes `< 0x20` per Python rules (`\b`, `\f`, `\n`, `\r`, `\t`, else `\u00XX`), and use TOML-appropriate escaping in `push_toml_string`.
  - **Requirement:** FR-4, FR-7, NFR-3
  - **Test gap:** Add byte-level serializer tests for quote, backslash, newline, `\b`, and `\u0001` across JSON, TOML, and envelope output.

- **F4 — Non-table section errors use model class names as locations**
  - **File:** `blood/packages/gdtools/config.blood:544-553, 582, 670, 692, 735`
  - **What:** `ensure_table` receives the model class name as its section argument for `godot`/`lint`/`format`/`coverage`, so non-table errors report loc `LintConfig` instead of `lint` (etc.); `test` is special-cased correctly.
  - **Why:** Pydantic reports `model_type` errors at the lowercase field location, so `config validate` schema errors and `config show` summaries diverge from the oracle for e.g. `lint = "bad"`.
  - **Fix:** Separate the error location key from the model class name in `ensure_table` (e.g., `ensure_table(raw, "lint", "LintConfig", issues)`), using the lowercase key as `issue.loc`.
  - **Requirement:** FR-2, AC-2
  - **Test gap:** Add pure-Blood tests and config oracle vectors for non-table values in `godot`, `lint`, `format`, `coverage`, and `test` asserting loc and Pydantic summary output.

- **F5 — Python repr emulation is incomplete**
  - **File:** `blood/packages/gdtools/config.blood:175-236`
  - **What:** `python_str_repr` always wraps values in single quotes and only escapes backslash and single quote; Python repr chooses double quotes when a string contains a single quote but no double quote, escapes newlines/tabs/control characters, and applies those rules recursively to containers.
  - **Why:** Pydantic error `input_value` fields use Python repr; invalid values containing single quotes, newlines, tabs, or nested containers produce wrong bytes and can break the one-error-per-line summary format, violating FR-2/FR-4.
  - **Fix:** Implement Python-compatible string repr quoting/escaping rules and apply recursively to tables/arrays; verify float formatting matches Python repr for common values.
  - **Requirement:** FR-2, FR-4
  - **Test gap:** Add tests with invalid values containing single quotes, double quotes, newlines, tabs, and nested tables/lists for both validate error text and show Pydantic summary.

- **F6 — CLI option parsing diverges from Click waiting on `=` values, `-h`, and `--`**
  - **File:** `blood/packages/gdtools/cli.blood:158-217, 262-293, 368-389`
  - **What:** The custom parser accepts `-h` as a help alias at root/config levels (upstream Click defines only `--help`), rejects long-option equals syntax such as `--project=DIR`, `--format=toml`, and `--output=PATH`, and treats `--` end-of-options as an unknown option.
  - **Why:** These are user-visible contract differences: `--json --project=/tmp/proj config show` succeeds upstream but emits `NoSuchOption` exit 2 natively; `-h` differs; `--` is mishandled. Violates FR-8 and AC-6.
  - **Fix:** Split long options on optional `=value`, support attached short-option values where Click does, handle `--` as end-of-options, and remove `-h` aliases to match Click's configured help option.
  - **Requirement:** FR-8, AC-6
  - **Test gap:** Add CLI vectors and unit tests for `--project=DIR`, `--format=toml`, `--output=PATH`, `-h` root/config, and `--` terminator in human and root-JSON modes.

- **F7 — Discovery production listing order is sorted, not raw OS traversal order**
  - **File:** `blood/packages/gdtools/discovery.blood:275-283, 359-362, 389-397`
  - **What:** Production discovery uses `std.sys.Fs.list`, which returns name-sorted entries on Linux, while Python preserves raw `os.walk`/`os.scandir` order; only tests inject oracle order through `discover_gd_files_in_with`.
  - **Why:** FR-6/AC-4 require source traversal order; three committed discovery goldens encode raw oracle order. Contents, exclusions, and dedup match, and the divergence is documented in `docs/cli-contract.md`, but traversal order is only partially matched.
  - **Fix:** Either provide raw directory enumeration that preserves filesystem listing order, or formally re-scope/record the traversal-order divergence as an explicit accepted deviation; add a production-API test asserting the chosen ordering contract.
  - **Requirement:** FR-6, AC-4
  - **Test gap:** Add a production-API discovery test asserting the chosen ordering contract; if raw order is required, add an integration test against a fixture whose creation order differs from name order.

- **F8 — Pure-Blood tests do not cover the full committed config/root matrix**
  - **File:** `blood/packages/gdtools/config_tests.blood:146-312`
  - **What:** Plan task P2.T2.1 requires testing all oracle config/root vectors in pure Blood, but tests cover selected hand-written cases rather than the full 23-case committed config matrix; missing categories include invalid non-GUT runtime values, non-table sections, Pydantic repr/escaping edges, and several coercion/range/error-order combinations.
  - **Why:** `compare-native` only executes 56 CLI vectors; the 23 library config vectors are verified only by the Python oracle itself, so native config parity regressions like F1/F4/F5 can ship undetected.
  - **Fix:** Add table-driven or individual pure-Blood tests mirroring each committed config/project-root vector (status, config/error payload, exact Pydantic summary strings) plus negative cases for F1/F4/F5 surfaces.
  - **Requirement:** FR-2, AC-2, P2.T2.1
  - **Test gap:** Port the remaining committed config vectors into `config_tests.blood` and add the missing parity cases identified above.

### Low

- **F9 — README lists invalid `--format json` option**
  - **File:** `blood/README.md:78-79`
  - **What:** README says `config show` accepts `--format toml|json`; in reality `--format` accepts only `toml`, JSON output is the separate `--json` flag, and `--format json` is rejected.
  - **Why:** Contradicts `docs/cli-contract.md`, help text, and CLI behavior.
  - **Fix:** State that `config show` accepts `--format toml` or `--json` (mutually exclusive).
  - **Requirement:** FR-10
  - **Test gap:** none

- **F10 — CLI contract doc omits `-p` option spelling in missing-value error**
  - **File:** `docs/cli-contract.md:51-52`
  - **What:** Doc states `--project`/`-p` without a value exits 2 with `Option '--project' requires an argument.`, but native emits the option spelling used (for `-p`, `Option '-p' requires an argument.`).
  - **Why:** Minor documentation inaccuracy.
  - **Fix:** Document the message as `Option '<option>' requires an argument.` or show both spellings.
  - **Requirement:** FR-10
  - **Test gap:** none

## Overrides

- <none>

## Plan compliance

All five planned phases are `verified` with checkpoints and evidence; every task and sub-task is checked and implemented. The only out-of-Touches change was the reported `compat/src/gdtools_oracle/compare_native.py` relative-binary resolution fix accepted in Phase 4. Review fix phase R1 is required for F1–F6 and F8–F10; F7 is tracked as deferred Medium debt pending a directory-enumeration capability decision.

## Out of scope

- Exact human/table/help output parity beyond meaning-equivalence (spec Out of Scope).
- Parser, linter, formatter, test-runner, coverage, watch, doctor, and version command semantics.
- Windows/macOS runtime validation (RM-18).

## Debt

- **F7** — Deferred Medium: production raw OS directory enumeration order requires a filesystem capability/API decision (e.g., Libc/FFI) outside minimal capabilities; documented divergence retained and roadmap follow-up to be captured. Issue link: unavailable (repository has no configured remote/issue tracker).

## Doc sync

`pending` — `docs/cli-contract.md` and `blood/README.md` will be updated for F9/F10 during review fixes; post-review sync will finalize.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 2 | 6 | 2 | 0 |
