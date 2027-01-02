"""Additive CLI parity vectors for Click ``--`` group reparse and root help.

The catalog in ``compat/fixtures/contract_additive/vectors.json`` defines opt-in
vectors pinning RM-20 + F8 behaviour against the live pinned Python/Click
oracle. Each vector has a committed golden in
``compat/goldens/contract_additive/<id>.json`` captured exclusively from the
pinned oracle (never from the Blood binary).

Every vector test asserts that the live pinned oracle reproduces its golden
byte-for-byte, then compares the built Blood binary to that same golden using
the frozen ``compare_native._run_vector`` comparator. Set
``GDTOOLS_NATIVE_COMPARE=0`` to skip the native binary comparison; set
``GDTOOLS_UPDATE_DASHDASH_GOLDENS=1`` to regenerate additive goldens from the
live pinned oracle. Frozen baselines and oracle sources are never written.
"""

from __future__ import annotations

import hashlib
import json
import os
import unittest
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.compare_native import _run_vector, load_contract_baseline
from gdtools_oracle.contract_baselines import _capture_cli_vector

ROOT = paths.installed_repo_root()
CATALOG_FILE = ROOT / "compat/fixtures/contract_additive/vectors.json"
GOLDEN_DIR = ROOT / "compat/goldens/contract_additive"
NATIVE_BINARY = ROOT / "blood/.blood/bin/gdtools"
FROZEN_BASELINE_FILE = ROOT / "compat/goldens/contract/baseline.json"
FROZEN_BASELINE_SHA256 = (
    "8da733b5d9b9c4482e593367931acd571631dbece3955ab53b71b56f0c25097d"
)
PINNED_VECTOR_COUNT = 98
SCHEMA_VERSION = 1
NATIVE_COMPARE_ENV = "GDTOOLS_NATIVE_COMPARE"
UPDATE_GOLDENS_ENV = "GDTOOLS_UPDATE_DASHDASH_GOLDENS"
VECTOR_TIMEOUT_SECONDS = 30
CAPTURE_SURFACES = ("exit_code", "stdout", "stderr")

REQUIRED_VECTOR_IDS: tuple[str, ...] = (
    "root_dashdash_json_equals",
    "root_dashdash_project_long",
    "root_dashdash_project_short",
    "root_dashdash_verbose",
    "root_dashdash_help",
    "root_dashdash_bogus",
    "root_dashdash_lint",
    "config_dashdash_dashdash",
    "config_dashdash_help",
    "config_dashdash_bogus",
    "root_json_dashdash_json_equals",
    "root_json_project_dashdash_json_equals",
    "root_help_exact_stdout",
    "root_json_dashdash_project_eq_missing",
    "root_json_dashdash_project_missing",
    "root_json_dashdash_short_project_missing",
    "human_dashdash_project_eq_missing",
    "human_dashdash_project_missing",
    "root_json_project_eq_dashdash_help",
    "root_json_project_dashdash_dashdash_help",
)


def _load_catalog() -> dict[str, Any]:
    """Load and structurally validate the additive vector catalog."""
    catalog = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    if catalog.get("schema_version") != SCHEMA_VERSION:
        raise ValueError("unsupported additive catalog schema_version")
    fixtures = catalog["fixtures"]
    compare_modes = catalog["compare_modes"]
    specs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for entry in catalog["vectors"]:
        vector_id = entry["id"]
        if vector_id in seen:
            raise ValueError(f"duplicate additive vector id: {vector_id}")
        seen.add(vector_id)
        spec = dict(entry)
        spec["category"] = entry["group"]
        spec["fixture"] = fixtures[entry["fixture"]]
        spec["compare"] = compare_modes[entry["compare"]]
        spec["golden"] = GOLDEN_DIR / f"{vector_id}.json"
        specs.append(spec)
    catalog["specs"] = specs
    return catalog


CATALOG = _load_catalog()
SPECS: tuple[dict[str, Any], ...] = tuple(CATALOG["specs"])


def _capture(spec: dict[str, Any]) -> dict[str, Any]:
    """Capture one vector's expected streams from the pinned Python oracle."""
    return _capture_cli_vector(spec)["expected"]


