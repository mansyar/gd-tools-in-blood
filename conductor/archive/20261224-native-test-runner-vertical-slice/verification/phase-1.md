# Phase 1 Verification — Test-Runner Oracle Baseline, Fixture Project, and Real Godot 4.8 Setup

- Track: `20261224-native-test-runner-vertical-slice`
- Phase: `1`
- Date: `2026-12-24`
- Branch: `feat/20261224-native-test-runner-vertical-slice`
- Base commit: `6d87cfad73f94bdb3a3066cfc942f8ecb4a354f4`
- Head commit: `5c8b18f`
- Result: `verified`

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Environment | `compat/.venv/bin/python -m gdtools_oracle env --check` | 0 | `status: ok`; Python 3.11.18, gdtoolkit 4.8.0, gd_tools 1.0.0, gdtools_oracle 0.1.0 |
| Goldens (generate) | `compat/.venv/bin/python -m gdtools_oracle generate` | 0 | `status: ok`; generators `formatter, parser, linter, coverage, contract, test_runner`; total 481, written 0 |
| Goldens (verify) | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `status: ok`; checked 481, mismatches `[]` |
| Unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | Ran 84 tests in 282.513s; OK |
| Golden drift | `git diff --exit-code -- compat/goldens` | 0 | No tracked golden drift after committed generation |
| Godot executable | `test -x /tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` | 0 | Executable present |
| Godot version | `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 --version` | 0 | stdout `4.8.stable.official.6b1d9928d`; stderr `libfontconfig.so.1: cannot open shared object file: No such file or directory` |

Full verification command (run synchronously in foreground, exit 0):

```sh
compat/.venv/bin/python -m gdtools_oracle env --check && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens && test -x /tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 && /tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 --version
```

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| P1.T1.1 | Deterministic, offline test-runner oracle baselines cover discovery/filter, GUT migration/config errors, Godot version parse/resolution, result/error payload and compact shaping, JUnit XML bytes, addon hashes, and flag/config validation; `gd-tools/` remains unedited | `compat/src/gdtools_oracle/test_runner_baselines.py`, `compat/goldens/test_runner/baseline.json`, `compat/goldens/test_runner/junit/*.xml`, `test_test_runner_baseline.py`; baseline has 18 CLI vectors, 6 discovery cases, 5 version parse, 6 compatibility, 3 resolution, 7 config validation, 2 JUnit files, 10 addon file hash records | verified |
| P1.T1.2 | `compare-native-test-runner --binary PATH` runs deterministic fake-Godot/contract vectors and compares strict JSON/envelopes/JUnit/addon files/exit codes; comparator/error/determinism unit tests included | `compat/src/gdtools_oracle/test_runner_compare.py`, `compat/src/gdtools_oracle/cli.py`, `compat/tests/test_test_runner_compare.py`; report `{command,status,binary,checked,mismatches}` with `native_binary_missing` / `native_binary_not_executable` / baseline errors; 84 tests pass | verified |
| P1.T2.1 | Small deterministic `compat/fixtures/native_test_project/` covers pass/fail/skip, tags, parameterized selector, retry/flaky, per-test timeout, lifecycle hooks, suite ordering; integration helpers copy fixture to temp before native invocation | `compat/fixtures/native_test_project/{project.godot,gd-tools.toml,test/*.gd}`, `compat/tests/test_native_test_project.py`, `compat/tests/support.py::copy_native_test_project`; fixture has no generated `.gd-tools`/addon artifacts | verified |
| P1.T2.2 | Official Godot 4.8 stable Linux binary available at `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64`, executable, not committed; asset/binary SHA-256 and version recorded | URL `https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip`; archive SHA-256 `df6cc1aa1dab73ae61bfe9607a4cbcd8e9d8312f1c2792bc7234c2c3bb3b8893`; executable SHA-256 `282e94c68452b889e85f8ce42bc08ddc3bab8fce0633c567ddd4856c02e1942a`; `--version` `4.8.stable.official.6b1d9928d`; primary evidence `.conductor/evidence/godot-4.8-download.txt`; local executable/version checks pass | verified |
| P1.T2.3 | `compat/README.md` documents test-runner oracle fixtures, comparator strictness, fixture layout, and real-Godot environment; manifest/provenance updated if new corpus files tracked | `compat/README.md` updated in `5c8b18f`; no new corpus files under manifest-scanned roots, so `compat/corpus/manifest.json` unchanged | verified |
| FR-19 | Native test-runner oracle baseline and comparator artifacts established | Above entries; generate/verify/test checks pass | verified |
| NFR-6 | Deterministic offline oracle fixture/baseline support | Repeated generation writes 0; verify checks 481 goldens; fixture tests copy to temp dirs; fake-Godot vectors need no network | verified |
| NFR-8 | Pinned local Godot 4.8 environment verified without committing binary | `.conductor/evidence/godot-4.8-download.txt`, executable and version checks above | verified |

## Evidence Paths

- `compat/goldens/test_runner/baseline.json`
- `compat/goldens/test_runner/junit/pass_fail_skip_flaky.xml`
- `compat/goldens/test_runner/junit/with_artifact_index.xml`
- `compat/src/gdtools_oracle/test_runner_baselines.py`
- `compat/src/gdtools_oracle/test_runner_compare.py`
- `compat/fixtures/native_test_project/`
- `compat/tests/test_test_runner_baseline.py`
- `compat/tests/test_test_runner_compare.py`
- `compat/tests/test_native_test_project.py`
- `.conductor/evidence/godot-4.8-download.txt`

## Deviations

None. All code, fixture, golden, test, and documentation changes are within the
phase `Touches` paths; the evidence file is the permitted uncommitted report.

## Notes

- No product code or `gd-tools/` snapshot files were modified.
- `compat/corpus/manifest.json` was intentionally left unchanged because no new
  files were added to the snapshot/vendored corpus roots.
- The Godot binary prints the container's missing `libfontconfig.so.1` warning
  on stderr but exits 0 and prints the expected `4.8.stable.official.6b1d9928d`
  version on stdout.
- Commits: `c30e85b` (baseline/comparator/tests/goldens),
  `3f03392` (fixture project and fixture tests), `5c8b18f` (README docs).

## Primary verification

- Command: `compat/.venv/bin/python -m gdtools_oracle env --check && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code -- compat/goldens && test -x /tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 && /tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 --version`
- Exit code: `0`
- Result: `env` ok; `generate`/`verify` 481 goldens with 0 mismatches; 84 compat tests passed in 255.585s; no golden drift; Godot 4.8 executable/version check succeeded.
- Additional project verification: `cd blood && blood check && blood test && blood lint` — exit `0` (Typecheck ok, 122 tests passed, lint exit 0).
- Phase guard: `ok: true`; no state/secret/outside-touch violations; squash allowed; evidence file confirmed present.
