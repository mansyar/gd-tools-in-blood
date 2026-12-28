# Complete native test-runner selection, ordering, snapshot, and artifact parity (RM-9b) — Specification

## Overview

Finish the native `gdtools test` command's parity with the Python reference implementation by adding the remaining RM-9b selection, ordering, sharding, snapshot, and artifact-publication surface, and by wiring `[test]` configuration values into execution. Builds directly on `20261227-test-runner-execution-parity` (RM-9a).

## Problem / Motivation

RM-9a delivered concurrent execution, worker batching, content-keyed preflight/import caches, and the RM-9a flag surface. However, `docs/native-test-runner.md` still documents divergences 7, 8 (RM-9b portion), 9, and 13: the artifact index is never published (`artifact_index_path` is always null and JUnit omits `artifact_index`), RM-9b flags are rejected with exit 2, `--test` is documented with last-wins semantics that need exact wording/behavior confirmation, and `[test]` config fields are accepted but inert. Roadmap items RM-10 (coverage), RM-11 (watch/check), and RM-13 (release parity) all depend on this surface; RM-10 in particular requires the artifact layout, snapshot env propagation, and config fallback resolution.

## Goals & Success Metrics

- Retire documented divergences 7, 9, 13 and the RM-9b portion of 8; keep divergences 10 (coverage flags) and the RM-10/RM-11 unknown-option behavior.
- Achieve byte-exact upstream parity for all 20 pinned CLI baseline vectors (regenerated after retiring divergence 7) plus additive RM-9a and RM-9b comparator vectors.
- Provide reproducible CI sharding, seeded ordering with deterministic replay, snapshot check/update propagation, and a complete run artifact index.

## Scope

### In Scope

- RM-9b CLI flags: `--shard K/N`, `--random-order`/`--no-random-order`, `--seed`, `--snapshot-check`, `--snapshot-update`; exact validation messages and PRE_CONFIG mutual-exclusion rules; `--test` single-value last-wins semantics and help wording.
- Effective option resolution from `[test]` config (`parallel`, `durations`, `strict_orphans`, `random_order`, `seed`, `snapshot_check`) with CLI-over-config precedence and CI auto-check.
- Shard selection before random ordering and worker batching; seeded deterministic ordering after preflight.
- Snapshot env propagation to isolated and batched worker processes.
- Run identity, `.gdtools-run` marker, `artifacts.json` publication with realized paths, seed, flaky, fail-fast/omitted metadata, incomplete-on-interrupt, retention pruning, JSON `artifact_index_path`, JUnit `artifact_index` property, and `Run artifacts:` line.
- Golden regeneration, additive comparator vectors, live Godot 4.8 integration evidence, and doc synchronization.

### Out of Scope

- Coverage subsystem, flags (`--coverage`, `--min`, `--min-branch`, `--show-uncovered`), and `_GDTCoverage` reporting (RM-10).
- Watch mode, `--changed`/`--base`, and combined `check` command (RM-11).
- Release notices, packaging, and full-parity sweep (RM-13).
- Lint/format persistent caches and parallel workers (RM-28/RM-29), and root `--help` lifecycle-command omission (F8).
- Editing `gd-tools/` upstream snapshot, `compat/src/gdtools_oracle/*`, or pinned addon `.gd` files.

## Functional Requirements

