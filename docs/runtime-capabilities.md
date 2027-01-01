# Blood `0.0.19` Runtime Capabilities — gd-tools Spike Report

- **Track:** `20261223-platform-runtime-capability-spike` (roadmap RM-2)
- **Date:** 2026-12-23
- **Platform:** Linux x86-64 (Ubuntu, Clang/LLD 18.1.8, Blood `0.0.19` pre-alpha at spike time)
- **Scope:** Linux-only, dev-only evidence; no product command behavior was added
  in this track.

## Summary and gate

**Overall gate: `GO with workarounds`.**

Policy: block a downstream track only for a critical workflow capability that is
`Blocked` with no workaround. No capability is rated `Blocked`:

- Process, filesystem/path, JSON, TOML, YAML, CLI/stdio, diagnostics/exit
  mapping, watch, and build characteristics passed on Linux.
- Filesystem walking and asset bundling need documented workarounds (caller-side
  filtering and source-literal/sidecar assets).
- The remaining GAP observations are genuine platform/library limits: on POSIX
  `DirEntry.hidden` is `false` for dotfiles, `Fs.list` has no built-in
  hidden/exclude predicate, a mode-000 file read was not EACCES-observable as
  root, and there is no first-class compile-time asset-embedding API.
- Windows was unverified during this Linux-only spike; current first-release
  Windows status is recorded in
  [`../verification/windows.md`](../verification/windows.md) (RM-18 now covers
  permanent Windows CI/MSI only).

Meaning for downstream tracks:

- **RM-4 (shared CLI contract):** proceed. `std.cli`, UTF-8 stdio, JSON, TOML,
  YAML, parsing/formatting/editing, diagnostics, exit-code mapping, and
  filesystem discovery primitives are proven. Implement hidden/exclusion
  filtering in the caller using dot-prefix checks and `std.path.is_under_in`.
  YAML is now available via `pkg/yaml` (pinned in `blood/package.lock`) and
  probed; TOML/JSON remain the coverage for current product config shapes and
  YAML follows the same duplicate-key policy observations (last-wins by default,
  strict duplicate rejection via `Options.allow_duplicate_keys = false`).
- **RM-5 (native test-runner vertical slice):** proceed. Process spawn,
  argv/env/cwd, separate and merged stdout/stderr capture, streaming,
  timeout (`IoError` with `IoKind.TimedOut`), SIGTERM/SIGKILL behavior, and
  process-tree cleanup via `IoChild.abort` with `SpawnOptions.piped()`
  (`own_group = true`) passed. Use that abort path for tree cleanup because
  `std.sys.Process.kill` accepts only a single PID. Temp directories, atomic
  writes, and error-kind mapping passed. Plan for generated Blood source
  constants or sidecar files resolved relative to the executable instead of a
  first-class asset-embedding API.
- **RM-6 (lossless GDScript parser):** proceed. Pure-Blood data, filesystem,
  path, CLI, and diagnostic primitives are sufficient for the parser slice; no
  watch, YAML, or asset dependency is required.
- **Watch (RM-11, delivered):** `pkg/watch` (pinned in `blood/package.lock`)
  was granted with `ffi: Ffi {}` in `blood/packages/gdtools/package.blood`.
  Bounded Linux probes passed for recursive
  create/modify/delete/rename events, coalescing/debounce, ignored paths, and
  clean shutdown with verified TempDir cleanup. Revalidate on Windows in RM-18;
  Linux evidence does not imply Windows behavior.

## Capability matrix

Ratings are exactly one of `Pass`, `Pass with workaround`, `Blocked`, or
`Unverified`. Evidence commands are reproducible from the repository root unless
noted otherwise.

