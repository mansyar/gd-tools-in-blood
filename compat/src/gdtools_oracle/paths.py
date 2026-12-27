"""Path and provenance constants for the compatibility oracle harness."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

ROOT_ENV_VAR = "GDTOOLS_ORACLE_ROOT"
MANIFEST_PATH = Path("compat/corpus/manifest.json")
FORMATTER_GOLDEN_DIR = Path("compat/goldens/formatter")
PARSER_GOLDEN_DIR = Path("compat/goldens/parser")
LINTER_GOLDEN_DIR = Path("compat/goldens/linter")
COVERAGE_GOLDEN_DIR = Path("compat/goldens/coverage")
CONTRACT_GOLDEN_DIR = Path("compat/goldens/contract")
TEST_RUNNER_GOLDEN_DIR = Path("compat/goldens/test_runner")
LIFECYCLE_GOLDEN_DIR = Path("compat/goldens/lifecycle")
LIFECYCLE_FIXTURE_DIR = Path("compat/fixtures/lifecycle")
GD_TOOLS_ROOT = "gd-tools"
VENDORED_CORPUS_ROOT = "compat/corpus/upstream-gdtoolkit-4.8.0"

GDTOOLS_SNAPSHOT: dict[str, Any] = {
    "id": "gd-tools",
    "mode": "in-place-read-only",
    "root": GD_TOOLS_ROOT,
    "repository": "https://github.com/mansyar/gd-tools",
    "commit": "1d8cbac3a9b11d8de90f8b698a460575f3c0800d",
    "license": "MIT",
    "license_source": "gd-tools/pyproject.toml",
    "file_pattern": "**/*.gd",
}

UPSTREAM_GDTOOLKIT: dict[str, Any] = {
    "id": "upstream-gdtoolkit-4.8.0",
    "mode": "vendored",
    "root": VENDORED_CORPUS_ROOT,
    "repository": "https://github.com/Scony/godot-gdscript-toolkit",
    "tag": "4.8.0",
    "commit": "79bd258d3c048e842403088708f82365e8fefd8f",
    "tarball": "gdtoolkit-4.8.0.tar.gz",
    "tarball_sha256": (
        "576937381e2b08113717321541678f72820fee0d4bc2d82a66d6eae09c71ac7e"
    ),
    "license": "MIT",
    "license_path": (
        "compat/corpus/upstream-gdtoolkit-4.8.0/LICENSE"
    ),
    "notice_path": (
        "compat/corpus/upstream-gdtoolkit-4.8.0/PROVENANCE.md"
    ),
    "file_pattern": "**/*.gd",
}

GDTOOLKIT_PIN = "4.8.0"
GDTOOLKIT_COMMIT = "79bd258d3c048e842403088708f82365e8fefd8f"


def installed_repo_root() -> Path:
    """Return the repository root containing this installed package.

    Returns:
        Absolute path to the repository checkout.
    """
    return Path(__file__).resolve().parents[3]


def resolve_root() -> Path:
    """Return the corpus root, honoring ``GDTOOLS_ORACLE_ROOT``.

    Returns:
        Absolute path used to resolve corpus and manifest paths.
    """
    override = os.environ.get(ROOT_ENV_VAR)
    if override:
        return Path(override).resolve()
    return installed_repo_root()
