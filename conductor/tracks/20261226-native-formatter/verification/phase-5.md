# Phase 5 Verification — CI enforcement, documentation, and final verification

- Track: `20261226-native-formatter` — Implement native formatter with byte parity and safety gates
- Phase: 5
- Date: 2026-12-27
- Branch: `feat/20261226-native-formatter`
- Base commit: `f02fb9a39876fd4a2afb65792a62f48278295f9b`
- Head commit: `6da6219b4c34275b2f0e4435347f585a37932865`
- Result: **verified**

## Commands and exit codes

All commands were run synchronously in the foreground from the repository root,
in the exact verification sequence required by the phase brief, and all exited 0.

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static check | `cd blood && blood check` | 0 | `ok: check` across all seven workspace members |
| Lint | `blood lint` | 0 | Advice-level `lint[...]` diagnostics only; no errors |
| Unit tests | `blood test` | 0 | `ok listed=0 picked=311 executed=130 passed=311 failed=0 skipped=0 refused=0 cached=181` |
| Dev probe build | `blood build formatprobe.main -o .blood/bin/formatprobe` | 0 | `ok: built formatprobe.main -> .blood/bin/formatprobe` |
| Product CLI build | `blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Python compat suite | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 129 tests ... OK (skipped=16)` |
| Oracle verify | `compat/.venv/bin/python -m gdtools_oracle verify` | 0 | `checked: 481, mismatches: [], status: ok` |
| Manifest check | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | 0 | `total: 487` (`gd-tools`: 107, `upstream-gdtoolkit-4.8.0`: 380), `status: ok` |
| Native formatter parity | `compat/.venv/bin/python -m gdtools_oracle compare-native-formatter --probe blood/.blood/bin/formatprobe --binary blood/.blood/bin/gdtools` | 0 | `checked: 490, mismatches: [], status: ok` |
| CI YAML | `compat/.venv/bin/python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml', encoding='utf-8'))"` | 0 | Valid YAML; no Python in `linux` job or product build/check steps; all 17 `contract` steps intact plus `Build native formatter probe` and `Compare native formatter parity` |
| Golden scope | `git diff --exit-code origin/main -- gd-tools compat/goldens` | 0 | Empty diff against `origin/main` (`2b36678`) for `gd-tools/` and `compat/goldens/` |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-11 | Wire formatter probe build + comparator into CI contract job beside parser/linter parity; valid YAML; no Python in product checks; existing steps intact | `.github/workflows/ci.yml` `contract` job builds `formatprobe.main` beside `gdscriptprobe.main`/`lintprobe.main`/`gdtools.main` and runs `compare-native-formatter` beside `compare-native-parser`/`compare-native-linter`; YAML load exit 0; `linux` job unchanged and Python-free | pass |
| FR-12 | Authoritative docs describe formatter engine, CLI/safety/probe/comparator, exact options/envelopes/exit codes, divergences, deferred debt, component ownership, scope audit | `docs/native-formatter.md` (new), `docs/cli-contract.md`, `blood/README.md`, `README.md`, `compat/README.md` updated; scope/golden audit via `git diff --exit-code origin/main -- gd-tools compat/goldens` | pass |
| NFR-1 | Native and standalone: pure Blood runtime; no product Python/`compat/`/`gd-tools/` dependency | `blood check`, `blood lint`, `blood build gdtools.main` and `blood test` pass without Python; `linux` CI job Python-free | pass |
| NFR-5 | Scope and resource discipline: builds/tests stay in workspace, no upstream Blood build, serial execution, batched probe | Verification stayed in `blood/` and `compat/`; `formatprobe --batch` invokes the corpus once; `format --jobs`/`format.jobs` validated but serial with no workers | pass |
| NFR-6 | Verification and evidence across static/unit/contract/comparator/CI-YAML/golden-scope checks | Commands table above; all 11 chained commands exit 0; phase-5 evidence records counts and scope proof | pass |
| AC-6 | CI contract job builds both probes and runs parser/linter/formatter comparators beside existing checks; YAML valid | 17-step `contract` job including all existing checks plus `Build native formatter probe` and `Compare native formatter parity`; YAML parse exit 0 | pass |
| AC-7 | Final audit passes all gates; no product Python dependency; `gd-tools/` and goldens unchanged; docs accurate | Full verification exit 0; `git status` clean; `git diff --exit-code origin/main -- gd-tools compat/goldens` exit 0; docs cross-checked against `blood/packages/gdtoolkit/formatter*.blood`, `blood/packages/gdtools/format_command.blood`, `format_runner.blood`, and `compat/src/gdtools_oracle/formatter_compare.py` | pass |

