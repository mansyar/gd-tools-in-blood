"""Consolidated additive watch/check contract vectors (FR-11, AC-9).

Every vector in ``compat/fixtures/watch_check_contract/vectors.json`` is
captured from the pinned ``gd-tools`` Python snapshot with Click's
``CliRunner`` and committed as a golden under
``compat/goldens/watch_check_additive/``. Pinned baseline SHA-256 digests in
the catalog guard the frozen contract corpus and baseline files against
accidental modification.

Pinned-oracle drift and golden integrity are checked on every test run.
Setting ``GDTOOLS_NATIVE_COMPARE=1`` additionally replays every vector against
the compiled native binary ``blood/.blood/bin/gdtools`` and compares exit
code, stdout, and stderr byte-for-byte after documented temp-path
normalization. Setting ``GDTOOLS_UPDATE_WATCH_CHECK_GOLDENS=1`` regenerates
the additive goldens from the pinned Python oracle.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from unittest import mock

from gdtools_oracle import paths
from gdtools_oracle.contract_baselines import (
    CONSOLE_COLUMNS,
    _invoke_snapshot_cli,
    materialize_fixture,
    normalize_output,
)
from gd_tools.test_results import TestDetail, TestResult

UPDATE_ENV = "GDTOOLS_UPDATE_WATCH_CHECK_GOLDENS"
NATIVE_COMPARE_ENV = "GDTOOLS_NATIVE_COMPARE"

GROUPS = (
    "help",
    "watch_options",
    "changed_options",
    "check_validation",
    "check_config_errors",
    "check_pipeline",
    "check_reports",
)


def repository_root() -> Path:
    """Return the repository checkout root."""
    return paths.installed_repo_root()


def load_catalog(root: Path) -> dict[str, Any]:
    """Load the consolidated additive watch/check vector catalog."""
    path = root / "compat" / "fixtures" / "watch_check_contract" / "vectors.json"
    return json.loads(path.read_text(encoding="utf-8"))


def golden_path(root: Path, catalog: dict[str, Any], vector_id: str) -> Path:
    """Return the committed golden path for a vector."""
    return root / catalog["goldens_root"] / f"{vector_id}.json"


def native_environment(root: Path, work: Path) -> dict[str, str]:
    """Build a deterministic environment for native binary replay."""
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in {"CI", "GODOT_BIN", "PYTHONPATH", "VIRTUAL_ENV"}
    }
    env.update(
        {
            "COLUMNS": CONSOLE_COLUMNS,
            "GD_TOOLS_NO_UPDATE_CHECK": "1",
            "HOME": str(work),
            "LANG": "C",
            "LC_ALL": "C",
            "NO_COLOR": "1",
            "PATH": f"{root / 'compat' / '.venv' / 'bin'}:/usr/bin:/bin",
            "PYTHONDONTWRITEBYTECODE": "1",
            "TERM": "dumb",
        }
    )
    return env


@contextmanager
def deterministic_failing_test_stage():
    """Replace the Godot test stage with a deterministic failing pinned result.

    A live failing Godot run stamps a timestamp-derived artifact directory into
    the report, so pinning its exact bytes as a golden is impossible. The
    lint-error-then-test-failure exit-code contract is captured from the real
    pinned `check` CLI with only the test runner mocked.
    """

    def fake_run_native_test_command(_config, **_kwargs):
        return TestResult(
            total=1,
            passed=0,
            failed=1,
            skipped=0,
            duration=0.0,
            junit_xml_path=None,
            coverage_data_path=None,
            stdout="",
            stderr="",
            artifact_index_path=None,
            test_details=[
                TestDetail(
                    suite="test_fail",
                    name="test_deliberate_failure",
                    status="fail",
                    duration=0.0,
                    message="assert_true",
                    diagnostics={},
                )
            ],
        )

    with mock.patch(
        "gd_tools.commands.check.run_native_test_command",
        side_effect=fake_run_native_test_command,
    ):
        yield


def capture_cli_vector(
    root: Path, catalog: dict[str, Any], vector: dict[str, Any], temp_base: Path
) -> dict[str, Any]:
    """Capture one vector from the pinned Python oracle."""
    work = temp_base / "work"
    work.mkdir(parents=True, exist_ok=True)
    materialize_fixture(work, catalog["fixtures"][vector["fixture"]])
    if vector.get("oracle_mock_test"):
        with deterministic_failing_test_stage():
            return _invoke_snapshot_cli(vector["argv"], work, temp_base)
    return _invoke_snapshot_cli(vector["argv"], work, temp_base)


def capture_native_vector(
    root: Path, catalog: dict[str, Any], vector: dict[str, Any], temp_base: Path
) -> dict[str, Any]:
    """Capture one vector from the compiled native binary."""
    work = temp_base / "work"
    work.mkdir(parents=True, exist_ok=True)
    materialize_fixture(work, catalog["fixtures"][vector["fixture"]])
    binary = root / catalog["native_binary"]
    completed = subprocess.run(
        [str(binary), *vector["argv"]],
        cwd=work,
        env=native_environment(root, work),
        capture_output=True,
        timeout=60,
        check=False,
    )
    return {
        "exit_code": completed.returncode,
        "stdout": normalize_output(completed.stdout, temp_base),
        "stderr": normalize_output(completed.stderr, temp_base),
    }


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
        "phase": catalog["phase"],
        "group": vector["group"],
        "description": vector["description"],
        "fixture": vector["fixture"],
        "argv": vector["argv"],
        "capture": capture,
    }


def prune_stale_goldens(root: Path, catalog: dict[str, Any]) -> None:
    """Remove additive goldens that no longer match a catalog vector."""
    golden_dir = root / catalog["goldens_root"]
    if not golden_dir.is_dir():
        return
    known = {vector["id"] for vector in catalog["vectors"]}
    for path in golden_dir.glob("*.json"):
        if path.stem not in known:
            path.unlink()


ROOT = repository_root()
CATALOG = load_catalog(ROOT)
VECTORS = CATALOG["vectors"]
VECTOR_BY_ID = {vector["id"]: vector for vector in VECTORS}


if os.environ.get(UPDATE_ENV) == "1":
    prune_stale_goldens(ROOT, CATALOG)


class TestWatchCheckContractVectors(unittest.TestCase):
    """Pinned-oracle goldens, baseline byte-stability, and native parity."""

    maxDiff = None

    def test_catalog_integrity(self) -> None:
        """Vector IDs are unique and reference declared fixtures and groups."""
        self.assertEqual(len(VECTORS), len(VECTOR_BY_ID))
        for vector in VECTORS:
            self.assertIn(vector["group"], GROUPS)
            self.assertIn(vector["fixture"], CATALOG["fixtures"])
            self.assertTrue(vector["description"])
            self.assertTrue(vector["argv"])
        self.assertGreaterEqual(len(VECTORS), 20)

    def test_pinned_baselines_byte_stable(self) -> None:
        """Frozen corpus and baseline files match the catalog SHA-256 digests."""
        pinned = CATALOG["pinned_baselines"]
        self.assertGreaterEqual(len(pinned), 7)
        for relative_path, expected_sha256 in sorted(pinned.items()):
            path = ROOT / relative_path
            self.assertTrue(path.is_file(), f"missing pinned baseline: {path}")
            actual_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(actual_sha256, expected_sha256, relative_path)

    def test_every_vector_has_a_pinned_golden(self) -> None:
        """All catalog vectors have committed oracle goldens and no stale goldens."""
        if os.environ.get(UPDATE_ENV) == "1":
            return
        for vector in VECTORS:
            path = golden_path(ROOT, CATALOG, vector["id"])
            self.assertTrue(path.is_file(), f"missing golden: {path}")
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(doc["vector_id"], vector["id"])
            self.assertEqual(doc["phase"], CATALOG["phase"])
            self.assertEqual(doc["group"], vector["group"])
            self.assertEqual(doc["description"], vector["description"])
            self.assertEqual(doc["fixture"], vector["fixture"])
            self.assertEqual(doc["argv"], vector["argv"])
        actual_ids = {
            p.stem for p in (ROOT / CATALOG["goldens_root"]).glob("*.json")
        }
        self.assertEqual(actual_ids, set(VECTOR_BY_ID))


def make_vector_test(vector: dict[str, Any]):
    """Build a per-vector unittest method."""

    def test_vector(self: TestWatchCheckContractVectors) -> None:
        golden_file = golden_path(ROOT, CATALOG, vector["id"])
        with tempfile.TemporaryDirectory(prefix="gdtools-watch-check-oracle-") as tmp:
            oracle_capture = capture_cli_vector(ROOT, CATALOG, vector, Path(tmp))
        if os.environ.get(UPDATE_ENV) == "1":
            golden_file.parent.mkdir(parents=True, exist_ok=True)
            golden_file.write_text(
                json.dumps(
                    golden_document(ROOT, CATALOG, vector, oracle_capture),
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
                encoding="utf-8",
            )
            return
        golden = json.loads(golden_file.read_text(encoding="utf-8"))
        self.assertEqual(oracle_capture, golden["capture"], "pinned oracle drift")
        if os.environ.get(NATIVE_COMPARE_ENV) != "1":
            return
        binary = ROOT / CATALOG["native_binary"]
        if not binary.is_file():
            self.skipTest(f"native binary not built: {binary}")
        with tempfile.TemporaryDirectory(prefix="gdtools-watch-check-native-") as tmp:
            native_capture = capture_native_vector(ROOT, CATALOG, vector, Path(tmp))
        if vector.get("oracle_mock_test"):
            # The live Godot test stage emits a timestamp-derived artifact hash
            # and a distinct pre-existing stage-status representation, so assert
            # the exit-code contract rather than byte-for-byte parity.
            self.assertEqual(native_capture["exit_code"], 2, native_capture)
            report = json.loads(native_capture["stdout"])
            self.assertEqual(report["exit_code"], 2, report)
            self.assertIn("lint", report["error_stages"], report)
            return
        self.assertEqual(native_capture, golden["capture"])

    test_vector.__name__ = f"test_vector_{vector['id']}"
    return test_vector


for _vector in VECTORS:
    setattr(
        TestWatchCheckContractVectors,
        f"test_vector_{_vector['id']}",
        make_vector_test(_vector),
    )


if __name__ == "__main__":
    unittest.main()