| Capability area | Rating | Evidence | Workarounds / design implications |
| --- | --- | --- | --- |
| Process control | **Pass** | Phase 2 command: `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs`. `process` suite: **20 PASS, 0 GAP** (argv/env/cwd spawn, invalid spawn errors, separate stdout/stderr, merge, exit 0/7, streaming, timeout, SIGTERM, SIGKILL escalation, process-tree cleanup). Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-2.md`. | `std.sys.Process.kill` targets one PID only; use `IoChild.abort` with `SpawnOptions.piped()` (`own_group = true`) to reap grandchildren/groups. Terminating only the leader leaves grandchildren alive. Timeout is reported as `IoError` with `IoKind.TimedOut`. |
| Filesystem and paths | **Pass with workaround** | Same Phase 2 command. `fs` suite: **25 PASS, 3 GAP** (recursive `Fs.list` walk, caller-side hidden/exclusion filtering, spaces/Unicode paths, symlinks incl. dangling/loop, `std.path` normalize/join/relative/parent/resolve, error kinds, atomic replace, `AtomicFile` temp lifecycle, directory mode, `TempDir` cleanup). Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-2.md`. | GAPs: POSIX `DirEntry.hidden` is `false` for dotfiles; `Fs.list` has no built-in hidden/exclude predicate; a mode-000 read was not EACCES-observable as root. Workaround: caller-side dot-prefix filtering plus `std.path.is_under_in` exclusion checks. |
| JSON | **Pass** | Phase 3 command: `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets`. `data` JSON observations PASS for parse, typed decode/encode round-trip, encode/parse round-trip, invalid-input diagnostics, empty/partial objects. Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-3.md`. | Duplicate keys are accepted with last-wins behavior (`{"a":1,"a":2}` yields `a=2`); record/maintain parity policy explicitly. |
| TOML | **Pass** | Same Phase 3 command. `data` TOML observations PASS for `gd-tools.toml` tables/arrays/comments (including reserved `[gd-tools]`), format comment/semantic/idempotence preservation, `set_value`/`set_string_with` Unicode editing, empty/partial documents, and invalid-input diagnostics. Dependency `toml` is pinned offline in `blood/package.lock`. Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-3.md`. | `pkg/toml` is suitable for config parsing/editing; preserve comments and verify idempotence in product code. |
| YAML | **Pass** | Phase R1 command: `(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml`. `data` suite: **21 PASS, 0 GAP, 0 FAIL**; YAML observations: **5 PASS, 0 GAP** (map/sequence/Unicode parse, parse/emit round-trip stable with emitted-length=124 and unicode preserved, empty/partial documents, five invalid-input diagnostics with kind/line/col/offset/msg, duplicate-key default last-wins plus strict `DuplicateKey` option). Dependency `yaml` is pinned in `blood/package.lock`. Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R1.md`. | Use `yaml.parse`/`yaml.emit` and `yaml.Doc` accessors. Default `allow_duplicate_keys=true` accepts last-wins; set `Options.allow_duplicate_keys=false` for strict duplicate rejection. Revalidate YAML on Windows/other targets in RM-18 if product code uses it there. |
| CLI and stdio | **Pass** | Same Phase 3 command. `cli` suite: **21 PASS, 0 GAP** — manual and derived specs, subcommands/options/positionals, help to stdout/exit 0, usage errors to stderr/exit 2, UTF-8 argv/stdout/stderr, `parse_versioned`, and entrypoint exit behavior. Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-3.md`. | Use `std.cli` derived/manual specs and `cli.report`; follow observed stdout/stderr exit contracts. |
| Embedded assets | **Pass with workaround** | Same Phase 3 command. `assets` suite: **1 PASS, 1 GAP** — a source-literal string constant embedded in the standalone binary runs from a clean temporary cwd; no first-class compile-time asset embedding API exists in public docs/signatures. Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-3.md`. | Workaround: generate Blood source string/byte constants at build time, or ship sidecar files resolved relative to the executable. Design implication: addon/template distribution needs codegen or an install-layout strategy. |
| Diagnostics and exit mapping | **Pass** | Same Phase 3 command. `cli` observations PASS for explicit error categories (`usage`/`config` → exit 2, `runtime` → exit 1), TOML parse failure → config exit 2, no globals/exceptions, and main entrypoint no-args/unknown-mode exit 2. Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-3.md`. | Map usage/config failures to 2 and runtime failures to 1 in product CLI; centralize error rendering. |
| Watch | **Pass** | Phase R1 command above. `watch` suite: **4 PASS, 0 GAP, 0 FAIL** — recursive create/modify/delete/rename events (create=true modify=true delete=true rename=true count=4), debounce/coalescing (coalesce_ms=60 writes=5 events=1 update=true window_ms=350), ignored-path handling (ignored_written=true filtered=true real_create=true watch_count=4), clean shutdown (watch_closed=true temp_closed=true temp_gone_after_close=true in_process_watch=true no_child_processes_spawned=true). Dependency `watch` (with transitive `walk`) is pinned in `blood/package.lock`, workspace grant `Grant { via: ["watch", "walk"], caps: [.Env, .Fs], allow_ffi: true }` is in `blood/workspace.blood`, and `runtimeprobes/package.blood` declares `ffi: Ffi {}`. `in_process_watch=true` records that `pkg/watch` operates in-process; `no_child_processes_spawned=true` records that the watch probe spawns no child processes. Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R2.md` (current output) and `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R1.md` (probe implementation). |
| Build time and binary size | **Pass** | Phase 4 measurement commands in "Measurements" below; cold/warm `blood check`/`blood test`/`blood build` timings and `stat` sizes recorded. Phase R1 current binary sizes: `runtimeprobes` 2,558,336 bytes; `gdtools` 121,400 bytes. Phase R1 `blood test`: `ok listed=0 picked=20 executed=3 passed=20 failed=0 skipped=0 refused=0 cached=17`. Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R1.md` and `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-4.md`. | Observations are informational, not pass/fail thresholds; cold builds rebuild `blood/.blood` and can take tens of seconds on the constrained 4-core machine. Prefer scoped `blood check`/`blood test` while developing. |
| Windows | **Pass** | Historical 2026-12-23 Linux-only spike: no Windows execution occurred; evidence was Linux-only on Blood `0.0.19` with Clang/LLD 18.1.8 (this report and `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R1.md`). Current first-release status: native Windows x86_64 release validation on `MSI` with pinned Blood `0.0.23` and `doctor 8/8 checks passed`, recorded in [`../verification/windows.md`](../verification/windows.md). | RM-18 now covers permanent Windows CI/MSI only; retain `runtimeprobes` for future Windows revalidation; do not infer Windows behavior from the historical Linux-only spike. |

