# Phase 3 Verification — Bundled Addon Assets, Protocol Models, and Result/JUnit Shaping

- Track: `20261224-native-test-runner-vertical-slice`
- Phase: `3`
- Date: `2026-12-24`
- Branch: `feat/20261224-native-test-runner-vertical-slice`
- Base commit: `edec83329b54f7e79cda23891d8beb98f925c5ad`
- Head commit: `7298c67`
- Result: `verified`

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Typecheck | `cd blood && blood check` | 0 | `ok: check` |
| Lint | `cd blood && blood lint` | 0 | Advice-only: `needless_clone` in new and pre-existing test files, `unmarked_copy` for `NativeResultSummary`/`runtimeprobes.ProbeHarness`, `swappable_str_params` for `native_result_detail`; zero `warning lint[...]` lines |
| Unit tests | `cd blood && blood test` | 0 | `ok listed=0 picked=183 executed=56 passed=183 failed=0 skipped=0 refused=0 cached=127` |
| Addon generator check | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`, `mode: check`; all nine `.gd` digests equal the committed `addon_files` golden entries and the module stamps the Blood package version |
| Addon asset tests | `compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_addon_assets.py' -v` | 0 | `Ran 9 tests` — `OK` |
| Addon comparator tests | `compat/.venv/bin/python -m unittest discover -s compat/tests -p 'test_test_runner_compare.py' -v` | 0 | `Ran 9 tests` — `OK` (includes `test_addon_expectations_skip_the_version_marker`, `test_installed_marker_is_pinned_to_the_blood_version`) |
| Oracle goldens | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `{"checked": 481, "mismatches": [], "status": "ok"}` |
| Oracle unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 95 tests in 304.563s` — `OK` (84 pre-existing + 9 addon-asset + 2 new comparator tests) |
| Golden drift | `git diff --exit-code edec8332..HEAD -- compat/goldens` | 0 | No committed golden changed in this phase |
| Snapshot guard | `git diff --exit-code edec8332..HEAD -- gd-tools` | 0 | The read-only upstream snapshot is untouched |

Full verification command (run synchronously in foreground against the phase
head tree, exit 0):

```sh
cd blood && blood check && blood lint && blood test && cd .. && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests
```

Observed output: `ok: check`; lint advice only (exit 0); `blood test`
`picked=183 executed=56 passed=183 failed=0`; oracle verify
`"checked": 481, "mismatches": [], "status": "ok"`; `Ran 95 tests … OK`.
The chain was re-run on the rework tree (head `7298c67`) and again exited
`0`.

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-4 (protocol subset) | Protocol v4 fixtures validate strict manifest/preflight/result parsing, unknown-field rejection, and status/exit consistency | `blood/packages/gdtools/test_protocol.blood` (strict `extra=forbid` key rejection, enum validation for runtime/execution/test/run/preflight statuses, `timeout_seconds > 0`, `retries >= 0`, protocol version 4, non-empty/unique parameter names with row-length and index checks, `res://` resource paths rejecting `.`/`..` segments and foreign schemes, `NativeSuite.batch_eligible`); `test_protocol_tests.blood` pins every validation message (`s.integration.scene: path segments must not be '.' or '..': "res://a/../b.tscn"`, `t: timeout_seconds must be greater than 0.`, `params: parameter value set 0 has 1 values; expected 2`, `native manifest.runtime: runtime must be one of native, gut`, unknown-key cases); env/argv/status-exit-mismatch fixtures are phase 4 | verified (subset) |
| AC-6 | Generated addon constants are deterministic and byte-identical to all 9 upstream files; auto-sync tests cover missing copy, untouched identical mtime, modified backup+overwrite+warning, `_version.txt` first/matching update, idempotent second run, stale-file preservation, and I/O errors | `compat/src/gdtools_oracle/addon_assets.py` + `compat/tests/test_addon_assets.py` (9 tests: determinism, `NATIVE_TEST_ADDON_FILES` order, embedded bytes equal the snapshot bytes, embedded SHA-256/size equal the committed golden `addon_files`, version marker is the Blood `gdtools` package version parsed from `blood/packages/gdtools/package.blood` and therefore differs from the upstream golden stamp, committed module current, drift/gap detection, write idempotence) and `addon-assets --check` above; `blood/packages/gdtools/test_addon.blood` + `test_addon_tests.blood` (fresh install of 9 assets + `_version.txt`, per-asset bytes, idempotent rerun with inode and mtime preserved, modified asset backed up to `.backups/<name>.bak` with the pinned warning, version-marker repair, unmanaged/`project.godot`/stale files preserved, last asset is a directory → `unable to read <path>: …`, `GdToolsError`, exit 2, no `_version.txt` written) | verified |
| AC-7 | JUnit and root JSON goldens check XML declaration/elements/properties/failure diagnostics/flaky attempts, payload key order, compact failures (collapse/truncation/location/snippet), zeroed error payloads, and human output separation | `blood/packages/gdtools/test_results.blood` + `test_results_tests.blood`: JUnit bytes equal the committed `junit/pass_fail_skip_flaky.xml` and `junit/with_artifact_index.xml` (single-quoted declaration, `<testsuites>`, one `gd-tools-native` suite with counts/`%.6f` time, `<properties>` for the artifact index, per-testcase `classname`/`name`/`time`, flaky `properties`, `<failure message=…>` text with sorted-KEY diagnostics JSON, `<skipped>`, atomic write through a neighbour temp file); payload JSON matches the golden `result_payloads` byte-for-byte in key order `status,total,passed,failed,skipped,duration,junit_xml_path,coverage_data_path,artifact_index_path,failures` and the zeroed `error_payload`; compact failure key order `suite,test,message[,location][,snippet]`, first-line collapse with `…` at 120/200, `location` rendering (`file:line`/`file`/`line N`), `format_compact_failure` line; human formatter assertions cover the table/summary lines, `Run artifacts:`, `✗ suite.name: <message>` plus `Diagnostics: {sorted json}`, bounded Godot stdout/stderr at 5000 bytes plus `\n... (truncated)`, the slowest-tests table, the footer, and the compact single-line mode; `--json` routing hook `native_results_stream(json_mode)` yields stdout/stderr streams | verified |
| AC-8 (helper subset) | Status/exit helper surface for the exit-code matrix | `native_overall_status` precedence `error > failed > passed` (with `failed`/`timeout`/`crashed` folding into failed), `native_payload_status`, `native_test_status_bucket`/`native_status_bucket_text` (`passed`→pass, `skipped`/`pending`→skip, else fail), `native_is_flaky` (passed with `attempts > 1`), `AddonError` → `GdToolsError`/exit 2, `ProtocolError` → `ConfigError`/exit 2; the CLI-level exit matrix itself is phase 5 | verified (subset) |
| NFR-1 | No Python/`compat/`/`gd-tools/` runtime dependency; assets generated at development time only | The product modules embed the addon as Blood raw strings and never read the upstream tree; the generator is a dev-only `gdtools_oracle` subcommand; the generated header and the new modules name the generator (not a language runtime or harness path) in their own text; `native_write_junit_xml`/`atomic_write_*` use `std.sys.Fs` only. Remaining `python`/`compat` matches inside `test_addon_assets.blood` are bytes of the upstream GDScript payload that FR-12 requires verbatim | verified |
| NFR-2 | Deterministic ordering and atomic writes via a neighbour temp file plus replace | Generated module bytes are stable and write-idempotent (`written: false` on rerun); validation rejects nothing nondeterministic; JSON/JUnit bytes are pinned by golden equality; `test_io.blood` + `test_io_tests.blood` cover parent-directory creation, atomic JSON/text/bytes writes, no temp residue, and `write_durable(…, .Stable)` fsync path | verified |
| NFR-5 | Malformed input and I/O failures produce structured errors, not panics, with correct exit codes | `test_protocol_tests.blood` pins malformed JSON, missing/typed-wrong fields, unknown keys, bad enums, bad parameters and bad resource paths as `ConfigError`/exit 2; `test_addon_tests.blood` pins the deployment failure message and exit 2 with no partial `_version.txt`; `test_io.blood` maps `std.sys.IoError` into the same error type | verified |
| NFR-7 | Asset integrity checked byte-for-byte; backups never clobber unrelated files | `addon-assets --check` recomputes and compares every embedded asset against the snapshot and the committed golden hashes (SHA-256/size per file, e.g. `gd_tools_mock.gd` `d30f9bee…fce0`/19474, `gd_tools_test.gd` `2cb7354f…3b5d`/88425); backups only ever write `addons/gd-tools-test/.backups/<name>.bak`, and unmanaged/stale files are preserved by test | verified |

