# Integrated Verification — track `20261224-native-test-runner-vertical-slice`

- **Track:** 20261224-native-test-runner-vertical-slice — "Implement native test-runner vertical slice"
- **Date:** 2026-12-24 (updated after the review fixes)
- **Branch:** feat/20261224-native-test-runner-vertical-slice
- **Base branch:** main (base SHA `33909c9ce1d87aa1eff863524b35f92773673888`)
- **Final phase checkpoint:** `3a0b1e3` (Phase 6); review-fix checkpoints `4b2d89e` (Phase R1) and `9e3b992` (round 2 fast path)
- **Verified head (product code):** `9e3b992` (all later commits touch `conductor/` state or `docs/` only)
- **Result:** pass

## Reuse decision

Phase 6 ran the complete static/unit/contract/integration chain on `3a0b1e3`, and
those layers were reused for the initial integration record (`e096c66`).

The track review then returned `BLOCK`, so the review-fix phase re-ran the whole
chain on `4b2d89e` (exit `0`) and the round-2 fix re-ran the affected layers on
`9e3b992`. The commands and observed results below are the post-fix run of the
primary on head `4b2d89e` plus the round-2 affected-layer run on `9e3b992`
(`/tmp/opencode/phase-r1-primary.log`, `.conductor/evidence/phase-r1-verification.txt`);
the only commits after `9e3b992` change `conductor/` state and one
`docs/native-test-runner.md` clarification, so no product, oracle, fixture or
golden artifact changed after the last full run.

## Layers

| Layer | Command | Result |
| --- | --- | --- |
| static | `cd blood && blood check` | ok (also ok on `9e3b992`) |
| static | `cd blood && blood lint` | exit 0, zero `warning lint[...]` (advice-only lines) |
| unit | `cd blood && blood test` | `picked=228 executed=88 passed=228 failed=0 skipped=0 refused=0 cached=140` (on `9e3b992`, with `GODOT_BIN` exported so the gated real-engine smoke takes its real branch) |
| unit (focused) | `GODOT_BIN=… blood test -k "native import smoke against a real Godot" --exact` | `picked=1 executed=1 passed=1 failed=0` — the round-2 assertion ran against real Godot 4.8 |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | ok; `gdtools-dev-smoke-ok` |
| contract | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | ok (487) |
| contract | `compat/.venv/bin/python -m gdtools_oracle generate` | `total 481 written 0` (no drift) |
| contract | `compat/.venv/bin/python -m gdtools_oracle verify` | `checked 481 mismatches []` |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | `checked 98` ok |
| contract | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | `checked 20` ok |
| integration | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | `Ran 110 tests in 402.851s — OK` (includes the import/preflight interrupt scenarios) |
| audit | `git diff --check` | clean |
| audit | `git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml` | clean (snapshot and shared packages untouched) |
| audit | `git diff --exit-code -- compat/goldens` | clean after oracle regeneration |

## Acceptance criteria

| ID | Criterion | Result |
| --- | --- | --- |
| AC-1 | `gdtools test` discovers and runs native suites with pass/fail/skip reporting | verified (unit + real-Godot integration) |
| AC-2 | Filtering (`PATHS`, `--suite`, `--test`, `--tag`) matches the pinned oracle | verified (`compare-native-test-runner`) |
| AC-3 | Godot resolution/version gate (>=4.5) with actionable errors | verified (unit + contract vectors) |
| AC-4 | Protocol v4 manifest/preflight/result round-trip with strict validation | verified (contract + real engine) |
| AC-5 | Real Godot 4.8 E2E: pass/fail/skip, filters, retry/flaky, timeout, lifecycle, interrupt → exit 130, no orphan processes | verified (110 compat tests incl. real-signal interrupt during suite execution, import and preflight) |
| AC-6 | Delivered surface documented (`docs/cli-contract.md`, `docs/native-test-runner.md`) | verified (Phase 6 + post-review sync) |
| AC-7 | Asset provenance/attribution recorded (`compat/NOTICE`) | verified (Phase 6) |
| AC-8 | Native-only: no Python/`compat/` runtime dependency | verified (grep audit, Phase 6) |
| AC-9 | Deferred surface documented; divergences recorded; evidence carries commands and Godot 4.8 asset details | verified (Phase 6 + review-fix evidence) |

## Evidence

- `conductor/tracks/20261224-native-test-runner-vertical-slice/verification/phase-1.md` … `phase-6.md`
- `conductor/tracks/20261224-native-test-runner-vertical-slice/verification/phase-r1.md` (review fixes), `phase-r2.md` (round 2), `review.md`
- `/tmp/opencode/phase6-primary.log`, `/tmp/opencode/phase-r1-primary.log`
- `.conductor/evidence/godot-4.8-download.txt`, `.conductor/evidence/phase-6-verification.txt`, `.conductor/evidence/phase-r1-verification.txt`

## Notes

- Godot is an external dependency; the pinned 4.8 Linux binary lives at
  `/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64`
  (zip SHA-256 `df6cc1aa1dab73ae61bfe9607a4cbcd8e9d8312f1c2792bc7234c2c3bb3b8893`,
  binary SHA-256 `282e94c68452b889e85f8ce42bc08ddc3bab8fce0633c567ddd4856c02e1942a`).
- Deferred to later tracks and captured on the roadmap: RM-9 (parity), RM-10
  (coverage), RM-11 (watch/check), RM-12 (lifecycle commands), RM-18 (Windows),
  RM-26 (coverage-addon preload gap), RM-27 (CI parity comparators).
- The review fixes (`4b2d89e`, `9e3b992`) changed interrupt handling in the
  import/preflight phases, made truncation character-based, and corrected the
  synthetic `<process>` `attempts`; `docs/native-test-runner.md` was clarified
  accordingly in the post-review sync.
