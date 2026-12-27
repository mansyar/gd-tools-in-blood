# Phase R1 Verification — Review Findings F1, F2, F3

- Track: `20261227-doctor-gut-fidelity-and-doc-sync`
- Phase: R1 — Resolve review findings F1, F2, F3
- Date: 2026-12-27
- Branch: `fix/20261227-doctor-gut-fidelity-and-doc-sync`
- Phase base: `ec89c5e` (HEAD at launch)
- Task commits: `41c821a` (F1/F2), `a9c101a` (F3)
- Result: **verified**

## Summary

Resolved all three findings from
`conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/review.md`
(0 Critical / 0 High / 2 Medium / 1 Low) without opportunistic changes,
fixture or golden edits, or edits to the pinned Python oracle:

- **F1 (Medium) — stat-based directory check**: replaced `doctor_is_dir`'s
  `std.sys.Fs.list(path)` + catch-`IoError` body in
  `blood/packages/gdtools/doctor.blood` with stat-follow semantics matching
  `config.blood`:
  `std.sys.Fs.stat_follow_os(std.path.OsPath.from_str(path))` and
  `stat.kind == std.sys.FileKind.Dir` inside the existing
  `try`/`catch std.sys.IoError { .. } => false`, following symlinks. This
  restores Python `Path.is_dir()` parity when `opendir` is denied (EACCES)
  so `addons/gut (GUT addon)` is still reported. No other doctor check or
  `doctor --fix` behavior was altered.
- **F2 (Medium) — `\s` ASCII control whitespace parity**: extended the
  `< 128u8` fast path of `doctor_gut_space_len` with
  `|| b == 28u8 || b == 29u8 || b == 30u8 || b == 31u8` so U+001C–U+001F
  match Python 3 `re` `\s`, while non-whitespace controls (`\x00`, `\x1b`)
  remain non-matching.
- **F3 (Low) — Python style guide**: in
  `compat/tests/test_doctor_legacy_gut_vectors.py`, wrapped the three
  >80-character lines (module docstring line 8, `load_fixture` path,
  `capture_vector` call in `build_vector_document`) and added `Args:` /
  `Returns:` sections to `load_fixture`, `capture_vector`, `compare_vectors`,
  and `compare_doctor_legacy_gut_vectors`. No behavioral changes.

## Added tests (`blood/packages/gdtools/doctor_tests.blood`)

1. `"doctor has gut extends matches U+001C through U+001F control
   whitespace"` — asserts `doctor_gut_space_len` and `doctor_has_gut_extends`
   on `\x1c`–`\x1f` at line start / between tokens / mixed with tab, and
   rejects `\x00` and `\x1b`.
2. `"doctor is dir follows symlinks and survives denied directory listing"` —
   under `std.sys.MemFs`, asserts `doctor_is_dir` follows symlinked dirs,
   rejects plain files, symlinked files, and missing paths; then under
   `provide { std.sys.MemFs, Gdtools.UnreadableDirFs("/work/addons/gut") }`
   asserts `doctor_legacy_gut_check` still reports
   `addons/gut (GUT addon); .gutconfig.json` when `list` is denied.
3. Supporting `layer Gdtools.UnreadableDirFs(move blocked: str):
   std.sys.Fs needs { std.sys.Fs }` denies `list` on one path via
   `std.sys.io(std.sys.IoKind.Denied, dir)` and forwards all other ops
   (`..`), simulating `opendir` EACCES even when the runner is uid 0.

Environment limitation (honest note): this container runs as uid 0 (root),
so `chmod 0000` on `addons/gut` remains readable and cannot reproduce real
EACCES. The forwarding `Fs` layer supplies the denied-`list` condition
directly while leaving `stat_follow_os` metadata intact, alongside direct
`doctor_is_dir` symlink and plain-file assertions.

The exact verification gate passed with exit 0. Blood unit count rose from
337 to 339 (2 new tests); all comparator counts and the 151-test real-Godot
compat suite stayed green with zero mismatches. Additive fixture files and
the additive vector document were left byte-stable.

## Exact verification command

```
(cd blood && blood check && blood lint && blood test && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe && blood build lintprobe.main -o .blood/bin/lintprobe && blood build formatprobe.main -o .blood/bin/formatprobe && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle
```

## Commands and per-layer results

