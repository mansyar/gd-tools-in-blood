# Phase 2 Verification — Process and Filesystem Probes

- **Track:** `20261223-platform-runtime-capability-spike`
- **Phase:** 2 — Process and filesystem probes
- **Date:** 2026-12-23
- **Branch:** `chore/20261223-platform-runtime-capability-spike`
- **Base commit:** `b2cfd07`
- **Head commit:** `0fb1717` (P2.T1 and P2.T2 share one code commit; evidence left uncommitted)
- **Result:** verified (with recorded capability GAP observations below)

## Commands

Exact verification command run from the repository root:

`cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs`

| Layer | Command (as run inside `blood/`) | Exit | Summary |
| --- | --- | --- | --- |
| Static check | `blood check` | 0 | `ok: check` |
| Lint | `blood lint` | 0 | `ok: 0 lint findings` |
| Unit tests | `blood test` | 0 | `ok listed=0 picked=11 executed=1 passed=11 failed=0 skipped=0 refused=0 cached=10` |
| Build | `blood build runtimeprobes.main -o .blood/bin/runtimeprobes` | 0 | `ok: built runtimeprobes.main -> .blood/bin/runtimeprobes` |
| Contract — process probe | `.blood/bin/runtimeprobes process` | 0 | 20 `process: PASS` observations, 0 `process: GAP` |
| Contract — filesystem probe | `.blood/bin/runtimeprobes fs` | 0 | 25 `fs: PASS` observations, 3 recorded `fs: GAP` observations |
| Exact combined verification | full command above | 0 | all stages succeeded; probe suites completed and cleaned up |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| **FR-2** | Process runtime probes cover spawn argv/env/cwd, separate stdout/stderr capture and streaming, exit codes, timeout, terminate/kill escalation, and process-tree cleanup. | `process` probe observations: spawn context and argv/env/cwd; invalid cwd/env/missing program/empty argv[0]; separate stdout/stderr, simultaneous capture, `MergeStdout`; exit 0/7; streaming while child runs; timeout budget `TimedOut`; SIGTERM; SIGKILL escalation with blocked SIGTERM; grandchild tree cleanup; marker `/proc` checks show no fixture survivor. | Pass |
| **FR-3** | Filesystem and path probes cover recursive walking, hidden/excluded paths, symlinks, path normalization/relative/absolute and errors, atomic replacement, temp-file lifecycle, permissions, and cleanup. | `fs` probe observations: temporary tree and recursive `Fs.list` walk; hidden dot entries and caller-side exclusion; spaces/Unicode path round-trip; symlink file/dir/dangling/loop metadata and resolution; walk does not follow symlink dirs; `std.path.normalize/join/relative/parent/resolve`; IoError kind mapping; `write_atomic` replacement without temp residue; `AtomicFile` abort/commit temp lifecycle; `create_dir_mode` 0700; permission mode 000 read observation; TempDir cleanup. | Pass (3 GAP observations recorded) |
| **NFR-3** | Probes are bounded, use private temporary directories, clean up, and leave no orphan fixture processes or temp files. | Process timeout budget 150 ms; marker scans confirm no leftovers for markers 7421/7441/7451/7461; readiness synchronization for blocked-signal probe; deferred `TempDir.close_quiet`; post-run `/tmp/.runtimeprobes-*` glob found no entries. | Pass |
| **NFR-4** | Verification is reproducible via the exact command and assertions are deterministic without brittle timing/size thresholds. | Exact combined command above exits 0; deterministic inline tests (`blood test`: 11 passed); presence/absence and error-kind assertions; timing observation only uses a 150 ms budget and 20 ms marker polling bounded by explicit timeouts. | Pass |
| **AC-2** | Process probe exercises all FR-2 behavior using the Blood-built helper and records observations including timeout/kill and surviving-child cleanup. | Same binary `runtimeprobes` spawns itself via `std.sys.Process.self_path()` using pure Blood helper flags; all 20 process observations PASS; timeout kills with `TimedOut`, SIGTERM and SIGKILL escalation behave as observed, and `IoChild.abort` removes the grandchild. | Pass |
| **AC-3** | Filesystem evidence covers walk, exclusions, symlinks, atomic replacement, temp files, permissions, and errors. | 25 fs PASS observations and 3 explicit GAP observations (POSIX `DirEntry.hidden`, no built-in hidden/exclude filter in `Fs.list`, root-mode permission-denied read not observable). | Pass |

## Captured Probe Observations

### Process suite (`blood/.blood/bin/runtimeprobes process`, cwd `blood/`)