## Task Mapping

| Task | Files | Commits |
| --- | --- | --- |
| P3.T1.1 | `compat/src/gdtools_oracle/addon_assets.py`, `compat/src/gdtools_oracle/cli.py`, `compat/tests/test_addon_assets.py`, `blood/packages/gdtools/test_addon_assets.blood` | `3392c36` |
| P3.T2.1 | `blood/packages/gdtools/test_io.blood`, `test_io_tests.blood`, `test_protocol.blood`, `test_protocol_tests.blood` | `04eb3c4` |
| P3.T3.1 / P3.T3.2 | `blood/packages/gdtools/test_results.blood`, `test_results_tests.blood` | `d6c1f2c` |
| P3.T1.2 | `blood/packages/gdtools/test_addon.blood`, `test_addon_tests.blood` | `1c507ee` |
| Lint cleanup (all tasks) | `test_protocol.blood`, `test_results.blood`, `test_addon.blood`, `test_addon_tests.blood`, `test_results_tests.blood`, `test_protocol_tests.blood` | `0f5a5f7` |
| NFR-1 wording + module regeneration | `compat/src/gdtools_oracle/addon_assets.py`, `test_addon_assets.blood`, `test_protocol_tests.blood`, `test_results.blood`, `test_results_tests.blood` | `d588511` |
| Rework: Blood package version marker | `compat/src/gdtools_oracle/addon_assets.py`, `blood/packages/gdtools/test_addon_assets.blood`, `compat/src/gdtools_oracle/test_runner_compare.py`, `compat/tests/test_addon_assets.py`, `compat/tests/test_test_runner_compare.py` | `7298c67` |