Every layer exited 0.

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Blood static | `(cd blood && blood check)` | 0 | `ok: check` |
| Blood lint | `blood lint` (from `blood/`) | 0 | Advice-only notes (`needless_clone`, `clone_then_clear`, `shadowed_param`, `swappable_str_params`, `unmarked_copy`), pre-existing and unrelated to changed files; zero warnings/errors. |
| Blood unit | `blood test` (from `blood/`) | 0 | `ok listed=0 picked=339 executed=143 passed=339 failed=0 skipped=0 refused=0 cached=196` (2 new tests vs. 337 baseline). |
| Blood probe build | `blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` | 0 | `ok: built gdscriptprobe.main -> .blood/bin/gdscriptprobe` |
| Blood probe build | `blood build lintprobe.main -o .blood/bin/lintprobe` | 0 | `ok: built lintprobe.main -> .blood/bin/lintprobe` |
| Blood probe build | `blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | `ok: built formatprobe.main -> .blood/bin/formatprobe` |
| Blood product build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, `total: 487` (107 `gd-tools` + 380 upstream gdtoolkit 4.8.0). |
| Golden verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `status: ok`, `checked: 482`, `mismatches: []`. |
| Parser comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `status: ok`, `checked: 499`, `mismatches: []`. |
| Linter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 994`, `mismatches: []`. |
| Formatter comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 490`, `mismatches: []`. |
| CLI contract comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 98`, `mismatches: []`. |
| Test-runner comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 20`, `mismatches: []`. |
| Lifecycle comparator | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `status: ok`, `checked: 37`, `mismatches: []`, `profile: native`, 7 suites (`version`, `doctor`, `init`, `addons`, `clean`, `install-hooks`, `completion`). |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `status: ok`, `errors: []`; 2 coverage + 9 test addon `.gd` files pinned byte-for-byte. |
| Real-Godot compat suite | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 151 tests in 531.668s — OK` (includes additive `doctor_legacy_gut` tests with `expect_native_mismatches: false` / 0 additive mismatches). |
| Read-only boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` | 0 | No changes to pinned upstream snapshot or oracle modules. |
| Exact Phase R1 gate | Full chained command above | 0 | Every command in the gate exited 0; real-Godot suite 531.668 s. |

Runtime note: the exact gate exceeded the shell harness's 600 s foreground
cap and was moved to the background; it was allowed to run to completion
with a single copy (no concurrent start) and exited 0 before this report was
written.

## Touch boundary and read-only surfaces

Changed files (all within Phase R1 Touches plus this evidence file):

- `blood/packages/gdtools/doctor.blood`
- `blood/packages/gdtools/doctor_tests.blood`
- `compat/tests/test_doctor_legacy_gut_vectors.py`
- `conductor/tracks/20261227-doctor-gut-fidelity-and-doc-sync/verification/phase-R1.md`

Clean read-only boundary: `git diff --exit-code main -- gd-tools
compat/src/gdtools_oracle` exit 0. `compat/goldens/*`, additive fixture
files, additive vector document, archived reviews, `plan.md`, `metadata.json`,
and `review.md` were not modified.

## Deviations

- None. Root-uid EACCES limitation handled within the allowed test file via
  a forwarding `std.sys.Fs` layer instead of `chmod 0000`, as described above.

## Primary verification

The primary independently re-ran the exact Phase R1 verification gate from
`plan.md` (full `blood check`, `blood lint`, `blood test`, four `blood build`s,
`manifest --check`, `verify`, all six `compare-native-*` comparators,
`addon-assets --check`, real Godot 4.8 `unittest discover -s compat/tests`,
and `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle`) with
**exit code 0** (`blood check` ok; lint advice-only; 339/339 Blood tests passed,
143 executed + 196 cached, 0 failed/skipped/refused; 4 builds ok; 487 manifest
files ok; 482 goldens verified with 0 mismatches; six comparators 499/994/490/98/20/37
with 0 mismatches; `addon-assets --check` ok; `Ran 151 tests in 548.841s — OK`;
read-only boundary diff clean). The chained gate exceeded the 600 s foreground
cap and auto-backgrounded once without a concurrent copy; it completed with
exit 0 before this note was appended. `phase_guard.py` on `ec89c5e..b33ad9d`
reported `outside_touches: []`, `state_violations: []`, `secret_violations: []`,
`can_squash: true`. Squash checkpoint: `8511be0`. **Verdict: verified.**