- **FR-1: RM-9b CLI surface.** `gdtools test` accepts `--shard K/N`, `--random-order/--no-random-order`, `--seed` (non-negative integer), `--snapshot-check`, `--snapshot-update` with upstream help text and semantics. `--suite` and `--test` are single-value (last occurrence wins); `--tag` is repeatable. Deferred RM-10/RM-11 flags continue to be rejected as `Error: No such option '<flag>'.` with exit code 2.
- **FR-2: Exact flag validation.** `_validate_shard` rejects malformed values with exact messages `must be of the form K/N (e.g. --shard 2/4).`, `must be of the form K/N with integer parts (e.g. --shard 2/4).`, and `requires 1 <= K <= N (e.g. --shard 2/4).`. PRE_CONFIG rules `--shard and --watch cannot be combined; --shard is a CI concern and --watch is a dev-loop concern.` and `--snapshot-check and --snapshot-update cannot be combined.` are first-violation-wins with `Error: ` prefix. PRE_DISPATCH rules remain intact.
- **FR-3: Config fallback resolution.** Effective values follow CLI > `[test]` config > upstream default for `parallel`, `durations`, `strict_orphans`, `random_order`, `seed`, `snapshot_check`. `seed` uses `is not None` so `0` is legal; when `--random-order`/`--no-random-order` is omitted, any of the flag, `config.test.random_order`, or an effective seed turns ordering on, and an explicit `--no-random-order` wins over a configured seed. `effective_snapshot_check = bool(snapshot_check or config.test.snapshot_check or CI.lower() == "true")`, forced `False` if `--snapshot-update`.
- **FR-4: Shard selection.** Sharding selects suites from discovery/plan order (`suite i` → shard `(i % N) + 1`) before random ordering and worker batching. An empty shard prints `--shard K/N: no suites assigned to this shard; nothing to run.` and returns a zeroed passed result without failing.
- **FR-5: Random ordering and seed.** Generate a 31-bit seed from `SystemRandom` when none is supplied; resolve CLI seed else config seed with `is not None`. Apply one `random.Random(seed)` stream to shuffle suites and then each suite's methods AFTER preflight. Emit `Random order: seed <seed> (replay with --seed <seed>)` via always-print text (stderr in root `--json` mode to preserve the single-envelope stdout contract) and record `seed` in the artifact index.
- **FR-6: Snapshot env propagation.** In both isolated and batched worker paths, set `GD_TOOLS_SNAPSHOT_UPDATE=1` iff update mode; set `GD_TOOLS_SNAPSHOT_CHECK=1` iff check mode, otherwise remove `GD_TOOLS_SNAPSHOT_CHECK` from inherited env so CI check mode does not leak into update runs. The addon's `GD_TOOLS_SNAPSHOT_BASE` default (`res://.gd-tools/snapshots`) is honored; pinned addon `.gd` files remain unchanged.
- **FR-7: Run identity and artifact layout.** Create `run_id = uuid.uuid4().hex` conforming to `^[A-Za-z0-9][A-Za-z0-9._-]*$`, write `.gdtools-run` marker at run start, and lay out `.gd-tools/artifacts/<run_id>/{artifacts.json,preflight/*,native/suite-%04d.{manifest,result,events.ndjson,log,coverage}}`. Only existing files appear as realized paths. Retention pruning deletes only direct child run directories containing `.gdtools-run` or `artifacts.json`.
- **FR-8: Artifact index publication.** Publish `artifacts.json` with statuses `passed|failed|error|cancelled|incomplete`, additive `omitted`, `skipped` → `fail_fast: "skipped"`, `seed`, `flaky` and per-suite `flaky_tests` (`is_flaky`: status in `("passed", "pass")` and `attempts > 1`). On interrupt, publish `status="incomplete"` with seed and print `Run interrupted: artifacts marked incomplete at <run_dir>`.
- **FR-9: JSON, JUnit, and human output parity.** JSON payload key order stays `status,total,passed,failed,skipped,duration,junit_xml_path,coverage_data_path,artifact_index_path,failures` with `artifact_index_path` non-null pointing to the published index. Print `Run artifacts: <run_dir>` in human mode and emit JUnit `<properties><property name="artifact_index" value="..." /></properties>` when the index path is non-null.
- **FR-10: Config schema acceptance.** `[test]` accepts `parallel`, `durations`, `random_order`, `seed`, `snapshot_check`, `strict_orphans` with `extra="forbid"` and feeds them into execution per FR-3.
- **FR-11: Golden contract and documentation.** Regenerate `compat/goldens/test_runner/baseline.json` so the 7 vectors previously annotated with the artifact-index divergence assert exact upstream parity; add opt-in additive `cli_rm9b_*` vectors under `GDTOOLS_NATIVE_COMPARE=1` while keeping all `cli_rm9a_*` vectors passing. Retire divergences 7, 9, 13 and the RM-9b part of 8 in `docs/native-test-runner.md` and `docs/cli-contract.md`.

## Non-Functional Requirements

- **NFR-1: Determinism and replay.** Same seed, fixture, and Godot version produce identical suite/method order and shard assignments; seeded failures are replayable with `--seed <seed>`.
- **NFR-2: Oracle contract.** `compat/.venv/bin/python -m gdtools_oracle {manifest --check,verify,compare-native,compare-native-test-runner,compare-native-linter,compare-native-formatter,compare-native-lifecycle,addon-assets --check}` pass; the 20 baseline vector *inputs* remain frozen and all 11 addon `.gd` files remain byte-exact; `gd-tools/` and `compat/src/gdtools_oracle/*` are untouched.
- **NFR-3: Verification layers.** Phase-gated static (`blood check && blood lint`), unit (`blood test`), build (`blood build gdtools.main -o .blood/bin/gdtools`), contract (oracle comparators plus additive vectors), and live Godot 4.8 `unittest discover -s compat/tests` (152 tests, skipped=1).
- **NFR-4: Touch boundary.** Changes confined to `blood/packages/gdtools/`, `compat/goldens/test_runner/`, `compat/tests/`, `docs/`, and Conductor state. No edits to `gd-tools/`, pinned addon `.gd` files, or `compat/src/gdtools_oracle/*`.
- **NFR-5: No regressions.** RM-9a execution/flags/caches/workers, parser, linter, formatter, shared CLI, and lifecycle comparators remain green.
- **NFR-6: Output discipline.** Exact upstream error strings; no ANSI escapes in `--json` mode; errors on stderr; stdout remains a single JSON envelope in root `--json` mode.

## Acceptance Criteria

