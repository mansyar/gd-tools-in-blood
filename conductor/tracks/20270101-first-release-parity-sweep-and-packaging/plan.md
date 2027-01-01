# Run first-release parity sweep, notices audit, and portable Linux/Windows packaging (RM-13) — Implementation Plan

> **Branch:** `chore/20270101-first-release-parity-sweep-and-packaging`
> **Base:** `main` @ `589509d8c536a5ca2eb38ec3bb41f2b3b824614e`
>
> Phase states are `pending`, `in_progress`, `verified`, `failed`, or `blocked`.
> Only the primary agent writes this file. Phase subagents report results and the
> primary records them.

## Phase 1: Full Parity Sweep and Divergence Audit

- **Goal:** Every comparator, offline unittest suite, live Godot 4.8 discovery, and Blood build/test passes, and every divergence statement in the docs matches shipped behaviour.
- **Depends on:** none
- **Covers:** FR-1, FR-2, NFR-2, NFR-4, AC-1, AC-2, AC-8, AC-11
- **Touches:** `docs/cli-contract.md`, `docs/native-test-runner.md`, `docs/native-watch-and-check.md`, `verification/parity-sweep.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `dc8e980`
- **Evidence:** `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-1.md`

- [x] **P1.T1: Run static, unit, and build gates** — covers: FR-1, AC-11
  - [x] **P1.T1.1: Run `blood check`, `blood lint`, `blood test`, `blood build gdtools.main -o .blood/bin/gdtools`**
  - [x] **P1.T1.2: Verify `blood --version` reports pinned `0.0.19`**
- [x] **P1.T2: Run all six comparators, manifest, verify, and addon-assets check** — covers: FR-1, AC-1, AC-8
  - [x] **P1.T2.1: Run `manifest --check` and `verify` against pinned goldens**
  - [x] **P1.T2.2: Run `compare-native-parser`, `compare-native-linter`, `compare-native-formatter`, `compare-native`, `compare-native-test-runner`, `compare-native-lifecycle`, and `addon-assets --check`**
  - [x] **P1.T2.3: Assert `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`**
- [x] **P1.T3: Run offline and live Godot compat unittests** — covers: FR-1, NFR-2, AC-1
  - [x] **P1.T3.1: Run `unittest discover -s compat/tests` offline**
  - [x] **P1.T3.2: Run live Godot `unittest` with pinned `GODOT_BIN`**
- [x] **P1.T4: Reconcile documented divergences against shipped behaviour** — covers: FR-2, AC-2
  - [x] **P1.T4.1: Audit every entry in `docs/cli-contract.md` ("Intentional divergences and limits"), `docs/native-test-runner.md`, and `docs/native-watch-and-check.md`**
  - [x] **P1.T4.2: Retire stale shipped divergences and retain only genuine intentional divergences (`migrate`, F8 root help, ANSI styling, standalone wrappers, schema-1 JSON cache, sorted discovery order)**
  - [x] **P1.T4.3: Record exact commands, results, and divergence audit table in `verification/parity-sweep.md`**

## Phase 2: MIT Licensing and Third-Party Notices Audit

- **Goal:** Root `LICENSE` and `THIRD-PARTY-NOTICES.md` preserve all required copyright/licence notices for the shipped binary and bundled assets.
- **Depends on:** Phase 1
- **Covers:** FR-3, AC-3, NFR-3
- **Touches:** `LICENSE`, `THIRD-PARTY-NOTICES.md`, `verification/notices.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && test -f LICENSE && test -f THIRD-PARTY-NOTICES.md && grep -Fq "Copyright (c) 2026 Anomaly" LICENSE && grep -Fq "mansyar" THIRD-PARTY-NOTICES.md && grep -Fq "Unicode License V3" THIRD-PARTY-NOTICES.md && grep -Fq "Apache" THIRD-PARTY-NOTICES.md && grep -Fiq "trademark" THIRD-PARTY-NOTICES.md`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `06e42fd`
- **Evidence:** `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-2.md`

- [x] **P2.T1: Add root MIT `LICENSE`** — covers: FR-3, AC-3
  - [x] **P2.T1.1: Include full MIT text and preserve Blood/Anomaly copyright notice from the pinned toolchain**
- [x] **P2.T2: Add `THIRD-PARTY-NOTICES.md`** — covers: FR-3, AC-3
  - [x] **P2.T2.1: Attribute Blood (`Copyright (c) 2026 Anomaly`, MIT), upstream `gd-tools` (`mansyar`, MIT per `gd-tools/pyproject.toml`), and `gdtoolkit` (MIT)**
  - [x] **P2.T2.2: Include Unicode License V3 and Apache 2.0 notcurses notices from `/root/.blood/toolchains/v0.0.19/`**
  - [x] **P2.T2.3: Inventory pinned addon `.gd` assets and coverage HTML templates, and state that MIT grants no trademark rights to upstream project names**
- [x] **P2.T3: Record notices audit evidence** — covers: FR-3, NFR-3
  - [x] **P2.T3.1: Write `verification/notices.md` mapping every bundled asset to its licence and notice file**

## Phase 3: Linux Release Build and Portable Packaging

- **Goal:** A reproducible Linux `--release` binary and checksummed distribution tarball pass smoke and CLI checks.
- **Depends on:** Phase 2
- **Covers:** FR-4, FR-5, NFR-1, NFR-4, NFR-5, AC-4, AC-5
- **Touches:** `scripts/release.sh`, `scripts/release-verify.sh`, `.gitignore`, `verification/linux.md`
- **Verification:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && bash scripts/release.sh linux && bash scripts/release-verify.sh linux`
- **Status:** verified

