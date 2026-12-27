"""Golden generation and verification pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from gdtools_oracle.errors import error_record
from gdtools_oracle.goldens import (
    build_golden_files,
    verify_golden_files,
    write_golden_files,
)
from gdtools_oracle.manifest import check_manifest

GENERATORS: tuple[str, ...] = (
    "formatter",
    "parser",
    "linter",
    "coverage",
    "contract",
    "test_runner",
    "lifecycle",
)


def generate_goldens(root: Path) -> dict[str, Any]:
    """Generate deterministic golden baselines.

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
    try:
        files = build_golden_files(root)
        written = write_golden_files(root, files)
    except Exception as exc:
        return {
            "command": "generate",
            "status": "error",
            "errors": [
                error_record(
                    "golden_generation_failed",
                    f"{type(exc).__name__}: {exc}",
                )
            ],
        }
    return {
        "command": "generate",
        "status": "ok",
        "generators": list(GENERATORS),
        "goldens": sorted(files),
        "written": written,
        "total": len(files),
    }


def verify_goldens(root: Path) -> dict[str, Any]:
    """Verify committed golden baselines offline.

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
    try:
        files = build_golden_files(root)
    except Exception as exc:
        return {
            "command": "verify",
            "status": "error",
            "errors": [
                error_record(
                    "golden_verification_failed",
                    f"{type(exc).__name__}: {exc}",
                )
            ],
        }
    checked, mismatches = verify_golden_files(root, files)
    return {
        "command": "verify",
        "status": "ok" if not mismatches else "error",
        "checked": checked,
        "mismatches": mismatches,
    }