## Phase R1 YAML and watch probe results

The `runtimeprobes data` and `runtimeprobes watch` suites now execute real
`pkg/yaml` and `pkg/watch` probes. Suites print `PASS`, expected `GAP`, or
assertion `FAIL` observations; expected GAPs do not count as failures, and any
suite with assertion `FAIL` observations exits nonzero. All suites exited `0`
in Phase R1 verification.

YAML dependency and observations (exact command:
`cd blood && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes data`):

```text
data: PASS yaml parse map, sequence, and unicode values: root=true name=gdtools/expected bool/u64/float/seq/unicode checked
data: PASS yaml parse/emit round-trip is stable and preserves semantics: emitted-length=124 reparsed=true unicode=true
data: PASS yaml empty and partial documents: empty=true partial=true
data: PASS yaml invalid input rejected with diagnostics: unclosed-flow(kind=UnexpectedEof line=2 col=1 offset=20 msg='unterminated flow collection') unterminated-string(kind=UnexpectedEof line=2 col=1 offset=20 msg='unterminated quoted scalar') tab-indent(kind=InvalidTab line=2 col=1 offset=3 msg='tab character cannot be used for indentation') invalid-escape(kind=InvalidEscape line=1 col=12 offset=11 msg='unknown escape sequence in double-quoted scalar') multiple-documents(kind=MultipleDocuments line=2 col=1 offset=5 msg='multiple YAML documents in single-document parse')
data: PASS yaml duplicate keys observed policy and strict option: default=accepted last-wins a=2 strict=kind=DuplicateKey line=2 col=1 offset=5 msg='duplicate mapping key'
```

Watch dependency and observations (exact command:
`cd blood && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes watch`):

```text
watch: PASS recursive create/modify/delete/rename events: create=true modify=true delete=true rename=true count=4 root=/tmp/.runtimeprobes-watch.blood-tmp-798421-10571569280116804397/root
watch: PASS debounce and coalescing observations: coalesce_ms=60 writes=5 events=1 update=true window_ms=350
watch: PASS ignored path handling: ignored_written=true filtered=true real_create=true watch_count=4
watch: PASS clean shutdown: watch_closed=true temp_closed=true temp_gone_after_close=true in_process_watch=true no_child_processes_spawned=true temp_dir=/tmp/.runtimeprobes-watch.blood-tmp-798421-10571569280116804397
```

The temp-directory path in the captured watch lines is ephemeral per run; the
observations to reproduce are the boolean fields, event count (`events=1` for
five writes inside the 60 ms coalesce window and 350 ms bounded drain), and
`temp_gone_after_close=true` clean-shutdown checks. `in_process_watch=true`
and `no_child_processes_spawned=true` are statements about the watch runtime
(`pkg/watch` is in-process) and probe implementation (the watch probe spawns no
child processes).

## Measurements (informational, not thresholds)

Measured on the constrained Linux development machine (4 cores, ~5.9 GB RAM,
Blood `0.0.19`, Clang 18.1.8). Cold means `blood/.blood` was removed immediately
before the command; warm was run immediately after the cold run. Timing used
bash `TIMEFORMAT='elapsed_seconds=%3R'` and `time`; sizes used `stat -c '%s'`.

