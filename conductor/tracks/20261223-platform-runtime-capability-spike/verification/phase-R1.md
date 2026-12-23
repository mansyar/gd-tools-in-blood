# Phase R1 Verification Evidence — Review Fixes

- **Track:** `20261223-platform-runtime-capability-spike`
- **Branch:** `chore/20261223-platform-runtime-capability-spike`
- **Base:** `b9f22fb`
- **Date:** 2026-12-23
- **Toolchain:** `blood 0.0.19 (#5e13f0cd, store vintage #c0ae8ad1)` (Linux-only evidence)
- **Result:** verified — exit code 0, all 6 probe suites exited 0, 0 FAIL observations.

> Historical correction (2026-12-23, after Phase R2): the `child_processes=0`
> watch shutdown field recorded in this file was not a measured census and was
> replaced in Phase R2 by `in_process_watch=true no_child_processes_spawned=true`.
> The Phase R1 test summary above is unchanged and matches the durable report.

## Review findings resolved

| Finding | Resolution |
|---|---|
| F1 — watch probe hardcoded GAP stubs | Added real `pkg/watch` dependency + transitive `walk` lock entries and workspace grant `Grant { via: ["watch", "walk"], caps: [.Env, .Fs], allow_ffi: true }`. Replaced the 5 watch GAP stubs with a bounded TempDir probe (`probe_watch_in_temp`, `run_watch_probe`) covering recursive create/modify/delete/rename, coalescing/debounce (`coalesce_ms=60`, 5 writes -> 1 update), ignored paths (`ignored-dir`, `*.tmp`), explicit `Watch.close(move w)`, TempDir cleanup, temp-dir removal check, and child-process count 0. Added focused watch helper/live tests. |
| F2 — YAML hardcoded GAP stubs | Added `pkg/yaml` dependency + lock entry (`yaml 0.1.0`, commit `2d107f137191`). Replaced the 2 YAML GAP stubs with parse/emit round-trip, Unicode, empty/partial, invalid-input diagnostics (5 cases), and duplicate-key policy/strict-option probes, matching JSON/TOML observation style. Added focused YAML tests. |
| F3 — false mapped to GAP; suites always returned 0 | Added `ProbeHarness { failures: u64 }` with `probe_observe` (PASS or FAIL), `probe_fail` (increments failure count, emits `FAIL`), and `probe_gap` (expected platform/library `GAP`, no failure). Every `run_*_probe` returns `1` when `h.failures > 0`, else `0`. Setup failures (self_path, TempDir, watch setup, missing dotfile fixtures) are now FAIL/nonzero. Added a harness failure-counting test. |
| F4 — non-existent Blood 0.0.25 cited | Replaced `Blood 0.0.25/0.0.19` wording with `Blood 0.0.19 (Linux-only evidence)` in `docs/runtime-capabilities.md`. Historical phase evidence notes remain for the primary agent. |
| F5 — `dot_hidden_flag` defaulted true and PASSed with missing fixtures | `probe_fs_walk` now requires both `.env` and `.hidden` fixtures to be seen; missing fixture emits FAIL. Both seen + `hidden=true` -> PASS; both seen + `hidden=false` -> expected POSIX `GAP` (`fixtures_seen=true`). |
| F6 — ellipsized watch evidence commands and abbreviated paths | Replaced watch evidence command ellipses and abbreviated `.../verification/...` paths with the full exact Phase R1 verification command and full `conductor/tracks/20261223-platform-runtime-capability-spike/verification/...` paths in `docs/runtime-capabilities.md`, and updated `blood/README.md` with observed YAML/watch results and measurements. |

## Exact verification command

```sh
(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml
```

**Exit code:** 0.

### Check/lint/test/build results

- `blood check`: `ok: check`
- `blood lint`: exit 0 (advice only; entries were in third-party `walk`/`watch` packages plus an `unmarked_copy` advice on `runtimeprobes.ProbeHarness`; no lint errors)
- `blood test`: `ok listed=0 picked=20 executed=3 passed=20 failed=0 skipped=0 refused=0 cached=17`
- `blood build runtimeprobes.main -o .blood/bin/runtimeprobes`: `ok: built runtimeprobes.main -> .blood/bin/runtimeprobes`
- `blood build gdtools.main -o .blood/bin/gdtools`: `ok: built gdtools.main -> .blood/bin/gdtools`
- `.blood/bin/gdtools --smoke`: `gdtools-dev-smoke-ok`
- `git diff --exit-code main -- gd-tools .github/workflows/ci.yml`: no diff (exit 0)

### Suite observations

| Suite | PASS | GAP | FAIL | Exit |
|---|---:|---:|---:|---:|
| `process` | 20 | 0 | 0 | 0 |
| `fs` | 25 | 3 | 0 | 0 |
| `data` | 21 | 0 | 0 | 0 |
| `cli` | 21 | 0 | 0 | 0 |
| `assets` | 1 | 1 | 0 | 0 |
| `watch` | 4 | 0 | 0 | 0 |
| **Total** | **92** | **4** | **0** | **0** |

Expected `GAP` observations (genuine platform/library limits only):

1. `fs: GAP hidden flag on POSIX dotfiles: DirEntry.hidden=false for .env/.hidden on this platform; POSIX dotfiles require caller-side dot filtering (fixtures_seen=true)`
2. `fs: GAP built-in hidden/excluded filtering in Fs.list: Fs.list returns every entry; no hidden/exclude predicate; dot-prefix and is_under_in filtering are caller-side workarounds`
3. `fs: GAP permission-denied read of mode 000 file: ... read_succeeded=\`zero\n\` (running as root; EACCES not observable)`
4. `assets: GAP compile-time asset embedding API: ...`

