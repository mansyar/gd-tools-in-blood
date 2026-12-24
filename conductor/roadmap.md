# Conductor Roadmap

<!-- next-rm-id: 28 -->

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
| RM-5 | Implement native test-runner vertical slice | feature | high | RM-2, RM-3, RM-4 | 20261224-native-test-runner-vertical-slice | user |

## Next

| id | title | type | priority | depends_on | track | origin |
| --- | --- | --- | --- | --- | --- | --- |
| RM-7 | Implement native linter with pinned gdtoolkit parity | feature | high | RM-3, RM-4, RM-6 | — | user |
| RM-8 | Implement native formatter with byte parity and safety gates | feature | high | RM-3, RM-4, RM-6 | — | user |
| RM-9 | Complete native test-runner parity | feature | high | RM-5 | — | user |
| RM-10 | Implement native coverage planner, runtime integration, and reports | feature | high | RM-3, RM-4, RM-5, RM-6, RM-9 | — | user |
| RM-11 | Implement watch mode and combined check workflow | feature | high | RM-4, RM-7, RM-8, RM-9, RM-10 | — | user |
| RM-12 | Implement project lifecycle commands and version/doctor contract | feature | high | RM-2, RM-3, RM-4 | — | user |
| RM-13 | Run first-release parity sweep, notices audit, and portable Linux/Windows packaging | chore | high | RM-7, RM-8, RM-11, RM-12 | — | user |
| RM-19 | Escape non-printable Unicode in Python-style repr parity | bug | medium | 20261223-shared-cli-contract | — | review:20261223-shared-cli-contract |
| RM-20 | Match Click group reparse semantics for `--` followed by option-like tokens | bug | medium | 20261223-shared-cli-contract | — | review:20261223-shared-cli-contract |
| RM-21 | Decide raw directory traversal order support for discovery | chore | medium | 20261223-shared-cli-contract | — | review:20261223-shared-cli-contract |
| RM-22 | Fix semicolon statement expected-set parity in GDScript parser | bug | medium | 20261223-lossless-gdscript-parser | — | review:20261223-lossless-gdscript-parser |
| RM-23 | Fix semicolon return-keyword expected-set parity in GDScript parser | bug | medium | 20261223-lossless-gdscript-parser | — | review:20261223-lossless-gdscript-parser |
| RM-24 | Match oracle inline-lambda return-keyword failure diagnostics | bug | medium | 20261223-lossless-gdscript-parser | — | review:20261223-lossless-gdscript-parser |
| RM-25 | Complete context-sensitive pattern-atom expected sets | bug | medium | 20261223-lossless-gdscript-parser | — | review:20261223-lossless-gdscript-parser |
| RM-26 | Deploy coverage addon dependency for the native test runner engine preload | bug | medium | 20261224-native-test-runner-vertical-slice | — | implement:20261224-native-test-runner-vertical-slice |
| RM-27 | Add native parity comparators to the CI contract job | chore | medium | 20261224-native-test-runner-vertical-slice | — | implement:20261224-native-test-runner-vertical-slice |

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
