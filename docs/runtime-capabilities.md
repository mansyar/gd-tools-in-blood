# Blood 0.0.19 Runtime Capabilities — gd-tools Spike Report

- **Track:** `20261223-platform-runtime-capability-spike` (roadmap RM-2)
- **Date:** 2026-12-23
- **Platform:** Linux x86-64 (Ubuntu, Clang/LLD 18.1.8, Blood 0.0.19 pre-alpha)
- **Scope:** Linux-only, dev-only evidence; no product command behavior was added
  in this track.

## Summary and gate

**Overall gate: `GO with workarounds`.**

Policy: block a downstream track only for a critical workflow capability that is
`Blocked` with no workaround. No capability is rated `Blocked`:

- Process, filesystem/path, JSON, TOML, CLI/stdio, diagnostics/exit mapping, and
  build characteristics passed on Linux.
- Filesystem walking and asset bundling need documented workarounds (caller-side
  filtering and source-literal/sidecar assets).
- Watch and YAML are `Unverified` because the local offline Blood package
  mirror lacks their package blobs; the API signatures exist, but the probes
  could not be executed without a network fetch. Populating the offline mirror
  or allowing a fetch is a clear, non-design-changing workaround.
- Windows is `Unverified` and deferred to RM-18; no Windows claims are made.

Meaning for downstream tracks:

- **RM-4 (shared CLI contract):** proceed. `std.cli`, UTF-8 stdio, JSON, TOML
  parsing/formatting/editing, diagnostics, exit-code mapping, and filesystem
  discovery primitives are proven. Implement hidden/exclusion filtering in the
  caller using dot-prefix checks and `std.path.is_under_in`. Do not depend on
  YAML until its package is available and probed; the product config requirement
  is covered by TOML/JSON.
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
- **Watch (future RM-11):** revalidate first by populating the offline mirror
  or allowing a package fetch, adding `Dep { name: "watch", source: .Blood }`,
  and running recursive create/modify/delete/rename, debounce/coalescing,
  ignored-path, and clean-shutdown probes. Until then, watch behavior is
  `Unverified`.

## Capability matrix

Ratings are exactly one of `Pass`, `Pass with workaround`, `Blocked`, or
`Unverified`. Evidence commands are reproducible from the repository root unless
noted otherwise.