```text
process: PASS spawn argv/env/cwd: status=code:0; observed cwd, env override, and full argv forwarding
process: PASS invalid cwd rejected: observation=io-error:NotFound, expected=io-error:NotFound
process: PASS invalid env entry rejected: observation=io-error:Invalid, expected=io-error:Invalid
process: PASS missing program spawn fails: observation=io-error:NotFound, expected=io-error:NotFound
process: PASS empty argv[0] rejected: observation=io-error:NotFound, expected=io-error:NotFound
process: PASS stdout captured separately: status=code:0 stdout=`hello-out\n` stderr=``
process: PASS stderr captured separately: status=code:0 stdout=`` stderr=`hello-err\n`
process: PASS simultaneous stdout/stderr captured separately: stdout=`out-line\n` stderr=`err-line\n`
process: PASS stderr MergeStdout captures both streams: stdout=`merged-out\nmerged-err\n` stderr=``
process: PASS exit code 0: status=code:0
process: PASS nonzero exit code 7: status=code:7
process: PASS streaming stdout/stderr while child runs: stdout=`stream-out\n` stderr=`stream-err\n` still_running=true
process: PASS timeout enforces run budget: observation=io-error:TimedOut budget_ms=150 marker=7421
process: PASS timeout leaves no fixture survivor: no marker 7421 in /proc after run_status returned
process: PASS SIGTERM terminates child: pid=570961 sent_term=true wait=exited:signal:15
process: PASS SIGTERM leaves no fixture survivor: no marker 7441 in /proc after abort
process: PASS SIGTERM blocked while signal watcher is active: pid=570962 ready=bytes=6 text=`ready\n` sent_term=true after_250ms=still-running
process: PASS SIGKILL escalation terminates blocked child: sent_kill=true after_kill=exited:signal:9 pid=570962
process: PASS kill escalation leaves no fixture survivor: no marker 7451 in /proc after abort
process: PASS process-tree cleanup reaps grandchild: pid=570963 grandchild_seen=true parent_wait=exited:signal:15 survived_leader_kill=true all_gone=true marker=7461
```

### Filesystem suite (`blood/.blood/bin/runtimeprobes fs`, cwd `blood/`)

```text
fs: PASS temporary fixture tree created: dirs=4 files=7 base=/tmp/.runtimeprobes-fs.blood-tmp-569787-12917037988455527581
fs: PASS recursive walk via Fs.list includes dirs/files: entries=13 expected=13 unicode_path_seen=true
fs: PASS walk includes hidden dot entries when unfiltered: contains .env=true contains .hidden/secret.txt=true
fs: GAP hidden flag on POSIX dotfiles: DirEntry.hidden for .env/.hidden=false; false is expected on POSIX so callers must dot-filter
fs: PASS caller-side exclusion filter via path.is_under_in: is_under_in=true relative=`excluded/skip.txt`
fs: GAP built-in hidden/excluded filtering in Fs.list: Fs.list returns every entry; no hidden/exclude predicate; dot-prefix and is_under_in filtering are caller-side workarounds
fs: PASS paths with spaces and Unicode round-trip: read=`cafe\n` path=/tmp/.runtimeprobes-fs.blood-tmp-569787-12917037988455527581/spaced dir/ünïcode/café.txt
fs: PASS symlink creation and lstat/stat metadata: created=true lstat_kind=Symlink stat_kind=Symlink
fs: PASS symlink target read and file/dir following: read_link=`a/b.txt` read_text=`b\n` link_dir_lists_c=true
fs: PASS dangling symlink exists via lstat, read fails NotFound: exists=true read_error=NotFound
fs: PASS resolve expands symlink target: resolved=`/tmp/.runtimeprobes-fs.blood-tmp-569787-12917037988455527581/a/b.txt` expected=`/tmp/.runtimeprobes-fs.blood-tmp-569787-12917037988455527581/a/b.txt`
fs: PASS symlink loop resolve reports ELOOP: resolve_error=Other(40) expected=Other(40)
fs: PASS recursive walk does not follow symlink dirs/loops: symlink_entries=true did_not_follow=true entries=18
fs: PASS path.normalize lexical folding: normalize=`/a/c/d` empty=`.`
fs: PASS path.join base and absolute-child rules: joined=`/tmp/.runtimeprobes-fs.blood-tmp-569787-12917037988455527581/a` abs_child=`/absolute/child`
fs: PASS path.relative under and equal base: relative=`a/b.txt` same=`.`
fs: PASS path.parent rejects root and empty: root_rejects=true empty_rejects=true
fs: PASS path.resolve resolves relative path against current directory: resolve_dot=`/root/projects/gd-tools-in-blood/blood` host_resolve=`/root/projects/gd-tools-in-blood/blood`
fs: PASS resolve error mapping (missing.., not-dir, empty): missing_before_dotdot=NotFound non_dir_parent=NotDir empty=NotFound
fs: PASS missing/read/list error kinds: read_missing=NotFound lstat_missing=NotFound list_file=NotDir
fs: PASS create/symlink collision errors: make_dir_under_file=Exists symlink_over_file=Exists
fs: PASS reading a directory fails with an IoError: read_dir_error=IsDir
fs: PASS Fs.write_atomic replaces existing file without temp residue: seeded=true replaced=true content=`after-atomic\n` temp_left=false
fs: PASS AtomicFile abort removes temp and preserves target: temp_seen=true wrote=true temp_gone=true target_content=`keep-before\n`
fs: PASS AtomicFile commit installs target with 0600 temp lifecycle: committed=true temp_seen=true temp_gone=true content=`committed\n` mode=384 expected_mode=384
fs: PASS create_dir_mode sets 0700 permission bits: created=true mode=448 expected=448
fs: GAP permission-denied read of mode 000 file: commit=true committed=true temp_seen=true temp_gone=true content=`zero\n` mode=0 expected_mode=0; read_succeeded=`zero\n` (running as root; EACCES not observable)
fs: PASS TempDir cleanup removes private tree: wrote=true existed=true closed=true gone_after_close=true dir_gone=true path=/tmp/.runtimeprobes-fs-cleanup.blood-tmp-569787-9112712068383970167
```

