# Phase 5 Verification — CI Contract Job, Documentation, and Scope Audit

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness`
- **Phase:** 5 — CI Contract Job, Documentation, and Scope Audit
- **Date:** 2026-12-23
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Base commit:** `5d904a7`
- **Head commit:** `4d769f4f5002d8a1d911a1a7dc71bf5c7e02c2b8`
- **Result:** verified

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (combined) | `compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood` | 0 | Offline golden verification, 53 unit tests, workflow YAML parse, whitespace check, and read-only/product diff check all passed synchronously in the foreground. |
| Oracle verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `status: ok`, `checked: 476`, `mismatches: []`, offline. |
| Unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 53 tests ... OK`. |
| YAML parse | `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` | 0 | `.github/workflows/ci.yml` parses as valid YAML with both `linux` and `contract` jobs. |
| Whitespace | `git diff --check` | 0 | No whitespace errors. |
| Read-only/product diff | `git diff --exit-code main -- gd-tools blood` | 0 | No changes to `gd-tools/` or `blood/` relative to `main`. |
| Manifest cross-check | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `status: ok`, counts `gd-tools: 107`, `upstream-gdtoolkit-4.8.0: 380`, `total: 487`. |

## Acceptance Criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-9 / AC-8 | `.github/workflows/ci.yml` contains a separate Linux `contract` job with Python 3.11 setup, pinned bootstrap, and offline oracle verification/tests, while the existing `linux` Blood job and its no-Python behavior are unchanged; workflow YAML is valid; local verification passes. | Added `contract` job on `ubuntu-latest`: `actions/checkout@v4`, `actions/setup-python@v5` with `python-version: "3.11"`, `bash compat/bootstrap.sh`, `manifest --check`, `verify`, and `unittest discover -s compat/tests`. Existing `linux` job was not modified and invokes no Python. YAML parse passed. | met |
| FR-10 / NFR-1 / NFR-3 / AC-9 | Documentation/provenance/licensing complete; no read-only/product changes; venv/generated artifacts ignored and untracked. | `compat/README.md` documents Python 3.11 prerequisite/isolation, bootstrap, offline verify, regeneration workflow, golden layout, normalization rules, provenance/MIT notices, downstream native-parity usage, CI contract job, limitations, and pure-Blood product boundary. New `compat/NOTICE` records gdtoolkit 4.8.0 MIT copyright Pawel Lampe/commit/vendored LICENSE path, gd-tools MIT declaration/commit/no standalone LICENSE, non-vendored `requirements.lock` dependencies, and product boundary. Audit results below. | met |

## Scope, license, and artifact audit

- **Touches-only changes:** committed diff contains only `.github/workflows/ci.yml`, `compat/README.md`, and new `compat/NOTICE`. `compat/corpus/**` was not modified. No Conductor state or historical evidence files changed.
- **Artifact ignore check:** `git check-ignore -v` confirms:
  - `compat/.venv/` → `.gitignore:9:compat/.venv/`
  - `compat/build/**` → `.gitignore:10:compat/build/`
  - `compat/dist/**` → `.gitignore:11:compat/dist/`
  - `__pycache__/**` and `*.pyc` → `.gitignore:5:__pycache__/`
  - `*.egg-info/**` → `.gitignore:8:*.egg-info/`
  - `.pytest_cache/`, `.ruff_cache/`, `.mypy_cache/` → `.gitignore:12-14`
- **No tracked artifacts:** `git ls-files -o --exclude-standard compat` listed only `compat/NOTICE` before commit (now tracked); `git ls-files compat/.venv '__pycache__' '*.pyc' '*.egg-info' compat/build compat/dist` returned no tracked files.
- **No Blood product Python/`compat` dependency:** `git grep -n -i -E 'compat|python' -- blood` found matches only in `blood/README.md` prose explicitly stating the pure-Blood/no-Python boundary. No `blood/packages/*/package.blood` or `blood/workspace.blood` references `compat` or Python; package deps remain `gdscript`, `gdtoolkit`, `toml`, `yaml`, `watch`.
- **Read-only and product scope:** `git diff --exit-code main -- gd-tools blood` exited 0. `gd-tools/` snapshot and all product files are untouched.
- **License/provenance accuracy:** `compat/NOTICE` points to the actual vendored `compat/corpus/upstream-gdtoolkit-4.8.0/LICENSE` full MIT text and `PROVENANCE.md`; it does not invent license texts. gd-tools license is recorded only as declared in `gd-tools/pyproject.toml`/`README.md` with the noted absence of a standalone `LICENSE` file.

## Live-CI limitation

- `git remote -v` returned no remotes. Live GitHub Actions execution has not run and cannot be claimed; evidence is local Linux execution with Python 3.11 and the pinned oracle environment plus local YAML validation. This limitation is recorded explicitly in `compat/README.md`.

## Evidence Paths

- `.github/workflows/ci.yml`
- `compat/README.md`
- `compat/NOTICE`

## Deviations

None.

## Notes

- Commit landed: `4d769f4f5002d8a1d911a1a7dc71bf5c7e02c2b8` (`chore(compat): add contract CI job, provenance notice, and harness docs`).
- This evidence file is intentionally left uncommitted for the primary state commit.

## Primary verification

- **Date:** 2026-12-23T14:04:48+07:00
- **Guard:** `python3 /root/.config/opencode/skills/conductor-implement/scripts/phase_guard.py --track 20261223-gdtoolkit-compatibility-oracle-harness --phase 5 --reported-commits 4d769f4` — `ok: true`, clean tree, only Touches files changed, no state/secret/scope violations, `can_squash: true`.
- **Command:** `compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood`
- **Exit code:** 0
- **Observed:** `verify` checked 476 goldens with `mismatches: []`, `status: ok`; 53 unit tests passed; workflow YAML parsed with separate `linux` (unchanged, no Python) and `contract` jobs; `git diff --check` clean; no `gd-tools/` or `blood/` diff.
- **Scope/evidence review:** Phase 5 implementation changes were limited to `.github/workflows/ci.yml`, `compat/README.md`, and `compat/NOTICE`; `compat/NOTICE` records MIT attribution/provenance and the live-CI/no-remote limitation is documented. Evidence appended and included in the squashed phase checkpoint.
