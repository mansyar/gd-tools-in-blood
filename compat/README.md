# Compatibility Oracle Harness

`compat/` is a development/CI-only harness that pins the upstream
`gdtoolkit==4.8.0` oracle in an isolated Python 3.11 virtual environment and
compares it against the read-only `gd-tools/` snapshot and a pinned fixture
corpus.

It is the reference oracle for the native Blood implementation. The shared
config/CLI contract (`blood/packages/gdtools`) is compared against these goldens
with `compare-native`, the pure-Blood lossless parser
(`blood/packages/gdscript`, observed through the dev-only `gdscriptprobe`) is
compared with `compare-native-parser`, and the native linter engine
(`blood/packages/gdtoolkit`) plus its CLI runner are compared with
`compare-native-linter` using the dev-only `lintprobe`, and the native formatter
engine (`blood/packages/gdtoolkit`) plus its CLI runner are compared with
`compare-native-formatter` using the dev-only `formatprobe`. The native test
runner is compared with `compare-native-test-runner`. Lifecycle commands
(`version`, `doctor`, `init`, `addons`, `clean`, `install-hooks`, `completion`)
are compared with `compare-native-lifecycle`. Remaining coverage parity
work builds on the same goldens. No Blood package depends on `compat/`
or Python, and no shipped Blood binary invokes Python or reads `compat/` at
build or runtime.

## Requirements and isolation

- Python 3.11 must be available as `python3.11` (for example
  `/usr/bin/python3.11`). The host's default `python3` (3.10) is never
  modified, and no system packages are installed.
- The only network-dependent step is bootstrap, which installs the exact
  hash-pinned distributions from `compat/requirements.lock` into the
  gitignored `compat/.venv`.
- After bootstrap, `manifest --check`, `generate`, `verify`,
  `compare-native-parser`, `compare-native-linter`,
  `compare-native-formatter`, `compare-native`, `compare-native-test-runner`,
  `compare-native-lifecycle`, and the unit tests are fully offline.

## Bootstrap

```sh
bash compat/bootstrap.sh
```

The script verifies `python3.11`, creates `compat/.venv`, installs the locked
dependencies with `--require-hashes`, adds explicit `.pth` entries for
`compat/src` and the read-only `gd-tools/src` snapshot (no editable install
writes into `gd-tools/`), and runs the environment checks.

The venv is verified against every exact pin in `compat/requirements.lock`,
including `gdtoolkit==4.8.0`, and must import `gd_tools` from
`gd-tools/src`. Failures exit nonzero with structured JSON.

## CLI

Run all commands with `compat/.venv/bin/python -m gdtools_oracle <command>`.

| Command | Purpose | Exit codes |
| --- | --- | --- |
| `env --check` | Verify Python version, exact pins, and imports | 0 ok, 1 error |
| `manifest` | Regenerate `compat/corpus/manifest.json` | 0 ok, 1 error |
| `manifest --check` | Verify manifest files, hashes, and provenance | 0 ok, 1 drift/corruption/missing |
| `generate` | Generate deterministic golden baselines | 0 ok, 1 error |
| `verify` | Verify committed golden baselines offline | 0 ok, 1 mismatch/error |
| `addon-assets` | Regenerate the bundled addon assets module (`blood/packages/gdtools/test_addon_assets.blood`) from the gd-tools snapshot | 0 ok, 1 error |
| `addon-assets --check` | Verify the bundled addon assets module is byte-identical to the snapshot | 0 ok, 1 drift/error |
| `compare-native --binary PATH` | Dev-only comparison of contract vectors against a native executable | 0 ok, 1 mismatch/error/missing binary |
| `compare-native-parser --binary PATH` | Dev-only comparison of 487 corpus + 12 edge parser observations against `gdscriptprobe` | 0 ok, 1 mismatch/error/missing binary |
| `compare-native-linter --probe PATH --binary PATH` | Dev-only comparison of 986 direct linter observations + 8 runner comparisons against `lintprobe` and `gdtools` | 0 ok, 1 mismatch/error/missing binary |
| `compare-native-formatter --probe PATH --binary PATH` | Dev-only comparison of 487 corpus formatter observations + 3 runner comparisons against `formatprobe` and `gdtools` | 0 ok, 1 mismatch/error/missing binary |
| `compare-native-test-runner --binary PATH` | Dev-only comparison of deterministic test-runner CLI vectors, JUnit bytes, and addon hashes against a native executable | 0 ok, 1 mismatch/error/missing binary |
| `compare-native-lifecycle --binary PATH [--suite LIST] [--profile native\|python]` | Dev-only comparison of deterministic lifecycle golden vectors (JSON envelopes, exit codes, exact stdout/stderr, generated file bytes) against a native executable | 0 ok, 1 mismatch/error/missing binary |

Output is deterministic JSON. The `manifest --check` command reports
`error` records with stable codes `manifest_missing`, `manifest_invalid`,
`manifest_drift`, `manifest_missing_entry`, `missing_file`, `hash_mismatch`,
`license_missing`, `notice_missing`, and `corpus_missing`. Entries outside a
source root are rejected as `manifest_invalid`, and unexpected entries are
rejected as `manifest_drift`. `generate` writes deterministic formatter, parser,
linter, coverage, contract, and test-runner goldens; `verify` rebuilds
expected goldens in memory and checks committed bytes, reporting `golden_missing`,
`golden_altered`, and `golden_unexpected` mismatches with a nonzero exit.
`compare-native --binary PATH` is dev-only: it runs the committed CLI contract
vectors against a supplied native executable and reports deterministic JSON
with `checked` and `mismatches`; it exits nonzero on mismatches or a
missing/non-executable binary. `PATH` may be relative or absolute; the oracle
resolves it to an absolute path before changing into each vector's temporary
working directory. `compare-native-parser --binary PATH` runs the dev-only
native parser probe (`blood/packages/gdscriptprobe`) once over all corpus and
declared edge inputs and reports deterministic JSON with `checked` and
`mismatches`; it exits nonzero on mismatches, probe failure/invalid output, or
a missing/invalid baseline, manifest, or binary. See "Native parser comparator"
below. `compare-native-linter --probe PATH --binary PATH` runs the dev-only
`lintprobe` and `gdtools lint` against the committed linter baseline (994
checks total) and exits nonzero on mismatches, child failures/invalid output,
or a missing/invalid baseline, manifest, probe, or CLI binary. See "Native
linter comparator" below.

