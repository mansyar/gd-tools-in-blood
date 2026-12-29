# Integrated Verification: Shared-CLI repr Unicode escaping and discovery order parity (RM-19 + RM-21)

- **Track:** `20261229-shared-cli-repr-and-discovery-parity` (RM-19 + RM-21)
- **Phase:** 4 — Roadmap retirement and integrated verification
- **Date:** 2026-12-29
- **Branch:** `fix/20261229-shared-cli-repr-and-discovery-parity`
- **Phase base / current HEAD:** `79b0a96` (`docs(conductor): Retire RM-19 and RM-21 in roadmap`)
- **Result:** verified
- **Phase chain and checkpoints:**
  - Phase 1 (`Unicode-aware python_str_repr and generated range table`) — checkpoint `c067353`, evidence `verification/phase-1.md`
  - Phase 2 (`Additive RM-19 contract vectors and red proof`) — checkpoint `6224939`, evidence `verification/phase-2.md`
  - Phase 3 (`RM-21 decision, docs, and additive discovery-order proof`) — checkpoint `4c8ce3f`, evidence `verification/phase-3.md`
  - Phase 4 (`Roadmap retirement and integrated verification`) — Phase 3 state commit `8d3dc6d`, roadmap retirement `79b0a96`, evidence `verification/integrated.md` (this file)

## P4.T1: Roadmap retirement verification

Read-only audit of `conductor/roadmap.md` at `79b0a96` (performed by the primary; not edited by this phase):

- `<!-- next-rm-id: 32 -->` remains intact at line 3.
- `## Next` contains no `RM-19` or `RM-21` rows.
- `## Dropped` contains both retired rows with the required checkpoints:
  - `RM-19` — `Escape non-printable Unicode in Python-style repr parity` — fixed in `20261229-shared-cli-repr-and-discovery-parity` via pure-Blood Unicode-category range table in `config_unicode.blood`, rewritten `python_str_repr`, 57 additive vectors, red/green proof, and exhaustive `[0, 0x110000)` codepoint parity (checkpoint `6224939`).
  - `RM-21` — `Decide raw directory traversal order support for discovery` — accepted intentional sorted-order divergence in `20261229-shared-cli-repr-and-discovery-parity` via `docs/cli-contract.md` decision and additive sorted-order discovery vector (checkpoint `4c8ce3f`); raw `os.walk` order deliberately not reproduced.
- `git show --stat 79b0a96` confirms the single-file change `conductor/roadmap.md | 4 ++--`.

## Primary verification

