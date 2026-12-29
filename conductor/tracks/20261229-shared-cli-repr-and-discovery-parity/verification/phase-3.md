# Phase 3 Verification: RM-21 accepted divergence, docs sync, and additive discovery-order proof

- **Track:** `20261229-shared-cli-repr-and-discovery-parity` (RM-19 + RM-21)
- **Phase:** 3 — RM-21 decision, docs, and additive discovery-order proof
- **Date:** 2026-12-29
- **Branch:** `fix/20261229-shared-cli-repr-and-discovery-parity`
- **Phase base:** `db53162`
- **Head commit (code/tests):** `637b143` (`75ddb40` P3.T1 docs, `99fc42a` P3.T2.1 additive fixture/goldens/test, `83a4dba` P3.T2.2 Blood tests, `637b143` nested `.git` fixture materialization)
- **Result:** verified

## Commands

All verification, test, lint, build, and comparator commands were waited on to
exit before subsequent work or reporting. The single combined Phase 3
verification command exceeded the shell's 600 s foreground cap and
auto-transitioned to a tracked process that completed with exit code 0 before
this report was written. Full raw output:
`/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c16006b2001YOWkQvhCCjlYbI.out`
(identical pass on pre-`.git`-materialization commit `83a4dba`:
`sh_2c14e8d25001YM3vB3kvtLt8IT.out`).

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Exact Phase 3 verification command (static + unit + build + pinned comparator + oracle unittest + live Godot) | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `ok: check`; `blood lint` advice-only (pre-existing `needless_clone` / `clone_then_clear` / `shadowed_param` / `unmarked_copy` / `swappable_str_params`, zero errors and zero new findings); `ok listed=0 picked=402 executed=176 passed=402 failed=0 skipped=0 refused=0 cached=226`; `ok: built gdtools.main -> .blood/bin/gdtools`; `compare-native` `checked 98`, `mismatches: []`, `status: ok`; `Ran 172 tests in 451.071s — OK (skipped=21)`; Godot layer `Ran 172 tests in 612.099s — OK (skipped=5)` |
| Additive discovery-order comparator, verbose targeted (`GDTOOLS_NATIVE_COMPARE=1`) | `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -p test_discovery_order_vectors.py -v` | 0 | `test_goldens_derive_from_sorted_order_oracle ... ok`; `test_native_binary_matches_sorted_oracle_byte_exact ... ok`; `test_order_exclusions_and_dedup_assertions ... ok`; `Ran 3 tests in 0.602s — OK` — 3/3 additive vectors byte-exact on `exit_code`, `stdout`, and `stderr` against `blood/.blood/bin/gdtools` |
| Additive discovery-order comparator via standard discovery | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | Exact Phase 3 verification command's `unittest discover -s compat/tests` and Godot-enabled layers (`172` tests each, OK) ran without `GDTOOLS_NATIVE_COMPARE`; the opt-in additive comparator was run explicitly targeted above with `GDTOOLS_NATIVE_COMPARE=1` |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-5 / AC-6 | Additive RM-21 discovery-order vector proves sorted deterministic traversal for mixed-case names, nested directories, and hidden/ignored entries without requiring raw `os.walk` order | `compat/fixtures/discovery_order/` mixed-case nested tree (`.gd`/`.GD`/`.gdshader`/`.tscn`, `.godot`/`.git`/`.gd-tools`/`addons`, `.gitignore`), `compat/fixtures/discovery_order/vectors.json` with 3 vectors (root default, subtree `Alpha` + `beta`, overlapping-path dedup), `compat/goldens/discovery_order_additive/*.json` derived from sorted-order `os.walk` oracle (18 / 6 / 4 expected files), `GDTOOLS_NATIVE_COMPARE=1` targeted comparator `Ran 3 tests in 0.602s — OK` byte-exact on all 3 vectors | verified |
| FR-6 / AC-7 (docs) | `docs/cli-contract.md` pins Unicode-category `input_value` repr escaping and replaces all "Medium debt (RM-21)" / "may still differ" wording with accepted intentional divergence | `docs/cli-contract.md` `input_value` note: quote selection, `\\`, chosen quote, `\t`, `\n`, `\r`, lowercase `\xNN` for C0/C1 controls and non-printable U+00A0..U+00FF (explicit U+00A0 NBSP `\xa0`), `\uNNNN` non-printable BMP, `\UNNNNNNNN` non-printable astral, printable Unicode raw UTF-8; traversal-order note and intentional-divergences bullet declare `std.sys.Fs.list` sorted-order deterministic on Linux as intended pure-Blood behavior, matching all 20 pinned cases' contents/exclusions/dedup, raw `os.walk`/`os.scandir` order deliberately not reproduced, RM-21 retired (not open debt); `grep` confirms zero "Medium debt" / "may still differ" occurrences. `conductor/roadmap.md` retirement is owned by Phase 4 | verified (docs half; roadmap retirement deferred to Phase 4 per plan) |
| FR-7 / NFR-2 | Pure-Blood unit tests in new `discovery_order_tests.blood` (no edits to `config_tests.blood` or `discovery_tests.blood`), strictly disjoint touch boundary | `blood/packages/gdtools/discovery_order_tests.blood` (149 lines, 3 tests + helpers) asserts sorted files-then-depth-first-dirs traversal, default hidden/ignored exclusions plus `Option.Some([])` override, and overlapping-root first-seen dedup under `std.test.TempDir` on `std.sys.SystemFs`, with no Python/FFI fallback; `blood test` 402 passed / 0 failed. `git diff --stat db53162..HEAD` touches only Phase 3 allowed paths | verified |
| AC-4 | All 98 pinned contract vectors and 20 discovery cases pass unchanged | `compare-native` `checked 98`, `mismatches: []`; committed `compat/goldens/contract/baseline.json`, pinned discovery cases, and addon `.gd` assets untouched; Godot-enabled `unittest discover` `Ran 172 tests ... OK (skipped=5)` | verified |
| AC-8 | Blood check, lint, test, and build pass | Exact combined command exit 0: `ok: check`; lint advice-only; 402 Blood tests passed / 0 failed; `ok: built gdtools.main -> .blood/bin/gdtools` | verified |
| AC-10 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` passes | Exact Godot-enabled layer in combined command: `Ran 172 tests in 612.099s — OK (skipped=5)` | verified |

## Evidence paths

- `docs/cli-contract.md` — P3.T1.1 `input_value` repr rules and P3.T1.2 RM-21 accepted intentional divergence notes.
- `compat/fixtures/discovery_order/` — physical mixed-case nested fixture tree (`README.md`, `project.godot`, `.gitignore`, `vectors.json`, 18 `.gd`/`.GD` lint-error files, `.gdshader`/`.tscn` noise files, and default-excluded `.godot`/`.git`/`.gd-tools`/`addons` directories).
- `compat/goldens/discovery_order_additive/` — 3 byte-exact goldens (`discovery_order_root_json.json`, `discovery_order_subtree_json.json`, `discovery_order_dedup_json.json`) with sorted-order `discovery_files`, `expected_relative_files`, and `expected` `{exit_code, stdout, stderr}`.
- `compat/tests/test_discovery_order_vectors.py` — always-on sorted-oracle/golden and exclusion/dedup assertions plus `GDTOOLS_NATIVE_COMPARE=1` native byte-exact comparator using `blood/.blood/bin/gdtools`.
- `blood/packages/gdtools/discovery_order_tests.blood` — pure-Blood sorted-order, exclusion, and dedup unit tests.
- Raw verification output: `/root/.local/share/opencode/shell/9b853aa228cbfbdea70f1af4eeb8cfd8101aaf9e/sh_2c16006b2001YOWkQvhCCjlYbI.out`.

## Deviations

- Git refuses to track a nested `.git` directory inside the repository
  (`git add -f compat/fixtures/discovery_order/.git/ignored_vcs.gd` exits 0 but
  stages nothing). To keep the `.git` hidden-exclusion fixture portable on a
  fresh checkout, `materialize_fixture` in
  `compat/tests/test_discovery_order_vectors.py` creates `.git/ignored_vcs.gd`
  in each isolated working copy; `compat/fixtures/discovery_order/README.md`
  documents this. No `compat/src/gdtools_oracle/*` file was modified.
- AC-7's `conductor/roadmap.md` retirement (RM-19 and RM-21 rows) is owned by
  Phase 4 per the track plan; Phase 3 restricts edits to `docs/cli-contract.md`
  for documentation, where both rows are described as retired/accepted rather
  than open debt.
- One extra task-level commit (`637b143`) beyond the plan's minimal list was
  required for the nested `.git` portability fix above; no scope expanded
  outside `Touches`.

## Notes

- Phase 3 delivers FR-5, FR-6 (docs half), FR-7, NFR-2, AC-6, AC-7 (docs half),
  AC-4, AC-8, AC-10. Pinned `compat/goldens/contract/baseline.json`, the 20
  pinned discovery cases, pinned addon `.gd` assets, `gd-tools/`,
  `compat/src/gdtools_oracle/*`, `config_tests.blood`, and `discovery_tests.blood`
  remain untouched.
- The additive discovery-order harness derives goldens from pinned CPython's
  `os.walk` with `dirs.sort()` / `files.sort()`, the same sorted-order oracle
  baseline used for the 20 immutable discovery cases. Each `.gd` file emits a
  single deterministic `unused-variable` error, so `-j 1 --report-format json`
  exposes discovery order verbatim in `errors[].file`; the test also verifies
  `discover_gd_files_many` API order equals the CLI error order.
- `blood lint` emits 200+ pre-existing `advice` lines across unrelated
  packages; zero errors and zero new findings in Phase 3 files.
- The evidence file is left uncommitted for the primary's state commit so the
  recorded head commit (`637b143`) remains stable.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Exit code:** 0
- **Result:** pass — `ok: check`; `blood lint` advice-only; `ok listed=0 picked=402 executed=176 passed=402 failed=0 skipped=0 refused=0 cached=226`; `ok: built gdtools.main -> .blood/bin/gdtools`; `compare-native` `checked 98`, `mismatches: []`, `status: ok`; `Ran 172 tests in 537.592s — OK (skipped=21)`; Godot layer `Ran 172 tests in 580.687s — OK (skipped=5)`.
- **Artifacts:** `/tmp/opencode/phase3-primary.log`, `/tmp/opencode/phase3-primary.exit`.
- **Additive comparator (`GDTOOLS_NATIVE_COMPARE=1`):** `GDTOOLS_NATIVE_COMPARE=1 compat/.venv/bin/python -m unittest discover -s compat/tests -p test_discovery_order_vectors.py -v` — exit 0, `Ran 3 tests in 0.602s — OK` (3/3 additive vectors byte-exact).