`compare-native-lifecycle --binary PATH` runs the committed lifecycle baseline
(`compat/goldens/lifecycle/baseline.json`) in a fresh temporary fixture per
vector, with `GD_TOOLS_NO_UPDATE_CHECK=1`, neutralized `GODOT_BIN=./fake_godot`
(an executable stub printing `4.8.0`), and no network or real Godot dependency.
It compares exit codes always, exact normalized stdout/stderr where declared,
and normalized generated file bytes. `--suite` accepts a comma-separated subset
of `version,doctor,init,addons,clean,install-hooks,completion` (default: all).
The default `--profile native` applies documented expectation transforms for
intentional native divergences (native version `0.1.0`, `version --json` keys
limited to `gd-tools` and `godot`, doctor tables/envelopes without the Python
`GD Toolkit` check, native addon `_version.txt` bytes, and `addons` CLI version);
`--profile python` compares raw pinned Python oracle output and is used for
self-verification against `python -m gd_tools`.

`GDTOOLS_ORACLE_ROOT` may override the repository root used for corpus and
manifest resolution during tests; environment checks still validate the
installed repository environment.

## Corpus and manifest

`compat/corpus/manifest.json` records:

- all 107 `*.gd` files from the read-only `gd-tools/` snapshot, referenced
  in place by repo-relative path, SHA-256, and byte size;
- all 380 `*.gd` fixtures vendored under
  `compat/corpus/upstream-gdtoolkit-4.8.0/`, also by repo-relative path,
  SHA-256, and byte size;
- provenance for both sources: gd-tools commit
  `1d8cbac3a9b11d8de90f8b698a460575f3c0800d`; gdtoolkit tag `4.8.0`,
  commit `79bd258d3c048e842403088708f82365e8fefd8f`, and tarball SHA-256
  `576937381e2b08113717321541678f72820fee0d4bc2d82a66d6eae09c71ac7e`;
- the vendored upstream MIT `LICENSE` hash and `PROVENANCE.md` notice hash.

The upstream fixtures are never edited; `gd-tools/` remains an untouched
read-only snapshot.

## Provenance and licensing

- `compat/NOTICE` is the attribution/provenance summary for the harness:
  gdtoolkit 4.8.0 (MIT, Copyright (c) 2019 Pawel Lampe, commit
  `79bd258d3c048e842403088708f82365e8fefd8f`), the read-only gd-tools snapshot
  (MIT as declared in `gd-tools/pyproject.toml` and `gd-tools/README.md`,
  commit `1d8cbac3a9b11d8de90f8b698a460575f3c0800d`; the snapshot has no
  standalone `LICENSE` file), and the fact that Python dependencies are
  installed from `compat/requirements.lock` during bootstrap rather than
  vendored.
- `compat/corpus/upstream-gdtoolkit-4.8.0/LICENSE` carries the full upstream
  MIT license text for the vendored fixtures, and
  `compat/corpus/upstream-gdtoolkit-4.8.0/PROVENANCE.md` records repository,
  release, commit, archive SHA-256, vendored contents, and never-edit rules.
- The harness code itself is declared `MIT` in `compat/pyproject.toml`.
- `compat/corpus/manifest.json` records the provenance and SHA-256 of both
  corpus sources and of the vendored `LICENSE` and `PROVENANCE.md`.
- The bundled native-test and coverage addons (`addons/gd-tools-test/`,
  `addons/gd-tools-coverage/`, embedded as
  `blood/packages/gdtools/test_addon_assets.blood` and
  `blood/packages/gdtools/coverage_addon_assets.blood`) are derived from the
  same MIT gd-tools snapshot and carry their attribution here; the port ships no
  third-party binary assets, no vendored fonts, and declares no network
  capability (equivalent to `GD_TOOLS_NO_UPDATE_CHECK=1`). The only non-source
  runtime dependency for real-Godot verification is the user-provisioned Godot
  binary, which is not redistributed.

## Regeneration workflow

Goldens are generated and verified only through the pinned venv:

```sh
# 1. Bootstrap once (network needed only here).
bash compat/bootstrap.sh

# 2. Regenerate goldens deterministically (idempotent; writes only changes).
compat/.venv/bin/python -m gdtools_oracle generate

# 3. Check corpus/manifest integrity offline.
compat/.venv/bin/python -m gdtools_oracle manifest --check

# 4. Verify committed goldens offline.
compat/.venv/bin/python -m gdtools_oracle verify

# 5. Review the regeneration diff and unit tests.
git diff -- compat/goldens
compat/.venv/bin/python -m unittest discover -s compat/tests
```

A legitimate behavioral change in the pinned oracle or corpus is committed as
the resulting golden diff after review. Do not hand-edit golden files; never
regenerate against a different gdtoolkit version or Python interpreter. If a
regeneration produces an unexpected diff, treat it as drift and investigate
rather than committing it.

## Native parser comparator

The native parser is implemented in `blood/packages/gdscript`; its authoritative
public API, CST/trivia model, spans/locations, diagnostic schema, recovery and
limits, divergences, and probe contract are documented in
[`docs/parser-contract.md`](../docs/parser-contract.md). The comparator is
dev-only and never enters product code or the `gdtools` binary.

Workflow (from the repository root, after `bash compat/bootstrap.sh`):

```sh
cd blood
blood pkg fetch
blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe
cd ..
compat/.venv/bin/python -m gdtools_oracle compare-native-parser \
  --binary blood/.blood/bin/gdscriptprobe
```

`gdscriptprobe` is a dev-only workspace member (`blood/packages/gdscriptprobe`)
that reads UTF-8 input files and emits deterministic JSON:

```json
{
  "schema_version": 1,
  "inputs": [
    {
      "path": "<path>",
      "status": "ok",
      "diagnostic_count": 0,
      "roundtrip_ok": true,
      "lossless_ok": true,
      "error": null
    }
  ]
}
```