## Evidence paths

- `conductor/tracks/20261226-native-formatter/verification/phase-3.md`
- `conductor/tracks/20261226-native-formatter/verification/phase-4.md`
- `conductor/tracks/20261226-native-formatter/verification/phase-5.md` (this file)
- `.github/workflows/ci.yml`
- `docs/native-formatter.md`, `docs/cli-contract.md`, `README.md`, `blood/README.md`, `compat/README.md`
- `compat/goldens/formatter/baseline.json` (pinned upstream oracle baseline, unchanged)

## Deviations

Documented intentional divergences (carried from Phase 3/4 evidence and now
recorded in `docs/native-formatter.md`, `docs/cli-contract.md`, `README.md`,
`blood/README.md`, and `compat/README.md`):

- Serial execution with no persistent cache or worker side effects while
  accepting and validating `--jobs`, `--no-cache`, `format.jobs`, and
  `format.cache`. Persistent cache and parallel workers are deferred follow-up debt.
- Clean structured `ConfigError` / `Error: Invalid TOML in ...` /
  `Error: Invalid configuration in ...` messages without Python `tomllib`
  parser detail.
- No standalone `gdformat` binary; `formatprobe` is dev-only.
- No new indent CLI/config surface (`spaces_for_indent` API only).
- Non-byte-matched ANSI styling and human-mode usage/help differences (root
  `--json` help command list, Python startup addon warnings, cache-file
  creation); JSON envelopes, error codes/messages, `data` payloads, and runner
  observations match.

No new deviations were introduced in Phase 5.

## Notes

- Task commits on `feat/20261226-native-formatter`:
  - `a08a951` — P5.T1: `ci(contract): enforce native formatter probe and comparator parity`
  - `6da6219` — P5.T2: `docs: describe native formatter engine, CLI contract, and parity evidence`
  - P5.T3 evidence first committed as `187fd8e` (`docs(verification): record phase-5 CI, docs, and final parity evidence`); this line is refined in the following evidence-only commit.
- Final parity counts: 460/460 exact UTF-8 formatted outputs, 27/27 canonical
  structured errors (26 `UnexpectedToken` + 1 pinned `IndexError` on
  `empty_func.gd`), 487/487 corpus observations, 3/3 runner goldens (`format`,
  `check`, `diff`), and `compare-native-formatter` `checked: 490, mismatches: []`.
  Parser/linter oracle `verify` `checked: 481, mismatches: []`; manifest
  `total: 487`.
- Unit counts: Blood `311 passed, 0 failed`; Python compat suite `129 tests, OK (skipped=16)`.
- Scope diff proof: `git diff --exit-code origin/main -- gd-tools compat/goldens`
  exited 0 with empty output; `git status --short` is clean. Only the six Touches
  files plus this evidence file differ from `f02fb9a`.

## Primary verification (orchestrator)

- `phase_guard.py --track 20261226-native-formatter --phase 5 --reported-commits a08a951,6da6219,187fd8e,7d500c8` → `ok: true`, clean tree, no state/secret/outside-Touches violations, `squash_guard.can_squash: true`, `plan_progress` 4/5 phases and 46/55 tasks.
- Exact Phase 5 verification chain re-run synchronously in the foreground → exit 0: `ok: check`; advisory lint only; `311 passed, 0 failed`; `formatprobe.main` and `gdtools.main` built; compat suite `Ran 129 tests ... OK (skipped=16)`; `verify checked: 481 mismatches: []`; `manifest total: 487`; `compare-native-formatter checked: 490 mismatches: []`; CI YAML parsed cleanly; `git diff --exit-code origin/main -- gd-tools compat/goldens` empty.
- Result: **verified**; accepted with approved divergences above. Phase task commits squashed to the phase checkpoint before the state commit.
