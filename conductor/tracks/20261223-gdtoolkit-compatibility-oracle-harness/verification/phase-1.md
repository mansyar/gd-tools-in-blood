# Phase 1 Verification Report — Pinned Oracle Environment, Corpus Manifest, and Harness Skeleton

- **Track:** `20261223-gdtoolkit-compatibility-oracle-harness` — Build Pinned gdtoolkit Compatibility Oracle Harness and Baseline Corpus
- **Phase:** `1` — Pinned Oracle Environment, Corpus Manifest, and Harness Skeleton
- **Date:** 2026-12-23
- **Branch:** `feat/20261223-gdtoolkit-compatibility-oracle-harness`
- **Base commit:** `a68c87d9692185948fbe17e4670df80f8ae6f52d`
- **Head commit:** `aa25c2ecd128861cfb3d0dde094655a562cb6124`
- **Result:** `verified`

## Tasks and commits

| Task | Status | Commit |
| --- | --- | --- |
| P1.T1 — Isolated bootstrap and pinned oracle dependencies | done | `9061026` |
| P1.T2 — Pinned corpus and provenance manifest | done | `0fcefba` |
| P1.T3 — Harness CLI, errors, and normalization framework | done | `aa25c2e` |

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Verification (exact, composite) | `bash compat/bootstrap.sh && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | All three stages passed synchronously in the foreground |
| Bootstrap / environment | `bash compat/bootstrap.sh` | 0 | Validated Python 3.11.18, created/reused gitignored `compat/.venv`, installed hash-pinned dependencies from `compat/requirements.lock`, exposed `compat/src` and read-only `gd-tools/src` via `.pth`, environment check `status: ok` |
| Manifest check | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | Manifest valid: 107 gd-tools + 380 upstream fixtures = 487 `.gd` files with hashes/provenance |
| Unit tests | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | 34 tests passed (`OK`) |
| Python line-length audit | grep `^.{81,}$` over `compat/**/*.py` | 0 (no matches) | All Python files follow the 80-column style guide |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| AC-1 | Bootstrap creates an isolated Python >=3.11 venv with gdtoolkit 4.8.0 pinned and a working import of both gdtoolkit and gd-tools snapshot. | `compat/bootstrap.sh`; `compat/requirements.lock` (gdtoolkit 4.8.0 wheel + sdist hashes); bootstrap `env --check` output: Python `3.11.18`, pins `gdtoolkit: 4.8.0`, imports `gdtoolkit` 4.8.0 and `gd-tools/src/gd_tools/__init__.py` 1.0.0; `compat/tests/test_environment.py`. System `/usr/bin/python3` (3.10) untouched; no system packages changed. | met |
| AC-2 | Manifest lists all 107 snapshot `.gd` files and 380 vendored upstream fixtures with hashes, provenance, and MIT notice; hash validation detects corruption. | `compat/corpus/manifest.json` (107 + 380 = 487 files, relative paths, SHA-256, byte sizes, gd-tools commit `1d8cbac…`, gdtoolkit tag `4.8.0`/commit `79bd258…`/tarball checksum, LICENSE and PROVENANCE hashes); `compat/corpus/upstream-gdtoolkit-4.8.0/{LICENSE,PROVENANCE.md}`; `compat/tests/test_manifest.py` corruption/missing/unlisted/drift cases. | met |
| AC-3 | `compat` CLI can generate goldens and verify committed goldens; verify exits 0 when unchanged and nonzero when a golden is missing or altered. | `compat/src/gdtools_oracle/cli.py`, `pipeline.py`: deterministic JSON surfaces for `manifest`, `manifest --check`, `generate`, `verify`; nonzero exits on environment/manifest errors; CLI tests in `compat/tests/test_cli.py`. Golden corpora/comparison are Phase 2+ deliverables, so this criterion is intentionally partial in Phase 1. | partial |
| AC-7 | Normalization rules cover documented volatile fields only and are covered by harness tests. | `compat/src/gdtools_oracle/normalization.py` (`NORMALIZATION_RULES`: checkout root, temp paths, timestamps, Python version banners); `compat/tests/test_normalization.py` proves exact bytes/order/line boundaries outside those fields are preserved. Full golden normalization coverage continues in later phases. | partial |
| AC-9 | Documentation and provenance/licensing are complete; `gd-tools/` and product packages untouched; venv/generated artifacts ignored. | `compat/README.md`; root `.gitignore` ignores `compat/.venv/`, caches, build/dist/egg-info; `git status` clean after commits; no changes under `gd-tools/` (docs/CI completion remains Phase 5). | partial |

## Evidence paths

- `compat/bootstrap.sh`
- `compat/requirements.lock`
- `compat/pyproject.toml`
- `compat/README.md`
- `compat/src/gdtools_oracle/{__init__,__main__,cli,environment,errors,manifest,normalization,paths,pipeline}.py`
- `compat/tests/{__init__,support,test_cli,test_environment,test_manifest,test_normalization}.py`
- `compat/corpus/manifest.json`
- `compat/corpus/upstream-gdtoolkit-4.8.0/LICENSE`
- `compat/corpus/upstream-gdtoolkit-4.8.0/PROVENANCE.md`
- `compat/corpus/upstream-gdtoolkit-4.8.0/tests/**` (380 vendored `.gd` fixtures)
- `.gitignore`
- This report: `conductor/tracks/20261223-gdtoolkit-compatibility-oracle-harness/verification/phase-1.md` (left uncommitted for the primary state commit)

## Deviations

None. All changes stayed within the Phase 1 `Touches` paths. The vendored corpus preserves upstream relative paths and includes the upstream MIT `LICENSE` and `PROVENANCE.md`; no files under `gd-tools/` were modified.

## Notes

- `compat/.venv` is gitignored and was bootstrapped locally with `/usr/bin/python3.11` (3.11.18); the system `python3` remains 3.10.12.
- `compat/requirements.lock` pins 24 distributions with SHA-256 hashes and includes both the gdtoolkit 4.8.0 wheel hash and sdist hash.
- The oracle package is importable via `.pth` entries rather than editable installs, so the read-only `gd-tools/` snapshot is never written to.
- `manifest --check`, `generate`, and `verify` all validate the pinned environment first. Phase 1 `generate`/`verify` are deterministic skeletons (0 goldens yet) ready for Phase 2 registration.
- `GDTOOLS_ORACLE_ROOT` allows tests to exercise manifest drift/corruption against temporary corpus roots while environment checks still validate the installed repository environment.
- The verification command was run synchronously in the foreground after all task commits and exited 0.

## Primary verification

- **Date:** 2026-12-23
- **Command:** `bash compat/bootstrap.sh && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m unittest discover -s compat/tests`
- **Exit code:** 0
- **Result:** Bootstrap verified Python 3.11.18 and 24 exact pins with gdtoolkit 4.8.0 and gd-tools snapshot imports; `manifest --check` reported 107 gd-tools + 380 upstream = 487 files `status: ok`; all 34 unit tests passed. Independent scope/guard check confirmed only Touches files plus evidence changed and working tree clean.