Usage is `gdscriptprobe --batch <path>...`. For rejected inputs, `status` is
`"error"` and `error` is the first strict diagnostic record using the oracle
fields (`error_kind`, `message`, `line`/`column`/`offset` or `null` when
location is absent, `token`, `expected`, `char`, `allowed`, and
`previous_tokens` where applicable). Exit codes are `0` success, `1`
read/UTF-8/write failure, and `2` usage error.

`compare-native-parser` validates the committed parser baseline and manifest,
materializes the 12 declared edge inputs in a temp directory, and invokes the
probe once with `--batch` over 487 corpus paths plus 12 edge paths (499 checks
total; baseline summary: 461 corpus ok / 26 corpus errors, 5 edge ok / 7 edge
errors). The probe runs with cwd `binary.parent`, environment
`GD_TOOLS_NO_UPDATE_CHECK=1`, `NO_COLOR=1`, `PYTHONDONTWRITEBYTECODE=1`, and a
120-second timeout. For each input it compares observation presence, status,
`roundtrip_ok`/`lossless_ok` (true for accepted inputs), `error` (null for
accepted, exact record equality for rejected inputs), and reports
`{command: "compare-native-parser", status: "ok"|"mismatch", binary, checked,
mismatches: [{id, surface, expected, actual}]}`. It exits `0` only on zero
mismatches and `1` on mismatch, probe failure/invalid output, timeout, missing
or invalid baseline/manifest, or missing/non-executable binary (stable error
codes include `parser_baseline_missing`, `parser_baseline_invalid`,
`native_binary_missing`, `native_binary_not_executable`,
`native_parser_probe_failed`, and `native_parser_probe_invalid`; errors are
reported as deterministic JSON).

Comparator test coverage (`compat/tests/test_parser_compare.py`) exercises a
passing dummy probe, injected status/diagnostic/round-trip mismatches with
deterministic mismatch records, probe crash/invalid output errors, and
missing/non-executable binary errors.

## Native linter comparator

The native linter engine (`blood/packages/gdtoolkit`) and `gdtools lint` are
implemented in pure Blood and documented in
[`docs/native-linter.md`](../docs/native-linter.md). The comparator is dev-only
and never enters product code or the `gdtools` binary.

Workflow (from the repository root, after `bash compat/bootstrap.sh`):

```sh
cd blood
blood pkg fetch
blood build lintprobe.main -o .blood/bin/lintprobe
blood build gdtools.main -o .blood/bin/gdtools
cd ..
compat/.venv/bin/python -m gdtools_oracle compare-native-linter \
  --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools
```

`lintprobe` is a dev-only workspace member (`blood/packages/lintprobe`) used as
`lintprobe --batch <config.yaml> <path>...`; it emits deterministic JSON
`{"schema_version": 1, "inputs": [...]}` with per-input `path`, `status`
(`ok`, `syntax_error`, or `config_error`), ordered `issues`, and structured
canonical syntax/config error records (optional absent fields omitted, sorted
`expected`/`allowed`). Exit codes are `0` success, `1` read/UTF-8/config
failure, and `2` usage error.

`compare-native-linter` validates the committed
`compat/goldens/linter/baseline.json` and manifest, materializes the two gdlint
configs (`default`, `configured`) and 6 declared edge inputs, and invokes the
probe once per config over all 487 corpus paths plus 6 edge paths (986 direct
observations). For each observation it compares presence, status, exact ordered
issue fields/messages/locations/severity, and canonicalized structured error
records. It then materializes the 3 runner fixtures (`clean.gd`,
`lint_issues.gd`, `invalid_indent.gd`) and runs `gdtools lint --no-cache -j 1
--report-format <format>` for `text`, `json`, `sarif`, and `github-actions`,
both directly and with root `--json` (8 runner comparisons), comparing exit
codes, normalized stdout/stderr bytes, JSON result counts/issues, envelope
values, and envelope/data/issue/error key order. Total `checked` is `994`.

Child invocations use a 120-second timeout and sanitized environment
`GD_TOOLS_NO_UPDATE_CHECK=1`, `COLUMNS=10000`, `NO_COLOR=1`, and
`PYTHONDONTWRITEBYTECODE=1`. Temporary fixture paths and checkout roots are
normalized to `<TEMP_DIR>`; everything else, including JSON key order, is
strict. The comparator reports
`{command: "compare-native-linter", status: "ok"|"mismatch", probe, binary,
checked, mismatches: [{id, surface, expected, actual}]}` and exits `0` only on
zero mismatches, `1` on mismatch, child failure/invalid output, timeout,
missing/invalid baseline or manifest, or missing/non-executable probe/CLI
binary. Stable error codes include `linter_baseline_missing`,
`linter_baseline_invalid`, `native_binary_missing`,
`native_binary_not_executable`, `native_linter_probe_failed`,
`native_linter_probe_invalid`, `native_linter_cli_failed`, and
`native_linter_cli_invalid`. `compare-native-formatter --probe PATH --binary
PATH` runs the dev-only `formatprobe` and `gdtools format` against the committed
formatter baseline (490 checks total) and exits nonzero on mismatches, child
failures/invalid output, or a missing/invalid baseline, manifest, probe, or CLI
binary. See "Native formatter comparator" below.

Comparator test coverage (`compat/tests/test_linter_compare.py`) exercises a
passing dummy probe/CLI, injected direct status/issue/error/missing-observation
mismatches, runner stdout/stderr/exit/envelope/key-order mismatches, structured
child failures, missing/non-executable binaries, missing baseline, CLI help,
and canonical error/normalization behavior.

## Native formatter comparator

The native formatter engine (`blood/packages/gdtoolkit`: `format_code`,
`format_code_default`, `check_formatting_safety`, and
`check_formatting_safety_default`) and `gdtools format` are implemented in pure
Blood and documented in
[`docs/native-formatter.md`](../docs/native-formatter.md). The comparator is
dev-only and never enters product code or the `gdtools` binary.

Workflow (from the repository root, after `bash compat/bootstrap.sh`):

```sh
cd blood
blood pkg fetch
blood build formatprobe.main -o .blood/bin/formatprobe
blood build gdtools.main -o .blood/bin/gdtools
cd ..
compat/.venv/bin/python -m gdtools_oracle compare-native-formatter \
  --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools
```

