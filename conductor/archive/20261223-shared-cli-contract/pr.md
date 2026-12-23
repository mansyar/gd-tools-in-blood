## Summary

Implements the shared native `gdtools` CLI contract: project-root resolution, pure-Blood `gd-tools.toml` loading/validation/serialization, `.gd` discovery and exclusions, JSON envelope v1 with error/exit mapping, root CLI framing, and the `config show|validate|schema` commands, plus a hidden `--smoke` path. Extends the pinned `compat/` oracle with 478 deterministic goldens, 98 CLI contract vectors, and `compare-native --binary`, and documents the contract and intentional divergences.

## Track

- **ID:** `20261223-shared-cli-contract`
- **Type:** `feature`
- **Spec:** [`conductor/archive/20261223-shared-cli-contract/spec.md`](conductor/archive/20261223-shared-cli-contract/spec.md)
- **Plan:** [`conductor/archive/20261223-shared-cli-contract/plan.md`](conductor/archive/20261223-shared-cli-contract/plan.md)
- **Review:** [`conductor/archive/20261223-shared-cli-contract/review.md`](conductor/archive/20261223-shared-cli-contract/review.md)

## What happened

| Phase | Goal | Result | Checkpoint | Notes |
| --- | --- | --- | --- | --- |
| 1: Contract Oracle Baselines and Native Compare Command | Extend `compat/` with deterministic full-matrix contract goldens and dev-only `compare-native --binary` | verified | `c94191e` | 478 goldens; 56 initial CLI vectors; existing 476 goldens unchanged |
| 2: Native Config Model, Project Root, and Config Command Handlers | Pure-Blood config model/defaults/validation, project root, serializers, path warnings, and config handlers | verified | `3846a4d` | `pkg/toml` already locked; no `main.blood` wiring yet |
| 3: Native File Discovery and Exclusions | Pure-Blood `.gd` discovery and hybrid exclusion matching source/oracle | verified | `bb404a7` | Accepted sorted `std.sys.Fs.list` traversal-order divergence documented (RM-21) |
| 4: Native CLI Framing, JSON Envelope, Exit Mapping, and Command Integration | Envelope v1, error/exit mapping, global flags, root parse errors, config dispatch, hidden `--smoke` | verified | `1f78baf` | `compare_native.py` resolves relative `--binary` paths; 56/56 CLI vectors matched |
| 5: Contract Documentation, Divergence Notes, and Scope Audit | Document contract/divergences, update READMEs, final audit | verified | `0f64d5c` | Pure-Blood/minimal capabilities and protected-path boundaries audited |
| R1: Review Fixes | Resolve findings F1–F6 and F8–F10; record F7 ordering contract | verified | `ff0ea36` | 98 CLI vectors, 32 config cases, 6 project-root cases; F5/F6/F7 tracked as debt |

## Requirements

