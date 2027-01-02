# Conductor Roadmap

<!-- next-rm-id: 32 -->

> Planned and future work. The roadmap stores **intent** — ordering, priority,
> and dependencies — not live state. `conductor-status` joins every entry whose
> `track` column is filled to that track's real metadata and registry state, so
> this file never has to be kept in sync by hand. Reorder rows within a bucket
> to set sequence. The roadmap is forward-looking: when a track completes, the
> completion commit removes its row — there is no Done bucket. Abandoned tracks
> move to `Dropped` with an `abandoned after <track-id>` reason. Use
> `conductor-roadmap` to add, refine, promote, or drop items; do not hand-edit
> the `id` or `track` columns.

## Now

| id | title | type | priority | depends_on | track | origin |
| --- | --- | --- | --- | --- | --- | --- |

## Next

| id | title | type | priority | depends_on | track | origin |
| --- | --- | --- | --- | --- | --- | --- |

## Later

| id | title | type | priority | depends_on | track | origin |
| --- | --- | --- | --- | --- | --- | --- |
| RM-14 | Implement legacy migrate command | feature | low | RM-13 | — | user |
| RM-15 | Complete shell-completion edge cases and remaining command polish | feature | low | RM-13 | — | user |
| RM-16 | Add macOS support | feature | low | RM-13 | — | user |
| RM-17 | Add installer and code-signing distribution packaging | chore | low | RM-13 | — | user |
| RM-18 | Add Windows CI and MSI validation once a Blood Windows archive is available | chore | low | 20261223-foundation-workspace-smoke | — | implement:20261223-foundation-workspace-smoke |

## Dropped

| id | title | reason |
| --- | --- | --- |
| RM-20 | Match Click group reparse semantics for `--` followed by option-like tokens | Fixed in 20270102-cli-dashdash-reparse-and-root-help-parity via pure-Blood `Group.resolve_command` reparse at root and `config`, exact pinned root `--help` (F8), 26 additive parity vectors, and full integrated verification (phase 2 checkpoint `0e60bab`) |
| RM-31 | Fix doctor legacy GUT check to require a directory rather than a file | Fixed in 20261227-doctor-gut-fidelity-and-doc-sync via `doctor_is_dir` and green additive vector `doctor_legacy_gut_plain_file` (checkpoint `fec031c`) |
| RM-19 | Escape non-printable Unicode in Python-style repr parity | Fixed in 20261229-shared-cli-repr-and-discovery-parity via pure-Blood Unicode-category range table in `config_unicode.blood`, rewritten `python_str_repr`, 57 additive vectors, red/green proof, and exhaustive `[0, 0x110000)` codepoint parity (checkpoint `6224939`) |
| RM-21 | Decide raw directory traversal order support for discovery | Accepted intentional sorted-order divergence in 20261229-shared-cli-repr-and-discovery-parity via `docs/cli-contract.md` decision and additive sorted-order discovery vector (checkpoint `4c8ce3f`); raw `os.walk` order deliberately not reproduced |
| RM-9 | Complete native test-runner execution and flag parity (RM-9a) | Fixed in 20261227-test-runner-execution-parity via RM-9a parallel workers, ≤12-suite batching, fail-open caches, fail-fast, durations, compact output, and strict-orphan controls (checkpoint `e6cf7b4`) |
| RM-30 | Complete native test-runner selection, ordering, snapshot, and artifact parity (RM-9b) | Fixed in 20261228-test-runner-selection-ordering-artifacts via RM-9b `--shard`, `--random-order`/`--seed`, snapshots, config fallback, and `artifacts.json` publication (checkpoint `6042775`) |
| RM-10 | Implement native coverage planner, runtime integration, and reports | Fixed in 20261229-native-coverage-planner-and-reporters via static planner, runtime collection, six report formats, and the `gdtools coverage` command group (checkpoint `a38f327`) |
| RM-11 | Implement watch mode and combined check workflow | Fixed in 20270101-native-watch-and-check-workflow via `gdtools check`, `test --watch`, `--changed`/`--base`, dependency-graph selection, watch hotkeys, and 27 additive contract vectors (checkpoint `476417a`) |
| RM-28 | Add persistent lint cache and parallel worker execution | Fixed in 20261228-lint-format-caches-and-parallel-workers via persistent lint cache and parallel worker execution (checkpoint `87bc04d`) |
| RM-29 | Add persistent format cache and parallel worker execution | Fixed in 20261228-lint-format-caches-and-parallel-workers via persistent format cache and parallel worker execution (checkpoint `87bc04d`) |
| RM-13 | Run first-release parity sweep, notices audit, and portable Linux/Windows packaging | Shipped in `20270101-first-release-parity-sweep-and-packaging` (checkpoint `82ef724`): full parity sweep, MIT/third-party notices, pinned Blood `0.0.23`, Linux and native Windows `MSI` release packaging with doctor `8/8`, release workflow, and integrated verification; permanent Windows CI/MSI remains RM-18 |
