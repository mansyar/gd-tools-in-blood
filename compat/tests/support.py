"""Shared test fixtures for the compatibility oracle harness."""

from __future__ import annotations

from pathlib import Path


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