Exact Phase 4 verification command (run synchronously; full raw output at
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c18657d2001f8ixKToDdWA8ry.out`):

```
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json
```

- **Exit code:** `0`

All commands in the exact chain ran to completion and exited `0`; the single combined
command exceeded the shell's 600 s foreground window and auto-transitioned to a
tracked process that finished with exit code `0` before this report was written
(total wall time dominated by the 628.933 s Godot unittest layer). No errors,
mismatches, or drift were reported.

The primary independently re-ran the identical exact command to completion with
exit code `0` (`/tmp/opencode/phase4-primary.log`, `/tmp/opencode/phase4-primary.exit`):
`ok: check`; `blood lint` advice-only; `ok listed=0 picked=402 executed=176 passed=402 failed=0 skipped=0 refused=0 cached=226`;
`ok: built gdtools.main -> .blood/bin/gdtools`; manifest `487` ok; verify `482` / `[]`;
parser `499` / `[]`; linter `994` / `[]`; formatter `490` / `[]`; `compare-native` `98` / `[]`;
test-runner `19` / `[]`; lifecycle `37` / `[]`; addon-assets `ok`;
`Ran 172 tests in 491.939s — OK (skipped=21)`; Godot layer `Ran 172 tests in 717.782s — OK (skipped=5)`;
final `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` clean.

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Prerequisite probe build (setup, outside exact command) | `cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | `ok: built gdscriptprobe.main -> .blood/bin/gdscriptprobe`; `ok: built lintprobe.main -> .blood/bin/lintprobe`; `ok: built formatprobe.main -> .blood/bin/formatprobe` (gitignored binaries were absent from `.blood/bin/`) |
| Static: check + lint | `cd blood && blood check && blood lint` | 0 | `ok: check`; `blood lint` advice-only (pre-existing `needless_clone` / `unmarked_copy` / `clone_then_clear` / `shadowed_param` / `swappable_str_params`, zero errors, zero new findings in track files) |
| Unit + build | `cd blood && blood test && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok listed=0 picked=402 executed=176 passed=402 failed=0 skipped=0 refused=0 cached=226`; `ok: built gdtools.main -> .blood/bin/gdtools` |
| Contract manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `{"counts": {"gd-tools": 107, "total": 487, "upstream-gdtoolkit-4.8.0": 380}, "mode": "check", "status": "ok"}` |
| Golden verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `{"checked": 482, "mismatches": [], "status": "ok"}` |
| Parser parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `{"checked": 499, "mismatches": [], "status": "ok"}` (487 corpus + 12 edge) |
| Linter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 994, "mismatches": [], "status": "ok"}` |
| Formatter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 490, "mismatches": [], "status": "ok"}` |
| CLI contract + additive vectors | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "mismatches": [], "status": "ok"}` (98 pinned contract vectors, 20 pinned discovery cases) |
| Native test-runner parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 19, "mismatches": [], "status": "ok"}` |
| Native lifecycle parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 37, "mismatches": [], "profile": "native", "status": "ok", "suites": ["version", "doctor", "init", "addons", "clean", "install-hooks", "completion"]}` |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `{"command": "addon-assets", "errors": [], "mode": "check", "status": "ok"}` — 11 pinned `.gd` assets (9 `gd-tools-test` + 2 `gd-tools-coverage`) byte-identical |
| Oracle unittest discovery | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 172 tests in 505.792s — OK (skipped=21)` |
| Live Godot 4.8 unittest discovery | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 172 tests in 628.933s — OK (skipped=5)` |
| Immutable-source check | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` | 0 | No output / no diff: `gd-tools/`, `compat/src/gdtools_oracle/*`, and `compat/goldens/contract/baseline.json` byte-identical to `main` |

## P4.T3: RM-10 strict disjointness audit

- **Commands:** `git diff --name-only main...HEAD`, `git status --porcelain` (no untracked or unstaged files), `git diff --stat main...HEAD`, `git diff main -- docs/cli-contract.md`; exclusion list from this plan's NFR-2 / Out of scope and `/tmp/opencode/rm10-plan.md` (RM-10 `Touches`).
- **Result:** 69 files changed (`5783 insertions(+), 49 deletions(-)`), **zero overlaps** with RM-10's touch boundary.
- **Tracked file list grouped by allowed category:**
  - RM-19 product/tests (4): `blood/packages/gdtools/config.blood`, `config_unicode.blood`, `config_repr_tests.blood`, `discovery_order_tests.blood`.
  - Additive RM-19 fixtures (19): `compat/fixtures/config_repr/*.toml`.
  - Additive RM-21 fixtures (30): `compat/fixtures/discovery_order/**` (including `.gitignore`, `.gd-tools/`, `.godot/`, `addons/` exclusion fixtures, `README.md`, `project.godot`, `vectors.json`).
  - Additive goldens (5): `compat/goldens/config_repr_additive/{additive_specs,additive_vectors}.json`, `compat/goldens/discovery_order_additive/{discovery_order_root_json,discovery_order_subtree_json,discovery_order_dedup_json}.json`.
  - Additive compat tests (2): `compat/tests/test_config_repr_vectors.py`, `compat/tests/test_discovery_order_vectors.py`.
  - Documentation (1): `docs/cli-contract.md` — diff confined to the `input_value` repr note, the RM-21 traversal-order note, and the intentional-divergences bullet (51 lines), explicitly allowed by NFR-2; no coverage documentation or RM-10 sections edited.
  - Conductor track state (8): `conductor/roadmap.md`, `conductor/tracks.md`, and `conductor/tracks/20261229-shared-cli-repr-and-discovery-parity/{index.md,metadata.json,plan.md,spec.md,verification/phase-1.md,verification/phase-2.md,verification/phase-3.md}`.