`formatprobe` is a dev-only workspace member (`blood/packages/formatprobe`)
used as `formatprobe --batch <path>...`; it emits compact deterministic JSON
`{"schema_version": 1, "inputs": [{"path", "status", "code", "error"}]}` by
calling `gdtoolkit.format_code_default`. Exit codes are `0` success, `1`
read/UTF-8/write failure, and `2` usage error (`usage: formatprobe --batch
<path>...`).

`compare-native-formatter` validates
`compat/goldens/formatter/baseline.json` and the manifest, invokes the probe
once over all 487 corpus observations (460 exact UTF-8 formatted outputs and 27
canonical structured errors: 26 `UnexpectedToken` plus 1 pinned `IndexError` on
`empty_func.gd`), and compares exact UTF-8 outputs or canonical structured
error records. It then materializes the runner fixtures (`format`, `check`,
`diff` modes) and runs `gdtools format --no-cache -j 1 [--check|--diff] <work>`
both directly and with root `--json`, comparing exit codes, normalized stderr,
JSON `data` fields (`files_checked`, `files_formatted`,
`files_needing_format`, `files_needing_format_paths`, `files_skipped`, `diffs`,
`check`, `diff`), resulting file bytes, and no-write behavior for `--check` and
`--diff`. Total `checked` is `490`.

Child invocations use a 300-second timeout and sanitized environment
`GD_TOOLS_NO_UPDATE_CHECK=1`, `COLUMNS=10000`, `NO_COLOR=1`, and
`PYTHONDONTWRITEBYTECODE=1`. Temporary fixture paths and checkout roots are
normalized to `<TEMP_DIR>`; corpus output bytes are never normalized. The
comparator reports `{command: "compare-native-formatter", status:
"ok"|"mismatch", probe, binary, checked, mismatches: [{id, surface, expected,
actual}]}` and exits `0` only on zero mismatches, `1` on mismatch, child
failure/invalid output, timeout, missing/invalid baseline or manifest, or
missing/non-executable probe/CLI binary. Stable error codes include
`formatter_baseline_missing`, `formatter_baseline_invalid`,
`native_binary_missing`, `native_binary_not_executable`,
`native_formatter_probe_failed`, `native_formatter_probe_invalid`,
`native_formatter_cli_failed`, and `native_formatter_cli_invalid`.

## Native test-runner oracle and fixture project

The test-runner oracle extension captures deterministic, offline observations
from the read-only `gd-tools/` snapshot. Godot itself is never required for
golden generation: a stdlib-only fake Godot executable (`fake_godot.py`)
configured by a sibling `fake_godot.json` handles `--version`, `--import`,
preflight (`gd_tools_test_preflight.gd`), and runner
(`gd_tools_test_runner.gd`) invocations. This module is dev-only and no
product code or `gd-tools/` snapshot file is modified.

`compat/goldens/test_runner/baseline.json` records:

- 18 CLI vectors captured with Click `CliRunner` under
  `GD_TOOLS_NO_UPDATE_CHECK=1`, `COLUMNS=10000`, `NO_COLOR=1`, and
  `color=False`: pass/fail/skip/flaky runs, compact failures, JUnit XML,
  `--no-exit-code`, suite/tag filters, no-suite errors, GUT migration errors
  from both CLI flag and config, unsupported/failing Godot probes, import
  timeouts, preflight failures, flag validation (`--base`,
  `--watch`/`--changed`, `--shard`, `--parallel`), and `init` addon deployment;
- 6 discovery cases covering sorted suites, tag filtering, parameterized
  `name[case]` selector preservation, GUT and non-native rejection errors,
  configured timeout/retries, and isolated declarations;
- Godot version parsing, `4.5.0+` compatibility checks, and `find_godot`
  resolution priority cases;
- 7 `TestConfig` validation/default cases, including GUT runtime rejection;
- ordered result/error JSON payloads and compact-failure shaping;
- exact JUnit XML golden bytes under `compat/goldens/test_runner/junit/`;
- SHA-256 and byte sizes for all installed native test-addon files under
  `addons/gd-tools-test/` (including `_version.txt`); the installed addon
  comparator additionally checks the two coverage-addon `.gd` files against the
  snapshot and both addons' `_version.txt` markers against the Blood package
  version.

Normalization replaces temporary directories with `<TEMP_DIR>` and 32-hex run
ids directly under `.gd-tools/artifacts/` with `<RUN_ID>`. All other bytes,
including JSON key order, XML bytes, stderr warnings, and exit codes, are
compared strictly. `compare-native-test-runner --binary PATH` validates the
binary and baseline, materializes each vector fixture in an isolated temporary
directory with executable fixtures chmod-ed, runs the supplied binary with
`GD_TOOLS_NO_UPDATE_CHECK=1`, `PYTHONDONTWRITEBYTECODE=1`, `NO_COLOR=1`, and
`COLUMNS=10000`, and reports
`{command: "compare-native-test-runner", status: "ok"|"mismatch", binary,
checked, mismatches}` with mismatch records `{id, surface, expected, actual}`.
Exit codes, normalized stdout/stderr, expected files (including JUnit XML), and
when declared `verify_addon` addon file hashes/sizes are compared. Stable error
codes include `test_runner_baseline_missing`, `test_runner_baseline_invalid`,
`native_binary_missing`, and `native_binary_not_executable`.

The bundled addons deployed by `gdtools test` originate from the read-only
`gd-tools/` snapshot (`gd-tools/src/gd_tools/addons/gd-tools-test/` and
`gd-tools/src/gd_tools/addons/gd-tools-coverage/`, MIT):

- `gd-tools-test` (nine `.gd` files: `gd_tools_test.gd`, `gd_tools_mock.gd`,
  `gd_tools_parameter_naming.gd`, `gd_tools_test_context.gd`,
  `gd_tools_test_runner.gd`, `gd_tools_test_preflight.gd`,
  `gd_tools_native_coverage.gd`, `gd_tools_snapshot_serializer.gd`,
  `gd_tools_snapshot_store.gd`) is embedded in
  `blood/packages/gdtools/test_addon_assets.blood`.
