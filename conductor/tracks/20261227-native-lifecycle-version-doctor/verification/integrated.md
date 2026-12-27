# Integrated Verification — 20261227-native-lifecycle-version-doctor

- Track: 20261227-native-lifecycle-version-doctor — Native lifecycle commands, version, and doctor contract
- Phase: integrated (all 5 phases verified)
- Branch: feat/20261227-native-lifecycle-version-doctor
- Final phase checkpoint: 4c9ebc8
- Date: 2026-12-27
- Result: **pass**

## Freshness check

`git diff --name-only 4c9ebc8..HEAD -- . ':!conductor'` is empty: no
non-conductor file changed after the final phase checkpoint. Under §5 freshness
reuse, all configured verification layers are inherited from the Phase 5
primary independent verification at checkpoint `4c9ebc8` (recorded in
`conductor/tracks/20261227-native-lifecycle-version-doctor/verification/phase-5.md`
under `## Primary verification`), which ran the complete configured chain
synchronously in the foreground on this exact code tree with exit code `0`.

## Command and result

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle manifest --check && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle compare-native-lifecycle --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m gdtools_oracle addon-assets --check && GODOT_BIN=/tmp/opencode/godot/Godot_v4.8-stable_linux.x86_64 compat/.venv/bin/python -m unittest discover -s compat/tests && git diff --exit-code main -- gd-tools
```

- Exit code: `0`
- Source: `verification/phase-5.md` (`## Primary verification`), checkpoint `4c9ebc8`

| Layer | Result | Summary |
| --- | --- | --- |
| Blood check / lint / test / build | pass | `ok: check`; advice-only lint (0 warnings); `321` tests passed, `0` failed; `blood/.blood/bin/gdtools` built |
| Corpus manifest | pass | `487` corpus entries |
| Golden verification | pass | `482` goldens, `0` mismatches |
| `compare-native` | pass | `98` CLI contract vectors, `0` mismatches |
| `compare-native-test-runner` | pass | `20` vectors, `0` mismatches |
| `compare-native-lifecycle` | pass | `34` vectors across all 7 suites (`version`, `doctor`, `init`, `addons`, `clean`, `install-hooks`, `completion`), `0` mismatches, `profile: native` |
| `addon-assets --check` | pass | `gd-tools-coverage` and `gd-tools-test` byte-identical to snapshot |
| Compat unittest + real Godot 4.8 | pass | `Ran 140 tests — OK` with pinned `GODOT_BIN` |
| Snapshot integrity | pass | `git diff --exit-code main -- gd-tools` clean |

## Acceptance criteria coverage

- AC-1..AC-9 (native version, doctor, init, addons, clean, install-hooks,
  completion, autoload): exercised by the 34-vector lifecycle comparator and
  the 321 Blood unit tests; per-phase evidence in `phase-2.md`..`phase-4.md`.
- AC-10 (goldens, normalization, CI enforcement of all six comparators plus
  `addon-assets --check`, RM-27 closed): verified by `manifest --check`,
  `verify`, `compare-native-lifecycle`, `.github/workflows/ci.yml` wiring, and
  doc reconciliation.
- AC-11 (full configured verification, Godot integration, read-only snapshot
  untouched): verified by the complete chain above.
