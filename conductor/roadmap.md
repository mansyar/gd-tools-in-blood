# Conductor Roadmap

<!-- next-rm-id: 19 -->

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
| RM-1 | Set up foundation workspace, standalone build, and Linux + Windows CI smoke | chore | high | — | 20261223-foundation-workspace-smoke | user |
| RM-2 | Spike platform runtime capabilities and record go/no-go findings | chore | high | RM-1 | — | user |
| RM-3 | Build pinned gdtoolkit compatibility oracle harness and baseline corpus | feature | high | RM-1 | — | user |
| RM-4 | Implement shared CLI contract for config, discovery, exclusions, JSON envelopes, and exit codes | feature | high | RM-1, RM-2, RM-3 | — | user |
| RM-5 | Implement native test-runner vertical slice | feature | high | RM-2, RM-3, RM-4 | — | user |
| RM-6 | Implement lossless GDScript parser with spans, trivia, diagnostics, and recovery | feature | high | RM-1, RM-3 | — | user |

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
| RM-18 | Add Windows CI and MSI validation once a Blood Windows archive is available | chore | medium | 20261223-foundation-workspace-smoke | — | implement:20261223-foundation-workspace-smoke |

## Later

| id | title | type | priority | depends_on | track | origin |
| --- | --- | --- | --- | --- | --- | --- |
| RM-14 | Implement legacy migrate command | feature | low | RM-13 | — | user |
| RM-15 | Complete shell-completion edge cases and remaining command polish | feature | low | RM-13 | — | user |
| RM-16 | Add macOS support | feature | low | RM-13 | — | user |
| RM-17 | Add installer and code-signing distribution packaging | chore | low | RM-13 | — | user |

## Dropped

| id | title | reason |
| --- | --- | --- |
