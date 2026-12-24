"""Tests for the generated bundled addon modules (P1.T1.1).

These tests are the offline proof that the committed Blood modules embed
the upstream addon files byte for byte, in the pinned ``gd_tools.init``
order, and that regeneration is deterministic. Both managed addons are
covered: the nine-file native test addon and the two-file coverage addon.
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
    ADDON_SPECS,
    BLOOD_PACKAGE_MANIFEST_PATH,
    COVERAGE_ADDON,
    TEST_ADDON,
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

# Snapshot digests pinned for the coverage addon (spec FR-2): the deployed
# bytes must equal the read-only upstream snapshot exactly.
COVERAGE_PINNED_DIGESTS = {
    "coverage.gd": (
        "4c991eb3035c85e6dcb010a9502a0b2f1a13e4f1be12d922fb7fffd9fc24d237",
        21634,
    ),
    "coverage_core.gd": (
        "227aece5e13b9bfd7696588ac1212ee22bc31d571c1a362813c218c882c35914",
        22301,
    ),
}


def _committed_module(spec=TEST_ADDON) -> str:
    """Read one committed generated module."""
    return (
        paths.installed_repo_root() / spec.module_path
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


def _version_literal(module_text: str, fn_name: str) -> str:
    """Return the raw version literal of one generated ``*_version`` fn."""
    pattern = re.compile(
        r"priv fn " + re.escape(fn_name) + r"\(\) -> str \{\n"
        r'    "(?P<literal>[^"]*)"\n'
        r"\}\n"
    )
    match = pattern.search(module_text)
    if match is None:
        raise AssertionError(f"no version literal for {fn_name}")
    return match.group("literal")


class AddonAssetsModuleTests(unittest.TestCase):
    """The generated modules mirror the upstream snapshot exactly."""

    def test_generation_is_deterministic(self) -> None:
        for spec in ADDON_SPECS:
            first = build_addon_assets_module(spec)
            second = build_addon_assets_module(spec)
            self.assertEqual(first, second, spec.key)
            self.assertTrue(first.endswith("}\n"), spec.key)
            self.assertNotIn("\r", first, spec.key)

    def test_module_declares_snapshot_order(self) -> None:
        expected_counts = {
            TEST_ADDON.key: 9,
            COVERAGE_ADDON.key: 2,
        }
        for spec in ADDON_SPECS:
            names = [
                name
                for name, _ in extract_embedded_assets(
                    build_addon_assets_module(spec)
                )
            ]
            self.assertEqual(names, list(addon_file_names(spec)), spec.key)
            self.assertEqual(
                len(names), expected_counts[spec.key], spec.key
            )

    def test_embedded_bytes_equal_snapshot(self) -> None:
        for spec in ADDON_SPECS:
            digests = addon_asset_digests(spec)
            for name, payload in extract_embedded_assets(
                build_addon_assets_module(spec)
            ):
                snapshot = (addon_source_dir(spec) / name).read_bytes()
                self.assertEqual(payload, snapshot, name)
                self.assertEqual(
                    hashlib.sha256(payload).hexdigest(),
                    digests[name]["sha256"],
                    name,
                )
                self.assertEqual(
                    len(payload), digests[name]["size"], name
                )

    def test_committed_module_matches_snapshot_hashes(self) -> None:
        for spec in ADDON_SPECS:
            digests = addon_asset_digests(spec)
            extracted = extract_embedded_assets(_committed_module(spec))
            self.assertEqual(
                [name for name, _ in extracted],
                list(addon_file_names(spec)),
                spec.key,
            )
            for name, payload in extracted:
                self.assertEqual(
                    hashlib.sha256(payload).hexdigest(),
                    digests[name]["sha256"],
                    name,
                )

    def test_coverage_digests_match_pinned_snapshot(self) -> None:
        """The coverage bytes match the digests pinned in the spec.

        FR-2: the deployed ``coverage.gd`` and ``coverage_core.gd`` must be
        byte-identical to the pinned upstream snapshot.
        """
        digests = addon_asset_digests(COVERAGE_ADDON)
        self.assertEqual(set(digests), set(COVERAGE_PINNED_DIGESTS))
        for name, (sha256, size) in COVERAGE_PINNED_DIGESTS.items():
            self.assertEqual(digests[name]["sha256"], sha256, name)
            self.assertEqual(digests[name]["size"], size, name)

    def test_committed_bytes_match_recorded_golden(self) -> None:
        committed = _committed_addon_files()
        for name, payload in extract_embedded_assets(
            _committed_module(TEST_ADDON)
        ):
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
        FR-4, plan P3.T1.2); the ``.gd`` assets stay byte-identical and
        are covered by the tests above.
        """
        expected = f"{addon_version()}\n"
        self.assertEqual(expected, "0.1.0\n")
        self.assertEqual(blood_package_version(), "0.1.0")
        manifest = (
            paths.installed_repo_root() / BLOOD_PACKAGE_MANIFEST_PATH
        ).read_text(encoding="utf-8")
        self.assertIn('version: "0.1.0"', manifest)
        literal = _version_literal(
            _committed_module(TEST_ADDON), "bundled_addon_version"
        )
        self.assertEqual(literal, "0.1.0\\n")
        upstream = _committed_addon_files()[
            "addons/gd-tools-test/_version.txt"
        ]
        self.assertNotEqual(
            hashlib.sha256(expected.encode("utf-8")).hexdigest(),
            upstream["sha256"],
        )

    def test_coverage_version_marker_is_blood_package_version(self) -> None:
        """The coverage marker diverges from upstream the same way."""
        expected = f"{addon_version()}\n"
        literal = _version_literal(
            _committed_module(COVERAGE_ADDON),
            "bundled_coverage_addon_version",
        )
        self.assertEqual(literal, "0.1.0\\n")
        self.assertEqual(expected, "0.1.0\n")

    def test_committed_module_is_current(self) -> None:
        for spec in ADDON_SPECS:
            self.assertEqual(
                _committed_module(spec), build_addon_assets_module(spec)
            )
        report = verify_addon_assets(paths.installed_repo_root())
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["errors"], [])
        self.assertEqual(
            set(report["addons"]), {spec.key for spec in ADDON_SPECS}
        )

    def test_verification_detects_drift_and_gaps(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = verify_addon_assets(root)
            self.assertEqual(missing["status"], "error")
            missing_messages = [
                error["message"]
                for error in missing["errors"]
                if error["code"] == "addon_module_missing"
            ]
            for spec in ADDON_SPECS:
                self.assertTrue(
                    any(
                        spec.module_path.as_posix() in message
                        for message in missing_messages
                    ),
                    spec.key,
                )

            write_addon_assets_module(root)
            self.assertEqual(verify_addon_assets(root)["status"], "ok")

            for spec in ADDON_SPECS:
                target = root / spec.module_path
                original = target.read_text(encoding="utf-8")

                target.write_text(original + "\n", encoding="utf-8")
                stale = verify_addon_assets(root)
                self.assertEqual(stale["status"], "error")
                self.assertIn(
                    "addon_module_stale",
                    {error["code"] for error in stale["errors"]},
                )

                reordered = original.replace(
                    addon_file_names(spec)[0], "gd_tools_other.gd"
                )
                self.assertNotEqual(reordered, original, spec.key)
                target.write_text(reordered, encoding="utf-8")
                report = verify_addon_assets(root)
                self.assertEqual(report["status"], "error")
                self.assertIn(
                    "addon_module_order",
                    {error["code"] for error in report["errors"]},
                )

                target.write_text(original, encoding="utf-8")
                self.assertEqual(
                    verify_addon_assets(root)["status"], "ok", spec.key
                )

    def test_write_is_idempotent(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = write_addon_assets_module(root)
            self.assertTrue(first["written"])
            second = write_addon_assets_module(root)
            self.assertFalse(second["written"])
            for spec in ADDON_SPECS:
                self.assertTrue(first["addons"][spec.key]["written"])
                self.assertFalse(second["addons"][spec.key]["written"])
                self.assertEqual(
                    (root / spec.module_path).read_text(encoding="utf-8"),
                    build_addon_assets_module(spec),
                )