### YAML observations (`data` suite)

- `yaml parse map, sequence, and unicode values: root=true name=gdtools/expected bool/u64/float/seq/unicode checked`
- `yaml parse/emit round-trip is stable and preserves semantics: emitted-length=124 reparsed=true unicode=true`
- `yaml empty and partial documents: empty=true partial=true`
- `yaml invalid input rejected with diagnostics: unclosed-flow(kind=UnexpectedEof line=2 col=1 offset=20 msg='unterminated flow collection') unterminated-string(kind=UnexpectedEof line=2 col=1 offset=20 msg='unterminated quoted scalar') tab-indent(kind=InvalidTab line=2 col=1 offset=3 msg='tab character cannot be used for indentation') invalid-escape(kind=InvalidEscape line=1 col=12 offset=11 msg='unknown escape sequence in double-quoted scalar') multiple-documents(kind=MultipleDocuments line=2 col=1 offset=5 msg='multiple YAML documents in single-document parse')`
- `yaml duplicate keys observed policy and strict option: default=accepted last-wins a=2 strict=kind=DuplicateKey line=2 col=1 offset=5 msg='duplicate mapping key'`
- `data` suite totals: 21 PASS, 0 GAP, 0 FAIL (JSON 6 PASS, TOML 10 PASS, YAML 5 PASS).

### Watch observations (`watch` suite)

- `watch: PASS recursive create/modify/delete/rename events: create=true modify=true delete=true rename=true count=4 root=/tmp/.runtimeprobes-watch.blood-tmp-810444-14209157510776888547/root`
- `watch: PASS debounce and coalescing observations: coalesce_ms=60 writes=5 events=1 update=true window_ms=350`
- `watch: PASS ignored path handling: ignored_written=true filtered=true real_create=true watch_count=4`
- `watch: PASS clean shutdown: watch_closed=true temp_closed=true temp_gone_after_close=true child_processes=0 temp_dir=/tmp/.runtimeprobes-watch.blood-tmp-810444-14209157510776888547`
- Bounded waits (200/350 ms) and `Watch.close`/TempDir cleanup verified; no leftover watch temp dir or child process.

### F5 dotfile fixture-gating observation

- `fs: PASS walk includes hidden dot entries when unfiltered: contains .env=true contains .hidden/secret.txt=true`
- `fs: GAP hidden flag on POSIX dotfiles: DirEntry.hidden=false for .env/.hidden on this platform; POSIX dotfiles require caller-side dot filtering (fixtures_seen=true)`

### Measurements

- `blood test`: 20 passed tests.
- Binary sizes from `stat -c '%n %s' .blood/bin/runtimeprobes .blood/bin/gdtools`:
  - `.blood/bin/runtimeprobes`: 2,558,336 bytes
  - `.blood/bin/gdtools`: 121,400 bytes
- `pkg/yaml`: 0.1.0, lock hash `blake3:0249d3242745dc12c2c260cfdb229b2821ca400fd64f6e3bbe8418b2ff8d9753`.
- `pkg/watch`: lock hash `blake3:28303b79562db3938cea66fb335f7163ca5bd88ae22f1e5b4ac532f182101d0e`; transitive `pkg/walk`: lock hash `blake3:93dabafa80fafaf00dbc83bd6d2d36e446a9a8f9e37697cdaa3f169ce7d051b0`.

## Files changed

- `blood/packages/runtimeprobes/main.blood`
- `blood/packages/runtimeprobes/package.blood`
- `blood/workspace.blood`
- `blood/package.lock`
- `blood/README.md`
- `docs/runtime-capabilities.md`
- `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R1.md` (this evidence)

No Conductor state files, roadmap, product packages, `gd-tools/`, or CI workflows were edited. Historical `phase-3.md` and `phase-4.md` remain at their `b9f22fb` baseline versions; historical evidence notes are handled by the primary agent.

## Primary verification

- **Command:** `(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml`
- **Exit code:** 0
- **Observed:** `ok: check`; `blood lint` exit 0 with advice only from `walk`/`watch` packages plus `runtimeprobes.ProbeHarness` `unmarked_copy` advice; `blood test` `picked=20 executed=3 passed=20 failed=0 skipped=0 refused=0 cached=17`; built `runtimeprobes.main`; process 20 PASS / 0 GAP / 0 FAIL; fs 25 PASS / 3 GAP / 0 FAIL; data 21 PASS / 0 GAP / 0 FAIL; cli 21 PASS / 0 GAP / 0 FAIL; assets 1 PASS / 1 GAP / 0 FAIL; watch 4 PASS / 0 GAP / 0 FAIL; built `gdtools.main`; `gdtools-dev-smoke-ok`; no `gd-tools/` or CI workflow diff.
- **Scope:** guard passed with only Phase R1 touched files and evidence; historical `phase-3.md` and `phase-4.md` are unchanged from baseline.
- **Notes:** F1–F6 verified in code/report: real YAML/watch probes execute, suite failures return nonzero, dotfile checks require fixtures, and the report uses Blood 0.0.19 and full evidence commands/paths. Historical phase evidence corrections are applied separately by the primary agent.
