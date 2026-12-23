"""Golden file building, writing, and deterministic comparison."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.coverage_baselines import (
    build_coverage_golden_files,
)
from gdtools_oracle.errors import error_record, sort_errors
from gdtools_oracle.formatter_baselines import (
    build_formatter_golden_files,
)
from gdtools_oracle.linter_baselines import build_linter_golden_files
from gdtools_oracle.manifest import load_manifest
from gdtools_oracle.parser_baselines import build_parser_golden_files

GOLDEN_ROOTS: tuple[Path, ...] = (
    paths.FORMATTER_GOLDEN_DIR,
    paths.PARSER_GOLDEN_DIR,
    paths.LINTER_GOLDEN_DIR,
    paths.COVERAGE_GOLDEN_DIR,
)


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def build_golden_files(root: Path) -> dict[str, bytes]:
    """Build every expected golden file in memory.

    Args:
        root: Repository root containing corpus inputs and manifest.

    Returns:
        Mapping of repo-relative golden path to exact bytes.
    """
    manifest = load_manifest(root)
    files: dict[str, bytes] = {}
    files.update(build_formatter_golden_files(root, manifest))
    files.update(build_parser_golden_files(root, manifest))
    files.update(build_linter_golden_files(root, manifest))
    files.update(build_coverage_golden_files(root, manifest))
    return files


def _prune_unexpected(root: Path, expected: set[str]) -> None:
    """Remove files under golden roots that are not expected."""
    for base_rel in GOLDEN_ROOTS:
        base = root / base_rel
        if not base.is_dir():
            continue
        entries = sorted(
            base.rglob("*"),
            key=lambda path: len(path.parts),
            reverse=True,
        )
        for path in entries:
            if path.is_file():
                rel = path.relative_to(root).as_posix()
                if rel not in expected:
                    path.unlink()
            elif path.is_dir() and not any(path.iterdir()):
                path.rmdir()


def write_golden_files(
    root: Path,
    files: dict[str, bytes],
) -> int:
    """Write golden files atomically per file and prune stale files.

    Args:
        root: Repository root.
        files: Mapping of repo-relative golden path to exact bytes.

    Returns:
        Number of golden files that were created or changed.
    """
    changed = 0
    for rel in sorted(files):
        path = root / rel
        data = files[rel]
        if path.is_file() and path.read_bytes() == data:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        changed += 1
    _prune_unexpected(root, set(files))
    return changed


def verify_golden_files(
    root: Path,
    files: dict[str, bytes],
) -> tuple[int, list[dict[str, Any]]]:
    """Compare expected golden bytes against the committed golden tree.

    Args:
        root: Repository root.
        files: Mapping of repo-relative golden path to exact bytes.

    Returns:
        Tuple of checked expected file count and sorted mismatch records.
    """
    mismatches: list[dict[str, Any]] = []
    expected_paths = set(files)
    checked = 0
    for rel in sorted(files):
        checked += 1
        path = root / rel
        expected = files[rel]
        if not path.is_file():
            mismatches.append(
                error_record(
                    "golden_missing",
                    f"golden file missing: {rel}",
                    path=rel,
                )
            )
            continue
        actual = path.read_bytes()
        if actual != expected:
            mismatches.append(
                error_record(
                    "golden_altered",
                    f"golden file differs: {rel}",
                    path=rel,
                    expected_sha256=_sha256_bytes(expected),
                    actual_sha256=_sha256_bytes(actual),
                    expected_size=len(expected),
                    actual_size=len(actual),
                )
            )
    for base_rel in GOLDEN_ROOTS:
        base = root / base_rel
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if rel not in expected_paths:
                mismatches.append(
                    error_record(
                        "golden_unexpected",
                        f"unexpected golden file: {rel}",
                        path=rel,
                    )
                )
    return checked, sort_errors(mismatches)
