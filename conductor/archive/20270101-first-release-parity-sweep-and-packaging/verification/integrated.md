# Integrated Verification — 20270101-first-release-parity-sweep-and-packaging

- **Track:** `20270101-first-release-parity-sweep-and-packaging` (RM-13)
- **Branch:** `chore/20270101-first-release-parity-sweep-and-packaging`
- **Final phase checkpoint:** `82ef724` (`chore(release): Add release workflow, docs, and integrated verification`)
- **Result:** pass
- **Pinned Blood toolchain:** `0.0.23`

## Freshness check

`git diff --name-only 82ef724..HEAD -- . ':!conductor'` returned empty (only `conductor/roadmap.md`, `plan.md`, and `metadata.json` changed after the final phase checkpoint). Every verification layer proven in Phase 5's `## Primary verification` therefore applies unchanged to the final tree; no duplicate full-suite run is required.

| Layer | Source | Command summary | Exit |
|---|---|---|---|
| Static (`blood check`, `blood lint`) | Phase 5 primary verification, checkpoint `82ef724` (`verification/phase-5.md`) | `BLOOD_TOOLCHAIN=0.0.23 blood check && BLOOD_TOOLCHAIN=0.0.23 blood lint` | 0 (`ok: check`; 4158 advice-only lines) |
| Unit (Blood) | Phase 5 primary verification | `BLOOD_TOOLCHAIN=0.0.23 blood test` | 0 (`picked=502 executed=228 passed=502 failed=0 cached=274`) |
| Build | Phase 5 primary verification | `BLOOD_TOOLCHAIN=0.0.23 blood build` for `gdtools.main`, `gdscriptprobe.main`, `lintprobe.main`, `formatprobe.main` | 0 |
| Workflow YAML assertions | Phase 5 primary verification | `yaml.safe_load` asserts `v*` in `on.push.tags` and `env.BLOOD_VERSION == "0.0.23"` | 0 |
| Contract / oracle | Phase 5 primary verification | `manifest --check` (487), `verify` (482), six comparators (499 / 994 / 490 / 98 / 19 / 37; all `mismatches: []`), `addon-assets --check` | 0 |
| Unittests (offline) | Phase 5 primary verification | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 (`Ran 336 tests in 571.573s OK (skipped=26)`) |
| Unittests (live Godot 4.8) | Phase 5 primary verification | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 (`Ran 336 tests in 638.778s OK (skipped=10)`) |
| Baseline stability | Phase 5 primary verification | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/*/baseline.json` | 0 |
| Linux release packaging | Phase 5 primary verification | `BLOOD_TOOLCHAIN=0.0.23 bash scripts/release.sh linux && BLOOD_TOOLCHAIN=0.0.23 bash scripts/release-verify.sh linux` | 0 (`--smoke: gdtools-dev-smoke-ok`, `doctor: 8/8 checks passed`, SHA256SUMS 6/6 and 4/4 OK) |
| Native Windows release packaging | Phase 4 checkpoint `a4cebe8` (`verification/phase-4.md`, `verification/windows.md`), unchanged since | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Platform windows` on linked `MSI` | 0 (`doctor: 8/8 checks passed`, `--smoke: gdtools-dev-smoke-ok`, SHA256SUMS 6/6 and 4/4 OK) |

## Artifact checksums and audit tables

Full commands, exit codes, final-tree Linux and native Windows SHA256 checksums, the intentional-divergence audit table, and the notices audit table are in root `verification/integrated.md` (also required by FR-10 / AC-10), backed by `verification/parity-sweep.md`, `verification/notices.md`, `verification/linux.md`, and `verification/windows.md`.

## Summary

All five phases are `verified` (`50/50` tasks), both Linux and native Windows release binaries pass smoke, `doctor 8/8`, and SHA256SUMS checks, all comparators report zero mismatches, 336 offline and 336 live-Godot compatibility tests pass, and pinned baselines remain byte-stable. Integrated verification: **pass**.
