# Product Definition — gd-tools in Blood

## Vision
A pure-Blood native replacement for the `gd-tools` CLI and the `gdtoolkit` parser/linter/formatter core: one standalone binary that gives GDScript teams the same lint, format, test, coverage, and project workflows without a Python runtime. The in-Godot GDScript addons stay unchanged in scope.

## Target Users
- Godot/GDScript developers using `gd-tools` locally on Linux or Windows.
- Teams and CI maintainers automating lint, format, tests, coverage, and project checks through JSON output and exit codes.
- Maintainers migrating existing `gd-tools` projects to a native binary without changing project config or tooling contracts.

## Core Use Cases
- Format and lint GDScript with gdtoolkit-compatible behaviour, including safe file writes and diagnostics.
- Run GDScript tests through Godot and collect/report coverage (text and JSON reports, diff/accuracy reports).
- Watch project files and re-run test/coverage workflows.
- Run combined project checks, initialize projects, install/update addons, configure and discover settings, check environment health, and clean generated state.
- Emit machine-readable JSON envelopes and exit codes stable enough for existing scripts and CI.

## Core Flows
1. Install the native binary; run `init` / `addons` / `config` in an existing Godot project.
2. Edit `.gd` files; `lint` or `format` with pinned gdtoolkit parser semantics and safe formatter checks.
3. Run `test` with the native runner and Godot; produce coverage and reports.
4. Use `watch` to rerun test/coverage on changes.
5. Run `check` as the combined project gate; use `doctor` and `clean` for diagnosis and recovery.
6. Consume JSON output and exit codes from CI or editor integrations.

## Goals & Success Metrics
- Strict compatibility with a pinned gdtoolkit version/commit and fixture set: match behaviour bug-for-bug, with a documented divergence list only for clear defects.
- Exact JSON envelopes, exit codes, config acceptance, and file bytes; human terminal text may be simpler but equivalent in meaning.
- Zero Python runtime, sidecar, or fallback in the shipped binary; Python lives only in the development/CI oracle harness.
- Native parser, linter, formatter, test runner, coverage, and watch workflows work on Linux and Windows before the first user-facing release.
- First standalone release covers the core workflow command set, not every legacy edge case.
- Formatting must be parse-safe, idempotent, sense-preserving, and comment-preserving; lint must not report false-clean results.
- Build/test loop remains workable on the constrained development machine.

## Scope & Non-Goals
- **In scope:** `format`, `lint`, `test`, `coverage`, `watch`, `check`, config/discovery, `init`, `addons`, `doctor`, `clean`, plus the native GDScript parser, linter, formatter, test runner, coverage planner, and reports.
- **Follow-up:** legacy `migrate` and shell-completion edge cases.
- **Out of scope:** in-Godot GDScript addons (`GdToolsTest`, coverage collector, editor plugin); Python runtime or runtime sidecar; macOS as a first-release platform; changing project config formats or observable data contracts.

## Constraints
- Blood 0.0.19 is pre-alpha: syntax/APIs may change; ownership-checker gaps; known mutation bug; Windows support experimental and must be proven early.
- Development machine is memory-constrained; keep builds scoped and prefer `blood check`/`blood test`.
- MIT licensing for Blood, gdtoolkit, and gd-tools; preserve notices and audit bundled assets. MIT grants no trademark rights to upstream names.
- Compatibility oracle is the Python implementation and its tests; `gd-tools/` is a read-only reference snapshot.

## Integrations & External Dependencies
- Godot executable for running GDScript tests and addon workflows; process spawning/capture/kill must work cross-platform.
- Existing `gd-tools.toml` configuration, project discovery, JSON/NDJSON envelopes, Git hooks, and CI invocation patterns.
- Pinned gdtoolkit version/commit and Python fixture suite only in development/CI, never linked or invoked by the shipped binary.
- No network services or telemetry assumed.

## Risks & Unknowns
- Blood 0.0.19 process, streaming, timeout, signal/kill, filesystem watching, and Windows behaviour may force design changes or block a first-class Windows release.
- Formatter data loss/comment handling is the highest correctness risk; parser/Lark semantics must be captured in a single lossless native parser.
- Strict parity freezes upstream quirks and can make intentional divergences (e.g. `doctor` Python/gdtoolkit checks, `version --json` fields) delicate to communicate.
- The required native test runner/coverage/watch scope expands the critical path beyond parser/linter/formatter.
- Long feedback gap: no usable public binary until all core native pieces and both platforms pass.

## Open Questions & Assumptions
- **Assumption:** first-release distribution and signing mechanism can be chosen during implementation; product requirement is a standalone Linux/Windows binary.
- **Assumption:** numeric performance targets are deferred; correctness parity is the primary gate, with no severe regression versus Python on the snapshot corpus.
- **Open:** exact handling of `version --json` and `doctor` divergence wording will be specified in implementation docs before release.
- **Open:** macOS support and leftover legacy commands are post-first-release work unless prioritised later.
