# Phase R2 Verification Evidence — Review Fixes

- **Track:** `20261223-platform-runtime-capability-spike`
- **Branch:** `chore/20261223-platform-runtime-capability-spike`
- **Phase base:** `ce042f0`
- **Date:** 2026-12-23
- **Toolchain:** `blood 0.0.19` (Linux-only evidence)
- **Result:** verified — exit code 0, all 6 probe suites exited 0, 0 FAIL observations.

## Review findings resolved

| Finding | Resolution |
|---|---|
| L1 — watch clean-shutdown output claimed unmeasured `child_processes=0` | Replaced the hardcoded `child_processes=0` detail in `run_watch_probe` clean-shutdown output with the observed design invariants `in_process_watch=true no_child_processes_spawned=true`: `pkg/watch` runs in-process and the watch probe spawns no child processes. Updated `docs/runtime-capabilities.md` watch matrix row, captured watch output block, and explanatory note to match. Historical `verification/phase-R1.md` was left untouched for the primary agent. |
| L2 — report and Phase R1 evidence disagreed on test summary | Aligned both `docs/runtime-capabilities.md` Phase R1 `blood test` summaries with the captured Phase R1 evidence: `ok listed=0 picked=20 executed=3 passed=20 failed=0 skipped=0 refused=0 cached=17`. The fresh Phase R2 run below is labelled separately. |
| L3 — failure-to-exit mapping untested and repeated inline | Extracted shared `probe_exit_code(h: ProbeHarness) -> u8` in `blood/packages/runtimeprobes/main.blood` and replaced all repeated inline `if h.failures > 0u64 { 1u8 } else { 0u8 }` branches across all six `run_*_probe` suites (including early returns). Extended the harness test to assert `probe_exit_code` returns `0` with passing observations and GAP-only observations, and `1` after recorded failures. |

## Exact verification command

```sh
(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml
```

**Exit code:** 0.

### Check/lint/test/build results

- `blood check`: `ok: check`
- `blood lint`: exit 0 (advice only; entries were in third-party `walk`/`watch` packages plus an `unmarked_copy` advice on `runtimeprobes.ProbeHarness`; no lint errors)
- `blood test` (fresh Phase R2 run, labelled separately from Phase R1):
  `ok listed=0 picked=20 executed=4 passed=20 failed=0 skipped=0 refused=0 cached=16`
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

### Watch observations (`watch` suite)

- `watch: PASS recursive create/modify/delete/rename events: create=true modify=true delete=true rename=true count=4 root=/tmp/.runtimeprobes-watch.blood-tmp-847192-2153597455606130818/root`
- `watch: PASS debounce and coalescing observations: coalesce_ms=60 writes=5 events=1 update=true window_ms=350`
- `watch: PASS ignored path handling: ignored_written=true filtered=true real_create=true watch_count=4`
- `watch: PASS clean shutdown: watch_closed=true temp_closed=true temp_gone_after_close=true in_process_watch=true no_child_processes_spawned=true temp_dir=/tmp/.runtimeprobes-watch.blood-tmp-847192-2153597455606130818`

## Files changed

- `blood/packages/runtimeprobes/main.blood`
- `docs/runtime-capabilities.md`
- `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R2.md` (this evidence)

No Conductor state files, other verification files, roadmap, product packages, `gd-tools/`, or CI workflows were edited.

## Deviations

- None.

## Blockers

- None.

## Primary verification

Independently reran the exact verification command on 2026-12-23 after the subagent report:

```sh
(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml
```

Exit code 0. Observed `ok: check`; lint exit 0 with advice only in third-party packages plus `runtimeprobes.ProbeHarness` `unmarked_copy`; `ok listed=0 picked=20 executed=3 passed=20 failed=0 skipped=0 refused=0 cached=17`; probe suites `92 PASS / 4 GAP / 0 FAIL`; watch clean-shutdown output `in_process_watch=true no_child_processes_spawned=true`; `gdtools-dev-smoke-ok`; no `gd-tools/` or `.github/workflows/ci.yml` diff.

Guard check passed (`ok: true`, clean tree, only `blood/packages/runtimeprobes/main.blood`, `docs/runtime-capabilities.md`, and `verification/phase-R2.md` changed vs phase base `ce042f0`).