## Evidence Paths

- `blood/packages/gdtools/test_addon.blood`
- `blood/packages/gdtools/test_addon_tests.blood`
- `blood/packages/gdtools/test_addon_assets.blood` (generated, 6814-line/227 KB module holding the 9 assets verbatim)
- `blood/packages/gdtools/test_io.blood`
- `blood/packages/gdtools/test_io_tests.blood`
- `blood/packages/gdtools/test_protocol.blood`
- `blood/packages/gdtools/test_protocol_tests.blood`
- `blood/packages/gdtools/test_results.blood`
- `blood/packages/gdtools/test_results_tests.blood`
- `compat/src/gdtools_oracle/addon_assets.py`
- `compat/src/gdtools_oracle/cli.py` (`addon-assets [--check]` subcommand)
- `compat/src/gdtools_oracle/test_runner_compare.py` (nine `.gd` files by hash/size plus the separate `_version.txt` marker pin)
- `compat/tests/test_addon_assets.py`
- `compat/tests/test_test_runner_compare.py`
- `compat/goldens/test_runner/baseline.json` and `compat/goldens/test_runner/junit/*.xml` (read-only pinned expectations; unchanged upstream provenance)

## Deviations

| File | Reason |
| --- | --- |
| `blood/packages/gdtools/test_addon.blood`, `blood/packages/gdtools/test_addon_assets.blood`, `compat/src/gdtools_oracle/addon_assets.py`, `compat/src/gdtools_oracle/test_runner_compare.py` | **Accepted divergence from the upstream Python installer**: the deployed `addons/gd-tools-test/_version.txt` holds the Blood `gdtools` package version — `0.1.0\n` (6 bytes, sha256 `59854984853104df5c353e2f681a15fc7924742f9a2e468c29af248dce45ce03`) — not upstream's `gd_tools.__version__` (`1.0.0\n`). `spec.md` line 133 and plan P3.T1.2 pin the Blood package version, and the byte-for-byte requirement of FR-12/FR-13 covers the nine `.gd` addon files only, which are still embedded verbatim (`addon-assets --check` proves every SHA-256/size equals the snapshot and the committed golden). The generator reads the version from a single deterministic source, `blood/packages/gdtools/package.blood` (`blood_package_version()`), and its docstrings plus the generated header record the divergence. The compat comparator handles the marker separately: `addon_expectations()` drops `_version.txt` from the golden map so the nine `.gd` files keep being compared by hash/size against `baseline["addon_files"]`, while `compare_installed_addons()` pins the installed marker to `ADDON_VERSION_MARKER = "0.1.0\n"` and reports it as `addon:addons/gd-tools-test/_version.txt`. `compat/goldens/test_runner/baseline.json` is untouched (upstream provenance); its `vector_strictness.addon_files` description is embedded in the golden and never claimed the marker was compared to upstream. |
| `compat/src/gdtools_oracle/cli.py` | The `addon-assets [--check]` subcommand was added to the oracle CLI because P3.T1.1 asks for a dev-only generator/check and `compat/src/gdtools_oracle/**` is an explicit Touches path. Existing subcommands and their output are unchanged. |
| `blood/packages/gdtools/test_io.blood` | Atomic writes delegate to `std.sys.Fs.write_atomic`/`write_durable` (neighbour temp, replace, parent creation) instead of hand-rolling temp-file creation and `rename`; no manual fsync knob is exposed by `write_atomic`, so `durable_write_text` uses `write_durable(…, .Stable)`. Behaviour (parent creation, atomic replace, no partial file) matches the pinned contract. |

