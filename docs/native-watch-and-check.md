# Native `check`, `--changed`, and `--watch` Workflow

This document is the authoritative contract for the native RM-11 workflow in
`blood/packages/gdtools`: the combined `gdtools check` command, git-change-based
suite selection (`gdtools test --changed` / `--base`), and the native interactive
watch loop (`gdtools test --watch`). It supersedes the deferred-surface notes in
[`docs/cli-contract.md`](cli-contract.md) and
[`docs/native-test-runner.md`](native-test-runner.md).

Exact CLI bytes are pinned by the Python oracle goldens under
`compat/goldens/` and the additive catalogs under
`compat/fixtures/check/`, `compat/fixtures/changed/`,
`compat/fixtures/watch_graph/`, `compat/fixtures/watch_session/`, and
`compat/fixtures/watch_check_contract/`. The relevant comparators are
`compat/.venv/bin/python -m gdtools_oracle compare-native`,
`compare-native-test-runner`, and `compare-native-lifecycle` with
`--binary blood/.blood/bin/gdtools`.

## Combined `gdtools check`

```text
gdtools [OPTIONS] check [OPTIONS] [PATHS]...
```

`check` runs format check, lint, and tests in sequence using the native engine
only — no Python, `gdformat`, `gdlint`, or `watchdog` subprocesses. It appears in
`gdtools --help` alongside `config`, `coverage`, `doctor`, `format`, `lint`,
`test`, and `version`.

| Option | Meaning |
| --- | --- |
| `[PATHS]...` | Optional existing paths forwarded to format check, lint, and test. Nonexistent paths produce `Invalid value for '[PATHS]...': Path '<arg>' does not exist.` (exit 2). |
| `--skip-format`, `--skip-lint`, `--skip-test` | Skip an individual stage. Skipping all three fails with `All stages skipped: enable at least one of format, lint, test.` (exit 2, `UsageError`). |
| `--changed` | Narrow the test stage to suites affected by uncommitted working-tree changes (`git status --porcelain`); forwarded to `test --changed`. |
| `--coverage` | Enable coverage in the test stage. |
| `--fail-fast` | Stop before later stages once a stage fails or errors; remaining stages are recorded as `skipped` with reason `fail-fast`. |
| `--no-cache` | Disable caches for the executed stages. |
| `-j, --jobs INTEGER RANGE [x>=1]` | Worker count forwarded to format and lint (invalid integers and values `< 1` produce Click-compatible errors, exit 2). |
| `--report-format [text\|json\|sarif\|github-actions]` | Aggregate report format (default `text`; invalid choices produce a Click-compatible error, exit 2). |
| `--help` | Show check help and exit 0. |

Root `--json` is handled by the shared v1 envelope: one JSON object is written to
stdout with `command: "check"` and `data` containing the aggregate check JSON,
while human-readable output goes to stderr. Check without root `--json` emits the
selected report format directly.

### Stage order, status, and exit codes

1. Format **check mode** (no writes) → 2. lint → 3. test. Format and lint share
   discovered `.gd` file sets when their excludes match.
2. Each executed stage has status `passed`, `failed`, or `error`. Skipped stages
   have status `skipped` and a `reason` (`--skip-format`, `--skip-lint`,
   `--skip-test`, or `fail-fast`). Error stages additionally carry `error` and
   `exit_code`.
3. Aggregate exit status:
   - `0` — all executed stages passed.
   - `1` — at least one executed stage failed (no errors).
   - `2` — at least one executed stage errored, config loading failed, or a CLI
     usage/validation error occurred. When config loading fails, all three
     stages are marked `error`.
4. The test stage forwards `coverage`, `no_cache`, `changed`, and effective
   `snapshot_check` (`CI=true` or config), runs with `no_exit_code=true`, and
   uses `check_test_stage_run` so the stage result is folded into the aggregate
   check report rather than emitting a nested test envelope.

### Report formats

- `text` — `[OK] <stage>: passed` / `[FAIL] <stage>: failed|error` lines, skip
  lines (suppressed by `-q`), and a final `[OK] All checks passed.`,
  `[FAIL] Check could not complete (see errors above).`, or
  `[FAIL] Check failed: <names>.`; skipped-stage `warnings` in text mode.