| Operation | Cold | Warm | Cold output/summary | Size |
| --- | ---: | ---: | --- | ---: |
| `blood check` | 4.682 s | 0.012 s | `ok: check` | — |
| `blood test` | 13.298 s | 3.431 s | Phase 4: cold `ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0`; warm summary reported `passed=16 failed=0 skipped=0 refused=0 cached=14`. Phase R1: `ok listed=0 picked=20 executed=3 passed=20 failed=0 skipped=0 refused=0 cached=17` | — |
| `blood build runtimeprobes.main -o .blood/bin/runtimeprobes` | 54.257 s | 0.020 s | `ok: built runtimeprobes.main -> .blood/bin/runtimeprobes` | Phase R1: 2,558,336 bytes (Phase 4: 2,003,296 bytes) |
| `blood build gdtools.main -o .blood/bin/gdtools` | 1.190 s | 0.012 s | `ok: built gdtools.main -> .blood/bin/gdtools` | 121,400 bytes |

Phase R1 watch measurements: `coalesce_ms=60`, `writes=5`, `events=1`,
`window_ms=350`; recursive scenario `count=4`; 4 `watch` observations passed
with 0 GAP and 0 FAIL. Phase R1 YAML observation: emitted-length=124, stable
parse/emit/parse round-trip, five invalid-input diagnostics with kind/line/col/
offset/msg. Phase R1 binary sizes were measured with
`stat -c '%n %s' .blood/bin/runtimeprobes .blood/bin/gdtools` from `blood/`.

Exact measurement commands as run inside `blood/`:

```bash
rm -rf .blood && echo cold_check && TIMEFORMAT='elapsed_seconds=%3R' && time blood check && echo warm_check && time blood check
rm -rf .blood && echo cold_test && TIMEFORMAT='elapsed_seconds=%3R' && time blood test && echo warm_test && time blood test
rm -rf .blood && echo cold_build_runtimeprobes && TIMEFORMAT='elapsed_seconds=%3R' && time blood build runtimeprobes.main -o .blood/bin/runtimeprobes && stat -c 'runtimeprobes_size_bytes=%s' .blood/bin/runtimeprobes && echo warm_build_runtimeprobes && time blood build runtimeprobes.main -o .blood/bin/runtimeprobes && stat -c 'runtimeprobes_size_bytes=%s' .blood/bin/runtimeprobes
rm -rf .blood && echo cold_build_gdtools && TIMEFORMAT='elapsed_seconds=%3R' && time blood build gdtools.main -o .blood/bin/gdtools && stat -c 'gdtools_size_bytes=%s' .blood/bin/gdtools && echo warm_build_gdtools && time blood build gdtools.main -o .blood/bin/gdtools && stat -c 'gdtools_size_bytes=%s' .blood/bin/gdtools
```

## Verification and evidence

Exact Phase R1 verification command (from repository root):

```bash
(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml
```

- Phase 1 scaffold/self-child evidence:
  `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-1.md`
- Phase 2 process/filesystem evidence:
  `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-2.md`
- Phase 3 data/CLI/assets/diagnostics evidence:
  `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-3.md`
- Phase 4 baseline watch/measurement evidence (superseded for YAML/watch status and Blood-version wording by Phase R1):
  `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-4.md`
- Phase R1 review-fix evidence (YAML/watch probes, harness failure separation,
  dotfile fixture gating, and round 1 verification):
  `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R1.md`
- Phase R2 review-fix evidence (watch in-process/no-child-process invariant,
  aligned test summary, shared `probe_exit_code` helper and test, and current
  verification):
  `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-R2.md`

This report documents the capability spike's own scope: no product CLI/command
behavior was added there, `gdtools --smoke` still prints
`gdtools-dev-smoke-ok`, and `gd-tools/` remains unchanged relative to `main`.
Later tracks — including native lifecycle, version, and doctor — wired all six
native comparators plus `addon-assets --check` into the Linux `contract` job in
`.github/workflows/ci.yml`, keeping the `linux` job Python-free. Remote `origin`
exists and live CI/PR execution is exercised through the remote; local Linux
verification is the authoritative evidence recorded here, no specific live
GitHub Actions run status is asserted, and the spike's Windows status is
superseded by native Windows validation in
[`../verification/windows.md`](../verification/windows.md) (RM-18 covers
permanent Windows CI/MSI only).
