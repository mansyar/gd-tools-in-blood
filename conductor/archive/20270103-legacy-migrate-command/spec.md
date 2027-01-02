# Implement legacy `migrate` command (RM-14) — Specification

## Overview

Port the pinned Python `gd-tools` `migrate` command and its `migration/` package
(~934 Python LOC across `commands/migrate.py` and `migration/*.py`, plus the 49-line
`native_test/bridge_scan.py` catalog) to pure Blood so `gdtools migrate` matches
the upstream CLI byte-for-byte. This closes the final functional gap in the
14-command root `--help` surface: root help already advertises `migrate`,
config validation errors and doctor advisories direct users to it, and today
every invocation exits 2 with `No such command 'migrate'.`.

## Problem / Motivation

Since v0.6.0 upstream removed the GUT compatibility bridge and documented
`gd-tools migrate` as the supported path from `extends GutTest` suites to
`extends GdToolsTest`. Native `gdtools` advertises `migrate` in exact root
`--help` bytes (pinned by the RM-20/F8 additive vector), while invoking it
fails with `NoSuchCommand`. Users following the config error
("Run `gd-tools migrate` or see docs/gut-migration.md") or doctor hint hit a
dead end. The remaining roadmap is low-priority polish; this is the only
functional command still missing from the advertised surface.

## Goals & Success Metrics

- `gdtools migrate` reproduces upstream exit codes, JSON envelopes, error
  messages, ANSI migration report bytes, and on-disk effects for pinned
  additive fixtures.
- Full upstream semantics: read-only report, `--apply`, `--config-only`,
  `.gutconfig.json` inventory and merge-never-clobber config translation, and
  atomic two-phase writes.
- All frozen goldens (482 baseline files, 98 contract `cli_vectors`) and pinned
  addon `.gd` assets stay byte-stable; verification passes all six comparators
  and the live Godot 4.8 suite.

## Scope

### In Scope

- `migrate` command dispatch, option grammar, output envelopes, and exit codes.
- GUT suite discovery with `allow_legacy=True` and `MigrationReport` assembly.
- Unsupported-construct and legacy-alias scan (bridge catalog + `_ALIAS_CALL_RE`).
- Conservative `extends GutTest` → `extends GdToolsTest` rewrite and unified diff.
- `.gutconfig.json` option inventory, translation classification, and
  merge-never-clobber `[test]` config update.
- Byte-exact ANSI terminal report (Rich `force_terminal`, width 100,
  `NullHighlighter`).
- Atomic two-phase apply (all reads/plans before any write); `.gutconfig.json`
  is never modified.
- Additive opt-in oracle vectors/goldens, documentation, and roadmap retirement.

### Out of Scope

- Restoring the removed GUT compatibility bridge or `test.runtime = "gut"`.
- Editing `gd-tools/`, `compat/src/gdtools_oracle/*`, pinned baseline goldens,
  or pinned addon `.gd` files.
- RM-15..RM-18 (completion polish, macOS, installer/code-signing, permanent
  Windows CI/MSI), RM-20/F3 stale doc nits outside the listed doc files, and
  performance targets (correctness parity is the gate).

## Functional Requirements

- **FR-1 (Command registration & grammar):** Recognize `migrate` in root
  dispatch (human and `--json` modes), accepting optional positional `PATH`
  (existing directory), `--apply`, `--config-only`, and `--help`; emit exact
  upstream usage/help and unknown-option errors.
- **FR-2 (Discovery & report model):** Resolve project root from `PATH` or
  discovery; load config; discover native suites with legacy GUT suites
  allowed; build `MigrationReport` with `res://` suite paths, test counts, and
  `res://.gutconfig.json` presence.
- **FR-3 (Static scan):** Reproduce `find_unsupported_constructs` catalog
  (longest-first names `assert_setget`, `assert_accessors`, `assert_exports`,
  `assert_property`, `assert_freed`, `pause_before_teardown`,
  `assert_engine_error`, `assert_push_` + suffix) and `assert_in`/`pending_test`
  alias detection with 1-based source line numbers in source order.
- **FR-4 (Conservative rewrite & diff):** Rewrite top-level
  `(?m)^(extends\s+)GutTest\b(.*)$` to `GdToolsTest`, preserving trailing
  content and line endings; generate upstream unified diffs for clean suites.
