# Phase 4 Verification: Roadmap retirement and integrated verification

- **Track:** `20261229-shared-cli-repr-and-discovery-parity` (RM-19 + RM-21)
- **Phase:** 4 — Roadmap retirement and integrated verification
- **Date:** 2026-12-29
- **Branch:** `fix/20261229-shared-cli-repr-and-discovery-parity`
- **Phase base:** `8d3dc6d` (Phase 3 state commit)
- **Roadmap retirement commit:** `79b0a96`
- **Integrated verification commit:** `ca415a8`
- **Result:** verified

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json`
- **Exit code:** 0
- **Result:** pass — `ok: check`; `blood lint` advice-only; `402` Blood tests passed / `0` failed; `ok: built gdtools.main -> .blood/bin/gdtools`; manifest 487; verify 482 / `[]`; parser 499 / `[]`; linter 994 / `[]`; formatter 490 / `[]`; `compare-native` 98 / `[]`; test-runner 19 / `[]`; lifecycle 37 / `[]`; addon-assets `ok`; `Ran 172 tests in 491.939s — OK (skipped=21)`; Godot layer `Ran 172 tests in 717.782s — OK (skipped=5)`; final immutable-source `git diff --exit-code` clean.
- **Artifacts:** `/tmp/opencode/phase4-primary.log`, `/tmp/opencode/phase4-primary.exit`.

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| P4.T1 / AC-7 | RM-19 and RM-21 retired in `conductor/roadmap.md` | `79b0a96`; `## Dropped` rows cite checkpoints `6224939` and `4c8ce3f`; `<!-- next-rm-id: 32 -->` intact | verified |
| P4.T2 / AC-8, AC-9, AC-10 | Full configured verification matrix passes | Exact command exit 0 above; full per-layer table in `verification/integrated.md` | verified |
| P4.T3 / AC-11, AC-12 | Zero RM-10 overlaps; all AC-1..AC-12 covered | RM-10 disjointness audit in `verification/integrated.md` (69 files, zero overlaps); AC table in `verification/integrated.md` | verified |

## Evidence paths

- `verification/integrated.md` — full integrated verification report and AC-1..AC-12 coverage.
- `verification/phase-1.md`, `verification/phase-2.md`, `verification/phase-3.md` — phase evidence with checkpoints `c067353`, `6224939`, `4c8ce3f`.
- `.conductor/evidence/phase-2-red-proof.json`, `.conductor/evidence/phase-2-exhaustive-codepoints.json` — additive proof artifacts.

## Deviations

- Gitignored dev-only probes `gdscriptprobe`, `lintprobe`, `formatprobe` were built into `blood/.blood/bin/` as a prerequisite for the exact Phase 4 verification command; no tracked file was changed by that setup.

## Notes

- `conductor/roadmap.md` retirement was performed by the primary (phase subagents are denied edits to `conductor/**` outside track verification files).
