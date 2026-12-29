"""Opt-in additive vectors pinning the RM-21 sorted-order divergence.

The fixture tree in ``compat/fixtures/discovery_order/`` is a mixed-case nested
project with hidden/ignored directories and a ``.gd``/``.gdshader``/``.tscn``
mix. Every ``.gd`` file emits exactly one deterministic ``unused-variable``
lint error, so ``lint --no-cache -j 1 --report-format json`` exposes discovery
order byte-for-byte in ``errors[].file``.

Goldens in ``compat/goldens/discovery_order_additive/`` are derived from the
pinned Python oracle with per-directory ``os.walk`` sorting (the same
sorted-order oracle traversal used for the 20 immutable pinned discovery
cases). When ``GDTOOLS_NATIVE_COMPARE=1``, the built native binary is compared
to those goldens byte-exact on ``exit_code``, ``stdout``, and ``stderr``.
No pinned fixture, golden, or baseline is modified. Goldens must be committed;
regeneration is only performed via the explicit ``--regenerate`` entry point.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from gdtools_oracle import paths
from gdtools_oracle.compare_native import _subprocess_env
from gdtools_oracle.contract_baselines import (
    _invoke_snapshot_cli,
    discover_gd_files_many,
    normalize_output,
)

VECTORS_PATH = Path("compat/fixtures/discovery_order/vectors.json")
GOLDEN_DIR = Path("compat/goldens/discovery_order_additive")
FIXTURE_DIR = Path("compat/fixtures/discovery_order")
NATIVE_BINARY = Path("blood/.blood/bin/gdtools")
DEFAULT_TIMEOUT_SECONDS = 90
EXACT_COMPARE = {
    "exit_code": "exact",
    "stdout": "exact",
    "stderr": "exact",
}


def load_catalog(root: Path) -> dict[str, Any]:
    """Load the additive discovery-order vector catalog."""
    return json.loads((root / VECTORS_PATH).read_text(encoding="utf-8"))


def golden_path(root: Path, vector_id: str) -> Path:
    """Return the committed golden path for one vector."""
    return root / GOLDEN_DIR / f"{vector_id}.json"


@contextmanager
def sorted_walk() -> Iterator[None]:
    """Apply deterministic per-directory sorting to ``os.walk``.

    Mirrors ``_capture_discovery_case`` from the pinned contract baselines.
    """
    original_walk = os.walk

    def sorted_os_walk(top: Any, *args: Any, **kwargs: Any):
        for dir_root, dirs, files in original_walk(top, *args, **kwargs):
            dirs.sort()
            files.sort()
            yield dir_root, dirs, files

    os.walk = sorted_os_walk
    try:
        yield
    finally:
        os.walk = original_walk


def _relativize(path: str) -> str:
    """Convert a normalized discovery path to a fixture-relative POSIX path."""
    for prefix in ("<TEMP_DIR>/work/", "./"):
        if path.startswith(prefix):
            path = path[len(prefix) :]
    return path.replace(os.sep, "/")


def capture_sorted_oracle_vector(
    spec: dict[str, Any], work: Path, temp_base: Path
) -> dict[str, Any]:
    """Capture one vector from the sorted-order pinned Python oracle."""
    with sorted_walk():
        observed = _invoke_snapshot_cli(spec["argv"], work, temp_base)
        previous_cwd = Path.cwd()
        os.chdir(work)
        try:
            api_files = discover_gd_files_many(spec["discovery_paths"])
        finally:
            os.chdir(previous_cwd)
    stdout = observed["stdout"]
    payload = json.loads(stdout)
    order = [issue["file"] for issue in payload["errors"]]
    expected_relative = list(spec["expected_relative_files"])
    assert [_relativize(path) for path in api_files] == expected_relative, (
        f"{spec['id']}: sorted API discovery order diverged"
    )
    assert [_relativize(path) for path in order] == expected_relative, (
        f"{spec['id']}: sorted CLI error order diverged"
    )
    return {
        "id": spec["id"],
        "description": spec["description"],
        "argv": list(spec["argv"]),
        "cwd": spec["cwd"],
        "discovery_paths": list(spec["discovery_paths"]),
        "compare": dict(EXACT_COMPARE),
        "expected_relative_files": expected_relative,
        "discovery_files": order,
        "expected": {
            "exit_code": observed["exit_code"],
            "stdout": observed["stdout"],
            "stderr": observed["stderr"],
        },
    }


def materialize_fixture(root: Path, work: Path) -> None:
    """Copy the physical fixture tree into an isolated working directory.

    Git refuses to track a nested ``.git`` directory, so the ignored VCS
    directory is materialized explicitly in every isolated copy.
    """
    shutil.copytree(root / FIXTURE_DIR, work, dirs_exist_ok=True)
    (work / ".git").mkdir(parents=True, exist_ok=True)
    (work / ".git" / "ignored_vcs.gd").write_text(
        "extends Node\n\nfunc compute_vcs(x: int) -> int:\n"
        "\tvar unused_vcs: int = 42\n\treturn x\n",
        encoding="utf-8",
    )


def load_committed_golden(
    root: Path, spec: dict[str, Any]
) -> dict[str, Any]:
    """Return a committed additive golden; never create a missing one."""
    path = golden_path(root, spec["id"])
    assert path.is_file(), f"missing committed golden {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def derive_sorted_oracle_vector(
    root: Path, spec: dict[str, Any]
) -> dict[str, Any]:
    """Derive one vector from the sorted-order pinned Python oracle."""
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp).resolve()
        work = temp_base / "work"
        work.mkdir()
        materialize_fixture(root, work)
        return capture_sorted_oracle_vector(spec, work, temp_base)


def regenerate_committed_goldens(root: Path) -> list[str]:
    """Explicitly regenerate all committed additive discovery-order goldens."""
    catalog = load_catalog(root)
    written: list[str] = []
    for spec in catalog["vectors"]:
        derived = derive_sorted_oracle_vector(root, spec)
        path = golden_path(root, spec["id"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(derived, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        written.append(spec["id"])
    return written


def run_native_vector(
    binary: Path, spec: dict[str, Any], work: Path, temp_base: Path
) -> dict[str, Any]:
    """Run the native binary on an isolated fixture copy."""
    completed = subprocess.run(
        [str(binary), *spec["argv"]],
        cwd=str(work),
        env=_subprocess_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=DEFAULT_TIMEOUT_SECONDS,
    )
    return {
        "exit_code": completed.returncode,
        "stdout": normalize_output(completed.stdout, temp_base),
        "stderr": normalize_output(completed.stderr, temp_base),
    }


class DiscoveryOrderVectorTests(unittest.TestCase):
    """Verify the accepted sorted-order divergence and its additive goldens."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.root = paths.installed_repo_root()
        cls.catalog = load_catalog(cls.root)
        cls.binary = cls.root / NATIVE_BINARY
        cls.goldens = {
            spec["id"]: load_committed_golden(cls.root, spec)
            for spec in cls.catalog["vectors"]
        }

    def test_committed_goldens_exist(self) -> None:
        for spec in self.catalog["vectors"]:
            with self.subTest(vector=spec["id"]):
                self.assertTrue(
                    golden_path(self.root, spec["id"]).is_file(),
                    f"missing committed golden {spec['id']}",
                )

    def test_goldens_derive_from_sorted_order_oracle(self) -> None:
        for spec in self.catalog["vectors"]:
            with self.subTest(vector=spec["id"]):
                derived = derive_sorted_oracle_vector(self.root, spec)
                self.assertEqual(self.goldens[spec["id"]], derived)

    def test_order_exclusions_and_dedup_assertions(self) -> None:
        excluded = (".godot/", ".git/", ".gd-tools/", "addons/")
        for spec in self.catalog["vectors"]:
            golden = self.goldens[spec["id"]]
            relative = [_relativize(path) for path in golden["discovery_files"]]
            self.assertEqual(relative, spec["expected_relative_files"])
            self.assertEqual(len(relative), len(set(relative)))
            for path in relative:
                self.assertTrue(path.lower().endswith(".gd"))
                self.assertFalse(
                    any(f"/{name}/" in f"/{path}" for name in excluded)
                )
        root_relative = [
            _relativize(path)
            for path in self.goldens["discovery_order_root_json"][
                "discovery_files"
            ]
        ]
        self.assertIn("ignored_by_gitignore.gd", root_relative)
        self.assertIn("Upper.GD", root_relative)
        self.assertNotIn("Alpha/Inner/deep.gdshader", root_relative)
        self.assertNotIn("Alpha/Inner/deep.tscn", root_relative)

    @unittest.skipUnless(
        os.environ.get("GDTOOLS_NATIVE_COMPARE") == "1",
        "set GDTOOLS_NATIVE_COMPARE=1 to run the native binary comparator",
    )
    def test_native_binary_matches_sorted_oracle_byte_exact(self) -> None:
        self.assertTrue(
            self.binary.is_file(), f"native binary missing: {self.binary}"
        )
        for spec in self.catalog["vectors"]:
            golden = self.goldens[spec["id"]]
            with self.subTest(vector=spec["id"]):
                with tempfile.TemporaryDirectory() as tmp:
                    temp_base = Path(tmp).resolve()
                    work = temp_base / "work"
                    work.mkdir()
                    materialize_fixture(self.root, work)
                    actual = run_native_vector(
                        self.binary, spec, work, temp_base
                    )
                self.assertEqual(
                    actual["exit_code"], golden["expected"]["exit_code"]
                )
                self.assertEqual(
                    actual["stdout"], golden["expected"]["stdout"]
                )
                self.assertEqual(
                    actual["stderr"], golden["expected"]["stderr"]
                )
                self.assertEqual(
                    [
                        issue["file"]
                        for issue in json.loads(actual["stdout"])["errors"]
                    ],
                    golden["discovery_files"],
                )


def main(argv: list[str]) -> int:
    """Regenerate committed goldens explicitly, or run the unittest suite."""
    if "--regenerate" in argv:
        root = paths.installed_repo_root()
        written = regenerate_committed_goldens(root)
        print(f"regenerated {len(written)} additive discovery-order goldens")
        return 0
    unittest.main(argv=["test_discovery_order_vectors", *argv])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
