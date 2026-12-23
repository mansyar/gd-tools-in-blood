"""Tests for corpus manifest generation and drift detection."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.manifest import (
    MANIFEST_SCHEMA_VERSION,
    build_manifest,
    check_manifest,
    load_manifest,
    manifest_counts,
    serialize_manifest,
    write_manifest,
)

try:
    from .support import make_corpus
except ImportError:
    from support import make_corpus


class ManifestTests(unittest.TestCase):
    """Manifest generation is deterministic and checks detect drift."""

    def test_generation_deterministic_and_relative_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            first = write_manifest(root)
            first_text = (
                root / paths.MANIFEST_PATH
            ).read_text(encoding="utf-8")
            second = write_manifest(root)
            second_text = (
                root / paths.MANIFEST_PATH
            ).read_text(encoding="utf-8")
            self.assertEqual(first, second)
            self.assertEqual(first_text, second_text)
            self.assertEqual(first_text, serialize_manifest(first))
            self.assertEqual(
                first["schema_version"], MANIFEST_SCHEMA_VERSION
            )
            self.assertEqual(
                manifest_counts(first),
                {
                    "gd-tools": 2,
                    "upstream-gdtoolkit-4.8.0": 2,
                    "total": 4,
                },
            )
            gd_paths = {
                record["path"]
                for record in first["sources"]["gd-tools"]["files"]
            }
            self.assertEqual(
                gd_paths,
                {
                    "gd-tools/src/gd_tools/addons/clean.gd",
                    "gd-tools/tests/fixtures/bad.gd",
                },
            )
            upstream = first["sources"]["upstream-gdtoolkit-4.8.0"]
            self.assertEqual(upstream["tag"], "4.8.0")
            self.assertEqual(
                upstream["commit"],
                "79bd258d3c048e842403088708f82365e8fefd8f",
            )
            self.assertEqual(len(upstream["license_sha256"]), 64)
            self.assertEqual(len(upstream["notice_sha256"]), 64)
            self.assertEqual(check_manifest(root), [])

    def test_detects_corrupt_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            target = root / "gd-tools/src/gd_tools/addons/clean.gd"
            target.write_text("extends Node2D\n", encoding="utf-8")
            errors = check_manifest(root)
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]["code"], "hash_mismatch")
            self.assertEqual(
                errors[0]["path"],
                "gd-tools/src/gd_tools/addons/clean.gd",
            )

    def test_detects_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            (root / "gd-tools/tests/fixtures/bad.gd").unlink()
            errors = check_manifest(root)
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]["code"], "missing_file")
            self.assertEqual(
                errors[0]["path"], "gd-tools/tests/fixtures/bad.gd"
            )

    def test_detects_new_unlisted_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            extra = root / "gd-tools/tests/fixtures/extra.gd"
            extra.write_text("extends Node\n", encoding="utf-8")
            errors = check_manifest(root)
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]["code"], "manifest_missing_entry")
            self.assertEqual(
                errors[0]["path"], "gd-tools/tests/fixtures/extra.gd"
            )

    def test_detects_missing_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            errors = check_manifest(root)
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]["code"], "manifest_missing")

    def test_detects_invalid_manifest_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            manifest_path = root / paths.MANIFEST_PATH
            manifest_path.parent.mkdir(parents=True, exist_ok=True)
            manifest_path.write_text("{not json", encoding="utf-8")
            errors = check_manifest(root)
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]["code"], "manifest_invalid")

    def test_detects_provenance_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            manifest = write_manifest(root)
            manifest["sources"]["gd-tools"]["commit"] = "0" * 40
            (root / paths.MANIFEST_PATH).write_text(
                json.dumps(manifest), encoding="utf-8"
            )
            errors = check_manifest(root)
            codes = {error["code"] for error in errors}
            self.assertIn("manifest_drift", codes)

    def test_detects_missing_license(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            (root / "compat/corpus/upstream-gdtoolkit-4.8.0/LICENSE").unlink()
            errors = check_manifest(root)
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]["code"], "license_missing")

    def test_detects_duplicate_manifest_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            manifest = write_manifest(root)
            files = manifest["sources"]["gd-tools"]["files"]
            files.append(dict(files[0]))
            (root / paths.MANIFEST_PATH).write_text(
                json.dumps(manifest), encoding="utf-8"
            )
            errors = check_manifest(root)
            codes = {error["code"] for error in errors}
            self.assertIn("manifest_invalid", codes)

    def test_real_corpus_counts_and_manifest_valid(self) -> None:
        root = paths.installed_repo_root()
        manifest = load_manifest(root)
        counts = manifest_counts(manifest)
        self.assertEqual(counts["gd-tools"], 107)
        self.assertEqual(counts["upstream-gdtoolkit-4.8.0"], 380)
        self.assertEqual(counts["total"], 487)
        self.assertEqual(check_manifest(root), [])
        self.assertEqual(
            build_manifest(root), manifest
        )
