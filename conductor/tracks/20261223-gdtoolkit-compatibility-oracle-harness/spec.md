# Build Pinned gdtoolkit Compatibility Oracle Harness and Baseline Corpus — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

Build a development/CI-only Python oracle harness under `compat/` pinned to
gdtoolkit 4.8.0 and Python 3.11, plus a deterministic baseline corpus and
committed goldens for formatter, linter, coverage planner, and parser
diagnostics. It becomes the contractual reference for native Blood parity tracks
without introducing any Python runtime dependency into the shipped binary.

## Problem / Motivation

Native Blood implementations need an exact, reproducible compatibility oracle.
gd-tools does not pin gdtoolkit, the host has Python 3.10 (gdtoolkit 4.8.0
requires >=3.11), and there is no committed baseline capturing gdtoolkit's
behavior across real GDScript files, formatter fixtures, linter output, coverage
plans, and syntax errors. Without this harness, downstream
parser/linter/formatter/coverage tracks would have no reliable parity target.

## Goals & Success Metrics

- **Goal:** A pinned, isolated oracle environment and reproducible CLI that
  generates and verifies committed deterministic goldens.
- **Metric:** `compat` verify command exits 0 against generated goldens;
  regeneration is deterministic; all corpus files and goldens have manifest
  hashes/provenance; no product package or shipped binary depends on Python or
  `compat/`.

## Scope

### In Scope

- Isolated Python 3.11 bootstrap/venv under `compat/.venv` (gitignored),
  gdtoolkit `4.8.0` pinned by tag/commit and hash, and gd-tools snapshot
  dependencies installed for oracle use.
- Corpus manifest covering all 107 gd-tools `.gd` files (referenced in place,
  read-only) and all 380 upstream gdtoolkit 4.8.0 `.gd` fixtures vendored with
  MIT notice/provenance.
- A `compat` Python CLI with deterministic regenerate and verify commands plus
  manifest/provenance output.
- Committed goldens for formatter outputs, linter observations, coverage-plan
  JSON, and parser failure diagnostics.
- Normalization rules for volatile runtime values only (temp paths, timestamps,
  checkout paths, Python version banners).
- A separate Linux contract CI job in `.github/workflows/ci.yml`; the existing
  Blood Linux job remains unchanged.
- Documentation of bootstrap, regeneration, verification, provenance, licensing,
  and downstream usage.

### Out of Scope

- Native Blood parser/linter/formatter/coverage implementation (later tracks).
- Product CLI changes, Blood package dependencies on Python/`compat/`, or
  runtime sidecars.