- **FR-5 (`.gutconfig.json` inventory):** Classify parsed keys against the 8
  `GUTCONFIG_OPTIONS` entries (`dirs`, `prefix`, `suffix`, `junit_xml_file`,
  `include_subdirs`, `should_exit`, `pre_run_script`, `post_run_script`) into
  `mapped`/`noop`/`dropped`/`unknown` in inventory order, preserving JSON key
  order for unknown keys.
- **FR-6 (Config translation):** Reproduce `build_config_update`:
  `test_dirs` (strip `res://` and trailing `/`), `prefix`, `suffix`, and
  `--junit-xml` CLI flag; skip targets already present in `gd-tools.toml`
  (merge-never-clobber) and report `skipped` / `untouched_keys`; treat
  non-list `dirs` as untouched.
- **FR-7 (ANSI report bytes):** Render `Migration Report` exactly as upstream
  `render_migration_report` (width 100, `force_terminal=True`,
  `NullHighlighter`): `[OK]`/`[FAIL]` suite lines, legacy aliases and
  unsupported constructs, pluralized `Summary:`, `Proposed rewrites (--apply):`
  diffs, `.gutconfig.json` classification section, and `_DOC_POINTER`.
- **FR-8 (CLI outcomes & exit codes):** No findings → `Nothing to migrate: no
  GUT suites and no .gutconfig.json found.` and exit 0; findings without
  `--apply`/`--config-only` → report and exit 1; `--config-only` without
  `.gutconfig.json` → `No .gutconfig.json found; nothing to translate.`;
  `--apply`/`--config-only` → atomic apply, status/warning/info lines, `applied:
  true`, exit 0; config/scan/JSON errors → exact `Error:` messages and exit 2.
- **FR-9 (JSON envelope parity):** Emit the upstream `data` payload keys
  `suites`, `gutconfig_present`, `has_findings`, `applied`, `config_only` plus
  root envelope fields and error payloads byte-identically in `--json` mode.
- **FR-10 (Additive oracle proof):** Add opt-in additive fixtures, goldens,
  and tests captured from the pinned Python oracle covering the full migrate
  surface while all frozen baselines remain byte-stable.
- **FR-11 (Docs & roadmap sync):** Add `docs/native-migrate.md`, update
  `docs/cli-contract.md`, retire RM-14 in `conductor/roadmap.md`, remove the
  two stale `(debt F8)` notes in `docs/native-coverage.md` and
  `docs/native-lifecycle.md`, and record integrated verification evidence.

## Non-Functional Requirements

- **NFR-1 (Verification layers):** Every phase passes
  `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)`;
  integrated verification runs all six `gdtools_oracle` comparators,
  `addon-assets --check`, both `unittest discover -s compat/tests` suites
  (including live Godot 4.8), and frozen-baseline invariance checks.
- **NFR-2 (Touch boundary):** Only `blood/packages/gdtools/migrate_*.blood`,
  minimal `blood/packages/gdtools/cli.blood` dispatch wiring, additive
  `compat/fixtures/migrate/`, `compat/goldens/migrate_additive/`,
  `compat/tests/`, `docs/`, `conductor/roadmap.md`, and Conductor state.
  No edits to `gd-tools/`, `compat/src/gdtools_oracle/*`, pinned
  `compat/goldens/*/baseline.json`, or pinned addon `.gd` assets.
- **NFR-3 (Oracle invariance):** Frozen goldens and oracle modules unchanged;
  additive vectors are opt-in and never alter existing comparator results.
- **NFR-4 (Determinism):** Dict/list iteration and rendered report order match
  upstream; no hash-seed-dependent ordering; ANSI bytes stable across runs.
- **NFR-5 (Atomicity & safety):** Two-phase apply reads and validates every
  file before writing any; `.gutconfig.json` is never written; existing
  `gd-tools.toml` keys are never clobbered; unreadable suites abort with no
  partial writes.
- **NFR-6 (No regressions):** All 14 root commands, config schema, and
  comparator baselines retain current behavior; correctness parity is the gate
  (no numeric performance target).

## Acceptance Criteria

- **AC-1 (FR-1):** `gdtools migrate --help`, unknown options, and missing
  `PATH` match pinned upstream bytes and exit codes.
- **AC-2 (FR-2, FR-3):** Migration report detects GUT suites, test counts,
  `.gutconfig.json`, unsupported constructs, and legacy aliases with the exact
  upstream line numbers.