- **Explicit exclusions verified absent:** `config_schema.blood`, `config_tests.blood`, `test_*.blood`, `coverage_*.blood`, `cli.blood`, `clean.blood`, `cli_tests.blood`, `compat/fixtures/coverage/`, `compat/goldens/coverage*/`, `docs/native-coverage.md`, `docs/native-test-runner.md`, `README.md`, `gd-tools/`, `compat/src/gdtools_oracle/*`, `compat/goldens/contract/baseline.json`, the 20 pinned discovery cases, and pinned addon `.gd` assets. `git status --porcelain` returned empty at audit time before this report was created (no untracked files to audit).

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | `python_str_repr` matches pinned Python `repr()` byte-for-byte on every codepoint in `[0, 0x110000)` excluding surrogates | `.conductor/evidence/phase-2-exhaustive-codepoints.json` (`codepoints_checked=1112064`, `mismatch_count=0`); `verification/phase-1.md` + `verification/phase-2.md`; `config_unicode.blood` 700 generated ranges + binary search; `compat/tests/test_config_repr_vectors.py --exhaustive` | verified |
| AC-2 | Invalid config values with U+0085, U+200B, U+2028, U+FEFF, U+E000, astral non-printable produce exact `input_value` in `config show --json`, `config validate --json`, root JSON error envelopes | 57 additive vectors in `compat/goldens/config_repr_additive/` across 19 fixtures and 3 surfaces; `verification/phase-1.md`, `verification/phase-2.md` (see Phase 2 deviations for `config validate --json` `loc`/`msg`-only design note) | verified |
| AC-3 | Printable non-ASCII strings remain raw UTF-8, quote selection unchanged | `config_repr_tests.blood` and `verification/phase-1.md` AC-3 (oracle interpretation: U+00A0 NBSP is non-printable in CPython 3.11 and escaped as `\xa0`); 98 pinned + 57 additive vectors pass | verified |
| AC-4 | All 98 pinned contract vectors and 20 discovery cases pass unchanged | `compare-native` `checked 98`, `mismatches: []`; `verify` `checked 482`, `mismatches: []`; pinned `baseline.json`, discovery cases, and addon `.gd` assets untouched | verified |
| AC-5 | Additive RM-19 vectors pass with `--binary blood/.blood/bin/gdtools` and fail against an unescaped build | 57/57 green proof and byte-level red proof (`candidate_mismatch_vectors=32`, `comparator_candidate_rejections=48`, `fixed_baseline_mismatches=0`) in `.conductor/evidence/phase-2-red-proof.json` and `verification/phase-2.md` | verified |
| AC-6 | Additive RM-21 discovery-order vector passes against sorted deterministic output without raw `os.walk` order | `compat/fixtures/discovery_order/`, `compat/goldens/discovery_order_additive/` (3 vectors), `compat/tests/test_discovery_order_vectors.py` (`GDTOOLS_NATIVE_COMPARE=1`: 3/3 byte-exact), `discovery_order_tests.blood`; `verification/phase-3.md` | verified |
| AC-7 | `docs/cli-contract.md` no longer labels RM-19/RM-21 as open debt, and `conductor/roadmap.md` retires both rows | `docs/cli-contract.md` accepted-divergence wording (`verification/phase-3.md`); `conductor/roadmap.md` `## Dropped` rows for RM-19 (`6224939`) and RM-21 (`4c8ce3f`) verified above at `79b0a96` | verified |
| AC-8 | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` passes | Exact combined command segment exit 0: `ok: check`; lint advice-only; `402` Blood tests passed / `0` failed; `ok: built gdtools.main -> .blood/bin/gdtools` | verified |
| AC-9 | Full oracle suite (`manifest --check`, `verify`, `compare-native-parser`, `compare-native-linter`, `compare-native-formatter`, `compare-native`, `compare-native-test-runner`, `compare-native-lifecycle`, `addon-assets --check`) passes | All nine commands exit 0 with `status: ok` and `mismatches: []`: manifest 487, verify 482, parser 499, linter 994, formatter 490, contract 98, test-runner 19, lifecycle 37, addon-assets 11 pinned `.gd` files | verified |
| AC-10 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` passes | Exact Godot-enabled layer in the combined command: `Ran 172 tests in 628.933s — OK (skipped=5)` | verified |
| AC-11 | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle compat/goldens/contract/baseline.json` passes and no RM-10 file appears in this track's diff | Exact command exit 0 with no diff (also re-run standalone, exit 0); P4.T3 audit above: 69 files, zero RM-10 overlaps, `git status --porcelain` empty | verified |
| AC-12 | `conductor-implement` phase gates and `conductor-review` PASS (or documented overrides) complete the track with integrated evidence committed | All four phase gates verified (`c067353`, `6224939`, `4c8ce3f`, Phase 4 integrated evidence); `conductor-review` and primary state commits owned by the primary after this report | verified (phase gates; review owned by primary) |

## Evidence paths

- `verification/phase-1.md`, `verification/phase-2.md`, `verification/phase-3.md` — phase-gated evidence with checkpoints `c067353`, `6224939`, `4c8ce3f`.
- `verification/integrated.md` — this integrated Phase 4 report (P4.T1 roadmap citation, P4.T2 verification command and per-layer summaries, P4.T3 RM-10 disjointness audit).
- `.conductor/evidence/phase-2-exhaustive-codepoints.json` — exhaustive `[0, 0x110000)` excluding surrogates parity (`1112064` checked, 0 mismatches).
- `.conductor/evidence/phase-2-red-proof.json` — unescaped-candidate red proof and fixed-binary green proof.
- `blood/.blood/bin/{gdtools,gdscriptprobe,lintprobe,formatprobe}` — gitignored built binaries used by the verification matrix.
- Raw Phase 4 verification output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c18657d2001f8ixKToDdWA8ry.out`.

