# Run first-release parity sweep, notices audit, and portable Linux/Windows packaging (RM-13) — Specification

> Requirements are stable. Once an `FR`, `NFR`, or `AC` ID is approved, do not
> renumber it. If a requirement is removed, mark it `Withdrawn` instead of
> deleting it.

## Overview

This track closes the first-release gate for the pure-Blood `gd-tools` port. It performs a full compatibility parity sweep across all shipped comparators and live Godot, reconciles documented divergences against shipped behaviour, audits MIT/third-party notices for the Blood toolchain and upstream Python projects, and produces portable release artifacts for Linux and Windows (release binaries, distribution layout, checksums, and a tag-triggered release workflow). Windows validation runs natively on the linked `MSI` machine rather than by Linux cross-compilation.

## Problem / Motivation

Eighteen feature, parity, and optimization tracks have merged, and `docs/cli-contract.md` still enumerates intentional divergences and deferred items that were partly retired by later tracks. There is no root `LICENSE` or `THIRD-PARTY-NOTICES.md` despite MIT licensing requirements for Blood, gd-tools, and gdtoolkit with notices preserved; no `--release` build or published distribution archive; and no release workflow. Without this sweep, a first release would ship stale divergence claims, unattributed bundled assets, and unvalidated binaries. RM-14 through RM-18 all depend on this gate.

## Goals & Success Metrics

- **Goal:** Verified first-release parity, accurate legal/divergence documentation, and validated portable Linux + Windows release artifacts.
- **Metric:** All six comparators, `addon-assets --check`, both `unittest` suites, and live Godot 4.8 discovery pass; pinned baselines stay byte-identical; every documented divergence matches shipped behaviour; Linux and Windows `--release` binaries pass `--smoke` and CLI checks; SHA256SUMS verify on both archives; CI and release workflows use pinned Blood `0.0.23`.

## Scope

### In Scope

- Full parity sweep: all six `gdtools_oracle` comparators, `addon-assets --check`, `unittest discover -s compat/tests` (offline), live Godot 4.8 discovery with `GODOT_BIN`, and a divergence-by-divergence audit of `docs/cli-contract.md`, `docs/native-*.md`, and `README.md`.
- Licensing and notices: root `LICENSE` (MIT), `THIRD-PARTY-NOTICES.md` enumerating Blood (Anomaly, MIT), upstream `gd-tools` (mansyar, MIT), `gdtoolkit` (MIT), Unicode License V3 and Apache 2.0 notcurses notices bundled with the pinned Blood toolchain, and an audit of pinned addon `.gd` assets and coverage HTML templates. Explicit note that MIT grants no trademark rights to upstream names.
- Linux release packaging: `blood build gdtools.main --release`, distribution directory containing the binary, `LICENSE`, `THIRD-PARTY-NOTICES.md`, documentation pointer, `SHA256SUMS`, tarball generation and verification script, plus `--smoke` (`gdtools-dev-smoke-ok`) and `version`/`doctor` sanity checks.
- Windows release packaging: native `--release` build and equivalent smoke/CLI/notice/archive validation executed on the linked `MSI` environment via a T3 thread (`environmentId` of the reachable full-access link); Windows archive and checksums validated there. No Linux cross-compilation.
- Release workflow: `.github/workflows/release.yml` triggered on `v*` tags and `workflow_dispatch`, with Linux and Windows jobs pinning Blood `0.0.23` and publishing checksummed release archives; Windows CI/MSI permanence remains RM-18.
- Documentation and roadmap sync: reconcile divergence notes, release/install instructions, README status, and retire RM-13 in `conductor/roadmap.md`; write `verification/integrated.md` with full evidence.

### Out of Scope

- RM-14 legacy `migrate`, RM-15 completion polish, RM-16 macOS, RM-17 installer/code-signing, RM-18 permanent Windows CI/MSI.
- RM-20 Click `--` group-reparse semantics and F8 root `--help` omission of five lifecycle commands (kept as documented intentional divergences; separate debt tracks).
- Interactive ANSI styling and standalone `gdlint`/`gdformat` wrappers.
- Edits to `gd-tools/`, `compat/src/gdtools_oracle/*`, pinned baseline goldens, or pinned addon `.gd` assets.
- Numeric performance targets (deferred per `conductor/product.md`; correctness parity remains the gate).

## Bug Details

> Not applicable — this is a chore track, not a bug fix.

