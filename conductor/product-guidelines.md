# Product Guidelines — gd-tools in Blood

## Voice & Tone
- Plain, terse, developer-facing CLI language: say what happened, where, and what to do next.
- Errors are actionable and include the relevant file/path, line/column, or pronged command; avoid marketing language and filler.
- Human terminal output is allowed to be simpler than upstream gd-tools, but must not change meaning, exit status, JSON data, or file bytes.
- Avoid emoji and decorative output in diagnostics; keep output readable in CI logs and Windows consoles.

## UX Principles & Interaction Patterns
- Preserve gd-tools command names, flags, config keys, JSON envelopes, and exit-code semantics for the supported command set.
- Default to safe operations: formatter writes only after parse/safety checks; destructive/overwrite commands require existing gd-tools semantics and clear reporting.
- Prefer non-interactive execution suitable for CI; diagnostics go to stderr and machine data to stdout where gd-tools does so.
- Make failures explicit and deterministic: never silently fall back to Python or report a false clean lint/format result.
- Keep Linux and Windows behaviour aligned; platform differences must be intentional and documented.

## Accessibility
- Do not rely on colour alone to convey severity or status; respect non-TTY/CI environments by keeping plain text fully understandable.
- Use line/column/path diagnostics and stable command summaries so screen readers and log tools can follow output.
- Keep Windows console encoding in mind: emit valid UTF-8, handle non-ASCII paths/comments safely, and avoid terminal control sequences where the target does not support them.

## Design System & Conventions
- CLI-only product; no GUI design system. Establish consistent conventions for subcommand help, error prefixes, path rendering, severity labels, JSON schemas, and exit-code mapping.
- Share parser diagnostics and source spans across lint/format/coverage so messages and locations agree.
- Reuse one internal project/config model rather than duplicating discovery and schema rules per command.

## Content Style & Terminology
- Use upstream terms where the compatibility contract requires them: `gd-tools`, `gdtoolkit`, `GDScript`, `Godot`, `gd-tools.toml`.
- In user-facing docs, describe the bundled native parser/linter/formatter as the native gdtoolkit-compatible engine; avoid implying the binary embeds or invokes Python.
- Refer to Python/upstream components as the reference implementation or compatibility oracle.
- Use relative paths in project-facing messages where practical and consistent with gd-tools; preserve exact JSON/path data contracts.

## Platform Conventions
- Linux and Windows are first-class for the first release; document platform-specific prerequisites (e.g. Godot executable discovery, shell invocation, process termination).
- Preserve project file bytes/line endings according to compatibility requirements; never normalize files in commands that should not rewrite them.
- Shell integration beyond the first-release core commands may follow later; do not let completion work block the core workflow.

## Internationalization & Localization
- English-only diagnostics and documentation for the first release; no translation framework planned.
- Preserve Unicode in source comments/strings and handle non-ASCII paths safely; do not assume ASCII-only projects.

## Legal, Privacy & Compliance
- Preserve MIT notices and attribution for Blood, gdtoolkit, gd-tools, and any bundled assets; maintain third-party notices and audit copied grammar/tests/templates.
- No telemetry, analytics, or network calls by default.
- Do not claim upstream trademarks or official affiliation; document intentional divergences (e.g. `doctor`, `version --json`).

## Open Questions & Assumptions
- **Assumption:** colour/NO_COLOR policy follows existing gd-tools/terminal conventions and can be finalised during CLI implementation.
- **Assumption:** exact human message normalization rules are defined in the compatibility harness; only data contracts are strict.
- **Open:** location and format of user documentation / release notes will be chosen during implementation.
