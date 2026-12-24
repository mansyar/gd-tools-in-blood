# Phase 6 Evidence — Documentation, Divergence Notes, and Final Scope Audit

- **Track:** `20261224-native-test-runner-vertical-slice`
- **Phase:** 6 (Documentation, Divergence Notes, and Final Scope Audit)
- **Date:** 2026-12-24
- **Branch:** `feat/20261224-native-test-runner-vertical-slice`
- **Base:** `c4557ca2b9ad316ebb7d0f054e731e1de0fc116c`
- **Head:** `21950a5`

## Result

`verified`. Phase 6 delivered documentation/comment-only changes (no product
behaviour change) and the full verification chain passed with exit code 0.

## Commands

| Command | Exit | Key output |
| --- | --- | --- |
| `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle generate && compat/.venv/bin/python -m gdtools_oracle verify && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && git diff --check && git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml` | `0` | `check` ok; `lint` exit 0 with zero `warning lint[...]` lines (advice only); `test` picked=224 passed=224 failed=0; build ok; `--smoke gdtools-dev-smoke-ok`; `manifest --check` ok (counts 107/380/487); `generate` written **0** (total 481); `verify` checked 481, mismatches `[]`; real-Godot `unittest` **Ran 108 tests in 388.475s — OK**; `compare-native` checked 98, mismatches `[]`; `compare-native-test-runner` checked 20, mismatches `[]`; `git diff --check` and `git diff --exit-code main -- <protected>` clean |

## Acceptance criteria

| AC | Status | Evidence pointer |
| --- | --- | --- |
| AC-6 — generated addon constants deterministic and byte-identical to the nine upstream `.gd`; auto-sync semantics (missing copied, identical untouched, backup+warning on drift, `_version.txt`, idempotent, no stale removal, I/O errors) | verified | `compat/tests/test_addon_assets.py` (in the 108-test OK run) and `compare-native-test-runner` `verify_addon` hashes (20 vectors, ok); addon unit tests in `blood/packages/gdtools/test_addon_tests.blood` (224 passed); divergence documented in `docs/native-test-runner.md`, `compat/README.md`, `compat/NOTICE`, and the code comment in `blood/packages/gdtools/test_addon.blood` |
| AC-7 — JUnit + root JSON goldens (default/explicit paths, parent creation, atomic write, XML declaration/elements/properties/failure diagnostics/flaky attempts, payload key order, compact failures, zeroed error payloads, human/JSON separation) | verified | `oracle verify` checked 481 (JUnit goldens under `compat/goldens/test_runner/junit/`); `compare-native-test-runner` 20 vectors ok; documented in `docs/native-test-runner.md` |
| AC-8 — exit matrix (pass 0, skipped-only 0, failure 1, `--no-exit-code` failure 0, infrastructure 2 even with `--no-exit-code`, usage/config 2, interrupt 130; human and JSON) | verified | `blood test` suite (224 passed) + `compare-native-test-runner` CLI/profile vectors; real-Godot integration tests in the 108-test OK run; exit table updated in `docs/cli-contract.md`; documented in `docs/native-test-runner.md` |
| AC-9 — deferred flags behave as documented; no product code references Python/`compat/`; docs describe the delivered surface and divergences; static/unit/contract/integration commands and Godot 4.8 asset details recorded | verified | Deferred-flag rejection list in `docs/native-test-runner.md`; native-only grep audit (below); `oracle manifest --check`/`verify`/`unittest`/`compare-native*` all ok; Godot 4.8 asset details in `compat/README.md` and `.conductor/evidence/godot-4.8-download.txt` |
| AC-1 — native parser parity (487 corpus + 12 edge) | verified | `unittest` OK + `compare-native-parser` in the contract job; parser/gdtoolkit untouched (`git diff --exit-code main` clean) |
| AC-2 — config/CLI contract vectors | verified | `compare-native` checked 98, mismatches `[]` |
| AC-3 — native CLI build and smoke | verified | `blood build` ok; `.blood/bin/gdtools --smoke` = `gdtools-dev-smoke-ok` |
| AC-4 — golden corpus determinism | verified | `oracle generate` written 0; `oracle verify` checked 481, mismatches `[]` |
| AC-5 — real-engine integration (GUI/engine behaviour) | verified | `GODOT_BIN` `unittest` run: 108 tests OK in 388.475s (includes phase-5 interrupt E2E and addon sync-before-import) |

## Task / commit mapping

| Task | Commit | Description |
| --- | --- | --- |
| P6.T1.1 | `7a59606` | `docs: document the native gdtools test contract and divergences` — updates `docs/cli-contract.md` (command surface, options pointer, exit table, deferred-surface list, workflow) and adds `docs/native-test-runner.md` |
| P6.T1.2 | `460a69d` | `docs: record addon provenance, real-Godot setup, and runner surface` — updates `blood/README.md`, `compat/README.md`, `compat/NOTICE` |
| P6.T2.1 | `21950a5` | `docs: document the addon version-marker divergence in code` — doc comment in `blood/packages/gdtools/test_addon.blood`; final audit + verification chain |

## Evidence paths

