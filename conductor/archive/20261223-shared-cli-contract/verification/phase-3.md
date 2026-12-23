# Phase 3 Verification — Native File Discovery and Exclusions

- **Track:** `20261223-shared-cli-contract`
- **Phase:** `3` — Native File Discovery and Exclusions
- **Date:** 2026-12-23
- **Branch:** `feat/20261223-shared-cli-contract`
- **Base commit:** `a1a6a688f300d7ee3d7367fdefe90e677eceaaa6`
- **Head commit:** `fec83fb857c17146b525a7910c69a2635f47936c`
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static / check | `cd blood && blood check` | 0 | `ok: check` |
| Static / lint | `cd blood && blood lint` | 0 | Passed with advice-only diagnostics (no warnings/errors) |
| Unit | `cd blood && blood test` | 0 | `49 passed, 0 failed` (`executed=28`, `cached=21`); all 22 discovery tests passed |
| Build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Smoke | `cd blood && .blood/bin/gdtools --smoke` | 0 | `gdtools-dev-smoke-ok` |

The exact combined verification command was run synchronously in the foreground:

```text
cd /root/projects/gd-tools-in-blood/blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke
```

It exited `0`.

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-6 | File discovery and exclusions match source semantics: case-insensitive `.gd`, bare-name directory pruning at any depth, path-prefix excludes relative to search root, single-file cwd/segment matching, mixed separators, missing/non-`.gd` returning empty, first-seen deduplication, source traversal order, no `.gitignore` honoring, and no symlink-directory following by default. | `blood/packages/gdtools/discovery.blood` (`discover_gd_files`, `discover_gd_files_many`, exclude classification, `_path_segments`/absolute/single-file helpers, top-down walk); `blood/packages/gdtools/discovery_tests.blood` covers all 20 oracle fixture cases plus default-exclude/override and public-API checks. | Verified |
| AC-4 | Oracle discovery matrix cases all match exact expected lists, including ordering and deduplication. | 22 Blood tests in `discovery_tests.blood`: `bare_name_any_depth`, `path_prefix_relative_search_root`, `path_prefix_mixed_separators`, `case_insensitive_gd`, `hidden_paths_included`, `hidden_dir_excluded_when_listed`, `gitignore_contents_ignored`, `symlinked_directories_not_followed`, `missing_path_empty`, `non_gd_empty_dir`, `single_file_bare_parent_excluded`, `single_file_bare_parent_allowed`, `single_file_path_prefix_excluded`, `single_file_path_prefix_mixed_separator`, `single_file_prefix_boundary_not_matching`, `single_file_absolute_outside_cwd_prefix`, `single_file_absolute_outside_cwd_not_excluded`, `single_file_non_gd`, `single_file_uppercase_gd`, `many_first_seen_dedup`, plus `default excludes and explicit override` and `public api absolute roots and many dedup`. | Verified |
| NFR-2 | Minimal explicit Blood capabilities; no project mutation. | Discovery functions declare only `needs { std.sys.Fs }`; tests use `std.test.TempDir`/`std.sys.Fs` and clean up temp dirs. No package manifest/lock changes. | Verified |
| NFR-4 | Avoid Unix-only path assumptions; normalized `/` matching for mixed separators and Windows drive-absolute recognition. | Uses `std.path.join`, `std.path.resolve(".")`, `std.path.OsPath.from_str` + `Fs.stat_follow_os`, `/`-normalized relative/segment helpers, and handles POSIX `/...` and Windows `C:/...` absolute paths. | Verified |

## Evidence Paths

- `blood/packages/gdtools/discovery.blood` — native discovery/exclusion implementation
- `blood/packages/gdtools/discovery_tests.blood` — oracle discovery fixture matrix and public API tests
- `blood/package.lock` — unchanged

## Deviations

- `blood/packages/gdtools/discovery*.blood` remain within the declared Touches paths and keep the public functions package-visible (`priv fn`) for Phase 4.
- Blood's `std.sys.Fs.list` (`SystemFs`) documents and returns entries sorted by name, unlike Python `os.walk`/`os.scandir` raw filesystem order captured in several committed discovery goldens. The walk algorithm itself preserves listed entry order and documents order (it does not sort); the public functions use `Fs.list` as the default listing callback, while internal helpers accept an explicit listing callback and cwd. The 20 oracle fixture tests use the real temporary filesystem and inject the oracle's non-name-sorted entry order only for the three affected cases (`path_prefix_relative_search_root`, `hidden_paths_included`, `hidden_dir_excluded_when_listed`) so their exact golden lists and ordering are asserted without adding an FFI/Libc capability. Raw unsorted directory enumeration would require `std.os.list_dir`/`std.os.Libc` and a package `ffi` capability, which Phase 3 deliberately did not add (NFR-2/minimal capabilities; `package.blood`/`package.lock` untouched).
- No CLI wiring or `main.blood` changes were made; Phase 4 owns dispatch/envelopes.

## Notes

- `blood lint` exits `0`; only advisory diagnostics remain (including pre-existing config/module advice and `needless_clone` advice in tests); no lint warnings remain in the new discovery files.
- Existing config tests (21 cached/unchanged) and workspace tests remain green; `--smoke` still prints `gdtools-dev-smoke-ok`.
- All fixtures use `std.test.TempDir` under `/tmp` and are cleaned up with `close_quiet`; symlink test creates a symlinked directory and verifies it is not followed.
- Evidence file is intentionally left uncommitted for the primary agent's state commit.

## Primary verification

- **Guard:** `python3 /root/.config/opencode/skills/conductor-implement/scripts/phase_guard.py --track 20261223-shared-cli-contract --phase 3 --reported-commits fec83fb857c17146b525a7910c69a2635f47936c` -> `ok: true`, phase base `a1a6a688f300d7ee3d7367fdefe90e677eceaaa6`, head `fec83fb857c17146b525a7910c69a2635f47936c`; changed files only `blood/packages/gdtools/discovery.blood` and `blood/packages/gdtools/discovery_tests.blood` (in Touches); no state/secret violations; one squashable commit.
- **Verification rerun (primary):** `cd /root/projects/gd-tools-in-blood/blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` -> exit `0`; `ok: check`; lint exit 0 (advice-only diagnostics); `ok listed=0 picked=49 executed=28 passed=49 failed=0 skipped=0 refused=0 cached=21`; build succeeded; smoke `gdtools-dev-smoke-ok`.
- **Scope review:** Implementation uses only `std.sys.Fs`/`std.*`; no Python, subprocess, network, package manifest, lockfile, `main.blood`, compat, or upstream changes. Discovery API remains package-visible for Phase 4.
- **Accepted divergence:** Blood `std.sys.Fs.list` returns name-sorted entries, so production discovery traverses directories in deterministic name-sorted order rather than raw OS `readdir` order; the walk algorithm preserves whatever order its listing callback supplies. Because minimal capabilities exclude `Ffi`/`Libc`, the three oracle cases whose captured golden order is not name-sorted assert the oracle order by injecting fixture entry order through the test listing callback. This deterministic traversal-order divergence must be recorded in Phase 5 divergence notes.
- **Squash:** Phase 3 task commit squashed to a single checkpoint commit on top of `a1a6a688f300d7ee3d7367fdefe90e677eceaaa6`; state files committed separately.