- Windows/macOS execution (Linux evidence now; no platform claims).
- Godot-dependent test execution, add-on runtime behavior, or network telemetry.
- Modifying the read-only `gd-tools/` snapshot or upstream gdtoolkit code.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Provide an isolated bootstrap that uses the locally installed `python3.11` interpreter (alongside unchanged system Python 3.10) to create `compat/.venv` and installs pinned gdtoolkit 4.8.0 (tag `4.8.0`, commit `79bd258d3c048e842403088708f82365e8fefd8f`) plus pinned dependencies and the gd-tools snapshot for oracle use. | must |
| FR-2 | Maintain a corpus manifest covering all 107 gd-tools `.gd` files in place and all 380 gdtoolkit 4.8.0 fixture `.gd` files vendored under `compat/` with SHA-256 hashes, source paths, upstream commit, and MIT provenance/notice. | must |
| FR-3 | Provide a `compat` Python CLI/package with deterministic `generate` and `verify` commands, structured output, and nonzero exit on golden drift or missing/corrupt inputs. | must |
| FR-4 | Capture and commit deterministic formatter baselines: exact formatted bytes for each parseable corpus input and structured failure observations for unparseable inputs, plus runner-level format/check/diff observations where gd-tools provides them. | must |
| FR-5 | Capture and commit deterministic linter baselines: ordered issue records (line/column/rule/message/severity) for corpus inputs under default and representative configured settings, including structured syntax-error behavior and runner JSON/SARIF/GitHub/text observations where available. | must |
| FR-6 | Capture and commit deterministic coverage-plan baselines by running the gd-tools snapshot coverage planner on its plan fixtures and cross-checking committed expected plan JSON. | must |
| FR-7 | Capture parser diagnostics for invalid corpus inputs (error kind, message, line, column/offset) as baseline observations for RM-6. | must |
| FR-8 | Apply normalization only to documented volatile fields while preserving exact bytes, ordering, diagnostics, and exit codes; encode normalization rules and tests in the harness. | must |
| FR-9 | Add a separate Linux `contract` job to `.github/workflows/ci.yml` that provisions Python 3.11, installs the pinned oracle environment, and runs `compat` verification; leave the Blood job and its no-Python behavior intact. | must |
| FR-10 | Document bootstrap, offline verify, regeneration, golden layout, provenance/licensing, normalization rules, and downstream usage; ensure venv/download artifacts are gitignored. | must |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | `compat/` and Python are development/CI-only; no Blood package depends on them and no Python is present in shipped binaries. |
| NFR-2 | Generation and verification are deterministic and reproducible from pinned versions/hashes; verify runs offline after bootstrap; generation is idempotent across repeated runs. |
| NFR-3 | `gd-tools/` remains read-only; vendored upstream fixtures carry MIT license attribution and provenance; container/download/venv artifacts are never committed. |
| NFR-4 | Harness runtime and golden volume stay small and bounded for the constrained machine; goldens are compact deterministic files and no full upstream repo build is required. |
| NFR-5 | Linux evidence is authoritative now; Windows behavior is unverified and deferred under RM-18. |
| NFR-6 | Failures are explicit and actionable (missing Python/venv, version mismatch, corrupt manifest, missing golden, drift), with no hidden global state. |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | Bootstrap creates an isolated Python >=3.11 venv with gdtoolkit 4.8.0 pinned and a working import of both gdtoolkit and gd-tools snapshot. | FR-1 |
| AC-2 | Manifest lists all 107 snapshot `.gd` files and 380 vendored upstream fixtures with hashes, provenance, and MIT notice; hash validation detects corruption. | FR-2 |
| AC-3 | `compat` CLI can generate goldens and verify committed goldens; verify exits 0 when unchanged and nonzero when a golden is missing or altered. | FR-3 |
| AC-4 | Formatter baselines are committed, deterministic on repeat generation, and include exact bytes/structured failures. | FR-4 |
| AC-5 | Linter and parser diagnostic baselines are committed, ordered, deterministic, and cover invalid syntax cases. | FR-5, FR-7 |
| AC-6 | Coverage-plan goldens are committed and match the snapshot's expected plan fixtures under the pinned oracle. | FR-6 |
| AC-7 | Normalization rules cover documented volatile fields only and are covered by harness tests. | FR-8 |
| AC-8 | CI workflow contains a valid Linux `contract` job running harness verification while the Blood job remains unchanged; local verification passes. | FR-9 |
| AC-9 | Documentation and provenance/licensing are complete; `git diff --exit-code main -- gd-tools` and product package checks confirm no read-only/product changes; venv/generated artifacts are ignored. | FR-10, NFR-1, NFR-3 |

## Edge Cases

- Missing `compat/.venv`, missing or wrong `python3.11`, wrong gdtoolkit version,
  corrupt manifest, missing golden, or altered golden.
- Offline `verify` after bootstrap; repeat generate/verify idempotence.
- Corpus inputs with invalid syntax, empty files, UTF-8/non-ASCII, CRLF/LF and
  missing final newline preservation.
- Volatile values such as temp paths, checkout paths, timestamps, and Python
  version banners.
- Corrupt or missing vendored fixture; gd-tools snapshot absence or modification.
- Large corpus or failing gd-tools imports fail clearly without
  partial/misleading golden updates.

## Dependencies

- **Tracks:** `20261223-foundation-workspace-smoke` (RM-1, complete and merged
  at `474eeb9`).
- **External:** Python 3.11 installed locally alongside system Python 3.10
  (environment prerequisite, not committed); network access only during
  bootstrap/CI setup to obtain pinned gdtoolkit 4.8.0 and pinned Python
  dependencies; no Godot binary is required for these baselines.

## Open Questions & Assumptions

- **Assumption:** Local bootstrap uses the installed `python3.11` binary
  (`/usr/bin/python3.11`, currently 3.11.18) to create `compat/.venv`; the
  default `/usr/bin/python3` remains 3.10 and is not modified. CI provisions
  Python 3.11 with `actions/setup-python`.
- **Assumption:** Upstream gdtoolkit fixtures are vendored under `compat/` with
  MIT attribution; `gd-tools/` snapshot files are referenced in place and never
  copied or modified.
- **Assumption:** Goldens are stored compactly while preserving exact bytes and
  failure behavior reproducibly and reviewably.
- **Assumption:** CI runs headless Linux only; live GitHub Actions execution
  remains pending until a git remote exists.

## References

- `gd-tools/pyproject.toml`, `gd-tools/tests/fixtures/`,
  `gd-tools/src/gd_tools/{format_runner,lint_runner,coverage/plan_generator}.py`
- gdtoolkit 4.8.0: `Scony/godot-gdscript-toolkit` tag `4.8.0`, commit
  `79bd258d3c048e842403088708f82365e8fefd8f`
- `docs/runtime-capabilities.md`, `conductor/product.md`,
  `conductor/tech-stack.md`, `conductor/workflow.md`