## Functional Requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | Run the full parity sweep and record exact results: `manifest --check`, `verify`, `compare-native-parser --binary blood/.blood/bin/gdscriptprobe`, `compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools`, `compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools`, `compare-native`, `compare-native-test-runner`, `compare-native-lifecycle`, `addon-assets --check`, `unittest discover -s compat/tests`, and live Godot `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | must |
| FR-2 | Audit every documented divergence in `docs/cli-contract.md` ("Intentional divergences and limits") and `docs/native-test-runner.md` against shipped behaviour; update stale entries so statements match the code, leaving only genuinely intentional divergences (including `migrate`, F8 root help, ANSI styling, standalone wrappers, schema-1 JSON cache, sorted discovery order) | must |
| FR-3 | Add root `LICENSE` (MIT) and `THIRD-PARTY-NOTICES.md` preserving copyright/licence notices for Blood (`Copyright (c) 2026 Anomaly`, MIT), upstream `gd-tools` (`mansyar`, MIT per `gd-tools/pyproject.toml`), `gdtoolkit`, Unicode License V3, Apache 2.0 notcurses notice from the pinned Blood toolchain, and pinned addon `.gd`/coverage HTML template assets; state that MIT grants no trademark rights to upstream project names | must |
| FR-4 | Produce a Linux `--release` binary via `blood build gdtools.main --release -o ...`, verify `--smoke` prints `gdtools-dev-smoke-ok`, and verify CLI basics (`--help`, `version`, `doctor`) against the expected contract | must |
| FR-5 | Produce a distribution packaging layout and script for Linux containing the release binary, `LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.md`/docs pointer, and `SHA256SUMS`; generate a `.tar.gz` archive and verify extraction plus `sha256sum -c SHA256SUMS` | must |
| FR-6 | Run native Windows `--release` build, `--smoke`, CLI basics, notices inclusion, archive creation, and checksum verification on the linked `MSI` environment via a T3 thread with its `environmentId`; record evidence in `verification/windows.md` and commit it | must |
| FR-7 | Add `.github/workflows/release.yml` triggered by `v*` tags and `workflow_dispatch`, with Linux and Windows jobs pinning Blood `0.0.23` (matching CI), building release artifacts, verifying `--smoke` and checksums, and uploading release archives/checksums | must |
| FR-8 | Keep all pinned baselines byte-stable (`git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`) and keep `gd-tools/` untouched | must |
| FR-9 | Update `README.md` status/release/install sections and `conductor/roadmap.md` to reflect first-release readiness and retire shipped RM-13 (without altering unrelated roadmap rows) | must |
| FR-10 | Write `verification/integrated.md` with exact commands, exit codes, Linux and Windows artifact checksums, divergence audit table, and notices audit results | must |

## Non-Functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | Pinned toolchain parity: release jobs use Blood `0.0.23` and verify `blood --version`; Linux CI pins Clang/LLD 18 as in `.github/workflows/ci.yml` |
| NFR-2 | Offline reproducibility: all comparators and compat unittests run without network; release archives contain all runtime notices |
| NFR-3 | Touch boundary: only root `LICENSE`, `THIRD-PARTY-NOTICES.md`, `scripts/release*`/`packaging*`, `.github/workflows/release.yml`, `docs/*`, `README.md`, `conductor/roadmap.md`, `verification/*`, and Conductor state; no edits to `gd-tools/`, `compat/src/gdtools_oracle/*`, pinned baseline goldens, or pinned addon `.gd`. Narrow documented exception for AC-6 Windows parity: `blood/packages/gdtools/godot.blood` and `blood/packages/gdtools/godot_tests.blood` (Windows executable extension and `PATH` detection matching Python `shutil.which`) |
| NFR-4 | Determinism and verifiability: `SHA256SUMS` are generated from release artifacts inside the distribution layout and verified with `sha256sum -c` (or Windows equivalent) on both platforms |
| NFR-5 | No numeric performance target; correctness parity and clean release validation are the gates, per `conductor/product.md` |
| NFR-6 | Windows validation executes natively on the linked `MSI` environment; if the link becomes unreachable before validation, record the blocker and stop rather than claiming unverified Windows parity |

## Acceptance Criteria

