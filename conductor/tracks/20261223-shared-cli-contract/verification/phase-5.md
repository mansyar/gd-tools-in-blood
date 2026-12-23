# Phase 5 Verification — Contract Documentation, Divergence Notes, and Scope Audit

- **Track:** `20261223-shared-cli-contract`
- **Phase:** 5 (P5.T1, P5.T2)
- **Branch:** `feat/20261223-shared-cli-contract`
- **Phase base:** `48cc3edd6afabbfb8a89f7c44f2c0f7d0d496c28`
- **Phase head (docs commit):** `f7fd24c678906ffa0cfa5c789d30dcadee08fbd1`
- **Result:** PASS (verification command exited 0)
- **Committed files:** `docs/cli-contract.md`, `blood/README.md`, `compat/README.md`
- **Uncommitted evidence:** this file (left for the primary agent to commit)

## Verification command

```bash
cd /root/projects/gd-tools-in-blood && (cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml
```

Overall exit code: **0**

| Check | Exit | Summary |
| --- | --- | --- |
| `blood check` | 0 | `ok: check` |
| `blood lint` | 0 | Advice-only style findings; no errors. |
| `blood test` | 0 | `ok listed=0 picked=60 executed=29 passed=60 failed=0 skipped=0 refused=0 cached=31` |
| `blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| `.blood/bin/gdtools --smoke` | 0 | `gdtools-dev-smoke-ok` |
| `gdtools_oracle verify` | 0 | `{"checked": 478, "command": "verify", "mismatches": [], "status": "ok"}` |
| `unittest discover -s compat/tests` | 0 | `Ran 68 tests` — `OK` |
| `compare-native --binary blood/.blood/bin/gdtools` | 0 | `{"binary": "blood/.blood/bin/gdtools", "checked": 56, "command": "compare-native", "mismatches": [], "status": "ok"}` |
| Python YAML parse of `.github/workflows/ci.yml` | 0 | Workflow YAML parses. |
| `git diff --check` | 0 | No whitespace errors. |
| `git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml` | 0 | Boundary paths unchanged vs `main`. |

## Requirements mapping

| Requirement | Evidence |
| --- | --- |
| FR-10 | `docs/cli-contract.md` documents command surface, options/conflicts, exit codes, project-root resolution, config model/coercions/validation, JSON envelope v1 and payloads, schema output, discovery/exclusion contract, hidden `--smoke`, divergences/limits, and dev/verification workflow. `blood/README.md` and `compat/README.md` updated to match implemented native config/CLI and current oracle workflow. |
| NFR-5 | Audit verifies native parity: Blood check/lint/test/build/smoke pass; oracle `verify` is 478/0; compat unit tests 68 OK; `compare-native` is 56/0 (all exact JSON/TOML/envelope/error/schema surfaces). |
| NFR-6 | Audit verifies boundaries: `gd-tools/`, `blood/packages/gdscript`, `blood/packages/gdtoolkit`, and `.github/workflows/ci.yml` are unchanged vs `main`; `gdtools` uses only `gdscript`, `gdtoolkit`, and locked pure-Blood `toml`; no Python/subprocess/network/FFI in product code; `compat/` remains Python dev/CI-only. |
| AC-8 | Phase 5 deliverable complete: authoritative contract doc plus updated workspace docs, full verification command exits 0, audit findings recorded. |

## Scope and parity audit findings

- **Committed file scope:** only `docs/cli-contract.md`, `blood/README.md`, and
  `compat/README.md` were changed in commit
  `f7fd24c678906ffa0cfa5c789d30dcadee08fbd1` (3 files, 428 insertions, 40
  deletions); no Blood code/tests, compat code/goldens, CI workflow, or
  `gd-tools/` files were edited.
- **Unchanged `gd-tools/`:** `git diff --exit-code main -- gd-tools` exits 0.
- **Unchanged `gdscript` / `gdtoolkit` packages:** both are unchanged vs `main`;
  manifests declare no extra deps/capabilities beyond `gdtoolkit → gdscript`.
- **Unchanged `linux` CI job:** `.github/workflows/ci.yml` is unchanged vs
  `main`; `linux` job remains Python-free (check, test, build, smoke) and the
  existing `contract` job runs manifest check, oracle verify, and oracle tests.
- **Package/capability boundaries:** `gdtools/package.blood` depends on
  `gdscript`, `gdtoolkit`, and `toml` (source `.Blood`); no `runtimeprobes`
  dependency. Product entry point `gdtools.main` uses only `std.sys.Env`,
  `std.sys.Stdio`, and `std.sys.Fs`.
- **No forbidden mechanisms:** grep of `blood/packages/gdtools` for
  Python/subprocess/process/network/socket/HTTP/FFI mechanisms found only
  comments/strings referencing Python-style JSON/error parity and `.gd`
  suffixes — no Python invocation, subprocess, network, or FFI usage.
- **Notice/licensing boundary:** `compat/NOTICE` remains the dev-only
  attribution notice; no notice or license files changed in this phase.
- **Docs accuracy:** docs were checked against implemented native behavior and
  oracle baseline data (`schema.json` 8621 bytes, 56 CLI vectors, 23 config,
  4 project-root, 20 discovery cases), including the documented sorted-order
  discovery divergence.

## Deviations

None.

## Notes

- Branch remained on `feat/20261223-shared-cli-contract`; no push/reset/switch/
  merge/tag operations were performed.
- Evidence file intentionally left uncommitted for the primary agent.

## Primary verification

- **Guard:** `phase_guard.py --track 20261223-shared-cli-contract --phase 5 --reported-commits f7fd24c678906ffa0cfa5c789d30dcadee08fbd1` returned `ok: true` (phase base `48cc3edd6afabbfb8a89f7c44f2c0f7d0d496c28`, head `f7fd24c678906ffa0cfa5c789d30dcadee08fbd1`, docs commit changed only the three Touches files, state/secret violations empty, single committable docs commit).
- **Independent verification:** reran the exact phase command from the brief and it exited **0**: `blood check` `ok: check`; `blood lint` exit 0 with advice-only diagnostics; `blood test` `60 passed, 0 failed`; `blood build ...` succeeded; `--smoke` printed `gdtools-dev-smoke-ok`; oracle `verify` `checked: 478, mismatches: []`; compat unit tests `Ran 68 tests ... OK`; `compare-native --binary blood/.blood/bin/gdtools` `checked: 56, mismatches: []`; CI YAML parsed; `git diff --check` clean; boundary diff against `main` for `gd-tools`, `gdscript`, `gdtoolkit`, and CI workflow exited 0.
- **Scope review:** reviewed the docs commit (`3 files, 428 insertions, 40 deletions`) and confirmed `docs/cli-contract.md` documents the CLI/config/envelope/exit/discovery contract and all intentional divergences (no network checks, deferred version/doctor, Linux-first and deferred Windows, sorted discovery order, simplified non-exact human output, pure-Blood minimal capabilities), while `blood/README.md` and `compat/README.md` match the implemented native CLI and oracle workflow. No product, compat code, CI, or `gd-tools/` changes.
- **Deviations:** none.
- **Result:** verified.