| Capability area | Rating | Evidence | Workarounds / design implications |
| --- | --- | --- | --- |
| Process control | **Pass** | Phase 2 command: `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes process && .blood/bin/runtimeprobes fs`. `process` suite: **20 PASS, 0 GAP** (argv/env/cwd spawn, invalid spawn errors, separate stdout/stderr, merge, exit 0/7, streaming, timeout, SIGTERM, SIGKILL escalation, process-tree cleanup). Evidence: `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-2.md`. | `std.sys.Process.kill` targets one PID only; use `IoChild.abort` with `SpawnOptions.piped()` (`own_group = true`) to reap grandchildren/groups. Terminating only the leader leaves grandchildren alive. Timeout is reported as `IoError` with `IoKind.TimedOut`. |
| Filesystem and paths | **Pass with workaround** | Same Phase 2 command. `fs` suite: **25 PASS, 3 GAP** (recursive `Fs.list` walk, caller-side hidden/exclusion filtering, spaces/Unicode paths, symlinks incl. dangling/loop, `std.path` normalize/join/relative/parent/resolve, error kinds, atomic replace, `AtomicFile` temp lifecycle, directory mode, `TempDir` cleanup). Evidence: `.../verification/phase-2.md`. | GAPs: POSIX `DirEntry.hidden` is `false` for dotfiles; `Fs.list` has no built-in hidden/exclude predicate; a mode-000 read was not EACCES-observable as root. Workaround: caller-side dot-prefix filtering plus `std.path.is_under_in` exclusion checks. |
| JSON | **Pass** | Phase 3 command: `cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes data && .blood/bin/runtimeprobes cli && .blood/bin/runtimeprobes assets`. `data` JSON observations PASS for parse, typed decode/encode round-trip, encode/parse round-trip, invalid-input diagnostics, empty/partial objects. Evidence: `.../verification/phase-3.md`. | Duplicate keys are accepted with last-wins behavior (`{"a":1,"a":2}` yields `a=2`); record/maintain parity policy explicitly. |
| TOML | **Pass** | Same Phase 3 command. `data` TOML observations PASS for `gd-tools.toml` tables/arrays/comments (including reserved `[gd-tools]`), format comment/semantic/idempotence preservation, `set_value`/`set_string_with` Unicode editing, empty/partial documents, and invalid-input diagnostics. Dependency `toml` is pinned offline in `blood/package.lock`. Evidence: `.../verification/phase-3.md`. | `pkg/toml` is suitable for config parsing/editing; preserve comments and verify idempotence in product code. |
| YAML | **Unverified** | Phase 3 recorded two explicit GAP observations: package availability and parse/round-trip/invalid input. `pkg/yaml` API is declared in bundled `pkg.sig`, but `blood pkg add yaml --offline` failed because the local offline mirror lacks yaml blobs; no network fetch was attempted. Evidence: `.../verification/phase-3.md`. | Workaround: populate the offline mirror or allow a fetch, add `Dep { name: "yaml", source: .Blood }`, then run YAML probes. Design implication: do not make YAML required for critical configuration; TOML/JSON cover current product shapes. |
| CLI and stdio | **Pass** | Same Phase 3 command. `cli` suite: **21 PASS, 0 GAP** — manual and derived specs, subcommands/options/positionals, help to stdout/exit 0, usage errors to stderr/exit 2, UTF-8 argv/stdout/stderr, `parse_versioned`, and entrypoint exit behavior. Evidence: `.../verification/phase-3.md`. | Use `std.cli` derived/manual specs and `cli.report`; follow observed stdout/stderr exit contracts. |
| Embedded assets | **Pass with workaround** | Same Phase 3 command. `assets` suite: **1 PASS, 1 GAP** — a source-literal string constant embedded in the standalone binary runs from a clean temporary cwd; no first-class compile-time asset embedding API exists in public docs/signatures. Evidence: `.../verification/phase-3.md`. | Workaround: generate Blood source string/byte constants at build time, or ship sidecar files resolved relative to the executable. Design implication: addon/template distribution needs codegen or an install-layout strategy. |
| Diagnostics and exit mapping | **Pass** | Same Phase 3 command. `cli` observations PASS for explicit error categories (`usage`/`config` → exit 2, `runtime` → exit 1), TOML parse failure → config exit 2, no globals/exceptions, and main entrypoint no-args/unknown-mode exit 2. Evidence: `.../verification/phase-3.md`. | Map usage/config failures to 2 and runtime failures to 1 in product CLI; centralize error rendering. |
| Watch | **Unverified** | Phase 4 command: `cd blood && ... && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes watch ...`. Watch suite: **0 PASS, 5 GAP** (availability, recursive events, debounce/coalescing, ignored paths, clean shutdown). Evidence: `.../verification/phase-4.md`. | `pkg/watch` API is declared in bundled `pkg.sig` (`watch.Watch.open/attach/next_batch/close`, `watch.Config.ignore/coalesce_ms/gitignore`, `watch.Coalescer`), but the local offline mirror lacks watch blobs; `blood pkg add watch --offline` failed and no network fetch was attempted. Workaround: populate mirror or allow fetch, add the dependency, then run the probe suite. Do not build watch product behavior until revalidated. |
| Build time and binary size | **Pass** | Phase 4 measurement commands in "Measurements" below; cold/warm `blood check`/`blood test`/`blood build` timings and `stat` sizes recorded. Binary sizes: `runtimeprobes` 2,003,296 bytes; `gdtools` 121,400 bytes. Evidence: `.../verification/phase-4.md`. | Observations are informational, not pass/fail thresholds; cold builds rebuild `blood/.blood` and can take tens of seconds on the constrained 4-core machine. Prefer scoped `blood check`/`blood test` while developing. |
| Windows | **Unverified** | No Windows execution occurred; all evidence is Linux-only on Blood 0.0.19 with Clang/LLD 18.1.8. There is no git remote, so live GitHub Actions CI has not run; `.github/workflows/ci.yml` was not changed by this track. Evidence: this report and `.../verification/phase-4.md`. | Windows is `Unverified` on Blood 0.0.25/0.0.19 and deferred to RM-18 until a Blood Windows release archive exists. Retain `runtimeprobes` for future Windows revalidation; do not infer Windows behavior from Linux probes. |

## Phase 4 watch probe result

The `runtimeprobes watch` suite completed and exited `0` while recording all
required watch scenarios as explicit GAP observations (exit nonzero only on a
harness crash). No watch dependency was added to `package.blood` or
`blood/package.lock`.