- `gd-tools-coverage` (two `.gd` files: `coverage.gd`, `coverage_core.gd`) is
  embedded in `blood/packages/gdtools/coverage_addon_assets.blood`; the engine
  addon's `gd_tools_native_coverage.gd` preloads its `coverage_core.gd`, so a
  fresh project needs the coverage addon to compile and run suites even though
  `--coverage` is still rejected.

Both modules are reproduced byte-for-byte by the dev-only `addon-assets`
command from `addon_assets.py`. The eleven `.gd` files are byte-identical to
the snapshot; each addon's `_version.txt` marker is intentionally **not**
identical: upstream writes `1.0.0\n`, while the Blood port writes its package
version `0.1.0\n` (matching `blood/packages/gdtools/package.blood`). The
comparator pins both markers separately via `ADDON_VERSION_MARKER` in
`compat/src/gdtools_oracle/test_runner_compare.py`, so byte-equality is
asserted for the eleven `.gd` files only (`ADDON_VERSION_RELATIVE_PATHS` covers
both markers). Real-Godot coverage lives in the integration tests: a
fresh-project scenario copies the fixture without any `addons/` directory and
without harness pre-staging, runs `gdtools test`, and asserts both addons are
deployed byte-identically (FR-6/FR-7). Autoload registration remains deferred; native lifecycle commands are
implemented with their own comparator and goldens (see below), and real
coverage planning/execution remains RM-10.

`compat/fixtures/native_test_project/` is a small deterministic real-Godot
project fixture. Tests copy it to temporary directories before invoking a
native binary so generated `addons/`, `.gd-tools/`, `.godot/`, marker, and log
files never dirty the repository. Its `project.godot` and `gd-tools.toml`
configure `test_dirs = ["test"]`, `timeout_seconds = 0.5`, and `retries = 1`.
The suites under `test/` cover:

- `pass_fail_skip_suite.gd`: passing, failing, `skip_test`, and `pending_test`;
- `tag_gated_suite.gd`: `TAGS = ["extended"]` and tag filtering;
- `parameterize_suite.gd`: `parameterize`/`test_ranked` selector
  `test_ranked[1-admin]`;
- `retry_flaky_suite.gd`: marker-file retry whose first attempt fails and second
  attempt passes (`attempts == 2`, flaky);
- `timeout_suite.gd`: async test exceeding the configured per-test timeout;
- `lifecycle_suite.gd`: `before_all`/`before_each`/`after_each`/`after_all`
  hook logging to `res://lifecycle.log`;
- `ordering_a_suite.gd` and `ordering_b_suite.gd`: deterministic suite order.

Real Godot integration uses the locally pinned Godot 4.8 Linux binary, which is
not committed. Provisioning and checksum evidence live in
`.conductor/evidence/godot-4.8-download.txt`: archive
`Godot_v4.8-stable_linux.x86_64.zip` SHA-256
`df6cc1aa1dab73ae61bfe9607a4cbcd8e9d8312f1c2792bc7234c2c3bb3b8893`,
executable SHA-256
`282e94c68452b889e85f8ce42bc08ddc3bab8fce0633c567ddd4856c02e1942a`,
and `--version` output `4.8.stable.official.6b1d9928d` (the runtime may emit a
libfontconfig warning on stderr). Test commands expect the executable at
`/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` and check `--version`.
Set `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` to run the
real-Godot integration tests in `compat/tests/`; without it, those tests skip
and the offline fake-Godot vectors still run.

## Formatter, parser, linter, coverage, contract, test-runner, and lifecycle goldens

Generated goldens live under `compat/goldens/`:

```text
compat/goldens/
  formatter/
    baseline.json               # ordered corpus + runner observations
    outputs/<source>/.../*.gd   # exact formatted bytes per parseable input
  parser/
    baseline.json               # invalid corpus + declared edge diagnostics
  linter/
    baseline.json               # default/configured issues + runner renderers
  coverage/
    baseline.json               # planner fixtures, cross-checks, failures
    plans/*.json                # exact compact write_plan_json bytes
  contract/
    baseline.json               # config, discovery, CLI, envelope, and exit vectors
    schema.json                 # exact generate_schema_text() bytes
  test_runner/
    baseline.json               # test-runner CLI/discovery/Godot/JSON/addon vectors
    junit/*.xml                 # exact native JUnit XML golden bytes
  lifecycle/
    baseline.json               # lifecycle vectors, declarative fixtures, captures, expectations
```

- `compat/goldens/lifecycle/baseline.json` embeds 34 deterministic vectors across
  `version`, `doctor`, `init`, `addons`, `clean`, `install-hooks`, and
  `completion`, their declarative `compat/fixtures/lifecycle/*.json` inputs,
  pinned Python oracle captures (exit code, normalized stdout/stderr, and exact
  normalized generated file bytes), documented normalization rules, and
  expectation transforms for intentional native divergences. `generate` and
  `verify` treat this file as a first-class golden root.
- `compat/goldens/formatter/baseline.json` records every corpus manifest
  entry in manifest source and file order. Parseable inputs record an exact
  UTF-8 output file under `compat/goldens/formatter/outputs/<source>/...`
  with its SHA-256 and size; unparseable or formatter-failing inputs record
  structured failure observations (`error_kind`, canonical `message`,
  `line`, `column`, `offset`, token/expected details where present).
- `compat/goldens/parser/baseline.json` records structured parser failures
  for invalid corpus inputs in the same manifest order, plus declared edge
  inputs (`PARSER_EDGE_INPUTS`) covering empty, whitespace, missing final
  newline, CRLF, UTF-8, unterminated string, invalid characters,
  indentation, keyword tokens, and NUL bytes. Set-valued Lark fields
  (`expected`, `allowed`) and messages are sorted for stable repeat
  generation; token history order is preserved. Its summary covers 487 corpus
  inputs (461 ok / 26 errors) and 12 edge inputs (5 ok / 7 errors); the
  `compare-native-parser` comparator checks all 499 observations against a
  native probe as described above.
