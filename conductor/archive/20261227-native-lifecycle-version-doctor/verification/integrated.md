# Integrated Verification — 20261227-native-lifecycle-version-doctor

- Track: 20261227-native-lifecycle-version-doctor — Native lifecycle commands, version, and doctor contract
- Phase: integrated (all 5 phases and review-fix Phase R1 verified)
- Branch: feat/20261227-native-lifecycle-version-doctor
- Final phase checkpoint: 4c9ebc8; review-fix checkpoint: 65d77c9
- Date: 2026-12-27
- Result: **pass**

## Freshness check

`git diff --name-only 4c9ebc8..HEAD -- . ':!conductor'` is non-empty: Phase R1
changed 18 non-conductor files to resolve review findings F1–F10. Per §5, a
full configured verification strategy was rerun on the final code tree by the
primary agent, with the exact command below and exit code `0`. This supersedes
the pre-review freshness reuse recorded at checkpoint `304454a` and the Phase 5
primary verification recorded in `verification/phase-5.md`.

## Command and result

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary .conductor/evidence/oracle_gdtools_wrapper --profile python && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools
```

- Exit code: `0`
- Source: primary independent verification in `verification/phase-R1.md`
  (`## Primary verification`), checkpoint `65d77c9`
- Additional oracle self-verification: `compare-native-lifecycle --binary
  .conductor/evidence/oracle_gdtools_wrapper --profile python` passed `37/37`
  (`mismatches: []`), validating that native expectations leave the pinned
  Python oracle output unchanged.

| Layer | Result | Summary |
| --- | --- | --- |
| Blood check / lint / test / build | pass | `ok: check`; advice-only lint (0 warnings); `328` tests passed, `0` failed; `blood/.blood/bin/gdtools` built |
| Corpus manifest | pass | `487` corpus entries |
| Golden verification | pass | `482` goldens, `0` mismatches; `generate` reports `written: 0` |
| `compare-native` | pass | `98` CLI contract vectors, `0` mismatches |
| `compare-native-test-runner` | pass | `20` vectors, `0` mismatches |
| `compare-native-lifecycle` | pass | `37` vectors across all 7 suites (`version`, `doctor`, `init`, `addons`, `clean`, `install-hooks`, `completion`), `0` mismatches, `profile: native` |
| `compare-native-lifecycle --profile python` (oracle wrapper) | pass | `37` vectors, `0` mismatches |
| `addon-assets --check` | pass | `gd-tools-coverage` and `gd-tools-test` byte-identical to snapshot |
| Compat unittest + real Godot 4.8 | pass | `Ran 141 tests in 488.366s — OK` with pinned `GODOT_BIN` |
| Snapshot integrity | pass | `git diff --exit-code main -- gd-tools` clean |

## Acceptance criteria coverage

- AC-1..AC-9 (native version, doctor, init, addons, clean, install-hooks,
  completion, autoload): exercised by the 37-vector lifecycle comparator,
  Blood unit tests (`328` passing, including autoload registration and
  outside-git structured errors), and per-phase evidence in `phase-2.md`..
  `phase-4.md` plus `phase-R1.md`.
- AC-10 (goldens, normalization, comparator extra-file detection, CI enforcement
  of all six comparators plus `addon-assets --check`, RM-27 closed): verified by
  `manifest --check`, `verify`, `compare-native-lifecycle`, `.github/workflows/ci.yml`
  wiring, and doc reconciliation.
- AC-11 (full configured verification, Godot integration, read-only snapshot
  untouched): verified by the complete chain above.