```text
watch: GAP watch package availability: pkg/watch public API (watch.Watch.open/attach/next_batch/close, Config.ignore/coalesce_ms) is declared in bundled pkg.sig, but the local offline mirror lacks watch blobs and blood pkg add watch --offline failed with unable-to-read-sha1-file errors; dependency not added and no network fetch attempted
watch: GAP recursive create/modify/delete/rename events: not executed because the watch dependency is unavailable offline; workaround: populate the offline mirror or allow a fetch, add Dep { name: "watch", source: .Blood }, then probe recursive create/modify/delete/rename events; design implication: gd-tools watch mode cannot be built or validated offline yet
watch: GAP debounce and coalescing observations: not executed because the watch dependency is unavailable offline; bundled API exposes watch.Config.coalesce_ms and watch.Coalescer, but batching/storm behavior is unverified; workaround: add the dependency once available and measure events within a bounded debounce window
watch: GAP ignored path handling: not executed because the watch dependency is unavailable offline; bundled API exposes watch.Config.ignore and watch.Config.gitignore, but matching semantics are unverified; workaround: add the dependency once available and assert ignored paths emit no events
watch: GAP clean shutdown: not executed because the watch dependency is unavailable offline; watch.Watch is linear and exposes close(move w), but open/close lifecycle and pending-event cleanup are unverified; workaround: add the dependency once available and assert close returns cleanly with no pending events or leftover work
```

## Measurements (informational, not thresholds)

Measured on the constrained Linux development machine (4 cores, ~5.9 GB RAM,
Blood 0.0.19, Clang 18.1.8). Cold means `blood/.blood` was removed immediately
before the command; warm was run immediately after the cold run. Timing used
bash `TIMEFORMAT='elapsed_seconds=%3R'` and `time`; sizes used `stat -c '%s'`.

| Operation | Cold | Warm | Cold output/summary | Size |
| --- | ---: | ---: | --- | ---: |
| `blood check` | 4.682 s | 0.012 s | `ok: check` | — |
| `blood test` | 13.298 s | 3.431 s | cold: `ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0`; warm: `executed=2 ... cached=14` | — |
| `blood build runtimeprobes.main -o .blood/bin/runtimeprobes` | 54.257 s | 0.020 s | `ok: built runtimeprobes.main -> .blood/bin/runtimeprobes` | 2,003,296 bytes |
| `blood build gdtools.main -o .blood/bin/gdtools` | 1.190 s | 0.012 s | `ok: built gdtools.main -> .blood/bin/gdtools` | 121,400 bytes |

Exact measurement commands as run inside `blood/`:

```bash
rm -rf .blood && echo cold_check && TIMEFORMAT='elapsed_seconds=%3R' && time blood check && echo warm_check && time blood check
rm -rf .blood && echo cold_test && TIMEFORMAT='elapsed_seconds=%3R' && time blood test && echo warm_test && time blood test
rm -rf .blood && echo cold_build_runtimeprobes && TIMEFORMAT='elapsed_seconds=%3R' && time blood build runtimeprobes.main -o .blood/bin/runtimeprobes && stat -c 'runtimeprobes_size_bytes=%s' .blood/bin/runtimeprobes && echo warm_build_runtimeprobes && time blood build runtimeprobes.main -o .blood/bin/runtimeprobes && stat -c 'runtimeprobes_size_bytes=%s' .blood/bin/runtimeprobes
rm -rf .blood && echo cold_build_gdtools && TIMEFORMAT='elapsed_seconds=%3R' && time blood build gdtools.main -o .blood/bin/gdtools && stat -c 'gdtools_size_bytes=%s' .blood/bin/gdtools && echo warm_build_gdtools && time blood build gdtools.main -o .blood/bin/gdtools && stat -c 'gdtools_size_bytes=%s' .blood/bin/gdtools
```

## Verification and evidence

Exact Phase 4 verification command (from repository root):

```bash
(cd blood && blood check && blood lint && blood test && blood build runtimeprobes.main -o .blood/bin/runtimeprobes && .blood/bin/runtimeprobes watch && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && git diff --exit-code main -- gd-tools .github/workflows/ci.yml
```

- Phase 1 scaffold/self-child evidence:
  `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-1.md`
- Phase 2 process/filesystem evidence:
  `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-2.md`
- Phase 3 data/CLI/assets/diagnostics evidence:
  `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-3.md`
- Phase 4 watch probe, measurements, and final verification evidence:
  `conductor/tracks/20261223-platform-runtime-capability-spike/verification/phase-4.md`

No product CLI/command behavior was added, `gdtools --smoke` still prints
`gdtools-dev-smoke-ok`, and `gd-tools/` plus `.github/workflows/ci.yml` remain
unchanged relative to `main`. Live GitHub Actions CI has not run because the
repository has no git remote; local Linux verification is the current evidence.
