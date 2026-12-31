# Phase 2 Verification — Dependency graph, change mapping, and watch scope

- Track: `20270101-native-watch-and-check-workflow` (RM-11 — Implement native watch mode and combined check workflow)
- Phase: 2 — Dependency graph, change mapping, and watch scope
- Date: 2027-01-01
- Branch: `feat/20270101-native-watch-and-check-workflow`
- Base commit: `a99494e`
- Head commit: `625f215`
- Result: **verified**

## Commands

| Layer | Command | Exit | Summary |
| --- | --- | --- | --- |
| Static check | `cd blood && blood check` | 0 | `ok: check` |
| Lint | `cd blood && blood lint` | 0 | Advice-only findings (pre-existing workspace + `needless_clone`); no `warning` or `error` findings |
| Blood unit tests | `cd blood && blood test` | 0 | `ok listed=0 picked=479 executed=223 passed=479 failed=0 skipped=0 refused=0 cached=256` |
| Native build | `cd blood && blood build gdtools.main -o .blood/bin/gdtools` | 0 | `ok: built gdtools.main -> .blood/bin/gdtools` |
| Native test-runner oracle | `compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools` | 0 | `checked=19`, `mismatches=[]`, `status=ok` |
| Compat unittest suite | `compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | `Ran 258 tests ... OK (skipped=21)`, including 17 additive watch-graph tests |
| Exact verification command | `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests` | 0 | All layers passed synchronously |

## Acceptance criteria

| ID | Criterion | Evidence | Status |
| --- | --- | --- | --- |
| FR-6 | Port `watch/scope.py`, `watch/dep_graph.py`, `watch/mapping.py` semantics: `.gd` `preload`/`load`/`extends`/`class_name`, `.tscn`/`.tres` `[ext_resource]`, `project.godot` autoloads; discovery-order transitive suite selection; global config selects all suites; non-runtime ignored; unmapped runtime falls back to full suite with upstream notice | `blood/packages/gdtools/watch_dep_graph.blood`, `blood/packages/gdtools/watch_mapping.blood`, `blood/packages/gdtools/watch_scope.blood`; `watch_dep_graph_tests.blood`, `watch_mapping_tests.blood`; `compat/fixtures/watch_graph/vectors.json` and goldens; `compat/tests/test_watch_graph_additive.py` | pass |
| FR-7 | Watch `.gd`, `.tscn`, `.tres`, root `project.godot` with `WATCH_EXCLUDES`, sorted project-relative POSIX paths, `modified`/`created`/`moved` triggering a run and `deleted` ignored | `watch_scope.blood` (`watch_excludes`, `is_watched_path`, `resolve_watched_files`, `classify_event`, `WatchAction`), `watch_scope_tests.blood`; additive vectors `scope_watched_paths`, `scope_resolved_files`, `scope_events`, `scope_excluded_vcs` | pass (scope and event classification; native event source/debounce in Phase 3) |
| AC-5 | Editing a helper `.gd`, `.tscn`, or `.tres` selects all transitively dependent suites; editing `project.godot` or `gd-tools.toml` selects all suites; non-runtime edits ignored; unmapped runtime path falls back to full suite with upstream notice | Blood unit tests in `watch_dep_graph_tests.blood` and `watch_mapping_tests.blood`; additive vectors `graph_direct_and_transitive`, `graph_reverse_and_impacted`, `graph_cycle_and_affected`, `mapping_classify`, `mapping_sibling_and_stem`, `mapping_global_config`, `mapping_transitive`, `mapping_unmapped`, `mapping_empty`; `test_upstream_notices_match_blood_contract` | pass |
| AC-6 | Watch scope honors suffixes and `WATCH_EXCLUDES`; atomic-save `moved` events trigger runs; `deleted` events ignored; bursts coalesce via 0.5s debounce and changes during a run produce one immediate follow-up run | `watch_scope_tests.blood` (`scope_events`, `watch_excludes`, `is_watched_path`, `resolve_watched_files`) and additive `scope_*` vectors cover scope suffixes, excludes, and event classification; debounce/coalescing is Phase 3 | partial for phase 2 (scope/event portion verified; watch-loop coalescing out of phase scope) |
| NFR-1 | Pure logic deterministic and injectable (clock, key source, event source, output sink) | Sorted watched-file snapshots, lexicographically sorted graph queries, discovery-order suite selection, fixed-order exclusion handling, pinned golden parity across isolated temp project roots in all 14 additive vectors | pass |

## Evidence paths

- `blood/packages/gdtools/watch_scope.blood` — `WATCH_EXCLUDES`, `WatchAction`, `is_watched_path`, `resolve_watched_files`, `classify_event`
- `blood/packages/gdtools/watch_dep_graph.blood` — `DependencyGraph`, `normalize_res_path`, parsing (`preload`/`load`/`extends`/`class_name`, `[ext_resource]`, autoloads), transitive `forward_dependencies`/`reverse_dependents`/`impacted_nodes`/`affected_suites`, `refresh`, `build_dependency_graph`
- `blood/packages/gdtools/watch_mapping.blood` — `ChangeSelection`, `map_changed_file`, `classify_changed_paths`, `select_for_changes`, `select_suites_for_changes`, upstream notices
- `blood/packages/gdtools/watch_scope_tests.blood`, `watch_dep_graph_tests.blood`, `watch_mapping_tests.blood` — 14 Blood unit tests
- `compat/fixtures/watch_graph/project/` — deterministic fixture project with scripts, scenes, resources, autoloads, cycles, and excluded paths
- `compat/fixtures/watch_graph/vectors.json` and `compat/fixtures/watch_graph/goldens/` — 14 additive vectors with pinned expectations and Python-oracle goldens
- `compat/tests/test_watch_graph_additive.py` — 17 unittest cases (catalog/golden integrity, upstream notice contract, per-vector parity)

## Deviations

- None. All changes stayed within `Touches`.

## Notes

- Phase 2 functions are declared `priv fn` within the `gdtools` package so Phase 3 can wire them into production without triggering `unwired_export` lint warnings; tests in the same package reach them directly.
- `dep_traverse` and `impacted_nodes` sort their results lexicographically and `affected_suites`/`select_for_changes` preserve suite discovery order, satisfying NFR-1 while matching upstream selection semantics.
- `blood lint` emits only pre-existing `advice` findings (including `needless_clone` in the new files) and exits 0.

## Primary verification

Command: `(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools) && compat/.venv/bin/python -m gdtools_oracle compare-native-test-runner --binary blood/.blood/bin/gdtools && compat/.venv/bin/python -m unittest discover -s compat/tests`
Exit code: 0
Result: `blood check` ok; `blood lint` advice-only (no errors); `blood test` `ok listed=0 picked=479 executed=223 passed=479 failed=0 skipped=0 refused=0 cached=256`; `blood build` ok; `compare-native-test-runner` `checked=19, mismatches=[]`; compat unittest `Ran 258 tests ... OK (skipped=21)`. Checkpoint: `306f69f`.
