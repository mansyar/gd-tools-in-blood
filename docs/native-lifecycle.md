# Native Lifecycle Commands and Divergences

This document records the native `gdtools` lifecycle surface implemented in
`blood/packages/gdtools` and its intentional divergences from the pinned Python
`gd-tools` snapshot. The lifecycle oracle goldens under
`compat/goldens/lifecycle/` and the
`compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools`
comparator (all seven suites by default; `--suite` selects a comma-separated
subset) are authoritative for exact bytes.

## Release identity and `version`

- The embedded native release version is `0.1.0`, matching the `_version.txt`
  marker stamped by the bundled addon installers. Upstream `1.0.0` appears only
  in the read-only Python snapshot.
- Root `--version` prints `gd-tools 0.1.0\n` and exits 0.
- `version` and `--json version` report only native components:
  - JSON envelope `data.versions` contains `"gd-tools": "0.1.0"` and
    `"godot": "<detected version>"` (or `"not detected"`). The upstream
    `"gdtoolkit"` and `"python"` keys are omitted because the native binary has
    no Python runtime or `gdtoolkit` dependency.
  - Human output is the `gd-tools Component Versions` table with columns
    `Component` and `Version` and the same two rows, rendered to match the
    pinned Rich table geometry at the configured console width.
- Update checks and addon-version notices are disabled; no network access is
  performed by `version` or `doctor`.

## `doctor` and `doctor --fix`

`doctor` runs eight native-only checks in a fixed order:

1. `Godot Binary`
2. `Godot Version`
3. `Native Test Addon`
4. `Legacy GUT`
5. `Coverage Addon`
6. `Editor Plugin`
7. `gd-tools.toml`
8. `Autoload`

The upstream `GD Toolkit` check (`gdlint`/`gdformat` availability) is omitted
because those tools are not part of the native runtime. Summary fields
(`passed`, `total`, `all_passed`), the `remaining` / `remaining_checks` fix
payloads, the `✓` / `✗` / `⚠` status symbols, and the
`<passed>/<total> checks passed` caption are computed over these eight checks,
both inside and outside a Godot project. No `GD Toolkit` name, Python probe, or
`gdtoolkit` probe appears anywhere in shipped product code. `doctor` exits 0
when `all_passed` is true and 1 otherwise; `--json` emits the shared v1
envelope on stdout and the human table on stderr.

`doctor --fix` is idempotent and preserves existing user files:

- Installs missing or outdated bundled addons in order
  (`gd-tools-coverage`, `gd-tools-test`, `gd-tools-editor`), with modified files
  preserved under `.backups/` and `_version.txt` stamped `0.1.0\n`. A failed
  addon install (`AddonError.Message`) is recorded only in the envelope's
  `errors` array; no `fixed` / `fixed_checks` action is reported for it.
- Creates missing `gd-tools.toml`, `gdlintrc` (or `.gdlintrc`),
  `gdformatrc` (or `.gdformatrc`), and `.gd-tools/`, maintaining `.gitignore`
  for `.gd-tools/`. Existing config and rc files are never overwritten.
- Reports `fix`, `fixed`, `fixed_checks`, `remaining`, `remaining_checks`, and
  `errors` in the JSON `data` payload and `[OK] Fixed <name>: <action>` lines
  in human mode, then re-runs the checks.

`doctor`'s `Legacy GUT` check sorts directory entries and `*.gd` paths,
recurses into nested subdirectories, reports `addons/gut (GUT addon)` and
`.gutconfig.json` as artifact groups joined with `"; "`, caps `GutTest suites:`
at five paths with `(+N more)`, and matches
`gd-tools/src/gd_tools/doctor.py`.

Legacy-GUT fidelity rules (verified against the pinned Python oracle):

- A `.gd` file is a `GutTest` suite when its content matches Python's multiline
  `^\s*extends\s+GutTest(?:\s|$)` (with `re.MULTILINE`), i.e. arbitrary
  whitespace — spaces, tabs, CRLF, or a newline — before `extends` and after it
  before `GutTest`, followed by whitespace or end-of-text. `extendsGutTest` and
  `extends GutTestHelper` are not matches. The native
  `doctor_has_gut_extends` applies the same semantics at text start and after
  each `\n`.