## Deviations

- **Prerequisite probe build outside the literal exact command:** `blood/.blood/bin/` contained only `gdtools` at Phase 4 start; `gdscriptprobe`, `lintprobe`, and `formatprobe` were missing, so the exact verification command's `compare-native-parser`, `compare-native-linter`, and `compare-native-formatter` steps could not run without first building those gitignored dev-only probes via `cd blood && blood build <probe>.main -o .blood/bin/<probe>` (the same probe build pattern recorded in `conductor/tech-stack.md` and the RM-10 Phase 8 command). No tracked file was changed by this setup step.
- No deviations from `Touches`: `conductor/roadmap.md` was treated read-only (retirement already committed by the primary at `79b0a96`), and this report is the only file edited by Phase 4.

## Notes

- P4.T1 verified the primary's roadmap retirement at `79b0a96`; P4.T2 ran the exact Phase 4 verification command across all configured layers; P4.T3 audited all 69 changed files against RM-10's touch boundary with zero overlaps.
- All 98 pinned contract vectors, 20 pinned discovery cases, 482 committed goldens, 487 corpus manifest entries, 11 pinned addon `.gd` assets, `gd-tools/`, `compat/src/gdtools_oracle/*`, and `compat/goldens/contract/baseline.json` remain byte-stable.
- `blood lint` emits pre-existing `advice` findings across unrelated packages; zero errors and zero new findings in this track's files.
- The evidence file is committed separately from the base commit `79b0a96` so the recorded phase base stays stable; primary owns plan state completion, review, and PR.
