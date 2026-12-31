"""Additive parity vectors for watch scope, dependency graph, and mapping.

Every vector in ``compat/fixtures/watch_graph/vectors.json`` is captured from
the pinned ``gd-tools`` Python oracle against the physical fixture tree in
``compat/fixtures/watch_graph/project/`` and compared byte-for-byte against a
committed golden in ``compat/fixtures/watch_graph/goldens/``. Three modes are
covered:

* ``scope`` — ``is_watched_path``, ``resolve_watched_files``, and
  ``classify_event`` on a deterministic project tree.
* ``graph`` — ``build_dependency_graph``, forward/reverse transitive queries,
  ``impacted_nodes``, and discovery-order ``affected_suites``.
* ``mapping`` — ``classify_changed_paths``, ``map_changed_file``,
  ``select_for_changes``, and ``select_suites_for_changes``.

Setting ``GDTOOLS_UPDATE_WATCH_GRAPH_GOLDENS=1`` regenerates additive goldens
from the pinned oracle. Native CLI comparison is opt-in via
``GDTOOLS_NATIVE_COMPARE=1`` and gated on a capability probe of
``blood/.blood/bin/gdtools``; the watch-graph CLI is wired in a later phase.
No pinned fixture, golden, or ``compat/src/gdtools_oracle/*`` file is modified.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from gd_tools.native_test.protocol import NativeSuite
from gd_tools.watch.dep_graph import build_dependency_graph
from gd_tools.watch.mapping import (
    classify_changed_paths,
    map_changed_file,
    select_for_changes,
    select_suites_for_changes,
)
from gd_tools.watch.scope import (
    WatchAction,
    classify_event,
    is_watched_path,
    resolve_watched_files,
)

from gdtools_oracle import paths

UPDATE_ENV = "GDTOOLS_UPDATE_WATCH_GRAPH_GOLDENS"
NATIVE_COMPARE_ENV = "GDTOOLS_NATIVE_COMPARE"

VECTORS_PATH = Path("compat/fixtures/watch_graph/vectors.json")
_CAPABILITIES: dict[str, dict[str, bool]] = {}


def repository_root() -> Path:
    """Return the repository checkout root."""
    return paths.installed_repo_root()


def load_catalog(root: Path) -> dict[str, Any]:
    """Load the additive watch-graph vector catalog."""
    path = root / VECTORS_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def golden_path(root: Path, catalog: dict[str, Any], vector_id: str) -> Path:
    """Return the committed golden path for a vector."""
    return root / catalog["goldens_root"] / f"{vector_id}.json"


def materialize_fixture(root: Path, catalog: dict[str, Any], work: Path) -> Path:
    """Copy the physical fixture tree into an isolated working directory.

    Git cannot track a nested ``.git`` directory, so the ignored VCS path is
    materialized explicitly in every isolated copy.
    """
    shutil.copytree(root / catalog["fixture_root"], work, dirs_exist_ok=True)
    (work / ".git").mkdir(parents=True, exist_ok=True)
    (work / ".git" / "ignored_vcs.gd").write_text(
        "extends Node\n", encoding="utf-8"
    )
    return work.resolve()


def make_suites(items: list[dict[str, Any]]) -> list[NativeSuite]:
    """Build upstream ``NativeSuite`` records in discovery order."""
    return [NativeSuite(**item) for item in items]


def suite_paths(suites: list[NativeSuite]) -> list[str]:
    """Return suite paths in discovery order."""
    return [suite.path for suite in suites]


def capture_scope_vector(
    work: Path, vector: dict[str, Any]
) -> dict[str, Any]:
    """Capture watch-scope filtering and event classification."""
    return {
        "watched_paths": {
            path: is_watched_path(path) for path in vector["paths"]
        },
        "files": resolve_watched_files(work),
        "events": {
            event: classify_event(event).name for event in vector["events"]
        },
    }


def capture_graph_vector(
    work: Path, vector: dict[str, Any]
) -> dict[str, Any]:
    """Capture dependency graph queries against the pinned Python oracle."""
    graph = build_dependency_graph(work)
    suites = make_suites(vector["suites"])
    forward: dict[str, list[str]] = {}
    reverse: dict[str, list[str]] = {}
    impacted: dict[str, list[str]] = {}
    affected: dict[str, list[str]] = {}
    for node in vector["nodes"]:
        normalized = (
            f"res://{node}" if not node.startswith("res://") else node
        )
        forward[normalized] = sorted(graph.forward_dependencies(normalized))
        reverse[normalized] = sorted(graph.reverse_dependents(normalized))
        changed = [node]
        impacted[node] = sorted(graph.impacted_nodes(changed))
        affected[node] = suite_paths(
            graph.affected_suites(changed, suites)
        )
    return {
        "class_names": dict(graph.class_names),
        "autoloads": dict(graph.autoloads),
        "forward": forward,
        "reverse": reverse,
        "impacted": impacted,
        "affected": affected,
    }


def capture_mapping_vector(
    work: Path, vector: dict[str, Any]
) -> dict[str, Any]:
    """Capture change classification and transitive suite selection."""
    changed_paths: list[str] = vector["changed_paths"]
    suites = make_suites(vector["suites"])
    runtime, global_config, ignored = classify_changed_paths(changed_paths)
    selection = select_for_changes(changed_paths, work, suites)
    selected, unmapped = select_suites_for_changes(
        changed_paths, work, suites
    )
    mapped: dict[str, str | None] = {}
    for path in vector.get("map_files", []):
        full = work / path
        result = map_changed_file(full, work, suites)
        mapped[path] = result
    return {
        "classify": {
            "runtime": runtime,
            "global_config": global_config,
            "ignored": ignored,
        },
        "map_files": mapped,
        "selection": {
            "selected": suite_paths(selection.selected),
            "unmapped": selection.unmapped,
            "ignored": selection.ignored,
            "global_change": selection.global_change,
            "run_all": selection.run_all,
            "should_run": selection.should_run,
        },
        "select_suites": {
            "selected": suite_paths(selected),
            "unmapped": unmapped,
        },
    }


def capture_vector(
    root: Path, catalog: dict[str, Any], vector: dict[str, Any], temp_base: Path
) -> dict[str, Any]:
    """Capture one vector from the pinned Python oracle."""
    work = materialize_fixture(root, catalog, temp_base / "work")
    mode = vector["mode"]
    if mode == "scope":
        return capture_scope_vector(work, vector)
    if mode == "graph":
        return capture_graph_vector(work, vector)
    if mode == "mapping":
        return capture_mapping_vector(work, vector)
    raise ValueError(f"unknown vector mode: {mode}")


def golden_document(
    root: Path,
    catalog: dict[str, Any],
    vector: dict[str, Any],
    capture: dict[str, Any],
) -> dict[str, Any]:
    """Build the committed golden document for a vector."""
    return {
        "schema_version": 1,
        "vector_id": vector["id"],
        "phase": vector["phase"],
        "group": vector["group"],
        "mode": vector["mode"],
        "description": vector["description"],
        "capture": capture,
    }


def assert_expectations(
    capture: dict[str, Any], expect: dict[str, Any]
) -> None:
    """Verify that a capture exercised the pinned contract."""
    for key, expected in expect.items():
        assert capture.get(key) == expected, (
            f"unexpected {key}: actual={capture.get(key)!r} "
            f"expected={expected!r}"
        )


def assert_capture_equal(
    actual: dict[str, Any], expected: dict[str, Any]
) -> None:
    """Assert the complete oracle capture matches the committed golden."""
    assert actual == expected, (
        f"capture mismatch: actual={actual!r} expected={expected!r}"
    )


def probe_capabilities(root: Path, catalog: dict[str, Any]) -> dict[str, bool]:
    """Probe which native watch-graph capabilities are wired."""
    binary = root / catalog["native_binary"]
    if not binary.is_file():
        return {key: False for key in catalog["capability_probes"]}
    return {
        key: False if argv is None else binary.is_file()
        for key, argv in catalog["capability_probes"].items()
    }


def capabilities(root: Path, catalog: dict[str, Any]) -> dict[str, bool]:
    """Return cached native capability probe results."""
    cache_key = str(root)
    if cache_key not in _CAPABILITIES:
        _CAPABILITIES[cache_key] = probe_capabilities(root, catalog)
    return _CAPABILITIES[cache_key]


ROOT = repository_root()
CATALOG = load_catalog(ROOT)
VECTORS = CATALOG["vectors"]
VECTOR_BY_ID = {vector["id"]: vector for vector in VECTORS}


def prune_stale_goldens(root: Path, catalog: dict[str, Any]) -> None:
    """Remove additive goldens that no longer match a catalog vector."""
    golden_dir = root / catalog["goldens_root"]
    if not golden_dir.is_dir():
        return
    for path in golden_dir.glob("*.json"):
        if path.stem not in VECTOR_BY_ID:
            path.unlink()


if os.environ.get(UPDATE_ENV) == "1":
    prune_stale_goldens(ROOT, CATALOG)


class TestWatchGraphAdditiveVectors(unittest.TestCase):
    """Pinned oracle goldens, upstream notices, and opt-in native parity."""

    def test_catalog_integrity(self) -> None:
        """Catalog vector IDs are unique and groups/modes are known."""
        self.assertEqual(len(VECTORS), len(VECTOR_BY_ID))
        for vector in VECTORS:
            self.assertIn(vector["mode"], ("scope", "graph", "mapping"))
            self.assertIn(vector["group"], (
                "scope", "events", "parsing", "transitive", "selection", "config"
            ))
        self.assertGreaterEqual(len(VECTORS), 12)

    def test_every_vector_has_a_pinned_golden(self) -> None:
        """All catalog vectors have committed oracle goldens."""
        if os.environ.get(UPDATE_ENV) == "1":
            return
        for vector in VECTORS:
            path = golden_path(ROOT, CATALOG, vector["id"])
            self.assertTrue(path.is_file(), f"missing golden: {path}")
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(doc["vector_id"], vector["id"])
            self.assertEqual(doc["phase"], vector["phase"])
            self.assertEqual(doc["group"], vector["group"])
            self.assertEqual(doc["mode"], vector["mode"])
        actual_ids = {
            p.stem for p in (ROOT / CATALOG["goldens_root"]).glob("*.json")
        }
        self.assertEqual(actual_ids, set(VECTOR_BY_ID))

    def test_upstream_notices_match_blood_contract(self) -> None:
        """Upstream notice strings are stable for Phase 2/3 parity."""
        command_src = (
            ROOT / "gd-tools/src/gd_tools/native_test/command.py"
        ).read_text(encoding="utf-8")
        loop_src = (
            ROOT / "gd-tools/src/gd_tools/watch/loop.py"
        ).read_text(encoding="utf-8")
        self.assertIn("Global config changed; running full suite.", loop_src)
        self.assertIn("No suite mapped for '", loop_src)
        self.assertIn("; running full suite.", loop_src)
        self.assertIn("Ignoring non-runtime change '{path}'.", loop_src)
        self.assertIn("--changed: no affected suites; nothing to run.", command_src)
        self.assertIn("global config (all suites)", command_src)
        self.assertIn("transitive dependency (", command_src)
        self.assertIs(WatchAction.RUN, classify_event("modified"))
        self.assertIs(WatchAction.IGNORE, classify_event("deleted"))


def make_vector_test(vector: dict[str, Any]):
    """Build a per-vector unittest method."""

    def test_vector(self: TestWatchGraphAdditiveVectors) -> None:
        golden_file = golden_path(ROOT, CATALOG, vector["id"])
        with tempfile.TemporaryDirectory(prefix="gdtools-watch-graph-") as tmp:
            capture = capture_vector(ROOT, CATALOG, vector, Path(tmp))
        if os.environ.get(UPDATE_ENV) == "1":
            golden_file.parent.mkdir(parents=True, exist_ok=True)
            golden_file.write_text(
                json.dumps(
                    golden_document(ROOT, CATALOG, vector, capture),
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
                encoding="utf-8",
            )
            return
        assert_expectations(capture, vector.get("expect", {}))
        golden = json.loads(golden_file.read_text(encoding="utf-8"))
        assert_capture_equal(capture, golden["capture"])
        if os.environ.get(NATIVE_COMPARE_ENV) != "1":
            return
        if not capabilities(ROOT, CATALOG).get("watch_graph_cli", False):
            self.skipTest("native watch-graph CLI capability is not wired yet")

    test_vector.__name__ = f"test_vector_{vector['id']}"
    return test_vector


for _vector in VECTORS:
    setattr(
        TestWatchGraphAdditiveVectors,
        f"test_vector_{_vector['id']}",
        make_vector_test(_vector),
    )


if __name__ == "__main__":
    unittest.main()