- `docs/native-test-runner.md` (new; the delivered `gdtools test` contract and
  the 12 accepted divergences)
- `docs/cli-contract.md`, `blood/README.md`, `compat/README.md`,
  `compat/NOTICE`
- `blood/packages/gdtools/test_addon.blood` (doc comment only)
- `.conductor/evidence/phase-6-verification.txt` (summarized chain output)
- Full chain stdout:
  `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2a55a1407001Depg9H479FpVIz.out`
- Godot 4.8 provisioning: `.conductor/evidence/godot-4.8-download.txt`

## Native-only / scope audit

- `grep -E 'gdtools_oracle|\.venv|python -m|import python|compat/'` over
  `blood/packages` matches only comments/test data
  (`test_results_tests.blood:10`, `test_command_tests.blood:7`, the generated
  header in `test_addon_assets.blood`); no product code imports or invokes Python
  or `compat/`.
- `grep -i '\bpython\b|compat'` over `blood/packages/gdtools` matches comments
  and oracle/JSON-repr test strings only.
- `git diff --exit-code main -- gd-tools blood/packages/gdscript
  blood/packages/gdtoolkit .github/workflows/ci.yml` is clean.
- `.github/workflows/ci.yml` unchanged: `linux` job remains Python-free;
  `contract` job runs `manifest --check`, `verify`, `compare-native-parser`, and
  the harness tests (it does not run `compare-native`/`compare-native-test-runner`).

## Deviations

- None. All edits stayed inside the phase `Touches` (`docs/`, `blood/README.md`,
  `compat/README.md`, `compat/NOTICE`, `blood/packages/gdtools/**` doc comments,
  and the verification file). The `.conductor/evidence/phase-6-verification.txt`
  artifact was added under the permitted `.conductor/evidence/` path.

## Notes

- Documentation/comment-only phase: no product-code behaviour change.
- `blood lint` exits 0 with zero `warning lint[...]` lines; it prints
  informational `advice lint[needless_clone]`/`advice lint[unmarked_copy]` lines
  (pre-existing, non-blocking).
- `oracle generate` reported `written 0` (no golden drift).
- Real Godot 4.8 emits harmless `libfontconfig.so.1` and root-superuser stderr
  warnings; not failures.
- This evidence file is intentionally left uncommitted.

## Primary verification

Independent verification by the primary on head `21950a52b2e6662f1662c5a2a275bbc40e570f86` (base `c4557ca`):

- Phase guard over reported commits `7a59606,460a69d,21950a5`: `ok: true`, clean
  working tree, no state or secret violations, `can_squash: true`.
- Boundary review: `outside_touches` were `docs/native-test-runner.md` and
  `compat/NOTICE` (both explicitly permitted by the phase brief) and
  `blood/packages/gdtools/test_addon.blood`, whose only change is a 5-line doc
  comment recording the version-marker divergence (confirmed with
  `git diff c4557ca..HEAD -- blood/packages/gdtools/test_addon.blood`). Accepted
  as a boundary exception: comment-only, no behaviour change.
- Primary reran the exact 13-layer Phase 6 chain synchronously; overall exit `0`
  (log `/tmp/opencode/phase6-primary.log`): `blood check` ok; `blood lint` exit 0
  with zero `warning lint[...]` lines (`grep -cE 'warning lint\[' = 0`);
  `blood test` `listed=0 picked=224 executed=86 passed=224 failed=0 skipped=0
  refused=0 cached=138`; `blood build gdtools.main -o .blood/bin/gdtools` ok;
  `--smoke` printed `gdtools-dev-smoke-ok`; `manifest --check` ok (487);
  `generate` `total 481 written 0`; `verify` `checked 481 mismatches []`;
  `GODOT_BIN=… unittest discover -s compat/tests` `Ran 108 tests OK in 389.428s`;
  `compare-native` `checked 98` ok; `compare-native-test-runner` `checked 20` ok;
  `git diff --check` clean; `git diff --exit-code main -- gd-tools
  blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml`
  clean.
- Native-only grep audit over `blood/packages/gdtools/**.blood`: no module
  imports, spawns, or otherwise depends on Python, `compat/`, `gd_tools/`, or the
  snapshot at runtime. Remaining textual matches are (a) pre-existing
  `python_str_repr`/`python_float_text` helpers and their doc comments in
  `config.blood` from the earlier shared-cli-contract track, (b) ported-source
  provenance doc comments, and (c) the `gdtoolkit` Blood package marker used by
  `gdtools.blood`. None is a Python or `compat/` runtime dependency.
- Acceptance criteria re-checked against the docs and the chain above: AC-6
  (documentation of deliverable surface), AC-7 (asset provenance/attribution in
  `compat/NOTICE`), AC-8 (native-only behaviour, no Python/`compat/` dependency),
  AC-9 (deferred surface documented; divergences recorded; evidence carries the
  verification commands and Godot 4.8 asset details) — all verified. AC-1..AC-5
  re-confirmed by the same green chain.
- Follow-up noted for a later track (do not act here): the CI `contract` job does
  not yet run `compare-native`/`compare-native-test-runner`, so those parity
  comparators are only exercised locally.
