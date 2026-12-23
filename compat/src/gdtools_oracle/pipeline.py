"""Golden generation and verification command skeletons.

Phase 1 establishes deterministic command surfaces. Later phases register
formatter, linter, coverage, and parser generators and verifiers here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from gdtools_oracle.manifest import check_manifest


def generate_goldens(root: Path) -> dict[str, Any]:
    """Run the golden generation pipeline.

    Args:
        root: Repository root.

    Returns:
        Deterministic command result dictionary.
    """
    errors = check_manifest(root)
    if errors:
        return {
            "command": "generate",
            "status": "error",
            "errors": errors,
        }
    return {
        "command": "generate",
        "status": "ok",
        "generators": [],
        "goldens": [],
        "written": 0,
    }


def verify_goldens(root: Path) -> dict[str, Any]:
    """Run the golden verification pipeline.

    Args:
        root: Repository root.

    Returns:
        Deterministic command result dictionary.
    """
    errors = check_manifest(root)
    if errors:
        return {
            "command": "verify",
            "status": "error",
            "errors": errors,
        }
    return {
        "command": "verify",
        "status": "ok",
        "checked": 0,
        "mismatches": [],
    }