- The formatter baseline also embeds gd-tools snapshot runner observations
  from `gd_tools.format_runner.run_format` in `format`, `check`, and `diff`
  modes over synthetic temp fixtures. These paths and stderr warnings are
  normalized to `<TEMP_DIR>`; corpus output bytes are never normalized.
  Runner observations explicitly pass explicit paths, set `jobs=1`, disable
  the format cache, and use an isolated temp `cache_dir`. Godot-dependent
  execution is recorded as an unavailable surface; default project-root
  discovery, persistent cache behavior, and CLI terminal/JSON rendering are
  documented runner limitations rather than captured output. `compare-native-formatter`
  checks all 460 exact UTF-8 formatted outputs, 27 canonical structured errors,
  and 3 runner goldens (`checked: 490, mismatches: []`); its native divergences
  are documented in [`docs/native-formatter.md`](../docs/native-formatter.md).
- `compat/goldens/linter/baseline.json` records exact ordered
  `gdtoolkit.linter.lint_code` observations for every corpus manifest entry
  under two declared configurations: pinned `DEFAULT_CONFIG` and a
  representative configured mapping using only real `DEFAULT_CONFIG` keys
  (`disable` of `function-name`, `unused-variable`, and
  `trailing-whitespace`; `max-line-length: 80`; `max-file-lines: 200`;
  `function-arguments-number: 5`; `max-returns: 3`). Each observation
  records `line`, `column`, `rule`, `message`, and `severity` (all gdtoolkit
  problems are recorded as `error`; gdlint has no warning severity) in exact
  `lint_code` return order. Syntax errors are recorded as
  `status: "syntax_error"` with structured canonical
  `diagnostics.describe_error` fields and sorted expected/allowed sets.
  Declared edge fixtures (`LINTER_EDGE_INPUTS`) cover clean input, naming,
  unused variables, line length, configured thresholds, and an indentation
  syntax error.
- The linter baseline also embeds gd-tools snapshot runner observations from
  `gd_tools.lint_runner.run_lint` plus all available renderers
  (`format_lint_json`, `format_lint_sarif`,
  `format_lint_github_actions`, and `format_lint_text`) over three synthetic
  temp fixtures. Runner JSON preserves discovery order; SARIF, GitHub
  Actions, and text sort issues by file/line/column. Fixture paths, config
  paths, cache dir, stdout/stderr, and renderer outputs are normalized to
  `<TEMP_DIR>`; issue messages and non-path fields are preserved exactly.
  Runner observations pass explicit fixture file paths in declared order,
  explicit default lint config, `jobs=1`, `use_cache=False`, and an isolated
  temp `cache_dir`; they use a deterministic `DedentError` fixture because
  raw Lark `str(exc)` can emit expected-token sets in hash-seed-dependent
  order. `format_lint_text` prints directly to the shared
  `gd_tools.output.console` and returns `None`; capture pins a 10000-column
  non-TTY Rich console. Godot dependency is not required for any captured
  pure-Python surface. The native comparator covers project-root/gdlintrc
  discovery, CLI exits/envelopes/formats, and structured config errors through
  its materialized runner fixtures; persistent cache hits, parallel worker
  scheduling, and interactive external terminal styling remain documented
  limitations rather than captured output.
- `compat/goldens/coverage/baseline.json` and
  `compat/goldens/coverage/plans/*.json` capture the gd-tools coverage planner
  (`gd_tools.coverage.plan_generator.generate_plan`, `read_plan_json`, and
  `write_plan_json`) under the pinned oracle. The eight declared snapshot plan
  fixtures (`simple`, `branches`, `loops`, `match_stmt`, `nested`,
  `edge_cases`, `edge_cases_advanced`, `ternary_anchors`) are copied one at a
  time into an isolated temporary project directory, matching
  `gd-tools/tools/generate_expected_plans.py`; plan files store the exact
  compact `write_plan_json` bytes (`separators=(',', ':')`, no trailing
  newline) with file and point order preserved. Each fixture record includes
  source and committed-expected hashes plus a cross-check against
  `gd-tools/tests/fixtures/plans/<name>.expected.json`: JSON semantic equality
  is recorded in `semantic_equal` and formatting equality in `bytes_equal`
  (the snapshot expected JSON is pretty-printed). Missing snapshot sources or
  expected plans are recorded explicitly with structured statuses rather than
  silently skipped. The baseline also records eight ordered failure-mode
  observations: malformed GDScript (skipped with a warning and empty plan),
  no trackable points (skipped with a warning and empty plan), empty project
  directory (empty plan), missing project directory (empty plan because
  discovery returns no files), `jobs < 1` (`ValueError`), and `read_plan_json`
  failures for a missing file, malformed JSON, and an outdated plan version
  (`CoveragePlanError` with exit code 2). Warning and error stdout/stderr are
  captured with `COLUMNS=10000` pinned so Rich terminal-width wrapping cannot
  vary by environment; only temporary paths are normalized to `<TEMP_DIR>`.
  This phase covers plan generation/serialization only: runtime instrumentation,
  playtest coverage, cache behavior, project exclusion/autoload discovery outside
  the isolated fixture projects, and CLI coverage subcommands are not captured.
- `compat/goldens/contract/baseline.json` records deterministic contract
  vectors captured from the pinned `gd-tools` snapshot: 32 config loading,
  validation, formatting, and path-warning cases; 6 project-root resolution
  cases; 20 file-discovery/exclusion cases; and 98 CLI vectors across
  `config show`, `config validate`, `config schema`, and root
  global-flag/error handling. Discovery baseline capture sorts `os.walk`
  directory and file entries per directory for host-independent determinism,
  matching the native `std.sys.Fs.list` sorted order; raw runtime source order
  remains a documented divergence tracked as RM-21.
  Those CLI vectors include fixture setup, argv, exit code, normalized
  stdout/stderr bytes, and expected output-file effects. `schema.json` stores
  the exact bytes from `generate_schema_text()`.
  Each CLI vector declares a `compare` strictness per surface: `exact` for
  JSON/TOML/schema/envelope/error bytes, `exit_only` for permitted simpler
  human output, or `ignore` where a surface is intentionally not compared.
  `compare-native --binary PATH` resolves the supplied path (relative or
  absolute) before entering per-vector temporary directories, materializes each
  vector fixture in an isolated temporary directory, executes the supplied
  executable with
  `GD_TOOLS_NO_UPDATE_CHECK=1`, `PYTHONDONTWRITEBYTECODE=1`, `NO_COLOR=1`, and
  a pinned 10000-column console, normalizes only temporary paths to
  `<TEMP_DIR>`, and reports `{command, status, binary, checked, mismatches}`
  with mismatch records `{id, surface, expected, actual}`. Exit codes are
  always compared; stdout/stderr are compared byte-for-byte for `exact`
  surfaces and only exit code is compared for `exit_only` surfaces. Comparison
  is dev-only and does not invoke the Python snapshot in place of the supplied
  binary.

