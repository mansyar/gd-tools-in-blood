# Additive coverage parity fixtures

This directory holds the Phase 1 additive coverage contract for the
`20261229-native-coverage-planner-and-reporters` track. It is additive only:
the 13 pinned goldens in `compat/goldens/coverage/` and the upstream snapshot
in `gd-tools/` remain byte-stable and unmodified.

## Contents

- `inventory.json` — inventory of the 13 pinned coverage-plan goldens
  (SHA-256, byte size, plan version/point counts) and the upstream coverage
  CLI/helper surface that later phases port to Blood.
- `vectors.json` — catalog of 39 additive parity vectors with pinned oracle
  expectations, capability gates, and normalization settings.
- `projects/` — deterministic fixture projects (GDScript sources, Godot
  project files, pinned plan/data/baseline documents, and a deterministic
  `fake_godot` stand-in for the playtest collector path).

## Pinning and replay

`compat/tests/test_coverage_additive_vectors.py` captures every vector from
the pinned Python oracle (`compat/.venv/bin/python -m gd_tools`) and compares
each capture byte-for-byte against
`compat/goldens/coverage_additive/<vector_id>.json`. Captures normalize only
the isolated work directory path (`<WORK>`), advisory
`baseline_meta.saved_at` timestamps (`<TIMESTAMP>`), and `mtime_ns` values
(`<MTIME_NS>`); parser caches, `__pycache__`, and the
`plan.meta.json` cache sidecar are excluded.

Native comparison is gated on `GDTOOLS_NATIVE_COMPARE=1` **and** on a runtime
capability probe of `blood/.blood/bin/gdtools` (for example
`gdtools coverage report --help`). Vectors whose capability is not yet present
in the native binary are skipped, so the contract stays green while progressively
tightening across phases 2–7. Later verification commands can select coverage
tests with `unittest discover -s compat/tests -k coverage`.

To regenerate goldens and refresh the pinned-golden inventory after an
intentional fixture change, set `GDTOOLS_UPDATE_COVERAGE_GOLDENS=1` when
running the coverage additive test module.