### Static, lint, unit, and build output

```text
ok: check
ok: 0 lint findings
ok listed=0 picked=11 executed=1 passed=11 failed=0 skipped=0 refused=0 cached=10
ok: built runtimeprobes.main -> .blood/bin/runtimeprobes
```

## Recorded Capability GAPs (for Phase 4)

1. **POSIX hidden-file metadata:** `std.sys.DirEntry.hidden` is `false` for dot-prefixed entries (`.env`, `.hidden`) on POSIX. Callers must detect hidden paths from the name/dot-prefix themselves.
2. **Built-in hidden/exclude filtering:** `std.sys.Fs.list` returns every entry and offers no hidden/exclude predicate. Caller-side dot-prefix filtering and `std.path.is_under_in` exclusion checks work as workarounds.
3. **Permission-denied acl behavior under root:** A mode-000 file's permission bits were observable (`mode=0`), but reading it still succeeded because the probe ran as root, so `EACCES` behavior was not observable in this environment.

Additional API observation for Phase 4: `std.sys.Process.kill` accepts only a single PID (process-group/zero/negative targets are rejected), while `IoChild.abort` with `SpawnOptions.piped()` (`own_group = true`) terminates the process group/tree. Terminating a leader with SIGTERM alone leaves its grandchild running (`survived_leader_kill=true`); `abort` removed it (`all_gone=true`).

## Evidence Paths

- Implementation and inline tests: `blood/packages/runtimeprobes/main.blood`
- Built probe binary: `blood/.blood/bin/runtimeprobes` (ignored)
- Verification record: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-2.md` (this file)
- Probe fixture cleanup verification: `/tmp/.runtimeprobes-*` glob returned no leftover entries after the verification run

## Deviations

None. Code changes stayed within `blood/packages/runtimeprobes/main.blood` (inside `Touches: blood/packages/runtimeprobes/**`); only this allowed evidence file was added outside that path. The extra same-binary helper modes (`--helper-report`, `--helper-io`, `--helper-block-term`) extend the existing self-child fixture without adding another fixture language.

## Notes

- P2.T1 and P2.T2 were implemented together because the probe helpers and dispatcher share `main.blood`; both are covered by commit `0fb1717`.
- Added focused parser tests for the new helper modes (valid forms and malformed arity/numeric/oversized duration cases), bringing the suite to 11 passing tests.
- The process suite records observed exit statuses as `.Code`/`.Signal`; timeout behavior on `std.sys.Process.run_status` is recorded as `IoError` with `IoKind.TimedOut` (observed on Blood 0.0.19).
- Probe observation details sanitize embedded newlines to `\n` so each observation remains one structured line.
- This verification file was left uncommitted so the implementation head remains `0fb1717`.

## Primary verification

Primary independently ran the exact verification command from the repository root after `phase_guard.py` reported `ok: true` with only `blood/packages/runtimeprobes/main.blood` changed:

```text
ok: check
ok: 0 lint findings
ok listed=0 picked=11 executed=1 passed=11 failed=0 skipped=0 refused=0 cached=10
ok: built runtimeprobes.main -> .blood/bin/runtimeprobes
process: PASS ... (20 PASS, 0 GAP)
fs: PASS ... (25 PASS, 3 GAP)
```

Exit 0. Scope check confirmed the implementation stayed within `blood/packages/runtimeprobes/**`; one commit (`0fb1717`) was squashed with this evidence into the Phase 2 checkpoint. The three fs GAPs and the process-group/tree observation are recorded for the Phase 4 capability report.
