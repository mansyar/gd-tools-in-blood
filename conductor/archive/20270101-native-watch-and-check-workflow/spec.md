# Specification: Implement native watch mode and combined check workflow (RM-11)

## Overview

Add two remaining first-release product surfaces to the pure-Blood `gdtools` binary: the combined `check` command (format check → lint → test with unified aggregate reporting) and the interactive `gdtools test --watch` development loop, together with `--changed` / `--base` transitive change selection. This completes the upstream `gd-tools` developer workflow on the native runtime and unblocks the RM-13 release parity sweep.

## Problem / Motivation

The native port has shipped the parser, linter, formatter, shared CLI/config/discovery, lifecycle commands, test runner execution and selection/artifact parity (RM-9a/RM-9b), persistent lint/format caches and parallel workers (RM-28/RM-29), native coverage (RM-10), and shared-CLI repr/discovery parity (RM-19/RM-21). What remains before a first-release parity sweep are the two user-facing workflows that tie those pieces together:

- `docs/cli-contract.md` still lists `check` and `watch` as deferred divergent surface, and roadmap RM-13 depends on RM-11.
- Users currently have to invoke `format --check`, `lint`, and `test` separately and manually chain them; there is no exit-code/report aggregation, `--fail-fast`, or `--changed` suite selection.
- Without `test --watch`, there is no edit → affected-suite rerun dev loop backed by the dependency graph, debounce coalescing, or TTY hotkeys.

## Goals & Success Metrics

- Full upstream parity for `gdtools check` (staged execution, options, exit codes, aggregate JSON/SARIF/GitHub Actions/text reports).
- Full upstream parity for `gdtools test --watch` (watch scope, atomic-save event handling, debounce/coalescing, dependency-graph selection, TTY hotkeys, banner and Ctrl+C/q shutdown) using a Blood-native event source.
- Full upstream parity for `--changed` / `--base` change collection, transitive selection, global-config fallback, and unmapped-runtime fallback.
- All pinned oracle baselines remain byte-stable; additive vectors prove parity without modifying the upstream snapshot or oracle internals.
- Correctness parity is the gate; no numeric performance target (per `conductor/product.md`).

## Scope (In)

