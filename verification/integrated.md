# Integrated Verification — First-Release Parity, Notices, and Portability

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: 5 (Covers FR-7, FR-8, FR-9, FR-10, NFR-1..NFR-5, AC-7..AC-12)
- Date: 2027-01-02
- Branch: `chore/20270101-first-release-parity-sweep-and-packaging`
- Phase base: `36f6667`
- Toolchain: pinned Blood `0.0.23` (`BLOOD_TOOLCHAIN=0.0.23 blood` on Linux; `blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)`); Windows native `blood 0.0.23 (#5451f8f8, store vintage #ce5d0f30)`
- Clang / LLD: 18 (matching `.github/workflows/ci.yml` and `.github/workflows/release.yml`)
- Godot: `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64` (`4.8.stable.official.6b1d9928d`)
- Oracle venv: `compat/.venv/bin/python` (Python 3.11, `gdtoolkit 4.8.0`)
- Result: **verified**

## Exact Phase 5 verification command

Run synchronously in the foreground from the repository root; exit code `0`:

```bash
(cd blood && BLOOD_TOOLCHAIN=0.0.23 blood check && BLOOD_TOOLCHAIN=0.0.23 blood lint && BLOOD_TOOLCHAIN=0.0.23 blood test && BLOOD_TOOLCHAIN=0.0.23 blood build gdtools.main -o .blood/bin/gdtools && BLOOD_TOOLCHAIN=0.0.23 blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && BLOOD_TOOLCHAIN=0.0.23 blood build lintprobe.main -o .blood/bin/lintprobe && BLOOD_TOOLCHAIN=0.0.23 blood build formatprobe.main -o .blood/bin/formatprobe) && compat/.venv/bin/python -c "import yaml; d=yaml.safe_load(open('.github/workflows/release.yml')); assert 'v*' in d[True]['push']['tags']; assert d['env']['BLOOD_VERSION']=='0.0.23'" && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json
```

### Per-command results