## Notes

- Landed surface: `test_addon.blood` (`install_native_test_addon`, `AddonSyncResult{created,updated,backed_up,version_written,warnings}`, `AddonError.Message`, `addon_error_code()=="GdToolsError"`, `addon_error_exit_code()==2`, `addon_backup_warning`, `addon_io_failure`); `test_io.blood` (`io_parent_dir`, `io_base_name`, `io_ensure_parent_dir`, `atomic_write_bytes`, `atomic_write_text`, `durable_write_text`); `test_protocol.blood` (protocol v4 enums/structs/decoders, `ProtocolError` with `ConfigError`/exit 2, `parse_native_manifest`, `parse_native_preflight_result`, `parse_native_run_result`, `native_suite_batch_eligible`); `test_results.blood` (aggregation, compact failures, JUnit XML bytes + atomic writer, JSON/error payloads, human formatter and `native_results_stream`).
- Every new item is package-private (`priv`) so phase 5 wires the CLI without an `unwired_export` lint and sibling test files stay able to call it.
- Lint treats `clone_in_loop`, `redundant_self_copy` and last-use `needless_clone` as fatal warnings; `blood lint` exits 0 only when no `warning lint[...]` line is printed. Fixing these meant borrowing instead of copying at read-borrow call sites; `std.buf.get` returns a *view* for non-`Copy` payloads, so those results keep `.clone()` when the value outlives the borrow.
- Float text reproduces the oracle's shortest round-trip rendering (`std.json.Value.from_f64(...).encode()`, `.0` suffix when needed); Blood's f64 sum `0.01+0.02+0.0+0.005` prints exactly `0.034999999999999996`, matching the golden, which is pinned by a test rather than treated as a defect.
- The JUnit fixture needs the single-line message (`expected 2, got 1`) while the payload fixture needs the five-line message; splitting the two fixtures was required for byte-equality with both goldens.
- `blood lint --fix` was not used; `gd-tools/`, `compat/goldens/`, `plan.md`, `spec.md`, `metadata.json`, `tracks.md` and `index.md` are untouched (`git diff --exit-code` clean for `gd-tools` and `compat/goldens` across the phase).
- Commits: `3392c36` (generator + module + tests), `04eb3c4` (protocol + atomic IO), `d6c1f2c` (result/JUnit/JSON shaping + human formatter), `1c507ee` (addon deployment), `0f5a5f7` (lint cleanup), `d588511` (tooling-neutral wording + regenerated module), `7298c67` (rework: `_version.txt` carries the Blood package version, comparator pins the marker separately).
- Rework detail: only the version marker changed in the generated module (6 lines); all nine embedded `.gd` payloads and their SHA-256 digests are unchanged, so the golden `addon_files` entries for the `.gd` files still match exactly. `blood` tests, `addon-assets --check`, the focused `test_addon_assets.py` (9 tests) and `test_test_runner_compare.py` (9 tests) runs, `gdtools_oracle verify` (481) and the full oracle unittest discovery (95 tests) were all re-run green after the rework.
- This evidence file is intentionally left uncommitted for the primary state commit; nothing else is dirty in the working tree.

## Primary verification

- Phase guard over reported commits `3392c36,04eb3c4,d6c1f2c,1c507ee,0f5a5f7,d588511,7298c67`:
  `ok: true`, clean working tree, no state/secret violations, no files
  outside `Touches`, `can_squash: true`, fallback range
  `3392c36..7298c67`.
- Independent grep confirmed the pinned marker: the generated module returns
  `bundled_addon_version() -> "0.1.0\n"` and `test_addon.blood` deploys it;
  the comparator pins `ADDON_VERSION_MARKER = "0.1.0\n"` and strips
  `_version.txt` from the golden addon map (`addon_expectations`) while
  `compare_installed_addons` checks the marker separately.
- Primary reran the exact Phase 3 verification command on the reported head
  `7298c67`: `cd blood && blood check && blood lint && blood test && cd ..
  && compat/.venv/bin/python -m gdtools_oracle verify &&
  compat/.venv/bin/python -m unittest discover -s compat/tests` — exit `0`;
  `ok: check`; lint advice-only with no `warning lint[...]` line;
  `picked=183 executed=56 passed=183 failed=0 skipped=0 refused=0
  cached=127`; oracle verify `{"checked": 481, "mismatches": [],
  "status": "ok"}`; oracle unittest `Ran 95 tests in 297.064s — OK`.
- Boundary check: `gd-tools/`, `compat/goldens/`, and
  `blood/packages/runtimeprobes/` are untouched by this phase.