| ID | Criterion | Verifies |
| --- | --- | --- |
| AC-1 | All nine oracle/comparator commands plus offline `unittest discover -s compat/tests` and live Godot `unittest` pass with exit 0 | FR-1 |
| AC-2 | `docs/cli-contract.md` and `docs/native-test-runner.md` divergence statements match shipped behaviour; stale shipped items removed and remaining intentional divergences explicitly listed | FR-2 |
| AC-3 | Root `LICENSE` contains complete MIT text; `THIRD-PARTY-NOTICES.md` lists Blood/Anomaly, gd-tools/mansyar, gdtoolkit, Unicode License V3, notcurses Apache 2.0, bundled addon/template assets, and the no-trademark note | FR-3 |
| AC-4 | Linux `--release` binary prints exactly `gdtools-dev-smoke-ok` for `--smoke`, and `--help`/`version`/`doctor` succeed | FR-4 |
| AC-5 | Linux distribution directory and `.tar.gz` contain binary, `LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.md`, and `SHA256SUMS`; extraction and `sha256sum -c SHA256SUMS` succeed | FR-5 |
| AC-6 | Windows native `--release` build, `--smoke`, CLI basics, archive and checksum verification succeed on the `MSI` environment, with evidence committed in `verification/windows.md` | FR-6 |
| AC-7 | `.github/workflows/release.yml` parses cleanly, pins `BLOOD_VERSION: "0.0.23"`, triggers on `v*` tags and `workflow_dispatch`, and defines Linux + Windows jobs with smoke and checksum verification | FR-7 |
| AC-8 | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` passes | FR-8 |
| AC-9 | `README.md` status and roadmap RM-13 row are accurate; `conductor/roadmap.md` retires RM-13 with reason and leaves RM-20 and Later rows intact | FR-9 |
| AC-10 | `verification/integrated.md` records all commands, results, checksums, and audit tables | FR-10 |
| AC-11 | `blood check`, `blood lint`, `blood test`, and `blood build gdtools.main -o .blood/bin/gdtools` all pass on the track branch | NFR-2 |
| AC-12 | No release script/workflow edit modifies pinned baselines or adds network-dependent steps to offline comparators | NFR-2, NFR-3 |

## Edge Cases

- Windows `MSI` link expires (`2027-01-22T01:46:22Z`) or becomes unreachable: stop with an explicit blocked phase and record the date/link state; never claim Windows validation without native evidence.
- Linux cross-compilation to `x86_64-pc-windows-gnu` fails with `cannot resolve native inputs for gdtools.main`: expected, documented; Windows artifacts must be built on Windows.
- `--smoke` output mismatch or hidden `--smoke` leaking into `--help`: fail release validation.
- Upstream Blood toolchain notices (Unicode License V3, Apache 2.0 notcurses) must be bundled verbatim with the MIT license text; do not substitute a bare MIT file.
- Release workflow tag plus manual dispatch running concurrently: artifact upload must not collide or overwrite checksums.
- Pinned baseline drift detected during sweep: halt and investigate without editing pinned goldens.

## Dependencies

- **Tracks:** `20261224-native-linter`, `20261226-native-formatter`, `20270101-native-watch-and-check-workflow`, `20261227-native-lifecycle-version-doctor` (all archived complete).
- **External:** Pinned Blood `0.0.23` Linux archive (CI), reachable linked `MSI` Windows environment with Blood installed (for FR-6), pinned Godot 4.8 binary `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64`, `compat/.venv` Python 3.11 oracle.

## Open Questions & Assumptions

- **Assumption:** The linked `MSI` environment has a Blood toolchain capable of `blood build gdtools.main --release` and a git checkout of this repository; if not, the Windows phase installs/pins the equivalent Blood version or stops with a recorded blocker.
- **Assumption:** Tag-triggered release artifacts are published as GitHub release assets (tarball/zip + SHA256SUMS), not PyPI or an MSI installer (RM-17/RM-18).
- **Assumption:** Upstream `gd-tools` license notice is derived from `gd-tools/pyproject.toml` (`license = {text = "MIT"}`, author `mansyar`) since the reference snapshot contains no separate `LICENSE` file; preserve upstream attribution accordingly.
- **Question:** Whether to include a code-signing step for Windows once RM-17 lands — out of scope here.

## References

- `conductor/roadmap.md` (RM-13, RM-14..RM-18)
- `conductor/product.md` (Constraints, Assumptions and Open Questions)
- `README.md`, `docs/cli-contract.md`, `docs/native-test-runner.md`, `docs/native-watch-and-check.md`
- `.github/workflows/ci.yml`, `gd-tools/pyproject.toml`, `gd-tools/.github/workflows/release.yml`
- `/root/.blood/toolchains/v0.0.23/{LICENSE,THIRD-PARTY-NOTICES.md,UNICODE-LICENSE.txt}`
- `blood/packages/gdtools/main.blood` (`--smoke`), `compat/README.md`

- **Toolchain upgrade decision (2027-01-02):** Per user direction and the Open Questions allowance, the pinned Blood toolchain was upgraded from `0.0.19` to `0.0.23` (first upstream release shipping `blood-0.0.23-windows-x86_64.zip` and compatible with the unmodified Blood workspace). `0.0.26` was tested and rejected because its new `IoKind.NotPermitted` / `view_escapes` checks fail `blood check` on unmodified product source.