Every command below ran synchronously in the foreground; each exited before the next started. Full Phase 5 output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2d340fd7c001XzGaxgW4T9E3bN.out`.

| Layer | Command | Exit | Result summary |
| --- | --- | --- | --- |
| Static (Blood) | `(cd blood && BLOOD_TOOLCHAIN=0.0.23 blood check)` | 0 | `ok: check` |
| Lint (Blood) | `(cd blood && BLOOD_TOOLCHAIN=0.0.23 blood lint)` | 0 | 4158 advice-only `lint[...]` lines, no errors |
| Unit (Blood) | `(cd blood && BLOOD_TOOLCHAIN=0.0.23 blood test)` | 0 | `ok listed=0 picked=502 executed=228 passed=502 failed=0 skipped=0 refused=0 cached=274` |
| CLI build | `(cd blood && BLOOD_TOOLCHAIN=0.0.23 blood build gdtools.main -o .blood/bin/gdtools)` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Probe builds | `(cd blood && BLOOD_TOOLCHAIN=0.0.23 blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && BLOOD_TOOLCHAIN=0.0.23 blood build lintprobe.main -o .blood/bin/lintprobe && BLOOD_TOOLCHAIN=0.0.23 blood build formatprobe.main -o .blood/bin/formatprobe)` | 0 | all three dev-only probes built |
| Release workflow YAML | `compat/.venv/bin/python -c "import yaml; d=yaml.safe_load(open('.github/workflows/release.yml')); assert 'v*' in d[True]['push']['tags']; assert d['env']['BLOOD_VERSION']=='0.0.23'"` | 0 | parsed cleanly; `v*` tag trigger and `BLOOD_VERSION: "0.0.23"` asserted |
| Manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`; gd-tools 107 + upstream-gdtoolkit-4.8.0 380 = 487 |
| Goldens | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 482`, `mismatches: []`, `status: ok` |
| Parser comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `checked: 499`, `mismatches: []` |
| Linter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 994`, `mismatches: []` |
| Formatter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490`, `mismatches: []` |
| CLI contract comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `checked: 98`, `mismatches: []` |
| Test-runner comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked: 19`, `mismatches: []` |
| Lifecycle comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `checked: 37`, `profile: native`, 7 suites, `mismatches: []` |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`; 11 pinned `.gd` assets byte-identical |
| Compat unittests (offline) | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 336 tests in 584.029s`, `OK (skipped=26)` |
| Compat unittests (live Godot 4.8) | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 336 tests in 688.517s`, `OK (skipped=10)` |
| Pinned baseline immutability | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 | clean |

### Release workflow verification

`.github/workflows/release.yml` parses cleanly with PyYAML (`compat/.venv/bin/python -c ...`, exit 0). It triggers on `push.tags: ['v*']` and `workflow_dispatch`, sets `env.BLOOD_VERSION: "0.0.23"`, pins Clang/LLD 18 and the SHA256-verified `blood-0.0.23-linux-x86_64.tar.gz` in the Linux job, installs the SHA256-verified `blood-0.0.23-windows-x86_64.zip` in the native Windows job, runs `scripts/release.sh linux` + `scripts/release-verify.sh linux` and `scripts/release.ps1 -Platform windows` respectively, asserts `--smoke` == `gdtools-dev-smoke-ok`, verifies `SHA256SUMS` in both jobs, uses run-ID-scoped artifact names (`gdtools-linux-x86_64-${{ github.run_id }}`, `gdtools-windows-x86_64-${{ github.run_id }}`), serializes same-ref runs with `concurrency`, and publishes release assets only on `v*` tag pushes via a separate `publish` job with platform-scoped checksum filenames (no manual-dispatch/tag-push asset collision). No offline comparator gains a network step.

## Linux release artifact checksums

Evidence from `verification/linux.md` (Phase 3, produced under Blood `0.0.19` before the user-directed `0.0.23` upgrade in `c93afa6`; CI/release workflow builds with pinned `0.0.23`). `--smoke` = `gdtools-dev-smoke-ok`; `doctor` = `8/8 checks passed`; `sha256sum -c SHA256SUMS` exited 0 for both the release-root and extracted distribution checksums.

Layout (`.release/linux/`): `gdtools-0.1.0-linux-x86_64.tar.gz` (2,440,731 bytes), `SHA256SUMS`, and `gdtools-0.1.0-linux-x86_64/` containing `gdtools` (5,308,272 bytes), `LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.md`, `SHA256SUMS`.

`.release/linux/SHA256SUMS`:

```text
6fd7a341612faf6f32aff3a70174cdcdd7d5b93eae2aaf7f5ac1d64a9c8469b3  gdtools-0.1.0-linux-x86_64.tar.gz
fa84799bb8387943239923b57f4219295bd19afa4c1748e7c458256107945140  gdtools-0.1.0-linux-x86_64/gdtools
b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021  gdtools-0.1.0-linux-x86_64/LICENSE
83f7ac3d6befbb9d85234ce8798812e0c70b367c8534b9ed1a6806d63cbb2cca  gdtools-0.1.0-linux-x86_64/THIRD-PARTY-NOTICES.md
54aa82153fbc2e8b9449127d66be70836e3270a87ac0d053bd303807fad0e2ba  gdtools-0.1.0-linux-x86_64/README.md
95739bba31c2339160e3d340e9472846e6e5e5537122716ff7311ca4ceb8292e  gdtools-0.1.0-linux-x86_64/SHA256SUMS
```

`.release/linux/gdtools-0.1.0-linux-x86_64/SHA256SUMS` (bundled in archive):

```text
fa84799bb8387943239923b57f4219295bd19afa4c1748e7c458256107945140  gdtools
b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021  LICENSE
83f7ac3d6befbb9d85234ce8798812e0c70b367c8534b9ed1a6806d63cbb2cca  THIRD-PARTY-NOTICES.md
54aa82153fbc2e8b9449127d66be70836e3270a87ac0d053bd303807fad0e2ba  README.md
```

## Windows release artifact checksums

Evidence from `verification/windows.md` (Phase 4, native Windows x86_64 on the linked `MSI` host, official SHA256-verified Blood `0.0.23` Windows archive `5db3eb5c56217271f373b0000e5e6f8943a2eb22bf043af9d9da8aa95a2869dc`). `scripts/release.ps1 -Platform windows` exited 0; `--smoke` = `gdtools-dev-smoke-ok` (built and extracted); `doctor` = `8/8 checks passed` (exit 0, built and extracted); checksums verified with both `Get-FileHash` and `sha256sum -c` in `.release/windows/` and the extracted distribution directory.

Layout (`.release/windows/`): `gdtools-0.1.0-windows-x86_64.zip` (2,396,712 bytes), `SHA256SUMS` (638 bytes), and `gdtools-0.1.0-windows-x86_64/` containing `gdtools.exe` (5,298,688 bytes), `LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.md`, `SHA256SUMS` (317 bytes). Archive SHA256: `9e72a95982251e49e8161263d3e35d64b71cbdb463100b5de72cabdfd049d5fc`; binary SHA256: `72928e72985a2ba54392e3c79c49d89652834ae835c3bcf41c99f1148a3a4572`.

`.release/windows/SHA256SUMS`:

```text
9e72a95982251e49e8161263d3e35d64b71cbdb463100b5de72cabdfd049d5fc  gdtools-0.1.0-windows-x86_64.zip
72928e72985a2ba54392e3c79c49d89652834ae835c3bcf41c99f1148a3a4572  gdtools-0.1.0-windows-x86_64/gdtools.exe
b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021  gdtools-0.1.0-windows-x86_64/LICENSE
ccf07c764550424473617b4009c36d27f333ad0efef9471e7283795b93ab8c01  gdtools-0.1.0-windows-x86_64/THIRD-PARTY-NOTICES.md
54aa82153fbc2e8b9449127d66be70836e3270a87ac0d053bd303807fad0e2ba  gdtools-0.1.0-windows-x86_64/README.md
74788f3613223ba786e059ad1feea97f55827deca4649e3ffd78498222d414c2  gdtools-0.1.0-windows-x86_64/SHA256SUMS
```

`.release/windows/gdtools-0.1.0-windows-x86_64/SHA256SUMS` (bundled in archive):

```text
72928e72985a2ba54392e3c79c49d89652834ae835c3bcf41c99f1148a3a4572  gdtools.exe
b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021  LICENSE
ccf07c764550424473617b4009c36d27f333ad0efef9471e7283795b93ab8c01  THIRD-PARTY-NOTICES.md
54aa82153fbc2e8b9449127d66be70836e3270a87ac0d053bd303807fad0e2ba  README.md
```

**Final-tree Linux release checksums (primary integrated verification, pinned Blood `0.0.23` and Phase 5 `README.md`):** `.release/linux/SHA256SUMS` — `c6a5e43ffe65d6f621e254b80338e90e2fe5e5c060754f5e99796e9b7c8f089d  gdtools-0.1.0-linux-x86_64.tar.gz`, `7a0fc7a64627618ebfc5024e3de71b7d69f76b07cf108bb9c778ab60184653dc  gdtools-0.1.0-linux-x86_64/gdtools`, `b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021  gdtools-0.1.0-linux-x86_64/LICENSE`, `ccf07c764550424473617b4009c36d27f333ad0efef9471e7283795b93ab8c01  gdtools-0.1.0-linux-x86_64/THIRD-PARTY-NOTICES.md`, `bed41ccded06e39e6be3308e2bf4bcfdbefc3cc509988ab453be4e9ea7698eca  gdtools-0.1.0-linux-x86_64/README.md`, `34c597ba98f5dd4e5df1ab065a56566bed432d12a01d12085c8de0190d8d2724  gdtools-0.1.0-linux-x86_64/SHA256SUMS`; `bash scripts/release.sh linux` + `bash scripts/release-verify.sh linux` exit 0 with `--smoke: gdtools-dev-smoke-ok`, `doctor: 8/8 checks passed`, release-root 6/6 and extracted 4/4 OK.

**Provenance note on bundled text checksums:** the Phase 3 Linux and Phase 4 Windows `SHA256SUMS` above record the exact bytes of their respective release directories and are not rewritten here (pinned evidence). They predate the Phase 5 `README.md` status/install refresh (current root `README.md` SHA256 `bed41ccded06e39e6be3308e2bf4bcfdbefc3cc509988ab453be4e9ea7698eca`), so the `README.md` entry `54aa82153fbc2e8b9449127d66be70836e3270a87ac0d053bd303807fad0e2ba` refers to the Phase 3/4 README bytes; similarly, the Linux `THIRD-PARTY-NOTICES.md` entry `83f7ac3d...` reflects the pre-`0.0.23` toolchain notice text while the Windows entry `ccf07c76...` reflects pinned `0.0.23`. `.github/workflows/release.yml` regenerates `SHA256SUMS` from the current tree on every run, so published artifacts stay self-consistent.

## Intentional-divergence audit

From `verification/parity-sweep.md` (Phase 1). Retained intentional divergences: `migrate` (RM-14) deferred, F8 root-help omission of five lifecycle commands, interactive ANSI styling, standalone `gdlint`/`gdformat` wrappers, schema-1 JSON caches (lint/format), and sorted discovery order (RM-21), plus the verified implementation-specific differences below.

| Source | Statement | Verdict | Action |
| --- | --- | --- | --- |
| `docs/cli-contract.md` — No network update/addon checks | Native binary performs no network update/addon checks (`GD_TOOLS_NO_UPDATE_CHECK=1` equivalent) | Genuine, matches pure-Blood code | Retain |
| `docs/cli-contract.md` — Deferred lifecycle surface | Only `migrate` (RM-14) remains unimplemented; all other commands (including RM-11 `check`, `--watch`, `--changed`, coverage, lifecycle) are shipped | Stale phrasing implying multiple deferred slices; root help F8, ANSI styling, standalone `gdlint` omitted from the bullet | Rewrote bullet to name only `migrate` plus F8 root help, ANSI styling, and standalone wrappers (`gdlint`, `gdformat`) |
| `docs/cli-contract.md` — Linter divergences | Structured gdlint config/YAML/path errors exit 2 instead of bare Python tracebacks; ANSI styling not byte-matched; schema-1 JSON cache instead of SQLite; deterministic bounded-fiber ordering; `--fix` warning + cache bypass | Genuine; `--fix` read-only warning itself is parity, cache bypass is native-only | Retain, clarified `--fix` warning parity and added "no standalone `gdlint` executable" |
| `docs/cli-contract.md` — Formatter divergences | Pure-Blood engine, schema-1 JSON cache, deterministic bounded-fiber ordering, no standalone `gdformat`, no indent CLI/config surface, ANSI/human/help blocks, startup addon warnings, cache-file creation | Mostly genuine; startup addon warnings confirmed; `Invalid TOML / config produces clean structured ConfigError output without Python TOML parser detail` stale/misleading | Retained genuine divergences; retired the stale TOML/ConfigError sentence |
| `docs/cli-contract.md` — Linux-first; Windows deferred | "Linux is the authoritative platform ... Windows runtime validation is deferred under RM-18" | Stale as an intentional divergence: RM-18 is permanent Windows CI/MSI, not a decision to forgo Windows validation | Retired from divergence list; replaced with "Implementation boundary and platform status" section pointing to `README.md`, `runtime-capabilities.md`, and RM-18 |
| `docs/cli-contract.md` — Discovery traversal order (RM-21) | Native `std.sys.Fs.list` name-sorted traversal; raw `os.walk`/`os.scandir` order not reproduced | Genuine accepted divergence | Retain |
| `docs/cli-contract.md` — Simplified human output | Help text and human tables may be simpler where vectors use `exit_only`/`ignore` | Genuine | Retain (cross-referenced with ANSI styling) |
| `docs/cli-contract.md` — Pure-Blood product | Only Blood + declared std capabilities in shipped code; `compat/` dev-only | Accurate implementation boundary, not an upstream CLI divergence | Moved to "Implementation boundary and platform status" section |
| `docs/native-test-runner.md` — Divergence 1 (`_version.txt` `0.1.0\n`) | Both managed addons stamp Blood package version `0.1.0\n` vs upstream `1.0.0\n` | Genuine, matches shipped code | Retain |
| `docs/native-test-runner.md` — Divergence 2 (embedded addon assets) | Eleven `.gd` files embedded as generated constants checked by `addon-assets --check` | Genuine; `addon-assets --check` exit 0 | Retain |
| `docs/native-test-runner.md` — Divergence 3 (integral floats in protocol integers) | Godot JSON float-valued integers accepted, non-integral rejected | Genuine | Retain |
| `docs/native-test-runner.md` — Divergence 4 (`NativePreflightError`) | Preflight failures use `NativePreflightError`; import failures keep `GdToolsError` | Genuine | Retain |
| `docs/native-test-runner.md` — Divergence 5 (synthetic `<process>` result) | Spawn failure/missing run dir yields synthetic `<process>` `engine` result | Genuine | Retain |
| `docs/native-test-runner.md` — Divergence 6 (bounded drain on teardown) | ~200 ms drain before SIGKILL | Genuine | Retain |
| `docs/native-test-runner.md` — Divergence 8 (frozen pre-RM-11 `NoSuchOption`) | Two combinations preserve pinned wording (`test --base` without `--changed`, `test --watch --changed`) | Genuine | Retain |
| `docs/native-test-runner.md` — Divergence 10 (coverage addon shipped and exercised) | Both addons auto-synced on every `test` run; upstream does not deploy per run | Genuine, verified by real-Godot integration tests | Retain |
| `docs/native-test-runner.md` — Divergence 11 (signal handling) | `std.sys.Signals` watcher maps interrupt to exit 130, no JUnit write | Genuine | Retain |
| `docs/native-test-runner.md` — Divergence 12 (non-byte-exact human table) | Human tables/help simpler where vectors compare exit codes only | Genuine | Retain |
| `docs/native-test-runner.md` — Deferred surface | Stale claim that `REMOVED_COVERAGE_FILES` cleanup is not implemented | Stale/self-contradictory; every upstream `test` flag is implemented and `clean_removed_coverage_files` in `clean.blood` handles cleanup | Rewrote section: no `test` options deferred; `migrate` (RM-14) is the only deferred CLI command |
| `docs/native-watch-and-check.md` — Flag validation table and frozen pre-RM-11 note | Declarative rule table in `test_validation.blood`, two frozen `NoSuchOption` strings | Genuine; all documented messages match shipped code | No edit required |

## Notices audit results

From `verification/notices.md` (Phase 2):

- `LICENSE` is byte-identical to pinned toolchain `LICENSE` (`Copyright (c) 2026 Anomaly`, full MIT text, `b1fe69afe2f6fe0884efc8936dab69bbdf3a319b3828a965ee1304fbd6a60021`).
- `THIRD-PARTY-NOTICES.md` preserves Unicode License V3 verbatim from `/root/.blood/toolchains/v0.0.23/UNICODE-LICENSE.txt` and Appendix A verbatim from `/root/.blood/toolchains/v0.0.23/THIRD-PARTY-NOTICES.md`, including the notcurses Apache 2.0 notice and full Apache License 2.0 text, plus attributions for Blood/Anomaly, upstream `mansyar`/gd-tools (`license = {text = "MIT"}` in `gd-tools/pyproject.toml`), `gdtoolkit`, the 11 pinned addon `.gd` assets, editor plugin/agent onboarding assets, and coverage HTML templates.
- Trademark check: explicitly states MIT grants no trademark rights to upstream project names (Blood/Anomaly, `mansyar`/gd-tools, gdtoolkit, Godot, Unicode, Inc., notcurses) and cross-references Apache 2.0 Section 6.
- `compat/.venv` Python packages and `gd-tools/` are development/CI-only and not shipped; no Jinja2, Python, or `gd-tools/` runtime files are shipped or read at runtime.
- `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` exited 0 (`status: ok`, `errors: []`), confirming all eleven embedded `.gd` addon files are byte-identical to the pinned upstream snapshot.
- Windows notice bundling (Phase 4): bundled `LICENSE` and `THIRD-PARTY-NOTICES.md` matched repository root bytes (`b1fe69afe...`, `ccf07c76...`) and contained `Copyright (c) 2026 Anomaly`, `mansyar`, `Unicode License V3`, `Apache`, and `trademark`.

## Evidence paths

- `verification/parity-sweep.md` — full Phase 1 command results and divergence-by-divergence audit
- `verification/notices.md` — bundled asset / licence mapping and notice provenance
- `verification/linux.md` — Linux `--release` build, distribution layout, smoke/CLI/checksum results and SHA256SUMS
- `verification/windows.md` — native Windows `--release` build, smoke/CLI/`doctor 8/8`/checksum results and SHA256SUMS
- `verification/integrated.md` — this file
- `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-5.md` — Phase 5 commands, acceptance criteria, evidence, and notes
- `.github/workflows/release.yml`, `README.md`, `LICENSE`, `THIRD-PARTY-NOTICES.md`, `scripts/release.sh`, `scripts/release-verify.sh`, `scripts/release.ps1`