- `gdtools check`: full stage pipeline, flags, validation, aggregate reporting, and exit-code semantics.
- `gdtools test --watch`: interaction with the existing native test command, including watch-specific validation rules, watch scope, event coalescing, dependency graph, change mapping, hotkeys, and session lifecycle.
- `gdtools test --changed` and `--base` (test command, check test stage, and watch selection reuse).
- Additive opt-in oracle vectors and pure-Blood unit coverage for deterministic logic (graph, mapping, scope, coalescer, key dispatch, check aggregation).
- Documentation sync (`docs/native-watch-and-check.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `README.md`) and roadmap retirement for RM-11 plus stale shipped rows.

## Scope (Out)

- RM-13 release parity sweep, notices, and packaging.
- Later RM-14 migrate, RM-15 completion polish, RM-16 macOS, RM-17 installer/code-signing, RM-18 Windows CI/MSI.
- RM-20 Click group reparse and F8 root `--help` omission (`init`, `addons`, `clean`, `install-hooks`, `completion`).
- ANSI styling and standalone `gdlint`/`gdformat` binaries.
- Any edits to `gd-tools/`, `compat/src/gdtools_oracle/*`, pinned addon `.gd` assets, or pinned baseline goldens.

## Functional Requirements

- **FR-1 — `check` staged pipeline:** Add `gdtools check [PATHS...]` executing stages in upstream order `format`, `lint`, `test`, with per-stage status (`passed`, `failed`, `error`, `skipped`), exit code `0` when every stage that ran passed, `1` when any stage failed, and `2` for configuration/environment errors (including when every stage was skipped by flags or config load fails).
- **FR-2 — `check` options and forwarding:** Support `--skip-format`, `--skip-lint`, `--skip-test`, `--coverage`, `--changed`, `--fail-fast`, `--no-cache`, `-j/--jobs`, `--report-format {text,json,sarif,github-actions}` with upstream help strings and validation. Forward `--jobs` and `--no-cache` to format/lint stages, `--coverage`/`--changed` to the test stage, and mark later stages `skipped` with reason `fail-fast`, or `--skip-<name>` for flag skips.
- **FR-3 — `check` aggregate reporting:** Emit the exact upstream JSON envelope data (`all_passed`, `status`, `exit_code`, `failed_stages`, `error_stages`, `skipped_stages`, `stages`), text summary lines (`<stage>: <status>` with optional detail, `All checks passed.`, `Check failed: ...`, `Check could not complete (see errors above).`), SARIF document via the existing `format_sarif_report`, and GitHub Actions annotations plus summary on stderr; keep stdout pure in JSON mode.
- **FR-4 — Watch and change flag validation:** Add `--watch`, `--changed`, and `--base` to `test` with upstream help and declarative rules in the staged validator: `--base requires --changed.`, `--changed and --watch cannot be combined; --watch already selects suites per change.`, `--shard and --watch cannot be combined; --shard is a CI concern and --watch is a dev-loop concern.`, `--watch is interactive and cannot run with CI=true.`, `--watch does not accept path arguments; it watches the whole project scope.` — all ERROR severity in their upstream stages (`PRE_CONFIG`, `PRE_DISPATCH`) with first-violation-wins `Error: ` prefix.
- **FR-5 — Git change collection:** Implement `--changed` working-tree collection (`git status --porcelain`, covering staged, unstaged, untracked, deleted, renamed) and `--changed --base <ref>` collection (`git merge-base <ref> HEAD` then `git diff --name-only`), with exit-2 `GitChangeError` outside a git repo or for an unknown ref, and exact no-change notices (`--changed: no changes detected (...); nothing to run.`, `--changed: no affected suites; nothing to run.`).
- **FR-6 — Dependency graph and change mapping:** Port upstream `watch/dep_graph.py`, `watch/mapping.py`, and `watch/scope.py` semantics: parse `.gd` `preload`/`load`/`extends`/`class_name`, `.tscn`/`.tres` `[ext_resource]`, and `project.godot` autoloads; map changed files to direct plus transitively dependent suites in discovery order; global config (`project.godot`, `gd-tools.toml`) selects all suites; non-runtime changes are ignored; unmapped runtime files fall back to the full suite with `No suite mapped for '<path>'; running full suite.` notices.
- **FR-7 — Watch scope and event source:** Watch `.gd`, `.tscn`, `.tres`, and root `project.godot` with upstream `WATCH_EXCLUDES`, sorted project-relative POSIX paths, `modified`/`created`/`moved` (atomic-save destination) triggering a run, `deleted` ignored, and a Blood-native event source using `watch`/`walk`/`.Env`/`.Fs` capabilities with 0.1s poll ticks.
- **FR-8 — Watch coalescing and loop:** Port `RunCoalescer` (`DEFAULT_DEBOUNCE_SECONDS = 0.5`, pending/running/dirty-during-run/due-immediately state machine) and `watch_loop` semantics: debounce bursts into one run, coalesce changes arriving during a run into exactly one immediate follow-up run, execute selected suites via the existing native pipeline (`suite_paths` narrowing for multi-suite selections), report per-run failures without aborting the session, and exit `0` on clean Ctrl+C or `q`.
- **FR-9 — Watch banner and TTY hotkeys:** Print `Watching {count} files (.gd, .tscn, .tres, project.godot; atomic-save moves included). Press Ctrl+C or 'q' to stop; TTY keys: a=all, f=failed, r/Enter=rerun.` and `Keys: [a] run all  [f] rerun failed  [r/Enter] rerun  [q] quit`; dispatch `a` (run all), `f` (rerun failed suites), `r`/Enter (rerun last), `q` (quit), unknown/`None` no-op; enable hotkeys only on a real interactive TTY and disable under `CI=true`, degrading safely when terminal setup fails.
- **FR-10 — Watch session integration:** Add `run_watch_mode` dispatching from `test` after config/flag/env validation, re-resolving watched files on each snapshot, preserving one session seed for `--random-order`, forwarding all existing execution flags (coverage, snapshot, isolation, parallel, durations, strict-orphans, tags, timeout, etc.) to each re-run, and surfacing startup failures (`find_godot` unsupported version, etc.) as exit-2 `GdToolsError`.
- **FR-11 — Additive oracle vectors and unit coverage:** Keep all pinned baselines byte-stable; add opt-in additive check/watch vectors (following the `GDTOOLS_NATIVE_COMPARE=1` additive pattern where needed) plus pure-Blood unit tests for deterministic graph/mapping/scope/coalescer/key-dispatch/check-aggregation logic, without touching `gd-tools/` or `compat/src/gdtools_oracle/*`.
- **FR-12 — Documentation and roadmap sync:** Add `docs/native-watch-and-check.md`, update `docs/cli-contract.md` (retire deferred `check`/`watch`/`--changed`/`--base` divergences), `docs/native-test-runner.md` (watch/changed flags), and stale `README.md` status/coverage claims; retire RM-11 and stale shipped roadmap rows (RM-9, RM-30, RM-10, RM-19, RM-21, RM-28, RM-29).

## Non-Functional Requirements

- **NFR-1 — Determinism:** Pure logic (dependency graph, change selection, scope, coalescer state, key dispatch, stage ordering, report payloads) must be deterministic and injectable (clock, key source, event source, output sink) so tests run without a real terminal or filesystem watcher.
- **NFR-2 — Purity and fail-safe runtime:** Watch event callbacks must never raise; terminal setup/restore and event-source failures degrade safely; unchanged `gd-tools/` and `compat/src/gdtools_oracle/*` are enforced by diff check.
- **NFR-3 — Verification layers:** Every phase passes phase-gated `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` plus the relevant oracle comparator; final phase runs all seven comparators (`manifest --check`, `verify`, `compare-native-parser`, `compare-native-linter`, `compare-native-formatter`, `compare-native`, `compare-native-test-runner`, `compare-native-lifecycle`), `addon-assets --check`, `unittest discover -s compat/tests`, and live Godot 4.8 unittest discovery with `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64`.
- **NFR-4 — Touch boundary:** Only `blood/packages/gdtools/*.blood`, additive `compat/fixtures/`, `compat/goldens/` additive directories, `compat/tests/`, `docs/`, `README.md`, and Conductor state. No edits to `gd-tools/`, `compat/src/gdtools_oracle/*`, pinned addon `.gd`, or existing pinned baseline goldens.
- **NFR-5 — No regressions:** Every existing Blood unit test, pinned oracle vector (98 contract, 20 test-runner, goldens), and live Godot compat test continues to pass unchanged.
- **NFR-6 — Output discipline:** JSON mode keeps stdout a single envelope; interactive banners, summaries, and stage chatter route to stderr when required by upstream semantics.

## Acceptance Criteria

- **AC-1 (FR-1, FR-2):** `check` runs `format → lint → test`, respects all `--skip-*` flags, `--fail-fast`, `--no-cache`, `--jobs`, `--coverage`, `--changed`, and maps all-pass / any-fail / config-or-all-skipped to exit `0` / `1` / `2` respectively with upstream reason strings.
- **AC-2 (FR-3):** `check --report-format json|text|sarif|github-actions` reproduces upstream envelope keys, status labels, summary lines, SARIF results, and GitHub Actions annotations byte-for-byte on additive vectors.
- **AC-3 (FR-4):** Every new watch/change validation rule fires in its upstream stage with the exact upstream message and exit `2`; `--watch` with `CI=true` or path arguments is refused.
- **AC-4 (FR-5):** `--changed` and `--changed --base <ref>` collect the exact upstream path sets from `git status --porcelain` / `git merge-base` + `git diff --name-only`, with exit-2 errors outside git or on unknown refs and exact no-change notices.
- **AC-5 (FR-6):** Editing a helper `.gd`, `.tscn`, or `.tres` selects all transitively dependent suites; editing `project.godot` or `gd-tools.toml` selects all suites; non-runtime edits are ignored; an unmapped runtime path falls back to the full suite with the upstream notice.
- **AC-6 (FR-7, FR-8):** Watch scope honors suffixes and `WATCH_EXCLUDES`; atomic-save `moved` events trigger runs; `deleted` events are ignored; bursts coalesce via 0.5s debounce and changes during a run produce exactly one immediate follow-up run.
- **AC-7 (FR-9):** Banner, keys hint, and `a`/`f`/`r`/Enter/`q` dispatch match upstream; non-TTY and `CI=true` never block on key input; Ctrl+C and `q` exit `0`.
- **AC-8 (FR-10):** `test --watch` forwards execution flags across re-runs, preserves one session seed for random order, re-resolves watched files each snapshot, and reports per-run failures without terminating the loop.
- **AC-9 (FR-11, NFR-2):** Additive vectors and deterministic unit tests pass; pinned baselines are byte-stable; `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` is clean.
- **AC-10 (NFR-3, NFR-5):** Full Blood check/lint/test/build, all oracle comparators, addon-assets check, contract tests, and live Godot 4.8 unittest discovery pass with no regressions.
- **AC-11 (FR-12):** `docs/cli-contract.md` no longer lists `check`, `watch`, `--changed`, or `--base` as deferred; `docs/native-watch-and-check.md`, `docs/native-test-runner.md`, and `README.md` reflect delivered behavior; roadmap RM-11 and stale shipped rows are retired.
- **AC-12 (NFR-4):** All edits stay inside the NFR-4 touch boundary.

## Edge Cases

- All three `--skip-*` flags set → usage error exit `2`, all stages `skipped` with `--skip-<name>` reasons.
- Config load failure at `check` startup → all three stages `error` with exit `2`.
- Shared discovery failure in `check` → recorded as a stage error, never an uncaught crash.
- `--changed` run with no changes or no affected suites → upstream notice and zero-test pass.
- `--watch` combined with `--changed`, `--shard`, `CI=true`, or path arguments → exact validation errors.
- Watch session started with unsupported Godot version → `GdToolsError` exit `2` before printing the banner.
- Non-TTY stdin, POSIX cbreak setup failure, or event-source error → safe degradation, no crash.
- File created after initial watch scan → picked up by re-resolving the watched snapshot.
- Unmapped runtime file or global config edit → full-suite fallback with notices.
- Session `--random-order` with or without explicit `--seed` → one consistent seed across all re-runs.

## Dependencies

- `20261223-shared-cli-contract` (shared CLI envelope, config, validation stages)
- `20261227-test-runner-execution-parity` (RM-9a execution pipeline)
- `20261228-test-runner-selection-ordering-artifacts` (RM-9b selection, ordering, snapshots)
- `20261228-lint-format-caches-and-parallel-workers` (RM-28/RM-29 cache and worker semantics)
- `20261229-native-coverage-planner-and-reporters` (RM-10 coverage plumbing used by `check --coverage` and watch coverage forwarding)
- `20261229-shared-cli-repr-and-discovery-parity` (RM-19/RM-21 repr and sorted discovery baseline)

## Open Questions & Assumptions

- **A-1:** Blood's `watch`/`walk`/`.Env`/`.Fs` capabilities support an event source equivalent to upstream `WatchdogEventSource` (0.1s poll ticks, atomic-save `moved` destinations) without native watchdog bindings; if a capability gap appears, document the minimal divergence in `docs/cli-contract.md` rather than weakening selection semantics.
- **A-2:** POSIX cbreak/TTY key polling can be reproduced with Blood stdlib or a bounded native helper; non-TTY and setup-failure paths must degrade to safe no-hotkey operation.
- **A-3:** Numeric performance targets are deferred per `conductor/product.md`; correctness parity is the gate.
- **A-4:** Additive oracle vectors follow the existing opt-in comparator pattern; pinned baseline expectations remain frozen.

## References

- `conductor/roadmap.md` (RM-11)
- `docs/cli-contract.md`, `docs/native-test-runner.md`, `docs/native-coverage.md`, `README.md`
- `gd-tools/src/gd_tools/watch/{dep_graph,loop,mapping,observer,scope,coalescer,session}.py`
- `gd-tools/src/gd_tools/commands/{check,test,test_validation}.py`, `gd-tools/src/gd_tools/changes.py`
- `blood/packages/gdtools/` (existing CLI, test, lint, format, coverage, config, validation modules)
- `compat/goldens/`, `compat/tests/`, `.github/workflows/ci.yml`