- **AC-1:** All RM-9b flags parse with exact `--help` text; `--seed -1` and malformed `--shard` values produce the exact upstream Click errors with exit code 2.
- **AC-2:** `--shard` and `--snapshot-check`/`--snapshot-update` mutual exclusions produce the exact upstream first-violation error strings.
- **AC-3:** `[test]` config values for all six fields change execution as CLI defaults and are overridden by explicit CLI flags; `seed = 0` is honored and `--no-random-order` overrides a configured seed.
- **AC-4:** `--shard 2/4` executes exactly the suites at plan indices `1, 5, 9, ...` before ordering; an empty shard succeeds with the exact no-suites message.
- **AC-5:** `--seed 42 --random-order` and replay `--seed 42` yield byte-identical suite/method order, print the exact `Random order: seed ...` line (stderr under `--json`), and record `seed: 42` in `artifacts.json`.
- **AC-6:** `--snapshot-check`, `--snapshot-update`, `config.test.snapshot_check`, and `CI=true` produce the exact worker env values in both isolated and batched execution paths, with inherited CI check cleared on update runs.
- **AC-7:** Every non-empty run creates a SAFE_RUN_ID-marked directory with `.gdtools-run`, `artifacts.json`, realized paths only, correct flaky/fail-fast/omitted metadata, and retention pruning of only marked direct child dirs.
- **AC-8:** Interrupted runs publish `status="incomplete"` indexes with seed and the exact `Run interrupted: ...` line.
- **AC-9:** Root `--json` payload has non-null `artifact_index_path` pointing to an existing index; human output includes `Run artifacts: ...`; JUnit XML includes the `artifact_index` property.
- **AC-10:** `compare-native-test-runner` passes all 20 regenerated baseline vectors byte-exact, all 38 opt-in `cli_rm9a_*` vectors, and new opt-in `cli_rm9b_*` vectors; `GDTOOLS_NATIVE_COMPARE=1` additive mode passes.
- **AC-11:** All other oracle commands, `addon-assets --check`, and live Godot 4.8 unittest discovery pass; `git diff gd-tools/ compat/src/gdtools_oracle/` is empty.
- **AC-12:** `docs/native-test-runner.md` and `docs/cli-contract.md` no longer list divergences 7, 9, 13 or the RM-9b unknown-option flags, while still documenting divergence 10 and RM-10/RM-11 deferred flags.

## Edge Cases

- `--seed 0` (falsy but legal) and `CI=TRUE`/`CI=true`/`CI= true ` casings.
- `--no-random-order` combined with a configured or explicit seed.
- `--shard 1/1`, `--shard N/N`, non-numeric parts, `0/2`, `3/2`, empty parts.
- Shard with more shards than suites; `--exitfirst` / `--isolate=suite` interaction with sharded and randomized runs.
- Snapshot check auto-enabled by `CI=true` while `--snapshot-update` is passed (update wins).
- Inherited `GD_TOOLS_SNAPSHOT_CHECK=1` in the parent environment during an update run.
- Empty `artifact_index_path` suppression when no index is published (interrupt before marker).
- Retention pruning must not delete unmarked sibling directories.
- `--json` mode routing of `Random order:` and `Run artifacts:` lines to stderr.
- Last-wins repeated `--test` while `--tag` accumulates.

## Dependencies

- `20261227-test-runner-execution-parity` (RM-9a: native execution engine, workers, caches, JSON/JUnit reporters, comparator harness).
- Upstream read-only oracle: `gd-tools/src/gd_tools/commands/{test.py,test_validation.py}`, `gd-tools/src/gd_tools/native_test/{command.py,orchestrator.py,ordering.py,artifacts.py,flaky.py,discovery.py}`, `gd-tools/src/gd_tools/config.py`, `gd-tools/src/gd_tools/addons/gd-tools-test/gd_tools_test.gd`.
- Blood skill docs and toolchain (`blood check`, `blood lint`, `blood test`, `blood build`).

## Open Questions & Assumptions

All scope questions resolved during the interview: import existing docs and oracle as seed; wire `[test]` config fully to retire divergence 13; implement full upstream artifact publication including pruning; include all RM-9b flags; require full oracle plus live Godot 4.8 verification.

- **Assumption A-1:** The 20 baseline vector *inputs* stay frozen; their *expected outputs* and divergence annotations are regenerated from upstream to reflect retired divergence 7 (oracle generator source untouched).
- **Assumption A-2:** `.events.ndjson` files are already produced by pinned addon code and passed via `GD_TOOLS_NATIVE_EVENTS`; RM-9b includes their realized paths in the artifact index rather than introducing a new event stream.

## References

- `conductor/roadmap.md` (RM-30), `conductor/archive/20261227-test-runner-execution-parity/spec.md` and `verification/integrated.md`.
- `docs/native-test-runner.md`, `docs/cli-contract.md`, `docs/workflow.md` / `conductor/workflow.md`.
- `compat/goldens/test_runner/baseline.json`, `compat/README.md`, `compat/tests/`.
- `blood/packages/gdtools/test_{options,validation,command,orchestrator,results,discovery,process,io,preflight,protocol}.blood`.