- [x] **P3.T1: Implement Linux release build script** — covers: FR-4, NFR-1, AC-4
  - [x] **P3.T1.1: Run `blood --version` pin check and `blood pkg fetch`**
  - [x] **P3.T1.2: Build `blood build gdtools.main --release -o <dist>/gdtools`**
  - [x] **P3.T1.3: Verify `--smoke` prints `gdtools-dev-smoke-ok` and `--help`/`version`/`doctor` succeed**
- [x] **P3.T2: Implement Linux distribution layout, tarball, and SHA256SUMS** — covers: FR-5, NFR-4, AC-5
  - [x] **P3.T2.1: Assemble distribution directory with binary, `LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.md`, and `SHA256SUMS`**
  - [x] **P3.T2.2: Create `.tar.gz` archive and generate `SHA256SUMS` for archive and binary**
  - [x] **P3.T2.3: Add `.release/` to `.gitignore`**
- [x] **P3.T3: Implement and run `scripts/release-verify.sh linux`** — covers: FR-5, AC-5
  - [x] **P3.T3.1: Extract the tarball into a clean temp dir, run `sha256sum -c SHA256SUMS`, and re-run `--smoke` on the extracted binary**
  - [x] **P3.T3.2: Record command output, artifact names, and checksums in `verification/linux.md`**

**Result:** verified
**Checkpoint:** 36a747e
**Evidence:** conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-3.md

## Phase 4: Native Windows Release Build and Validation on MSI Environment

- **Goal:** A native Windows `--release` binary and checksummed archive are built and validated on the linked `MSI` environment, with evidence committed.
- **Depends on:** Phase 3
- **Covers:** FR-6, NFR-4, NFR-6, AC-6
- **Touches:** `scripts/release.ps1`, `verification/windows.md`, `blood/packages/gdtools/godot.blood`, `blood/packages/gdtools/godot_tests.blood`
- **Verification:** `t3_environment_links` confirms `MSI` reachable/full-access; on that environment run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows` and commit its output plus checksums in `verification/windows.md`; on Linux run `(cd blood && BLOOD_TOOLCHAIN=0.0.23 blood check && BLOOD_TOOLCHAIN=0.0.23 blood lint && BLOOD_TOOLCHAIN=0.0.23 blood test && BLOOD_TOOLCHAIN=0.0.23 blood build gdtools.main -o .blood/bin/gdtools) && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `a4cebe8` (published range `eeaef7c..a4cebe8`; fallback range retained because MSI evidence commits were already pushed to `origin`, and no force-push is permitted)
- **Evidence:** conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-4.md
- **Retry:** Per user direction, the pinned Blood toolchain was upgraded from `0.0.19` to `0.0.23` (commit `c93afa6`) to obtain the first official Windows x86_64 release archive; Phase 4 validated natively on `MSI` with pinned Blood `0.0.23` without modifying `blood/package.lock`.
- **NFR-3 exception:** Windows `doctor` AC-6 requires our native Godot executable detection (`blood/packages/gdtools/godot.blood`) to recognize Windows `.exe`/`.cmd`/`.bat` and `;`-delimited `PATH` instead of POSIX execute bits, matching Python `shutil.which` parity; the two `blood/packages/gdtools/godot*.blood` files are the sole product-source touch added for this fix.

- [x] **P4.T1: Implement Windows release and verification script** — covers: FR-6, NFR-4, NFR-6
  - [x] **P4.T1.1: Verify `blood --version`, fetch packages, and build `blood build gdtools.main --release` natively on Windows**
  - [x] **P4.T1.2: Verify `--smoke` equals `gdtools-dev-smoke-ok` and `--help`/`version`/`doctor` succeed**
  - [x] **P4.T1.3: Assemble Windows distribution directory with binary, `LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.md`, archive, and `SHA256SUMS`; verify checksums**
- [x] **P4.T2: Run native validation on linked `MSI` environment** — covers: FR-6, AC-6, NFR-6
  - [x] **P4.T2.1: Launch a T3 thread with the `MSI` environmentId on the track branch and execute `scripts/release.ps1 -Platform windows`**
  - [x] **P4.T2.2: Commit exact commands, Blood version, `--smoke` output, artifact name, and SHA256 in `verification/windows.md`**
  - [x] **P4.T2.3: Stop with a blocked phase if the `MSI` link is unreachable; do not claim unverified Windows parity**

## Phase 5: Release Workflow, Docs/Roadmap Sync, and Integrated Verification