- `addons/gut (GUT addon)` is reported only when `addons/gut` is a directory
  (`Path.is_dir()` equivalent via `doctor_is_dir`); a regular file or absent
  path produces no such label. `.gutconfig.json` still requires a regular file.
- Six additive oracle vectors and fixtures under
  `compat/fixtures/lifecycle/additive/doctor_legacy_gut_vectors.json` cover
  these edges (multi-space, leading tab, tab-with-comment, CRLF, multiline
  `extends`, >5 suites with `(+N more)`, plain file at `addons/gut`, and missing
  directory). They are checked by the additive comparator with
  red-before-green proof (`verification/phase-1.md`, `verification/phase-2.md`)
  and live outside the byte-stable 37-vector committed golden baseline.

`register_coverage_autoload(root)` is the shared idempotent helper that writes
`_GDTCoverage="*res://addons/gd-tools-coverage/coverage.gd"` as the **first**
entry in the `[autoload]` section of `project.godot`. It creates the section
when absent (ensuring a trailing newline first), inserts the entry after the
header and any blank lines, fixes a wrong path in place when already first, and
removes a later occurrence while inserting the corrected entry at position 0
when non-first. All other autoload lines are preserved; an already-correct file
is left byte-identical. `doctor --fix` leaves `project.godot` unchanged to
match the pinned oracle captures; initialization flows own autoload
registration.

The pinned Python oracle exposes no `--register-autoload` CLI flag, so this
autoload registration path is verified by Blood unit tests in
`blood/packages/gdtools/init_tests.blood` rather than a lifecycle comparator
vector. This is a documented oracle-surface deviation; it does not alter any
golden bytes or `--profile python` self-verification.

## `install-hooks` native-only guards

The pinned Python oracle does not enforce git or pre-existing config validity
before writing hook files. The native `install-hooks` command adds two guarded
paths that emit the shared v1 exit-2 `GdToolsError` envelope on stdout and
`Error: <message>\n` on stderr while writing **no** files:

- Outside a git repository (no `.git` file or directory at the project root or
  an ancestor): `Not a git repository: <root>`, exercised by the
  `hooks_outside_git` vector with the documented native-only
  `install-hooks-outside-git` expectation transform.
- Malformed existing `.pre-commit-config.yaml`: the config is parsed before
  `.pre-commit-hooks.yaml` is written, producing
  `Malformed .pre-commit-config.yaml` with the existing config byte-unchanged,
  exercised by the `hooks_malformed_config` vector with the documented
  native-only `install-hooks-malformed-config` expectation transform.

Both transforms apply only under `apply_lifecycle_expectations(...,
profile="native")`; `profile="python"` self-verification uses raw pinned oracle
captures. Existing install-hooks fixtures include an empty `.git` directory so
pinned oracle vectors remain valid under the native profile (empty directories
are not collected as golden files).

## Other documented divergences

- `init` is non-interactive and never requires a TTY.
- Addon-version notices and update checks are disabled.
- `addons status` human header prints `CLI version: 1.0.0`, an upstream
  compatibility mapping of native `0.1.0`; addon rows and `--json` payloads
  report native `0.1.0` consistently (debt F9 / RM-28).
- Root `--help` matches the pinned upstream 14-command surface verbatim,
  including the lifecycle commands added after Phase 1 and `migrate`; see
  [`cli-contract.md`](cli-contract.md) and
  [`native-migrate.md`](native-migrate.md).
- The emitted Click-style shell-completion scripts reference the
  `_GD_TOOLS_COMPLETE=<shell>_complete` callback protocol, which the native
  binary does not implement; only script generation and invalid-shell handling
  are covered by the `completion` suite. Runtime completion callbacks are
  deferred under RM-15 (debt F10).
- Linux is authoritative for filesystem, path, and console-width behavior;
  Windows support remains out of scope (RM-18).
