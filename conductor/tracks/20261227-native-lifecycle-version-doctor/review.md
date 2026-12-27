# Review: Native lifecycle commands, version, and doctor contract

- **Track:** `20261227-native-lifecycle-version-doctor`
- **Type:** `feature`
- **Branch:** `feat/20261227-native-lifecycle-version-doctor`
- **Range:** `d614932..d5e0dfe`
- **Date:** `2026-12-27T10:30:00Z`
- **Verdict:** `BLOCK`

## Summary

All configured verification layers pass on the final tree (freshness reuse from
integrated verification at `304454a`), and 5/5 phases are verified with 19/19
tasks done. Three High findings violate explicit acceptance criteria: a fake
`GD Toolkit` doctor check emitted outside a Godot project, an autoload helper
that silently no-ops when `[autoload]` is absent and does not reorder an
existing entry, and `install-hooks` missing the required structured exit-2
error outside a git repository. Four Medium and three Low findings are recorded
for consideration; `review.strict: false` allows non-blocking findings to be
deferred with recorded debt.

## Verification

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| check/lint/test/build | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools)` | pass | `verification/integrated.md` (321 tests, zero warnings) |
| corpus manifest | `compat/.venv/bin/python -m gdtools_oracle manifest --check` | pass | `verification/integrated.md` (487 entries) |
| goldens | `compat/.venv/bin/python -m gdtools_oracle verify` | pass | `verification/integrated.md` (482 goldens, 0 mismatches) |
| CLI contract | `compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools` | pass | `verification/integrated.md` (98 vectors) |
| test-runner | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | pass | `verification/integrated.md` (20 vectors) |
| lifecycle | `compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools` | pass | `verification/integrated.md` (34 vectors) |
| addon assets | `compat/.venv/bin/python -m gdtools_oracle addon-assets --check` | pass | `verification/integrated.md` |
| compat suite + Godot 4.8 | `GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests` | pass | `verification/integrated.md` (140 tests OK) |
| snapshot integrity | `git diff --exit-code main -- gd-tools` | pass | `verification/integrated.md` |
| freshness | `git diff --name-only 304454a..HEAD -- . ':!conductor'` | pass | empty (pre-review doc sync only) |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1, AC-1 | P2.T1, P2.T1.1, P2.T1.2 | `version_tests.blood`, lifecycle version suite | covered |
| FR-2, AC-2, AC-3 | P2.T2, P2.T3 | `doctor_tests.blood`, lifecycle doctor suite | partial (F1, F4, F7) |
| FR-3, AC-4 | P3.T1 | lifecycle init suite | covered |
| FR-4, AC-5 | P3.T2 | lifecycle addons suite | covered (F9 Low) |
| FR-5, AC-6 | P4.T1 | lifecycle clean suite | covered |
| FR-6, AC-7 | P4.T2 | lifecycle install-hooks suite | partial (F3, F5) |
| FR-7, AC-8 | P4.T3 | lifecycle completion suite | covered (F10 Low) |
| FR-8, AC-9 | P2.T3, P3.T3, P4.T1 | `init_tests.blood`, lifecycle clean --coverage vector | partial (F2) |
| FR-9 | P1.T1, P1.T2, P1.T3 | `test_lifecycle_compare.py`, `test_lifecycle_baselines.py` | partial (F6) |
| FR-10, AC-10 | P5.T1, P5.T3 | `.github/workflows/ci.yml`, `verification/integrated.md` | covered |
| NFR-1 | P2, P3, P4 | `blood check`, `verification/integrated.md` | covered |
| NFR-2 | P1, P2, P3, P4 | lifecycle comparator, `verification/integrated.md` | partial (F7) |
| NFR-3 | P3.T2, P4.T1, P4.T2 | clean/dry-run vectors, `verification/integrated.md` | partial (F5, F6) |
| NFR-4 | P2, P3, P4 | `compare-native` (98 vectors), lifecycle error vectors | covered |
| NFR-5 | P5.T3 | `docs/native-lifecycle.md`, `docs/cli-contract.md`, `conductor/tech-stack.md` | covered (F8 Low) |
| AC-11 | P5.T2 | `verification/integrated.md` full chain | covered |

## Findings

### Critical

- <none>

### High

- **F1 — Fake `GD Toolkit` doctor check outside a Godot project**
  - **File:** `blood/packages/gdtools/doctor.blood:503-515`
  - **What:** `doctor_json_checks` injects a hardcoded `GD Toolkit` check with
    `passed: true` and message `gdlint and gdformat are installed` whenever
    `project.godot` is absent, with no probe. The `doctor_missing_project`
    vector (`compat/src/gdtools_oracle/lifecycle_baselines.py:229-237`) has
    `expectation: None` so the comparator enforces this fake check, and
    `blood/packages/gdtools/doctor_tests.blood:20-30` asserts it.
  - **Why:** Directly violates FR-2 ("No Python/gdtoolkit checks are
    performed") and AC-2 ("doctor runs native-only checks (no Python/gdtoolkit
    check names)"); users outside a Godot project are falsely told gdlint and
    gdformat are installed. `docs/native-lifecycle.md:49-51` documents the
    workaround but cannot override the spec.
  - **Fix:** Remove the `outside_project` special case from `doctor_json_checks`
    so `doctor` and `doctor --fix` always emit the 8 native checks; add
    `"doctor-json"` expectation to the `doctor_missing_project` vector and
    regenerate `compat/goldens/lifecycle/baseline.json`; update
    `doctor_tests.blood` and `docs/native-lifecycle.md:49-51`.
  - **Requirement:** FR-2, AC-2
  - **Test gap:** Replace `doctor_tests.blood:20-30` with an assertion that no
    `GD Toolkit` check is emitted outside a project, and verify the
    `doctor_missing_project` vector under `profile: native`.

- **F2 — `_GDTCoverage` autoload registration incomplete**
  - **File:** `blood/packages/gdtools/doctor.blood:361-408`
  - **What:** `register_coverage_autoload` neither creates a `[autoload]`
    section when one is absent (it writes unchanged content and returns `true`)
    nor moves an existing `_GDTCoverage` entry to the first autoload position
    (it overwrites the path in place), contradicting its own doc comment,
    `docs/native-lifecycle.md:65-70`, and the pinned oracle
    `gd-tools/src/gd_tools/init.py:264-354`.
  - **Why:** Violates FR-8/AC-9 and the spec edge case "autoload already
    present with a different path"; `init --register-autoload` silently
    succeeds without registering the autoload on a `project.godot` lacking
    `[autoload]`, and incorrect autoload ordering breaks
    `_GDTCoverage._ready()` instrumentation of earlier autoloads. No golden
    vector uses `--register-autoload`, so the comparator cannot detect this.
  - **Fix:** Port `gd-tools/src/gd_tools/init.py:264-354`: append
    `\n[autoload]\n\n_GDTCoverage="*res://addons/gd-tools-coverage/coverage.gd"\n`
    when no section exists, fix a wrong path, and move an existing
    `_GDTCoverage` entry to position 0 before other autoloads.
  - **Requirement:** FR-8, AC-9
  - **Test gap:** Add Blood unit tests in `blood/packages/gdtools/init_tests.blood`
    for a `project.godot` without `[autoload]` and for `_GDTCoverage` existing
    at a non-first position with a wrong path; add a lifecycle vector covering
    `init --register-autoload`.

- **F3 — `install-hooks` lacks structured exit-2 error outside a git repository**
  - **File:** `blood/packages/gdtools/install_hooks.blood:146-215`
  - **What:** `run_install_hooks_command` has no git-repository check; it
    writes `.pre-commit-hooks.yaml` and `.pre-commit-config.yaml` and exits 0
    outside a git repository. No `.git` lookup exists in
    `blood/packages/gdtools/`.
  - **Why:** Unmet acceptance criterion AC-7 and FR-6 ("returns a structured
    exit-2 error outside a git repository");
    `verification/phase-5.md:71` marks AC-7 pass without any outside-git
    vector or implementation.
  - **Fix:** Detect `.git` (directory or file) at the project root or an
    ancestor via `std.sys.Fs`, and return
    `install_hooks_failure(root_json, "GdToolsError", 2, "Not a git repository: ...")`
    before any writes. Because the Python oracle does not have this check, add
    a native-only expectation transform and fixtures with `.git`, plus an
    explicit outside-git vector expecting the structured exit-2 envelope.
  - **Requirement:** FR-6, AC-7, NFR-4
  - **Test gap:** Add a lifecycle comparator vector running
    `--json install-hooks --all` outside a git repository asserting exit 2 and
    the structured `GdToolsError` envelope with no files written.

### Medium

- **F4 — `doctor --fix` records `[OK] Fixed` for failed addon installs**
  - **File:** `blood/packages/gdtools/doctor.blood:633-668`
  - **What:** Each addon install block catches `AddonError.Message`, pushes to
    `errors`, and still unconditionally pushes a `DoctorFixAction`.
  - **Why:** Reports successful fixes for addons it failed to install,
    violating AC-3's accurate fix accounting.
  - **Fix:** Move `fixed.push(DoctorFixAction { ... })` into the success branch
    after `install_*` returns.
  - **Requirement:** FR-2, AC-3
  - **Test gap:** Unit test simulating an `AddonError` during
    `doctor_fix_issues` asserting `fixed.is_empty()` and errors recorded.

- **F5 — Malformed `.pre-commit-config.yaml` silently overwritten**
  - **File:** `blood/packages/gdtools/pre_commit.blood:201-229`
  - **What:** `pre_commit_parse_config` returns `.None` on bad YAML, which
    `pre_commit_install_hooks` turns into `unwrap_or([])` at line 291 and
    overwrites at line 356; the pinned oracle raises `GdToolsError` (exit 2).
  - **Why:** Destroys the user's foreign hook entries instead of producing a
    structured error; violates NFR-3 (no data loss) and FR-6.
  - **Fix:** Distinguish a missing config file from malformed YAML; return a
    structured exit-2 `GdToolsError` without writing
    `.pre-commit-config.yaml` (parse before writing `.pre-commit-hooks.yaml`).
  - **Requirement:** FR-6, NFR-3, NFR-4
  - **Test gap:** Comparator vector with a malformed `.pre-commit-config.yaml`
    asserting exit 2 and byte-unchanged config file.

- **F6 — Comparator ignores unexpected extra files**
  - **File:** `compat/src/gdtools_oracle/lifecycle_compare.py:194-213`
  - **What:** `_run_vector` only checks files listed in
    `expected.get("expected_files", {})`; files created by the candidate that
    are absent from the captured oracle file set are never detected.
  - **Why:** Weakens FR-9 golden fidelity: a native command can write
    unexpected files into a project fixture and still pass.
  - **Fix:** Collect the actual file set under `work` using `_collect_files`,
    compare sorted keys to `expected["expected_files"].keys()`, and emit a
    `file:<rel>` mismatch for any extra file.
  - **Requirement:** FR-9, NFR-3
  - **Test gap:** Test where the candidate binary writes an extra file and
    assert the comparator reports a `file:<rel>` mismatch.

- **F7 — Legacy GUT diagnostic ordering and formatting**
  - **File:** `blood/packages/gdtools/doctor.blood:250-293`
  - **What:** `doctor_legacy_gut_check` uses unsorted, non-recursive
    `std.sys.Fs.list(dir)`, joins all suite paths with `", "`, and labels
    `addons/gut` without `(GUT addon)`; upstream `doctor.py:259-309` sorts
    `rglob("*.gd")`, caps at 5 suites with `(+N more)`, and joins groups with
    `"; "`.
  - **Why:** With multiple GutTest suites the ordering is filesystem-dependent
    (NFR-2) and messages diverge from the pinned oracle; no lifecycle fixture
    exercises this path.
  - **Fix:** Sort entries, recurse into subdirectories, format artifact groups
    as upstream (`addons/gut (GUT addon)`, `GutTest suites: <up to 5> (+N more)`),
    and join with `"; "`.
  - **Requirement:** FR-2, NFR-2
  - **Test gap:** Lifecycle vector with several GutTest suites across nested
    `test/` directories asserting deterministic sorted/capped output.

### Low

- **F8 — Root `--help` omits five implemented lifecycle commands**
  - **File:** `blood/packages/gdtools/cli.blood:6-25`
  - **What:** `root_help_text` adds `--version`, `doctor`, and `version` but
    omits `init`, `addons`, `clean`, `install-hooks`, and `completion`;
    `docs/cli-contract.md:406-408` inaccurately calls the command list
    "intentionally frozen to the contract golden".
  - **Fix:** Add the five commands to `root_help_text()`, update the contract
    vector strictness accordingly, or correct the documentation's claim.

- **F9 — `addons status` human header version diverges from its own rows**
  - **File:** `blood/packages/gdtools/addons_manager.blood:21-28`
  - **What:** Prints `CLI version: 1.0.0` (mapped from native `0.1.0`) while
    rows print `CLI 0.1.0` and `--json` reports `cli_version: 0.1.0`.
  - **Fix:** Use a single version representation in the human header and rows,
    or explicitly document the upstream-compatibility mapping.

- **F10 — Completion scripts reference an unimplemented `_GD_TOOLS_COMPLETE` protocol**
  - **File:** `blood/packages/gdtools/completion.blood:5-139`
  - **What:** Emitted Click-style scripts invoke `_GD_TOOLS_COMPLETE=<shell>_complete gd-tools`,
    which the native binary never handles; spec defers shell-completion
    edge-case polish to RM-15.
  - **Fix:** Document this limitation in `docs/native-lifecycle.md` alongside
    RM-15, or implement the `_GD_TOOLS_COMPLETE` protocol in `cli.blood`.

## Overrides

- <none>

## Plan compliance

All 5 planned phases and 19 tasks are marked verified with deterministic guard
checks, primary independent verification, and squashed or explicitly noted
fallback checkpoints. No task is marked complete without verification; however
F1, F2, and F3 demonstrate that AC-2, AC-7, and AC-9 were not fully enforced by
the chosen golden vectors.

## Out of scope

F8 and F10 are documentation/edge-case polish explicitly deferred under
NFR-5 and RM-15; Windows parity remains RM-18.

## Debt

- F8, F9, F10 — non-blocking documentation and compatibility-mapping cleanup;
  deferred to a follow-up track (RM-28 proposed).
- F4, F5, F6, F7 — Medium findings to be addressed in Phase R1 where feasible;
  any remaining items are recorded as tracked debt after re-review.

## Doc sync

`pending` — review fixes and post-review synchronization still pending.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 3 | 4 | 3 | 0 |
