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
| RM-9 | Complete native test-runner execution and flag parity (RM-9a) | feature | high | 20261224-native-test-runner-vertical-slice | — | user |
| RM-30 | Complete native test-runner selection, ordering, snapshot, and artifact parity (RM-9b) | feature | high | 20261227-test-runner-execution-parity | — | user |
| RM-10 | Implement native coverage planner, runtime integration, and reports | feature | high | 20261223-gdtoolkit-compatibility-oracle-harness, 20261223-shared-cli-contract, 20261224-native-test-runner-vertical-slice, 20261223-lossless-gdscript-parser, 20261227-test-runner-execution-parity, RM-30 | — | user |
| RM-11 | Implement watch mode and combined check workflow | feature | high | 20261223-shared-cli-contract, 20261224-native-linter, 20261226-native-formatter, 20261227-test-runner-execution-parity, RM-30, RM-10 | — | user |
| RM-13 | Run first-release parity sweep, notices audit, and portable Linux/Windows packaging | chore | high | 20261224-native-linter, 20261226-native-formatter, RM-11, 20261227-native-lifecycle-version-doctor | — | user |
| RM-20 | Match Click group reparse semantics for `--` followed by option-like tokens | bug | medium | 20261223-shared-cli-contract | — | review:20261223-shared-cli-contract |
| RM-28 | Add persistent lint cache and parallel worker execution | feature | medium | 20261224-native-linter | — | implement:20261224-native-linter |
| RM-29 | Add persistent format cache and parallel worker execution | feature | medium | 20261226-native-formatter | — | implement:20261226-native-formatter |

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
| RM-31 | Fix doctor legacy GUT check to require a directory rather than a file | Fixed in 20261227-doctor-gut-fidelity-and-doc-sync via `doctor_is_dir` and green additive vector `doctor_legacy_gut_plain_file` (checkpoint `fec031c`) |
| RM-19 | Escape non-printable Unicode in Python-style repr parity | Fixed in 20261229-shared-cli-repr-and-discovery-parity via pure-Blood Unicode-category range table in `config_unicode.blood`, rewritten `python_str_repr`, 57 additive vectors, red/green proof, and exhaustive `[0, 0x110000)` codepoint parity (checkpoint `6224939`) |
| RM-21 | Decide raw directory traversal order support for discovery | Accepted intentional sorted-order divergence in 20261229-shared-cli-repr-and-discovery-parity via `docs/cli-contract.md` decision and additive sorted-order discovery vector (checkpoint `4c8ce3f`); raw `os.walk` order deliberately not reproduced |