- [x] `FR-1` — Project-root resolution matches oracle including symlink-following checks (tests: `blood/packages/gdtools/project_root.blood`, contract project-root cases)
- [x] `FR-2` — Config model/defaults/validation/coercions/path warnings match source (partial: non-printable Unicode repr parity deferred as RM-19)
- [x] `FR-3` — Advisory path warnings and validate exit semantics match oracle
- [x] `FR-4` — `config show` human/TOML/JSON bytes and conflict handling match
- [x] `FR-5` — Deterministic schema bytes and `--output/-o` behavior match
- [x] `FR-6` — Discovery/exclusions match all 20 oracle cases (partial: raw OS traversal order divergence deferred as RM-21)
- [x] `FR-7` — JSON envelope v1 bytes, errors, exit mapping, and stderr routing match
- [x] `FR-8` — Root CLI framing, config dispatch, and hidden `--smoke` work (partial: after-`--` option-like group reparse deferred as RM-20)
- [x] `FR-9` — Contract goldens generate repeat-clean, verify offline, and native compare runs 98 vectors with zero mismatches
- [x] `FR-10` — Contract/divergence docs and READMEs updated; boundaries preserved
- [x] `NFR-1` — Product remains pure Blood; no Python/subprocess/network/telemetry
- [x] `NFR-2` — Minimal `Env`/`Stdio`/`Fs` capabilities; no product capability/FFI expansion
- [x] `NFR-3` — Deterministic committed offline-verifiable goldens
- [x] `NFR-4` — Portable path primitives; Windows validation deferred to RM-18
- [x] `NFR-5` — Scoped Blood checks pass; existing no-Python `linux` CI job unchanged
- [x] `NFR-6` — `gd-tools/`, `gdscript/`, `gdtoolkit/`, CI workflow untouched
- [x] `AC-1` — Explicit/upward/invalid/symlinked project-root paths match 6 oracle cases
- [x] `AC-2` — Config defaults/validation/coercion/warning matrix matches 32 oracle cases (partial: RM-19)
- [x] `AC-3` — Config show/validate/schema JSON/TOML/schema bytes, payloads, file effects, exits match
- [x] `AC-4` — Discovery matrix matches 20 oracle cases (partial: RM-21)
- [x] `AC-5` — Envelope bytes/key order/errors/exit/stderr/default routing match 98 CLI vectors
- [x] `AC-6` — Root flags/help/conflicts/dispatch/smoke pass (partial: RM-20)
- [x] `AC-7` — Generate repeat-clean, verify 478/0 mismatches, compat 68 tests OK, native compare 98/0 mismatches
- [x] `AC-8` — Blood check/lint/test/build/smoke, YAML/hygiene/boundary checks pass; docs updated

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| unit | `cd blood && blood test` | pass (73 passed, 0 failed) | `conductor/archive/20261223-shared-cli-contract/verification/phase-R1.md` |
| lint | `cd blood && blood lint` | pass (advice-only) | `conductor/archive/20261223-shared-cli-contract/verification/phase-R1.md` |
| typecheck | `cd blood && blood check` | pass | `conductor/archive/20261223-shared-cli-contract/verification/phase-R1.md` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass (`gdtools-dev-smoke-ok`) | `conductor/archive/20261223-shared-cli-contract/verification/phase-R1.md` |
| contract | `compat/.venv/bin/python -m gdtools_oracle generate && verify && compare-native --binary blood/.blood/bin/gdtools` | pass (478 goldens, 98 vectors, 0 mismatches) | `conductor/archive/20261223-shared-cli-contract/verification/phase-R1.md` |
| integration | YAML parse, `git diff --check`, protected-path boundary diff | pass | `conductor/archive/20261223-shared-cli-contract/verification/integrated.md` |

## Review

- **Verdict:** `PASS WITH FINDINGS`
- **Rounds:** 2
- **Fixed:** 8 findings (F1–F4, F7 re-scoped, F8–F10)
- **Accepted/deferred:** 3 Medium residuals (F5 → RM-19, F6 → RM-20, F7 → RM-21; see `review.md`)

## Deviations and risks

- Production discovery uses name-sorted `std.sys.Fs.list`, while Python preserves raw `os.walk` order; three raw-order discovery goldens use injected listing order and the divergence is documented (Medium debt/RM-21).
- `compat/src/gdtools_oracle/compare_native.py` resolves a relative `--binary` path before changing into per-vector temp directories.
- Human help/table output is meaning-equivalent rather than byte-exact where oracle vectors mark only exit/output-file behavior.
- Intentional divergences: no network update/addon checks, deferred `version`/`doctor` surface, hidden `--smoke`, Linux-first validation (RM-18).
- Residual parity gaps: non-printable Unicode Python repr (RM-19) and Click group-reparse after `--` option-like tokens (RM-20).

## Follow-ups

- RM-19 — Escape non-printable Unicode in Python-style repr parity (Medium; deferred F5)
- RM-20 — Match Click group reparse semantics for `--` followed by option-like tokens (Medium; deferred F6)
- RM-21 — Decide raw directory traversal order support for discovery (Medium; accepted divergence F7)

## Rollback

```bash
# Revert the completed track diff against main (no PR/merge; no remote configured)
git revert --no-edit 80fa19ffe41407c4152c69f9259e32cd7fd87795..HEAD
```

No data migration or feature flag is involved; revert restores the foundation smoke binary and prior `compat/` harness. The contract goldens under `compat/goldens/contract/` and docs would revert with the track.
