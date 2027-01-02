"""Additive parity vectors for the legacy ``gdtools migrate`` workflow.

Every vector in ``compat/fixtures/migrate/vectors.json`` is captured from the
pinned ``gd-tools`` snapshot with Click's ``CliRunner`` and committed as a
golden in ``compat/goldens/migrate_additive/``. Each vector is replayed against
the compiled native binary ``blood/.blood/bin/gdtools`` and compared
byte-for-byte on exit code, stdout, stderr, and post-invocation file contents
after documented temp-path normalization. Frozen contract baselines under
``compat/goldens/contract/`` are never modified.

Setting ``GDTOOLS_UPDATE_MIGRATE_GOLDENS=1`` regenerates the additive goldens
from the pinned Python oracle. Setting ``GDTOOLS_NATIVE_COMPARE=0`` skips the
native replay comparison.
"""

from __future__ import annotations

import contextlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.contract_baselines import (
    CONSOLE_COLUMNS,
    _invoke_snapshot_cli,
    materialize_fixture,
    normalize_output,
)

UPDATE_ENV = "GDTOOLS_UPDATE_MIGRATE_GOLDENS"
NATIVE_COMPARE_ENV = "GDTOOLS_NATIVE_COMPARE"
GROUPS = (
    "options",
    "usage_errors",
    "config_errors",
    "no_findings",
    "discovery",
    "read_only",
    "config_only",
    "apply",
)


def repository_root() -> Path:
    """Return the repository checkout root."""
    return paths.installed_repo_root()


def load_catalog(root: Path) -> dict[str, Any]:
    """Load the additive migrate vector catalog."""
    path = root / "compat" / "fixtures" / "migrate" / "vectors.json"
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


def vector_work(work: Path, vector: dict[str, Any]) -> Path:
    """Return the invocation cwd for a vector."""
    cwd_rel = vector.get("cwd", ".")
    return work if cwd_rel == "." else work / cwd_rel


def after_files_snapshot(
    work: Path, vector: dict[str, Any], temp_base: Path
) -> dict[str, str | None]:
    """Capture normalized contents of files named in ``after_files``."""
    result: dict[str, str | None] = {}
    for rel in vector.get("after_files", []):
        path = work / rel
        result[rel] = (
            normalize_output(path.read_bytes(), temp_base)
            if path.is_file()
            else None
        )
    return result


def capture_record(
    capture: dict[str, Any],
    vector: dict[str, Any],
    after_files: dict[str, str | None],
) -> dict[str, Any]:
    """Build a comparable record for one vector invocation."""
    record: dict[str, Any] = {"capture": capture}
    if "after_files" in vector:
        record["after_files"] = after_files
    return record


@contextlib.contextmanager
def oracle_terminal_environment():
    """Keep TERM non-dumb so Rich honors the report's fixed 100-column width.

    Rich's ``Console(force_terminal=True, width=100)`` falls back to 80 columns
    when ``TERM=dumb``. The native binary always uses the declared 100-column
    report width, so both implementations must see a non-dumb terminal.
    """
    previous = os.environ.get("TERM")
    os.environ["TERM"] = "xterm"
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("TERM", None)
        else:
            os.environ["TERM"] = previous


def capture_cli_vector(
    root: Path, catalog: dict[str, Any], vector: dict[str, Any], temp_base: Path
) -> dict[str, Any]:
    """Capture one vector from the pinned Python oracle."""
    work = temp_base / "work"
    work.mkdir(parents=True, exist_ok=True)
    materialize_fixture(work, catalog["fixtures"][vector["fixture"]])
    with oracle_terminal_environment():
        capture = _invoke_snapshot_cli(
            vector["argv"], vector_work(work, vector), temp_base
        )
    return capture_record(
        capture, vector, after_files_snapshot(work, vector, temp_base)
    )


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
        cwd=vector_work(work, vector),
        env=native_environment(root, work),
        capture_output=True,
        timeout=60,
        check=False,
    )
    capture = {
        "exit_code": completed.returncode,
        "stdout": normalize_output(completed.stdout, temp_base),
        "stderr": normalize_output(completed.stderr, temp_base),
    }
    return capture_record(
        capture, vector, after_files_snapshot(work, vector, temp_base)
    )


