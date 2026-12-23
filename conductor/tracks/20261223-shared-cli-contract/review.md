# Review: Implement Shared CLI Contract for Config, Discovery, Exclusions, JSON Envelopes, and Exit Codes

- **Track:** `20261223-shared-cli-contract`
- **Type:** `feature`
- **Branch:** `feat/20261223-shared-cli-contract`
- **Range:** `80fa19ffe41407c4152c69f9259e32cd7fd87795..ff0ea36`
- **Date:** `2026-12-23T17:31:42+07:00`
- **Verdict:** `PASS WITH FINDINGS`

## Summary

Round-2 delta re-review confirms the two High parity defects and all other blocking findings from round 1 were resolved by Phase R1, with no new Critical or High findings. Two non-blocking Medium residuals remain: Python repr escaping for non-printable Unicode (F5) and Click group-reparse semantics after `--` followed by option-like tokens (F6). The documented discovery traversal-order divergence (F7) remains accepted Medium debt. The implementation is ready for post-review documentation sync and completion.

## Verification

Checks were rerun after Phase R1 at checkpoint `ff0ea36` and reused for this re-review because no non-`conductor/` code changed afterward.

| Layer | Command | Result | Evidence |
| --- | --- | --- | --- |
| test | `compat/.venv/bin/python -m unittest discover -s compat/tests` | pass (68 tests) | `verification/phase-R1.md`, checkpoint `ff0ea36` |
| coverage | n/a (not configured) | n/a | `conductor/workflow.md` |
| lint | `cd blood && blood lint` | pass (advice-only) | `verification/phase-R1.md`, checkpoint `ff0ea36` |
| typecheck | `cd blood && blood check` | pass | `verification/phase-R1.md`, checkpoint `ff0ea36` |
| unit | `cd blood && blood test` | pass (73 passed, 0 failed) | `verification/phase-R1.md`, checkpoint `ff0ea36` |
| build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke` | pass (`gdtools-dev-smoke-ok`) | `verification/phase-R1.md`, checkpoint `ff0ea36` |
| contract | `compat/.venv/bin/python -m gdtools_oracle generate && verify && compare-native --binary blood/.blood/bin/gdtools` | pass (478 goldens, 98 CLI vectors, 0 mismatches) | `verification/phase-R1.md`, checkpoint `ff0ea36` |
| hygiene | CI YAML parse, `git diff --check`, protected-path boundary diff | pass | `verification/phase-R1.md`, checkpoint `ff0ea36` |

## Requirements

| ID | Implemented by | Verified by | Status |
| --- | --- | --- | --- |
| FR-1 | P2.T2, R1.T1 | `project_root.blood`, 6 project-root oracle cases, compare-native | covered |
| FR-2 | P2.T1, P2.T2, R1.T1 | `config_tests.blood`, `config_handler_tests.blood`, 32 config cases, baseline vectors | partial (F5) |
| FR-3 | P2.T1, P2.T2, R1.T1 | `config_tests.blood`, `config_handler_tests.blood`, baseline vectors | covered |
| FR-4 | P2.T1, P2.T2, R1.T1 | `config_tests.blood`, `config_command_tests.blood`, compare-native | covered |
| FR-5 | P2.T1, P2.T2, R1.T1 | `config_handler_tests.blood`, schema golden, compare-native | covered |
| FR-6 | P3.T1, R1.T3 | `discovery_tests.blood`, 20 discovery cases, `docs/cli-contract.md` | partial (F7) |
| FR-7 | P4.T1, P4.T2, R1.T2 | `envelope_tests.blood`, `cli_tests.blood`, compare-native | covered |
| FR-8 | P4.T2, R1.T2 | `cli_tests.blood`, `main.blood`, compare-native | partial (F6) |
| FR-9 | P1.T1, P1.T2, R1.T3 | contract harness/tests, oracle verify, compare-native | covered |
| FR-10 | P5.T1, P5.T2, R1.T3 | `docs/cli-contract.md`, READMEs, boundary checks | covered |
| NFR-1 | P2.T1, P4.T2 | `blood check`, `package.blood`, README | covered |
| NFR-2 | P2.T1, P3.T1, P4.T2 | `main.blood`, `blood check`, `blood test` | covered |
| NFR-3 | P1.T1, P1.T2, R1.T3 | contract tests, oracle generate/verify | covered |
| NFR-4 | P2.T1, P3.T1 | `discovery.blood`, `docs/cli-contract.md` | covered |
| NFR-5 | P1.T2, P5.T2, R1.T3 | Blood test/build, YAML check, verification docs | covered |
| NFR-6 | P1.T2, P5.T2, R1.T3 | oracle manifest check, boundary diff checks | covered |
| AC-1 | P2.T2, R1.T1 | 6 project-root oracle cases, compare-native | covered |
| AC-2 | P2.T1, P2.T2, R1.T1 | 32 config cases, `config_tests.blood`, baseline vectors | partial (F5) |
| AC-3 | P2.T1, P2.T2, P4.T2, R1.T1 | `config_handler_tests.blood`, compare-native, schema golden | covered |
| AC-4 | P3.T1, R1.T3 | 20 discovery oracle cases, sorted-order API test, docs | partial (F7) |
| AC-5 | P4.T1, P4.T2, R1.T2 | `envelope_tests.blood`, `cli_tests.blood`, compare-native | covered |
| AC-6 | P4.T2, R1.T2 | `cli_tests.blood`, compare-native, smoke | partial (F6) |
| AC-7 | P1.T1, P1.T2, R1.T3 | contract tests, oracle verify, compare-native | covered |
| AC-8 | P5.T1, P5.T2, R1.T3 | Blood checks/build/smoke, workflow YAML/boundary checks | covered |

## Findings

### Critical

- <none>

### High

- <none>

### Medium

- **F5 — Python repr leaves non-printable Unicode raw**
  - **File:** `blood/packages/gdtools/config.blood:368-412` (`docs/cli-contract.md:163-165`)
  - **What:** `python_str_repr` escapes only ASCII controls and leaves every byte `>= 0x80` raw. For example, TOML `[test]\nruntime = "\u00a0"` produces Python repr `'\xa0'` while Blood emits raw UTF-8; the docs also claim raw non-ASCII unconditionally.
  - **Why:** `config validate` / `config show` load-failure messages and root `--json` error payloads containing `input_value` diverge from the pinned Python oracle for valid TOML containing non-printable Unicode.
  - **Fix:** Iterate UTF-8 code points and mirror Python unicode repr: keep printable non-ASCII raw; escape non-printable Unicode (C0/C1 controls, Zs except space, Cf/Cs/Co/Cn/Zl/Zp) as `\xNN` (<= 0xFF), `\uNNNN` (<= 0xFFFF), or `\UNNNNNNNN`; update `docs/cli-contract.md:163-165`.
  - **Requirement:** FR-2, AC-2
  - **Test gap:** Add baseline config/vector cases for `\u00a0`, `\u0080`, `\u200b` in `input_value`, plus pure-Blood tests.
  - **Disposition:** Deferred to roadmap **RM-19** (issue proposal skipped: non-interactive run, no configured issue tracker/remote).

- **F6 — After-`--` option-like tokens use ad hoc errors instead of Click group reparse**
  - **File:** `blood/packages/gdtools/cli.blood:292-306, 724-739` (`docs/cli-contract.md:60-63`)
  - **What:** After `--`, `parse_root_args`/`dispatch_config` produce ad hoc `NoSuchCommand`/`NoSuchOption` results. Click reparses the remaining tokens as group options when the first token looks like an option. Examples: `-- --json=x` should be `BadOptionUsage: Option '--json' does not take a value.`; `-- --project` and `-- -p` should be missing-argument `BadOptionUsage`; `-- -v` should be `NoSuchCommand`; `config -- --` should be `NoSuchCommand`.
  - **Why:** Root/config framing and root `--json` envelope bytes diverge from Click for valid CLI inputs using `--` followed by option-like tokens, leaving FR-8/AC-6 incomplete.
  - **Fix:** Mirror Click group `resolve_command` after `--`: when the first remaining positional token has a `-` prefix, reparse remaining tokens as group options, propagate parser errors/Help, otherwise raise `NoSuchCommand` using the original token; apply the same to `dispatch_config`; update docs.
  - **Requirement:** FR-8, AC-6
  - **Test gap:** Add contract vectors and pure-Blood tests for `-- --json=x`, `-- --project`, `-- -p`, `-- -v`, `-- -`, `-- -- --help`, and `config -- --`.
  - **Disposition:** Deferred to roadmap **RM-20** (issue proposal skipped: non-interactive run, no configured issue tracker/remote).

### Low

- <none>

### Resolved in Phase R1

- **F1** fixed: `test.runtime` rejects non-`"native"` values with Pydantic `literal_error`, preserving `"gut"` precedence and issue ordering; tests and oracle vectors added.
- **F2** fixed: path checks use symlink-following stat with broken-link-false parity; discovery no-symlink-directory recursion preserved; tests and oracle cases added.
- **F3** fixed: shared C0 JSON escaping, `ensure_ascii=True` config JSON parity, and `tomli_w`-compatible TOML escaping; tests and vectors added.
- **F4** fixed: lowercase section locations with model class names in messages; all five non-table sections covered.
- **F7** resolved per frozen decision: no capability/FFI expansion; production public-API sorted-order test added; sorted traversal order documented as Medium debt (FR-6/AC-4 partial). See Debt **RM-21**.
- **F8** fixed: full committed config/project-root matrix and edge cases ported into pure-Blood tests.
- **F9** fixed: `blood/README.md` documents `--format toml` or `--json` as mutually exclusive.
- **F10** fixed: `docs/cli-contract.md` documents `Option '<option>' requires an argument.` with all spellings.

## Overrides

- <none>

## Plan compliance

All five planned phases are `verified` with checkpoints and evidence; Phase R1 (Review Fixes) is `verified` at checkpoint `ff0ea36`. All tasks/sub-tasks are checked and implemented. The only out-of-Touches change was the reported `compat/src/gdtools_oracle/compare_native.py` relative-binary resolution fix accepted in Phase 4. R1 changed exactly 14 allowed files with no capability/FFI expansion or protected-path edits.

## Out of scope

- Exact human/table/help output parity beyond meaning-equivalence (spec Out of Scope).
- Parser, linter, formatter, test-runner, coverage, watch, doctor, and version command semantics.
- Windows/macOS runtime validation (RM-18).

## Debt

- **F5** — Medium, deferred: non-printable Unicode in Python repr parity. Roadmap follow-up **RM-19**; issue proposal skipped (no remote/issue tracker, non-interactive run).
- **F6** — Medium, deferred: Click group reparse semantics after `--` followed by option-like tokens. Roadmap follow-up **RM-20**; issue proposal skipped (no remote/issue tracker, non-interactive run).
- **F7** — Medium, accepted divergence: raw OS directory enumeration order requires a filesystem capability/API decision (e.g., Libc/FFI) outside minimal capabilities. Roadmap follow-up **RM-21**; issue proposal skipped (no remote/issue tracker, non-interactive run).

## Doc sync

`updated` — post-review sync updated `conductor/tracks/20261223-shared-cli-contract/spec.md` with the accepted sorted discovery traversal-order note (RM-21) and `conductor/tech-stack.md` with 98 CLI vectors, 32 config cases, 6 project-root cases, R1 parity fixes, and residual Medium debt (RM-19..RM-21). Product/product-guidelines unchanged; no product behavior changed after R1 verification.

## History

| Round | Verdict | Critical | High | Medium | Low | Fixed |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | BLOCK | 0 | 2 | 6 | 2 | 0 |
| 2 | PASS WITH FINDINGS | 0 | 0 | 2 | 0 | 8 (F7 re-scoped) |
