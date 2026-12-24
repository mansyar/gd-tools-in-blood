"""Tests for the generated bundled addon module (P3.T1.1).

These tests are the offline proof that the committed Blood module embeds
the nine upstream addon files byte for byte, in
``NATIVE_TEST_ADDON_FILES`` order, and that regeneration is
deterministic.
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from gdtools_oracle import paths
from gdtools_oracle.addon_assets import (
    ADDON_MODULE_PATH,
    BLOOD_PACKAGE_MANIFEST_PATH,
    addon_asset_digests,
    addon_file_names,
    addon_source_dir,
    addon_version,
    blood_package_version,
    build_addon_assets_module,
    extract_embedded_assets,
    verify_addon_assets,
    write_addon_assets_module,
)

_VERSION_RE = re.compile(
    r"priv fn bundled_addon_version\(\) -> str \{\n"
    r'    "(?P<literal>[^"]*)"\n'
    r"\}\n"
)


def _committed_module() -> str:
    """Read the committed generated module."""
    return (
        paths.installed_repo_root() / ADDON_MODULE_PATH
    ).read_text(encoding="utf-8")


def _committed_addon_files() -> dict:
    """Load the committed test-runner addon golden entries."""
    path = (
        paths.installed_repo_root()
        / paths.TEST_RUNNER_GOLDEN_DIR
        / "baseline.json"
    )
    baseline = json.loads(path.read_text(encoding="utf-8"))
    return baseline["addon_files"]


class AddonAssetsModuleTests(unittest.TestCase):
    """The generated module mirrors the upstream snapshot exactly."""

    def test_generation_is_deterministic(self) -> None:
        first = build_addon_assets_module()
        second = build_addon_assets_module()
        self.assertEqual(first, second)
        self.assertTrue(first.endswith("}\n"))
        self.assertNotIn("\r", first)

    def test_module_declares_snapshot_order(self) -> None:
        names = [name for name, _ in extract_embedded_assets(
            build_addon_assets_module()
        )]
        self.assertEqual(names, list(addon_file_names()))
        self.assertEqual(len(names), 9)

    def test_embedded_bytes_equal_snapshot(self) -> None:
        digests = addon_asset_digests()
        for name, payload in extract_embedded_assets(
            build_addon_assets_module()
        ):
            snapshot = (addon_source_dir() / name).read_bytes()
            self.assertEqual(payload, snapshot, name)
            self.assertEqual(
                hashlib.sha256(payload).hexdigest(),
                digests[name]["sha256"],
                name,
            )
            self.assertEqual(len(payload), digests[name]["size"], name)

    def test_committed_module_matches_snapshot_hashes(self) -> None:
        digests = addon_asset_digests()
        extracted = extract_embedded_assets(_committed_module())
        self.assertEqual(
            [name for name, _ in extracted], list(addon_file_names())
        )
        for name, payload in extracted:
            self.assertEqual(
                hashlib.sha256(payload).hexdigest(),
                digests[name]["sha256"],
                name,
            )

    def test_committed_bytes_match_recorded_golden(self) -> None:
        committed = _committed_addon_files()
        for name, payload in extract_embedded_assets(_committed_module()):
            record = committed[f"addons/gd-tools-test/{name}"]
            self.assertEqual(
                hashlib.sha256(payload).hexdigest(),
                record["sha256"],
                name,
            )
            self.assertEqual(len(payload), record["size"], name)

    def test_committed_version_marker_is_blood_package_version(self) -> None:
        """The marker is the Blood package version, not upstream's.

        Stamping ``0.1.0`` instead of ``gd_tools.__version__`` is a
        deliberate divergence from the upstream Python installer (spec
        FR-13, plan P3.T1.2); the nine ``.gd`` assets stay byte-identical
        and are covered by the tests above.
        """
        expected = f"{addon_version()}\n"
        self.assertEqual(expected, "0.1.0\n")
        self.assertEqual(blood_package_version(), "0.1.0")
        manifest = (
            paths.installed_repo_root() / BLOOD_PACKAGE_MANIFEST_PATH
        ).read_text(encoding="utf-8")
        self.assertIn('version: "0.1.0"', manifest)
        match = _VERSION_RE.search(_committed_module())
        self.assertIsNotNone(match)
        self.assertEqual(match.group("literal"), "0.1.0\\n")
        upstream = _committed_addon_files()[
            "addons/gd-tools-test/_version.txt"
        ]
        self.assertNotEqual(
            hashlib.sha256(expected.encode("utf-8")).hexdigest(),
            upstream["sha256"],
        )

    def test_committed_module_is_current(self) -> None:
        self.assertEqual(_committed_module(), build_addon_assets_module())
        report = verify_addon_assets(paths.installed_repo_root())
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["errors"], [])

    def test_verification_detects_drift_and_gaps(self) -> None:
        module = _committed_module()
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / ADDON_MODULE_PATH
            missing = verify_addon_assets(root)
            self.assertEqual(missing["status"], "error")
            self.assertEqual(
                missing["errors"][0]["code"], "addon_module_missing"
            )

            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(module + "\n", encoding="utf-8")
            stale = verify_addon_assets(root)
            self.assertEqual(stale["status"], "error")
            codes = {error["code"] for error in stale["errors"]}
            self.assertIn("addon_module_stale", codes)

            target.write_text(
                module.replace("gd_tools_mock.gd", "gd_tools_other.gd"),
                encoding="utf-8",
            )
            reordered = verify_addon_assets(root)
            self.assertEqual(reordered["status"], "error")
            codes = {error["code"] for error in reordered["errors"]}
            self.assertIn("addon_module_order", codes)

    def test_write_is_idempotent(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = write_addon_assets_module(root)
            self.assertTrue(first["written"])
            second = write_addon_assets_module(root)
            self.assertFalse(second["written"])
            self.assertEqual(
                (root / ADDON_MODULE_PATH).read_text(encoding="utf-8"),
                build_addon_assets_module(),
            )