- `json` — aggregate object with `all_passed`, `status`, `exit_code`,
  `failed_stages`, `error_stages`, `skipped_stages`, and `stages`.
- `sarif` — SARIF 2.1.0 aggregate report.
- `github-actions` — GitHub Actions annotations plus `check: <stage summary>`
  on stderr.

## Git-changed suite selection: `gdtools test --changed`

```text
gdtools test --changed [--base TEXT] [-v] [OPTIONS] [PATHS]...
```

| Option | Meaning |
| --- | --- |
| `--changed` | Run only suites selected from git-changed files via the static GDScript/scene/resource dependency graph. |
| `--base TEXT` | With `--changed`: diff from `merge-base(<ref>, HEAD)` to `HEAD` instead of the uncommitted working tree (for CI pull requests). Requires `--changed`. |

Change collection (`changes.blood`) uses `git status --porcelain` without
`--base` (uncommitted staged and unstaged changes; rename destination paths
win) or `git merge-base <ref> HEAD` followed by `git diff --name-only <base>
HEAD` with `--base`. Git availability, non-git project roots, and unknown base
refs produce upstream-compatible `GitChangeError` messages with exit 2, for
example `Unknown base ref '<ref>': --base must name an existing git ref
(branch, tag, or commit).`.

### Selection policy

- Watched/runtime suffixes are `.gd`, `.tscn`, and `.tres`; root `project.godot`
  and `gd-tools.toml` are global config. Excluded directories are `.godot`,
  `.gd-tools`, `.git`, `addons/gd-tools-coverage`, and `addons/gd-tools-test`
  (deployed gd-tools addons only; user addons remain selectable).
- A static dependency graph parses `preload`/`load`/`extends`/`class_name`,
  `[ext_resource]`, and autoloads, then computes transitive reverse dependents.
  Editing a helper, scene, or `.tres` resource runs every transitively dependent
  suite. Suite mapping matches exact suite paths first, then sibling
  `test_<stem>.gd` / `<stem>_test.gd` suites (prefix takes precedence), then any
  selected suite with a matching stem (`src/` → `tests/` layouts).
- Editing root global config (`project.godot`, `gd-tools.toml`) selects all
  suites and prints `Global config changed; running full suite.`. Non-runtime
  changes are ignored; a genuinely unmapped runtime file prints `No suite
  mapped for '<path>'; running full suite.` and falls back to the full suite.
- Status notices (written to stderr in root `--json` mode, stdout otherwise):
  - `--changed: no changes detected (working tree vs HEAD); nothing to run.`
    or `--changed: no changes detected (base '<ref>'); nothing to run.`
  - `--changed: <n> of <total> suites selected (<source>)` or
    `--changed: all <total> suites selected (global config change)`
  - `--changed: ignoring <n> non-runtime change(s).`
  - `--changed: no affected suites; nothing to run.`
  - With `-v`, per-path `  <path> -> <detail>` lines where detail is
    `global config (all suites)`, `ignored (non-runtime)`,
    `transitive dependency (N suites): ...`, a suite path, or `no mapping`.
- Empty selection exits 0 with an empty test summary (and a shared v1 envelope
  in `--json` mode).

## Interactive watch mode: `gdtools test --watch`

```text
gdtools test --watch [OPTIONS]
```

`--watch` watches the whole project scope and re-runs dependency-graph-selected
affected suites on change. No path arguments are accepted.

- Banner: `Watching {count} files (.gd, .tscn, .tres, project.godot;
  atomic-save moves included). Press Ctrl+C or 'q' to stop; TTY keys: a=all,
  f=failed, r/Enter=rerun.`
- Interactive TTY keys (enabled only on a real interactive TTY, not with
  `CI=true`): hint
  `Keys: [a] run all  [f] rerun failed  [r/Enter] rerun  [q] quit`;
  `a` runs all suites, `f` reruns failed suites (printing
  `No failed suites to re-run.` when empty), `r`/Enter reruns the last
  selection, `q` prints `Quitting watch session.\n` and exits 0. Ctrl+C
  (0x03) maps to `q`; SIGINT/SIGTERM perform a clean exit. TTY raw-mode setup
  and restore errors degrade safely to non-interactive mode.
