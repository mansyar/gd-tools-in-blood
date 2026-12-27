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
`<passed>/<total> checks passed` caption are computed over these eight checks.
`doctor` exits 0 when `all_passed` is true and 1 otherwise; `--json` emits the
shared v1 envelope on stdout and the human table on stderr.

For compatibility with callers outside a Godot project that still expect the
legacy 9-check JSON shape, the `GD Toolkit` pass entry is retained only when
`project.godot` is absent. No Python or `gdtoolkit` probe is ever executed.

`doctor --fix` is idempotent and preserves existing user files:

- Installs missing or outdated bundled addons in order
  (`gd-tools-coverage`, `gd-tools-test`, `gd-tools-editor`), with modified files
  preserved under `.backups/` and `_version.txt` stamped `0.1.0\n`.
- Creates missing `gd-tools.toml`, `gdlintrc` (or `.gdlintrc`),
  `gdformatrc` (or `.gdformatrc`), and `.gd-tools/`, maintaining `.gitignore`
  for `.gd-tools/`. Existing config and rc files are never overwritten.
- Reports `fix`, `fixed`, `fixed_checks`, `remaining`, `remaining_checks`, and
  `errors` in the JSON `data` payload and `[OK] Fixed <name>: <action>` lines
  in human mode, then re-runs the checks.

`register_coverage_autoload(root)` is the shared idempotent helper that writes
`_GDTCoverage="*res://addons/gd-tools-coverage/coverage.gd"` into the
`[autoload]` section of `project.godot`, creating the section when needed and
moving an existing `_GDTCoverage` entry to the first position. `doctor --fix`
leaves `project.godot` unchanged to match the pinned oracle captures;
initialization flows own autoload registration.

## Other documented divergences

- `init` is non-interactive and never requires a TTY.
- Addon-version notices and update checks are disabled.
- Shell-completion edge cases are not implemented.
- Linux is authoritative for filesystem, path, and console-width behavior;
  Windows support remains out of scope (RM-18).
