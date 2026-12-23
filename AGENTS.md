# Notes for agents

Read `README.md` first — it has the goal, scope, layout, environment and the
open design questions.

## Ground rules

- `gd-tools/` is an upstream **reference snapshot** (Python). Do not edit it
  unless the task explicitly asks; read it to understand behaviour and port
  from it.
- The Blood workspace is `blood/`. Run `blood check` / `blood test` from inside
  `blood/` after edits. Before writing Blood, read the toolchain's skill docs:
  `/root/.blood/default/share/skill/SKILL.md` and its `references/`; use
  `blood guide`, `blood guide std`, `blood guide list` as needed.
- Blood is pre-alpha 0.0.19. Expect gaps; check `references/traps.md` and
  `references/errors.md` before assuming a Rust-like idiom works.
- This machine is memory-constrained (5.9 GB RAM + 4 GB swap, shared with 32
  containers). Do not clone or build the full `anomalyco/blood` repo here; keep
  builds scoped to this workspace and prefer `blood check` / `blood test`.
- Keep the Python implementation and its test suite as the compatibility
  oracle for any ported behaviour.

## Layout

- `README.md` — project brief, environment, open questions
- `blood/` — Blood workspace (`workspace.blood` lists members; currently empty)
- `gd-tools/` — upstream `mansyar/gd-tools` snapshot (commit `1d8cbac…`)

<!-- conductor:start -->
## Conductor

This project uses Conductor for spec-driven development.

- Start with `conductor/index.md`.
- Run `conductor-status` before proposing work.
- Use `conductor-new-track` for new work, `conductor-implement` for
  execution, and `conductor-review` before a PR.
- Treat `conductor/tracks/*/plan.md`, `metadata.json`, `tracks.md`, and
  `review.md` as Conductor state. Do not edit them outside the Conductor
  workflow.
<!-- conductor:end -->
