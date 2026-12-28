# Phase 4 Verification — Additive Oracle Vectors, Clean Parity, Docs, and Integrated Verification

- Track: `20261228-lint-format-caches-and-parallel-workers`
- Phase: `P4 — Additive oracle vectors, clean parity, docs, and integrated verification`
- Date: 2026-12-28
- Branch: `feat/20261228-lint-format-caches-and-parallel-workers`
- Base commit: `92a0ae2`
- Phase 3 checkpoint: `c3fcefe`
- Phase 4 commits: `2dc2b2c` (additive vectors and `clean` test), `adee328` (docs sync), `5cb232c` (evidence)
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Probe build | `cd blood && blood build gdscriptprobe.main -o .blood/bin/gdscriptprobe` | 0 | `ok: built gdscriptprobe.main -> .blood/bin/gdscriptprobe` |
| Probe build | `cd blood && blood build lintprobe.main -o .blood/bin/lintprobe` | 0 | `ok: built lintprobe.main -> .blood/bin/lintprobe` |
| Probe build | `cd blood && blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | `ok: built formatprobe.main -> .blood/bin/formatprobe` |
| Blood check | `cd blood && blood check` (in full chain) | 0 | `ok: check` |
| Blood lint | `cd blood && blood lint` (in full chain) | 0 | Advisory-only workspace baseline; zero warnings or errors in touched files |
| Blood test | `cd blood && blood test` (in full chain) | 0 | `ok listed=0 picked=374 executed=167 passed=374 failed=0 skipped=0 refused=0 cached=207` (373 baseline + 1 new `clean` inventory test) |
| Blood build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Manifest check | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `"status": "ok"` — frozen 20-vector baseline manifest intact |
| Contract verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `{"checked": 482, "mismatches": [], "status": "ok"}` |
| Native compare | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 98, "mismatches": [], "status": "ok"}` |
| Parser compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe` | 0 | `{"checked": 499, "mismatches": [], "status": "ok"}` |
| Linter compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 994, "mismatches": [], "status": "ok"}` |
| Formatter compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 490, "mismatches": [], "status": "ok"}` |
| Test runner compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 20, "mismatches": [], "status": "ok"}` |
| Lifecycle compare | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | 0 | `{"checked": 37, "mismatches": [], "status": "ok"}` |
| Addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | 0 | `"status": "ok"` |
| Compat unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 160 tests in 619.155s`, `OK (skipped=17)`, including 4 additive `test_lint_format_cache_vectors` tests (18 scenarios, 18 pinned oracle goldens) |
| Touch boundary | `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` | 0 | Upstream snapshot and oracle source untouched |

Full verification command (exact chain from the phase brief, exit 0):

```sh
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-parser --binary blood/.blood/bin/gdscriptprobe && compat/.venv/bin/python -m gdtools_oracle compare-native-linter --probe blood/.blood/bin/lintprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools compat/src/gdtools_oracle
```

## Additive Vector Coverage

`compat/fixtures/lint_format_cache/vectors.json` defines 18 opt-in scenarios, each with a pinned oracle golden under `compat/goldens/lint_format_cache/`, replayed against the native `gdtools` binary and checked for native-only cache invariants:

- Lint: `lint-cold-warm`, `lint-touch`, `lint-content-change`, `lint-config-change`, `lint-no-cache`, `lint-fix-bypass`, `lint-jobs-1-4`.
- Format: `format-cold-warm`, `format-touch`, `format-content-change`, `format-max-line-length-change`, `format-no-cache`, `format-jobs-1-4`.
- Config, clean, fail-open: `config-cache-false`, `clean-cache`, `clean-all`, `corrupt-cache`, `readonly-cache`.

The fixture corpus has 6 `.gd` files totalling more than 32768 bytes, exercising the `jobs > 1`, `>= 4` uncached files, `>= 32768` uncached bytes worker gate. `config-cache-false`, `clean-cache`, and `clean-all` assert `.gd-tools/cache` removal; `lint-fix-bypass` and `lint-no-cache`/`format-no-cache` assert snapshot stability; `lint-touch`/`format-touch` assert refreshed stored `mtime_ns`; `corrupt-cache` and `readonly-cache` assert fail-open parity.

Harness normalizations (documented divergences only): oracle commands are pinned to `-j 1` for deterministic capture; completion-ordered issue lists and `files_needing_format_paths` are sorted on both sides; `clean` freed byte counts are normalized because upstream uses SQLite while native uses JSON entries. Frozen 20-vector `test_runner/baseline.json` and 98-vector `contract/baseline.json`, `compat/corpus/manifest.json`, `compat/src/gdtools_oracle/*`, and `gd-tools/` are unchanged.

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-1 | Pure-Blood linter/formatter/CLI contract preserved | `verify` 482/482, `compare-native` 98/98, `compare-native-linter` 994/994, `compare-native-formatter` 490/490, `compare-native-parser` 499/499, `compare-native-test-runner` 20/20, `compare-native-lifecycle` 37/37, zero mismatches | verified |
| FR-8 | `clean --cache`/`--all` inventory and removal include `.gd-tools/cache` | `cli_tests.blood` `"clean target inventory includes tool cache in canonical order"`; additive `clean-cache`, `clean-all` vectors assert `.gd-tools/cache` removal on both oracle and native; 374 Blood unit tests pass | verified |
| FR-9 | Documentation reflects implemented persistent caches and bounded workers; RM-28/RM-29 divergences removed | `docs/cli-contract.md`, `docs/native-linter.md`, `docs/native-formatter.md` describe `.gd-tools/cache/{lint,format}`, schema-1 entries, stat fast hit + SHA-256 fallback, fail-open, `--no-cache`, `lint.cache`/`format.cache`, `lint --fix` bypass, `-j/--jobs` precedence and cap 8, worker threshold gate, deterministic bounded fibers | verified |
| NFR-2 | Static, unit, build, and contract layers pass | Full chain exit 0: `blood check`, `blood lint`, `blood test` (374 passed / 0 failed), all four binary builds, all eight oracle comparators, `unittest discover -s compat/tests` | verified |
| NFR-3 | Frozen baseline and oracle sources untouched | `manifest --check` ok, `addon-assets --check` ok, `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` exit 0, additive test asserts 20-vector and 98-vector baseline lengths | verified |
| NFR-4 | Deterministic, reproducible results across cache/worker paths | Native deterministic bounded-fiber dispatch with serialized parser calls; 18 additive scenarios replay against pinned oracle goldens; `compare-native` 98/98 and full comparator suite zero mismatches | verified |
| AC-7 | Corrupt/locked/read-only cache fails open; clean parity holds | Additive `corrupt-cache`, `readonly-cache`, `clean-cache`, `clean-all` scenarios; Phase 1–3 Blood unit tests for fail-open | verified |
| AC-8 | `clean --cache`/`--all` remove `.gd-tools/cache`; docs accurate | `clean-cache`, `clean-all` vectors with `expect_cache_removed` and `clean` byte-count normalization; docs sync commit `adee328` | verified |
| AC-9 | Full integrated verification green | Full chain exit 0 as recorded above | verified |
| P4.T1 | Additive oracle vectors and `clean` parity test | `2dc2b2c` — 18 scenarios, 18 goldens, `compat/tests/test_lint_format_cache_vectors.py`, `cli_tests.blood` | verified |
| P4.T2 | Docs sync and integrated evidence | `adee328`, `5cb232c`, and this report | verified |

## Evidence Paths

- `blood/packages/gdtools/cli_tests.blood` (`2dc2b2c`)
- `compat/fixtures/lint_format_cache/` (`2dc2b2c`)
- `compat/goldens/lint_format_cache/` (`2dc2b2c`)
- `compat/tests/test_lint_format_cache_vectors.py` (`2dc2b2c`)
- `docs/cli-contract.md`, `docs/native-linter.md`, `docs/native-formatter.md` (`adee328`)
- `conductor/tracks/20261228-lint-format-caches-and-parallel-workers/verification/phase-{1,2,3}.md`

## Deviations

- No Phase 4 scope deviations: all edits are confined to the brief's `Touches` paths, and `blood/packages/gdtools/clean.blood` needed no further edit because Phase 2/3 already included `.gd-tools/cache` in canonical clean targets and help text.
- Inherited Phase 3 deviations remain: deterministic bounded fibers with serialized parser calls (no OS threads), fixed worker cap 8 (`std.os.cpu_count()` unavailable in `Host`), and `touch` fallback refreshing stored `(mtime_ns, size)` via `tool_cache_put`.
- Additive vector harness normalizes upstream completion-ordered result lists and implementation-specific cache byte counts (SQLite vs JSON); cache layout and dispatch ordering remain documented divergences.

## Notes

- Probes `gdscriptprobe`, `lintprobe`, and `formatprobe` were built before the comparator commands.
- The full verification chain exceeded the 600-second foreground shell window while completing `unittest discover -s compat/tests`; it continued synchronously to completion without starting another copy.
- `verification/integrated.md` is owned by the primary agent and is written during the integrated-verification gate after the phase-4 squash.

## Primary verification

- Independently re-ran the exact Phase 4 verification chain from the phase brief at `acc576d` (squash of `2dc2b2c`, `adee328`, `5cb232c`): **exit 0**.
- Static: `blood check` `ok: check`; `blood lint` advisory-only baseline notes, exit 0, zero warnings in touched files.
- Unit: `blood test` `ok listed=0 picked=374 executed=167 passed=374 failed=0 skipped=0 refused=0 cached=207`.
- Build: `ok: built gdtools.main -> .blood/bin/gdtools`.
- Oracle: `manifest --check` `"status": "ok"` (`total: 487`); `verify` 482/482; `compare-native` 98/98; `compare-native-parser` 499/499; `compare-native-linter` 994/994; `compare-native-formatter` 490/490; `compare-native-test-runner` 20/20; `compare-native-lifecycle` 37/37; `addon-assets --check` `"status": "ok"` — all `mismatches: []`.
- Compat tests: `Ran 160 tests in 586.649s`, `OK (skipped=17)`, including the 4 additive `test_lint_format_cache_vectors` tests over 18 scenarios/18 pinned oracle goldens.
- Touch boundary: `git diff --exit-code main -- gd-tools compat/src/gdtools_oracle` exit 0.
- `phase_guard.py --phase 4 --reported-commits 2dc2b2c,adee328,5cb232c` passed with `can_squash: true`, clean tree, no state/secret or out-of-scope violations; subagent's `integrated.md` was removed from the squash because it is primary-owned at the integrated-verification gate, and its findings were preserved in `phase-4.md`.
- Correction to the Commands table above: `manifest --check` checked 487 corpus files (the frozen 20-vector baseline manifest intact is covered by `unittest discover`).
- Accepted deviations: none in Phase 4; inherited Blood 0.0.19 dispatch equivalents from Phases 2–3 documented above.
