"""Golden file building, writing, and deterministic comparison."""

from __future__ import annotations

import hashlib
import os
import stat
import tempfile
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.contract_baselines import (
    build_contract_golden_files,
)
from gdtools_oracle.coverage_baselines import (
    build_coverage_golden_files,
)
from gdtools_oracle.errors import error_record, sort_errors
from gdtools_oracle.formatter_baselines import (
    build_formatter_golden_files,
)
from gdtools_oracle.lifecycle_baselines import build_lifecycle_golden_files
from gdtools_oracle.linter_baselines import build_linter_golden_files
from gdtools_oracle.manifest import load_manifest
from gdtools_oracle.parser_baselines import build_parser_golden_files
from gdtools_oracle.test_runner_baselines import (
    build_test_runner_golden_files,
)

GOLDEN_ROOTS: tuple[Path, ...] = (
    paths.FORMATTER_GOLDEN_DIR,
    paths.PARSER_GOLDEN_DIR,
    paths.LINTER_GOLDEN_DIR,
    paths.COVERAGE_GOLDEN_DIR,
    paths.CONTRACT_GOLDEN_DIR,
    paths.TEST_RUNNER_GOLDEN_DIR,
    paths.LIFECYCLE_GOLDEN_DIR,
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
    files.update(build_contract_golden_files(root, manifest))
    files.update(build_test_runner_golden_files(root, manifest))
    # Lifecycle goldens require a full checkout with lifecycle fixtures and
    # the pinned Python oracle; synthetic corpus roots in tests omit both.
    lifecycle_fixtures = root / paths.LIFECYCLE_FIXTURE_DIR
    lifecycle_python = root / "compat" / ".venv" / "bin" / "python"
    if lifecycle_fixtures.is_dir() and lifecycle_python.is_file():
        files.update(build_lifecycle_golden_files(root, manifest))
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


def _default_file_mode() -> int:
    """Return the umask-derived default mode for a new file."""
    previous_umask = os.umask(0)
    try:
        return 0o666 & ~previous_umask
    finally:
        os.umask(previous_umask)


def write_golden_files(
    root: Path,
    files: dict[str, bytes],
) -> int:
    """Write changed goldens via staged atomic files, then prune stale ones.

    Every changed golden is first written to a temporary file in its target
    directory. Staged files receive an existing target's permission bits, or
    a umask-derived mode for new targets, before ``os.replace()`` applies
    them to the golden path. Only after all temporary files are staged
    successfully are they moved into place with ``os.replace()``, so a failure
    while writing leaves existing golden files byte-for-byte unchanged.
    Unexpected files are pruned only after every replacement succeeds.

    Args:
        root: Repository root.
        files: Mapping of repo-relative golden path to exact bytes.

    Returns:
        Number of golden files that were created or changed.
    """
    changed: list[tuple[Path, bytes]] = []
    for rel in sorted(files):
        path = root / rel
        data = files[rel]
        if path.is_file() and path.read_bytes() == data:
            continue
        changed.append((path, data))

    staged: list[tuple[Path, Path]] = []
    default_mode: int | None = None
    try:
        for path, data in changed:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.is_file():
                mode = stat.S_IMODE(path.stat().st_mode)
            else:
                if default_mode is None:
                    default_mode = _default_file_mode()
                mode = default_mode
            fd, temp_name = tempfile.mkstemp(
                dir=path.parent,
                prefix=f".{path.name}.",
                suffix=".tmp",
            )
            temp_path = Path(temp_name)
            staged.append((temp_path, path))
            with os.fdopen(fd, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.chmod(temp_path, mode)
        for temp_path, path in staged:
            os.replace(temp_path, path)
    except BaseException:
        for temp_path, _path in staged:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass
        raise
    _prune_unexpected(root, set(files))
    return len(changed)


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
