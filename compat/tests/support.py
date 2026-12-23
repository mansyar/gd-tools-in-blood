"""Shared test fixtures for the compatibility oracle harness."""

from __future__ import annotations

import shutil
from pathlib import Path

NATIVE_TEST_FIXTURE = (
    Path("compat") / "fixtures" / "native_test_project"
)


def copy_native_test_project(repo_root: Path, dest: Path) -> Path:
    """Copy the native test fixture into a temp directory.

    Integration tests must invoke native binaries against this copy so
    generated addons, imports, logs, and artifacts never dirty the repo.
    """
    source = repo_root / NATIVE_TEST_FIXTURE
    shutil.copytree(source, dest)
    return dest


def make_corpus(root: Path) -> None:
    """Create a minimal valid corpus tree for manifest tests."""
    files = {
        "gd-tools/src/gd_tools/addons/clean.gd": "extends Node\n",
        "gd-tools/tests/fixtures/bad.gd": "func broken(:\n",
        "compat/corpus/upstream-gdtoolkit-4.8.0/LICENSE": "MIT\n",
        "compat/corpus/upstream-gdtoolkit-4.8.0/PROVENANCE.md": (
            "# provenance\n"
        ),
        "compat/corpus/upstream-gdtoolkit-4.8.0/tests/a.gd": "a\n",
        "compat/corpus/upstream-gdtoolkit-4.8.0/tests/nested/b.gd": (
            "b\n"
        ),
    }
    for relative, content in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