`generate` is deterministic and idempotent: it writes only changed golden
files, prunes stale files under the formatter/parser/linter/coverage/contract/
test-runner golden roots, and is safe to rerun. `verify` works offline against the
committed golden bytes and fails on missing, altered, or unexpected golden
files.

## Output normalization

Golden comparisons normalize only documented volatile fields, implemented in
`gdtools_oracle.normalization` and listed in `NORMALIZATION_RULES`:

| Rule | Placeholder | Scope |
| --- | --- | --- |
| `checkout-root` | `<CHECKOUT_ROOT>` | Caller-supplied repository/checkout root path |
| `temp-paths` | `<TEMP_DIR>` | Caller-supplied temporary directory prefixes |
| `timestamps` | `<TIMESTAMP>` | ISO-8601 date-times with `T` and timezone |
| `python-version-banner` | `<PYTHON_VERSION>` | Standalone `Python X.Y.Z` banner lines |
| `lifecycle-python-version` | `<PYTHON_VERSION>` | Python runtime version strings/table rows in lifecycle `version` output |
| `lifecycle-native-divergences` | documented expectations | `version` keys/value, `doctor` Python check, addon `_version.txt`, `init` summary, `addons` CLI version |

Test-runner baseline normalization additionally replaces 32-hex native run ids
directly under `.gd-tools/artifacts/` with `<RUN_ID>` (implemented in
`gdtools_oracle.test_runner_baselines.normalize_runner_output`).

All other bytes, including line endings, whitespace, and ordering, are
preserved exactly. Linter baseline normalization applies only to documented
runner temp-path fields and structured Lark expected/allowed sorting; corpus
issue order, messages, and contents are unchanged. Coverage baseline
normalization applies only to temporary paths in captured planner warnings and
error messages; plan JSON bytes, fixture ordering, and non-path message text
are unchanged. Contract baseline normalization applies only to temporary
fixture paths (replaced with `<TEMP_DIR>`) in captured CLI stdout/stderr and
file-effect records; all other envelope bytes, key order, spacing, UTF-8
content, exit codes, and schema bytes are preserved exactly. Formatter baseline
normalization applies only to temporary paths in runner stderr and CLI data;
corpus output bytes and canonical structured errors are unchanged.
Lifecycle baseline normalization applies `<TEMP_DIR>` plus the Python version
string/table-row rule to captured stdout/stderr and generated file bytes; it
never masks exit codes, error codes, assertions, or non-version file contents.
Documented native expectation transforms in `gdtools_oracle.lifecycle_baselines`
are applied to expected captures only under `--profile native` and are recorded
in `LIFECYCLE_EXPECTATIONS`.
`compare-native`
applies the same `<TEMP_DIR>` replacement to actual and expected contract
output; native binaries must therefore remain deterministic outside temporary
paths.

## Tests

```sh
compat/.venv/bin/python -m unittest discover -s compat/tests
```

Unit tests use the standard library `unittest` module and run offline. They
cover the oracle CLI, environment checks, manifest/corpus integrity, all golden
generators/verifiers, `compare-native` (including missing/invalid binaries and
deterministic mismatch records), `compare-native-parser` (passing dummy
probe, injected status/diagnostic/round-trip mismatches, probe crash/invalid
output, and missing/non-executable binary), `compare-native-linter` (passing
dummy probe/CLI, injected direct and runner mismatches, structured child
failures, missing/non-executable binaries, missing baseline, and canonical
error/normalization behavior), `compare-native-formatter` (passing dummy
probe/CLI, injected direct and runner mismatches, structured child failures,
missing/non-executable binaries, missing baseline, and canonical error/normalization
behavior), and
`compare-native-test-runner` (passing dummy binary, strict exit/stdout/stderr/
file/addon mismatches, deterministic mismatch reports, invalid/missing
baseline, and missing/non-executable binary), and `compare-native-lifecycle`
(suite filtering, native/python profiles, strict exit/stdout/stderr/file
mismatches, invalid suite/profile/binary errors, and self-verification of the
committed baseline against the pinned Python oracle entrypoint). Lifecycle
baseline tests cover deterministic regeneration, suite/family coverage,
normalization rules, and every documented expectation transform.
Test-runner baseline tests also
check committed structure, normalization, JUnit hashes, repeat-capture
determinism, and fixture-project discovery on temporary copies.

## CI contract job

`.github/workflows/ci.yml` has two independent Linux jobs:

- `linux` — the existing Blood job (Clang/LLD 18, pinned Blood 0.0.23,
  `blood check`, `blood test`, `blood build gdtools.main`, and the `--smoke`
  assertion). It is unchanged and runs without Python.
- `contract` — a separate `ubuntu-latest` job that provisions Python 3.11 with
  `actions/setup-python@v5`, installs Clang/LLD 18 and pinned Blood 0.0.23,
  runs `blood pkg fetch` and builds `gdscriptprobe.main`, `lintprobe.main`,
  `formatprobe.main`, and `gdtools.main`, runs `bash compat/bootstrap.sh`, then
  runs `compat/.venv/bin/python -m gdtools_oracle manifest --check`,
  `compat/.venv/bin/python -m gdtools_oracle verify`,
  `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary
  blood/.blood/bin/gdscriptprobe`,
  `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe
  blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools`,
  `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe
  blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools`,
  `compat/.venv/bin/python -m gdtools_oracle compare-native --binary
  blood/.blood/bin/gdtools`,
  `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary
  blood/.blood/bin/gdtools`,
  `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary
  blood/.blood/bin/gdtools`,
  `compat/.venv/bin/python -m gdtools_oracle addon-assets --check`, and
  `compat/.venv/bin/python -m unittest discover -s compat/tests`.