def golden_document(
    root: Path,
    catalog: dict[str, Any],
    vector: dict[str, Any],
    record: dict[str, Any],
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
        "cwd": vector.get("cwd", "."),
        **record,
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


class TestMigrateAdditiveVectors(unittest.TestCase):
    """Pinned oracle goldens and native byte-for-byte parity checks."""

    maxDiff = None

    def test_catalog_integrity(self) -> None:
        """Vector IDs are unique and reference declared fixtures and groups."""
        self.assertEqual(len(VECTORS), len(VECTOR_BY_ID))
        for vector in VECTORS:
            self.assertIn(vector["group"], GROUPS)
            self.assertIn(vector["fixture"], CATALOG["fixtures"])
            for rel in vector.get("after_files", []):
                self.assertFalse(Path(rel).is_absolute(), rel)
        self.assertGreaterEqual(len(VECTORS), 24)

    def test_every_vector_has_a_pinned_golden(self) -> None:
        """All catalog vectors have committed oracle goldens."""
        if os.environ.get(UPDATE_ENV) == "1":
            return
        for vector in VECTORS:
            path = golden_path(ROOT, CATALOG, vector["id"])
            self.assertTrue(path.is_file(), f"missing golden: {path}")
            doc = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(doc["vector_id"], vector["id"])
            self.assertEqual(doc["phase"], CATALOG["phase"])
            self.assertEqual(doc["group"], vector["group"])
            self.assertEqual(doc["argv"], vector["argv"])
            self.assertEqual(doc["cwd"], vector.get("cwd", "."))
        actual_ids = {p.stem for p in (ROOT / CATALOG["goldens_root"]).glob("*.json")}
        self.assertEqual(actual_ids, set(VECTOR_BY_ID))


def make_vector_test(vector: dict[str, Any]):
    """Build a per-vector unittest method."""

    def test_vector(self: TestMigrateAdditiveVectors) -> None:
        golden_file = golden_path(ROOT, CATALOG, vector["id"])
        with tempfile.TemporaryDirectory(prefix="gdtools-migrate-oracle-") as tmp:
            oracle_record = capture_cli_vector(
                ROOT, CATALOG, vector, Path(tmp)
            )
        if os.environ.get(UPDATE_ENV) == "1":
            golden_file.parent.mkdir(parents=True, exist_ok=True)
            golden_file.write_text(
                json.dumps(
                    golden_document(ROOT, CATALOG, vector, oracle_record),
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
                encoding="utf-8",
            )
            return
        golden = json.loads(golden_file.read_text(encoding="utf-8"))
        expected = {
            key: golden[key]
            for key in ("capture", "after_files")
            if key in golden
        }
        self.assertEqual(oracle_record, expected, "pinned oracle drift")
        if os.environ.get(NATIVE_COMPARE_ENV) == "0":
            return
        binary = ROOT / CATALOG["native_binary"]
        if not binary.is_file():
            self.skipTest(f"native binary not built: {binary}")
        with tempfile.TemporaryDirectory(prefix="gdtools-migrate-native-") as tmp:
            native_record = capture_native_vector(
                ROOT, CATALOG, vector, Path(tmp)
            )
        self.assertEqual(native_record, expected)

    test_vector.__name__ = f"test_vector_{vector['id']}"
    return test_vector


for _vector in VECTORS:
    setattr(
        TestMigrateAdditiveVectors,
        f"test_vector_{_vector['id']}",
        make_vector_test(_vector),
    )


if __name__ == "__main__":
    unittest.main()