- **AC-3 (FR-4):** Read-only mode prints exact proposed unified diffs and
  rewrites no files; exit 1 when findings exist, 0 otherwise.
- **AC-4 (FR-5, FR-7):** `.gutconfig.json` classification and ANSI report
  bytes match upstream for `mapped`, `noop`, `dropped`, and `unknown` keys.
- **AC-5 (FR-6, FR-8):** `--config-only` translates into `gd-tools.toml` with
  merge-never-clobber, emits suggested `--junit-xml` flags, preserves
  `.gutconfig.json`, and prints upstream success/skip/warning lines.
- **AC-6 (FR-8, NFR-5):** `--apply` rewrites only clean suites, leaves dirty
  suites untouched with manual-migration warnings, and performs no partial
  writes on read/TOML failure.
- **AC-7 (FR-8, FR-9):** `--json` envelope and error payloads match upstream
  byte-for-byte across all exit codes (0, 1, 2).
- **AC-8 (FR-10, NFR-3):** Additive vectors pass against both binaries while
  `git diff --exit-code main -- compat/goldens/*/baseline.json` and all
  comparator baselines stay clean.
- **AC-9 (FR-11):** `docs/cli-contract.md` no longer lists `migrate` as
  deferred, `docs/native-migrate.md` documents the command, stale `(debt F8)`
  prose is gone, and RM-14 is retired from `Next`.
- **AC-10 (NFR-1):** Integrated verification passes all six comparators,
  `addon-assets --check`, both unittest suites (live Godot 4.8), and
  `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`.
- **AC-11 (NFR-2):** No out-of-boundary files modified.
- **AC-12 (NFR-4, NFR-6):** Repeated runs produce identical bytes and all
  previously green parity vectors remain green.

## Edge Cases

- Zero GUT suites and no `.gutconfig.json` (exit 0, `Nothing to migrate`).
- `.gutconfig.json` containing an invalid JSON object or non-dict root (exit 2,
  exact `Error: Cannot read .gutconfig.json: ...` / `must contain a JSON object`).
- `dirs` present as a non-list string (reported untouched, not iterated per char).
- Existing `gd-tools.toml` `[test]` keys colliding with translated keys (skipped,
  never overwritten).
- Dirty suites with unsupported constructs alongside clean suites under
  `--apply` (clean rewritten, dirty untouched, warning count emitted).
- Suite files that cannot be read during `plan_rewrites` (exit 2, no writes).
- Invalid TOML in `gd-tools.toml` during apply (exit 2, no writes).
- Indented or quoted `extends GutTest` text (not rewritten); trailing comments
  and CRLF preserved.
- Unknown `.gutconfig.json` keys and audit/translate/no-op/drop inventory order.

## Dependencies

- `20270101-first-release-parity-sweep-and-packaging` (RM-13, archived
  complete, PR #19) — first-release packaging baseline.
- `20261223-shared-cli-contract` (archived complete) — root CLI dispatch,
  `--json` envelope, config loading/saving, discovery.
- `20261227-test-runner-execution-parity` (archived complete) — discovery of
  legacy GUT suites and preflight construct catalog.

## Open Questions & Assumptions

- **A-1:** Blood can emit exact ANSI escape sequences matching Rich's
  `force_terminal=True`, width-100 console (verified by additive golden); if
  any color-code difference emerges, resolve within this track rather than
  accepting a divergence.
- **A-2:** `save_config` / TOML serialization in Blood produces the same
  `gd-tools.toml` key ordering and value formatting as upstream Pydantic save;
  additive `--config-only` and `--apply` fixtures will verify on-disk bytes.
- **A-3:** No numeric performance target; correctness parity and atomic safety
  are the gates.

## References

- `gd-tools/src/gd_tools/commands/migrate.py`
- `gd-tools/src/gd_tools/migration/{scan,rewrite,apply,gutconfig,translate,reporter}.py`
- `gd-tools/src/gd_tools/native_test/bridge_scan.py`
- `gd-tools/docs/gut-migration.md`
- `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`
- `conductor/roadmap.md` (RM-14), `conductor/product.md`
- `blood/packages/gdtools/cli.blood`, `config.blood`, `test_discovery.blood`,
  `test_preflight.blood`, `coverage_addon_assets.blood` (`write_json_atomic`)
- `compat/goldens/contract/baseline.json`, `compat/README.md`,
  `.github/workflows/ci.yml`
