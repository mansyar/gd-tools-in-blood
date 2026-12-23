"""Tests for lock parsing and environment verification."""

from __future__ import annotations

import importlib.metadata
import tempfile
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.environment import (
    LockedDependency,
    canonicalize_name,
    check_environment,
    compare_installed_versions,
    parse_requirements_lock,
)
from gdtools_oracle.errors import OracleError


class RequirementsLockTests(unittest.TestCase):
    """The lock file is exact-pinned, hash-pinned, and complete."""

    def test_real_lock_pins_gdtoolkit_4_8_0_with_both_hashes(self) -> None:
        root = paths.installed_repo_root()
        dependencies = parse_requirements_lock(
            root / "compat" / "requirements.lock"
        )
        by_name = {
            canonicalize_name(dep.name): dep for dep in dependencies
        }
        self.assertIn("gdtoolkit", by_name)
        gdtoolkit = by_name["gdtoolkit"]
        self.assertEqual(gdtoolkit.version, "4.8.0")
        self.assertIn(
            "b11d8fe5549d1b31361e323d51d5a5bb359010c12f3a3472c3c838fb0eee90fb",
            gdtoolkit.hashes,
        )
        self.assertIn(
            "357813d4802f12284451ed242ced779a5f11682f0310879e40149729d6812d61",
            gdtoolkit.hashes,
        )
        for dependency in dependencies:
            self.assertTrue(dependency.hashes)
            for value in dependency.hashes:
                self.assertEqual(len(value), 64)
        self.assertEqual(by_name["lark"].version, "1.2.2")
        self.assertEqual(by_name["radon"].version, "6.0.1")
        self.assertEqual(by_name["docopt-ng"].version, "0.9.0")
        self.assertEqual(by_name["pydantic"].version, "2.14.4")

    def test_missing_lock_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(OracleError) as raised:
                parse_requirements_lock(Path(tmp) / "missing.lock")
            self.assertEqual(raised.exception.code, "lock_missing")

    def test_unpinned_requirement_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "requirements.lock"
            lock.write_text(
                "gdtoolkit>=4.8.0 \\\n"
                "    --hash=sha256:" + "0" * 64 + "\n",
                encoding="utf-8",
            )
            with self.assertRaises(OracleError) as raised:
                parse_requirements_lock(lock)
            self.assertEqual(raised.exception.code, "lock_invalid")

    def test_missing_hash_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "requirements.lock"
            lock.write_text("gdtoolkit==4.8.0\n", encoding="utf-8")
            with self.assertRaises(OracleError) as raised:
                parse_requirements_lock(lock)
            self.assertEqual(raised.exception.code, "lock_invalid")

    def test_invalid_hash_length_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "requirements.lock"
            lock.write_text(
                "gdtoolkit==4.8.0 \\\n    --hash=sha256:abc123\n",
                encoding="utf-8",
            )
            with self.assertRaises(OracleError) as raised:
                parse_requirements_lock(lock)
            self.assertEqual(raised.exception.code, "lock_invalid")

    def test_duplicate_requirement_rejected(self) -> None:
        digest = "0" * 64
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "requirements.lock"
            lock.write_text(
                f"PyYAML==6.0.5 --hash=sha256:{digest}\n"
                f"pyyaml==6.0.5 --hash=sha256:{digest}\n",
                encoding="utf-8",
            )
            with self.assertRaises(OracleError) as raised:
                parse_requirements_lock(lock)
            self.assertEqual(raised.exception.code, "lock_invalid")

    def test_multiple_hashes_and_continuations_parsed(self) -> None:
        first = "a" * 64
        second = "b" * 64
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "requirements.lock"
            lock.write_text(
                "# comment\n"
                "pydantic-core==2.50.5 \\\n"
                f"    --hash=sha256:{first} \\\n"
                f"    --hash=sha256:{second}\n",
                encoding="utf-8",
            )
            deps = parse_requirements_lock(lock)
            self.assertEqual(len(deps), 1)
            self.assertEqual(deps[0].hashes, (first, second))


class EnvironmentCheckTests(unittest.TestCase):
    """Environment checks detect mismatches and verify the live venv."""

    def test_compare_installed_versions_reports_mismatch_and_missing(
        self,
    ) -> None:
        deps = (
            LockedDependency("click", "8.5.1", ("0" * 64,)),
            LockedDependency("watchdog", "7.1.1", ("0" * 64,)),
        )

        def getter(name: str) -> str:
            if name == "click":
                return "8.4.0"
            raise importlib.metadata.PackageNotFoundError(name)

        errors = compare_installed_versions(deps, version_getter=getter)
        codes = {error["code"] for error in errors}
        self.assertEqual(codes, {"version_mismatch", "package_missing"})

    def test_live_environment_is_pinned_and_imports_snapshot(self) -> None:
        report = check_environment()
        self.assertEqual(report["status"], "ok", report["errors"])
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["pins"]["gdtoolkit"], "4.8.0")
        self.assertEqual(
            report["imports"]["gdtoolkit"]["version"], "4.8.0"
        )
        self.assertTrue(report["imports"]["gdtoolkit"]["imported"])
        self.assertTrue(report["imports"]["gd_tools"]["imported"])
        self.assertEqual(
            report["imports"]["gd_tools"]["file"],
            "gd-tools/src/gd_tools/__init__.py",
        )
        self.assertEqual(
            report["imports"]["gd_tools"]["version"], "1.0.0"
        )
        self.assertTrue(report["imports"]["gdtools_oracle"]["imported"])

    def test_missing_lock_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = check_environment(Path(tmp))
            codes = {error["code"] for error in report["errors"]}
            self.assertEqual(report["status"], "error")
            self.assertIn("lock_missing", codes)
            self.assertIn("snapshot_path_mismatch", codes)