- Event source (`watch_events.blood`, `watch_scope.blood`): the `watch`
  capability's recursive watcher is polled on a 0.1 s tick
  (`WATCH_POLL_TICK_MS`), paths are normalized to project-relative POSIX form
  and suffix/exclude filtered, and same-batch delete/create pairs are inferred
  as `moved` events for editor atomic saves. The live watch loop uses
  `watch_session_snapshot` (re-resolved watched files via
  `resolve_watched_files` + `std.sys.Fs.lstat`) fed through
  `watch_snapshot_events`, avoiding holding a linear event source across loop
  iterations.
- Coalescing (`watch_coalescer.blood`, `watch_loop.blood`): `DEFAULT_DEBOUNCE_SECONDS`
  is `0.5`; changes during a run set `dirty_during_run` and trigger an immediate
  rerun on completion without another debounce window. Loop sleep ticks are
  50 ms (`WATCH_TICK_SLEEP_MS`). Run lines are formatted
  `Run {n}: {status} ({count} tests)`; a session with `random_order` pins one
  `session_seed` for all re-runs.
- Suite narrowing (`watch_run_selection`): a single selected suite runs via
  `--suite <name>`, multiple via exact paths, and full selection with no path
  filter. All execution flags except `--shard` (`--coverage`, `--retries`,
  tags, timeouts, etc.) are forwarded through
  `test_execute_with_paths`.
- Root `--json --watch` returns a single watch-start envelope (`command:
  "test"`, exit 0) whose `data` is
  `{"status": "watch", "total": 0, "passed": 0, "failed": 0, "skipped": 0,
  "duration": 0.0, "failures": [], "watch": true}`.

## Flag validation (exit 2 unless noted)

The declarative rule table in `test_validation.blood` is evaluated in order; the
first violation wins.

| Stage | Rule | Message / effect |
| --- | --- | --- |
| Pre-config | `--base` requires `--changed` | `--base requires --changed.` |
| Pre-config | `--changed` excludes `--watch` | `--changed and --watch cannot be combined; --watch already selects suites per change.` |
| Pre-config | `--shard` excludes `--watch` | `--shard and --watch cannot be combined; --shard is a CI concern and --watch is a dev-loop concern.` |
| Pre-config | `--snapshot-check` excludes `--snapshot-update` | `--snapshot-check and --snapshot-update cannot be combined.` |
| Post-config | `--min` / `--show-uncovered` require `--coverage` | `--min is only valid with --coverage; ignoring.` / `--show-uncovered is only valid with --coverage; ignoring.` (warnings) |
| Pre-dispatch | `--watch` forbidden with `CI=true` | `--watch is interactive and cannot run with CI=true.` |
| Pre-dispatch | `--watch` rejects path arguments | `--watch does not accept path arguments; it watches the whole project scope.` |

Two frozen pre-RM-11 `NoSuchOption` strings are deliberately preserved in
`test_deferred_option_rejection` for the pinned vectors
`cli_test_flag_base_unknown` (`test --base` without `--changed`) and
`cli_test_flag_watch_unknown` (`test --watch --changed`) in
`compat/goldens/test_runner/baseline.json`; those two combinations are covered
by `compare-native-test-runner` and excluded from the new byte-exact additive
catalog. All other invalid combinations use the declarative rules above.

## Verification

The RM-11 workflow is covered by Blood unit tests (`*_tests.blood`), pinned
Python-oracle comparators (`compare-native`, `compare-native-test-runner`,
`compare-native-lifecycle`), and additive parity suites:

- `compat/tests/test_watch_graph_additive.py` (14 vectors)
- `compat/tests/test_watch_loop_additive.py`
- `compat/tests/test_watch_session_additive.py` (4 goldens)
- `compat/tests/test_check_additive.py` (27 vectors)
- `compat/tests/test_watch_check_contract.py` (27 consolidated additive vectors,
  7 pinned-baseline SHA-256 digests, and opt-in
  `GDTOOLS_NATIVE_COMPARE=1` byte-for-byte native replay)

See also [`docs/cli-contract.md`](cli-contract.md),
[`docs/native-test-runner.md`](native-test-runner.md),
[`docs/native-coverage.md`](native-coverage.md), and
[`conductor/roadmap.md`](../conductor/roadmap.md).