def _golden_record(
    spec: dict[str, Any],
    capture: dict[str, Any],
) -> dict[str, Any]:
    """Build a deterministic additive golden document."""
    return {
        "argv": list(spec["argv"]),
        "capture": capture,
        "description": spec["description"],
        "fixture": spec["fixture"],
        "group": spec["group"],
        "phase": CATALOG["phase"],
        "schema_version": SCHEMA_VERSION,
        "vector_id": spec["id"],
    }


def _write_golden(spec: dict[str, Any]) -> None:
    """Write one additive golden captured from the live pinned oracle."""
    capture = _capture(spec)
    record = _golden_record(spec, capture)
    spec["golden"].write_text(
        json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def regenerate_goldens() -> None:
    """Regenerate all additive goldens from the pinned Python oracle."""
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    for spec in SPECS:
        _write_golden(spec)


def _load_golden(spec: dict[str, Any]) -> dict[str, Any]:
    """Read and validate one committed additive golden document."""
    golden = json.loads(spec["golden"].read_text(encoding="utf-8"))
    if golden.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"{spec['id']}: unsupported golden schema_version")
    if golden.get("vector_id") != spec["id"]:
        raise ValueError(f"{spec['id']}: golden vector_id mismatch")
    if golden.get("argv") != spec["argv"]:
        raise ValueError(f"{spec['id']}: golden argv mismatch")
    if golden.get("fixture") != spec["fixture"]:
        raise ValueError(f"{spec['id']}: golden fixture mismatch")
    capture = golden["capture"]
    if not all(surface in capture for surface in CAPTURE_SURFACES):
        raise ValueError(f"{spec['id']}: golden capture missing surfaces")
    return capture


def _native_vector(
    spec: dict[str, Any],
    capture: dict[str, Any],
) -> dict[str, Any]:
    """Build a vector accepted by ``compare_native._run_vector``."""
    return {
        "id": spec["id"],
        "fixture": spec["fixture"],
        "cwd": spec["cwd"],
        "argv": list(spec["argv"]),
        "compare": dict(spec["compare"]),
        "expected": capture,
    }


class ContractAdditiveDashdashTests(unittest.TestCase):
    """Pinned-oracle and native-binary parity for additive dashdash vectors."""

    def test_catalog_covers_required_parity_groups(self) -> None:
        """Catalog covers required after-``--``, config, JSON and help cases."""
        ids = {spec["id"] for spec in SPECS}
        self.assertTrue(set(REQUIRED_VECTOR_IDS).issubset(ids))
        self.assertEqual(len(ids), len(SPECS))
        help_spec = next(
            spec
            for spec in SPECS
            if spec["id"] == "root_help_exact_stdout"
        )
        self.assertEqual(help_spec["argv"], ["--help"])
        self.assertEqual(help_spec["compare"]["stdout"], "exact")
        self.assertEqual(help_spec["compare"]["stderr"], "exact")

    def test_frozen_baseline_and_oracle_invariance(self) -> None:
        """Frozen 98-vector baseline and oracle digest remain intact."""
        digest = hashlib.sha256(
            FROZEN_BASELINE_FILE.read_bytes()
        ).hexdigest()
        self.assertEqual(digest, FROZEN_BASELINE_SHA256)
        baseline = load_contract_baseline(ROOT)
        self.assertEqual(len(baseline["cli_vectors"]), PINNED_VECTOR_COUNT)


def _make_vector_test(spec: dict[str, Any]):
    """Build one unittest method comparing live oracle, golden and native."""

    def test_vector(self: unittest.TestCase) -> None:
        capture = _load_golden(spec)
        self.assertEqual(_capture(spec), capture)
        if os.environ.get(NATIVE_COMPARE_ENV) == "0":
            return
        if not NATIVE_BINARY.is_file():
            self.skipTest(f"native binary not built: {NATIVE_BINARY}")
        mismatches = _run_vector(
            NATIVE_BINARY,
            _native_vector(spec, capture),
            VECTOR_TIMEOUT_SECONDS,
        )
        self.assertEqual(mismatches, [])

    return test_vector


for _spec in SPECS:
    setattr(
        ContractAdditiveDashdashTests,
        f"test_vector_{_spec['id']}",
        _make_vector_test(_spec),
    )


if os.environ.get(UPDATE_GOLDENS_ENV) == "1":
    regenerate_goldens()


if __name__ == "__main__":
    unittest.main()