- **Goal:** Tag/manual release workflow, accurate README/roadmap, and full integrated verification evidence close the release gate.
- **Depends on:** Phase 4
- **Covers:** FR-7, FR-8, FR-9, FR-10, NFR-1, NFR-2, NFR-3, NFR-5, AC-7, AC-8, AC-9, AC-10, AC-12
- **Touches:** `.github/workflows/release.yml`, `README.md`, `conductor/roadmap.md`, `verification/integrated.md`
- **Verification:** `(cd blood && BLOOD_TOOLCHAIN=0.0.23 blood check && BLOOD_TOOLCHAIN=0.0.23 blood lint && BLOOD_TOOLCHAIN=0.0.23 blood test && BLOOD_TOOLCHAIN=0.0.23 blood build gdtools.main -o .blood/bin/gdtools && BLOOD_TOOLCHAIN=0.0.23 blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && BLOOD_TOOLCHAIN=0.0.23 blood build lintprobe.main -o .blood/bin/lintprobe && BLOOD_TOOLCHAIN=0.0.23 blood build formatprobe.main -o .blood/bin/formatprobe) && compat/.venv/bin/python -c "import yaml; d=yaml.safe_load(open('.github/workflows/release.yml')); assert 'v*' in d[True]['push']['tags']; assert d['env']['BLOOD_VERSION']=='0.0.23'" && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json`
- **Status:** verified

- [x] **P5.T1: Add `.github/workflows/release.yml`** — covers: FR-7, NFR-1, AC-7
  - [x] **P5.T1.1: Trigger on `v*` tags and `workflow_dispatch`, pin `BLOOD_VERSION: "0.0.23"`, install Clang/LLD 18 on Linux**
  - [x] **P5.T1.2: Define Linux and Windows jobs calling the release scripts, verifying `--smoke` and checksums, and uploading release archives with SHA256SUMS**
- [x] **P5.T2: Sync README and roadmap** — covers: FR-9, NFR-3, AC-9
  - [x] **P5.T2.1: Update `README.md` status, release/install instructions, Linux/Windows support statements, and notice pointer**
  - [x] **P5.T2.2: Move RM-13 to `Dropped` with reason linking this track and its PR; leave RM-20 and Later rows intact**
- [x] **P5.T3: Integrated verification and evidence** — covers: FR-8, FR-10, NFR-2, NFR-3, NFR-5, AC-8, AC-10, AC-12
  - [x] **P5.T3.1: Re-run the full comparator, unittest, live Godot, build, and baseline-diff chain**
  - [x] **P5.T3.2: Write `verification/integrated.md` with exact commands, exit codes, Linux/Windows checksums, and divergence/notices audit tables**

**Result:** verified
**Checkpoint:** 82ef724
**Evidence:** conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-5.md

## Phase R1: Review Fixes

- **Goal:** Resolve review findings F1–F4 (README Windows checksum snippet, stale Blood 0.0.19/Windows Unverified doc claims, trailing whitespace, stale is_executable_file doc comment).
- **Depends on:** Phase 5
- **Covers:** F1, F2, F3, F4
- **Touches:** `README.md`, `docs/cli-contract.md`, `docs/parser-contract.md`, `docs/runtime-capabilities.md`, `docs/native-coverage.md` (reported deviation for F2 stale-version grep), `verification/linux.md`, `blood/packages/gdtools/godot.blood`
- **Verification:** `git diff --check c852c16b6203a8fb281cce77401516eac8464347..HEAD -- . ':!conductor' && (cd blood && BLOOD_TOOLCHAIN=0.0.23 blood check && BLOOD_TOOLCHAIN=0.0.23 blood lint && BLOOD_TOOLCHAIN=0.0.23 blood test && BLOOD_TOOLCHAIN=0.0.23 blood build gdtools.main -o .blood/bin/gdtools) && ! grep -En 'Blood 0\.0\.19|pinned Blood 0\.0\.19|Windows.*Unverified' docs/*.md`
- **Status:** verified
- **Result:** verified
- **Checkpoint:** `8e20b51` (published fallback range `67d306d..8e20b51`; primary verification evidence `a409217`)
- **Evidence:** `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-R1.md`

- [x] **R1.T1: Resolve F1** — covers: F1
  - [x] **R1.T1.1: Fix `README.md:95` PowerShell checksum split and validate snippet on Windows**
- [x] **R1.T2: Resolve F2** — covers: F2
  - [x] **R1.T2.1: Remove stale Blood 0.0.19 CI claims and Windows Unverified statements from `docs/cli-contract.md`, `docs/parser-contract.md`, and `docs/runtime-capabilities.md`** (plus reported deviation in `docs/native-coverage.md:143`)
- [x] **R1.T3: Resolve F3 and F4** — covers: F3, F4
  - [x] **R1.T3.1: Trim trailing whitespace in `verification/linux.md:32,57`**
  - [x] **R1.T3.2: Update `blood/packages/gdtools/godot.blood:194` doc comment for POSIX vs Windows executability**