The `contract` job never feeds Python or `compat/` into the `linux` job, build,
or binary. The `linux` (Blood) job stays Python-free; all six native comparators
plus `addon-assets --check` are enforced in the Linux `contract` job with pinned
Blood 0.0.23 and Python tooling.

**CI execution:** remote `origin`
(`https://github.com/mansyar/gd-tools-in-blood.git`) exists, so live CI/PR
execution is exercised through the remote. The workflow file is validated
locally by YAML parsing and all harness commands it runs are verified locally
on Linux with Python 3.11 and the pinned oracle environment (including the
real-Godot integration suite with pinned Godot 4.8). No specific live GitHub
Actions run status is asserted in this document; Windows remains `Unverified`
under RM-18.

## Downstream native-parity usage

The native Blood parser, linter, formatter, config/CLI, and test-runner
implementations and future coverage and diagnostic tracks use `compat/goldens/`
as the parity oracle:

- Match structured JSON fields (ordering, issue records, diagnostics, hashes)
  and CLI/library exit codes exactly as committed. Parser parity uses
  `compare-native-parser` over all 487 corpus + 12 edge observations; linter
  parity uses `compare-native-linter` over 986 direct observations plus 8
  runner comparisons (`checked: 994`); formatter parity uses
  `compare-native-formatter` over 487 corpus observations (460 outputs + 27
  errors) plus 3 runner comparisons (`checked: 490`); documented native-only
  parser extensions (recovery, explicit `Error` nodes, `LimitExceeded`
  depth/diagnostic-cap markers, native CST node kinds) are listed in
  `docs/parser-contract.md`, linter divergences in `docs/native-linter.md`, and
  formatter divergences in `docs/native-formatter.md`.
- Match formatter output bytes (exact UTF-8) and coverage plan bytes exactly,
  including line endings, trailing newlines, and compact JSON separators.
- Match config semantics for the captured default and representative
  configured settings.
- Normalize only the documented volatile fields (`NORMALIZATION_RULES`), not
  golden content.
- Treat any divergence as a defect unless it is explicitly documented as an
  intended divergence for a clear oracle/product defect.

`compat/` contains only the Python oracle and its goldens; it adds no Blood
implementation or runtime dependency. The native implementation lives under
`blood/` and does not depend on this harness or on Python.

## Limitations

- **Coverage planner only:** coverage goldens cover `generate_plan`,
  `write_plan_json`, and `read_plan_json` over declared fixtures and failure
  modes. Runtime instrumentation, playtest coverage, cache behavior, and
  coverage CLI subcommands are not captured.
- **Uncaptured runner surfaces:** Godot-dependent behavior, default
  project-root/config discovery, persistent caches, parallel worker scheduling,
  CLI terminal/JSON rendering, and external terminal styling are recorded as
  limitations rather than goldens (see each baseline description above).
- **Contract comparison limits:** `compare-native --binary PATH` is a dev-only
  helper for committed contract vectors. It requires a standalone executable
  (given as a relative or absolute path, resolved before per-vector cwd
  changes) that accepts the same argv and environment contract as the snapshot;
  it does
  not build Blood, infer alternate flags, normalize terminal styling, CRLF, or
  rich human rendering, and honors `exit_only` vectors by comparing the exit
  code without comparing human stdout/stderr bytes. Missing or non-executable
  binaries fail with structured errors rather than skipped vectors.
- **Test-runner comparison limits:** the test-runner golden vectors use a
  deterministic fake Godot executable and do not require Godot; they cover the
  Python snapshot's discovery, version resolution, config/flag validation,
  preflight/runner protocol handling, JSON/compact payloads, JUnit bytes,
  addon hashes, and exit codes, but do not execute the real GDScript addon.
  Real-Godot behavior is exercised separately by integration tests against
  `compat/fixtures/native_test_project/` and the pinned local Godot 4.8
  binary; generated addon/artifact files are never written into the committed
  fixture.
- **Parser comparison limits:** `compare-native-parser --binary PATH` is a
  dev-only comparator for strict parser observations over the committed corpus
  and 12 edge inputs; it does not build Blood, execute recovery-mode comparisons
  or linter/formatter/coverage surfaces, or normalize parser output. It requires
  a working `gdscriptprobe` executable and a valid committed baseline/manifest.
  Missing or non-executable binaries fail with structured errors rather than
  skipped observations. Native-only recovery and limit behavior is covered by
  Blood tests and documented in `docs/parser-contract.md`.
- **Linter comparison limits:** `compare-native-linter --probe PATH --binary
  PATH` is a dev-only comparator over committed direct linter observations and
  materialized runner fixtures; it does not capture persistent cache hits,
  parallel worker scheduling, interactive terminal/ANSI styling, or
  standalone `gdlint` behavior. It requires working `lintprobe` and `gdtools`
  executables plus a valid committed baseline/manifest; missing or
  non-executable binaries, child failures, and baseline mismatches fail with
  structured errors rather than being skipped. Structured config errors are
  intentionally documented divergences rather than byte-matched tracebacks.
- **Formatter comparison limits:** `compare-native-formatter --probe PATH
  --binary PATH` is a dev-only comparator over the committed formatter corpus
  and 3 runner modes (`format`, `check`, `diff`); it does not capture persistent
  cache hits, parallel worker scheduling, interactive ANSI styling, standalone
  `gdformat` behavior, or the indent CLI/config surface. It requires working
  `formatprobe` and `gdtools` executables plus a valid committed
  baseline/manifest; missing or non-executable binaries, child failures, and
  baseline mismatches fail with structured errors rather than being skipped.
  Structured config errors and human-mode presentation differences are
  intentionally documented divergences.
- **CI execution:** remote `origin` exists and live CI/PR execution is
  exercised through the remote; authoritative evidence recorded here is local
  Linux execution plus YAML validation, and no specific live GitHub Actions run
  status is asserted. The `contract` job's Blood build steps mirror all locally
  verified comparators and `addon-assets --check`.
- **Linux only:** Linux is the authoritative platform. Windows is unverified
  and deferred under roadmap item RM-18.
- **Product boundary:** `compat/` and Python are development/CI-only; Blood
  packages and shipped binaries have no Python or `compat/` dependency.
