"""Pinned environment parsing and verification for the oracle harness."""

from __future__ import annotations

import importlib
import importlib.metadata
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from gdtools_oracle import paths
from gdtools_oracle.errors import OracleError, error_record, sort_errors

_REQUIREMENT_RE = re.compile(
    r"^([A-Za-z0-9_.-]+)==([^\s;]+)\s+(.*)$"
)
_HASH_RE = re.compile(r"--hash=sha256:([0-9a-f]{64})")


@dataclass(frozen=True)
class LockedDependency:
    """One exact-pinned dependency from ``compat/requirements.lock``."""

    name: str
    version: str
    hashes: tuple[str, ...]


def canonicalize_name(name: str) -> str:
    """Normalize a distribution name for comparisons.

    Args:
        name: Distribution name such as ``PyYAML`` or ``pydantic_core``.

    Returns:
        Canonical lowercase hyphenated name.
    """
    return re.sub(r"[-_.]+", "-", name).lower()


def parse_requirements_lock(path: Path) -> tuple[LockedDependency, ...]:
    """Parse an exact-pinned, hash-pinned requirements lock file.

    Args:
        path: Path to ``compat/requirements.lock``.

    Returns:
        Locked dependencies in file order.

    Raises:
        OracleError: If the file is missing, unpinned, or lacks hashes.
    """
    if not path.is_file():
        raise OracleError(
            "lock_missing",
            f"requirements lock missing: {path}",
            path=str(path),
        )
    raw_lines = path.read_text(encoding="utf-8").splitlines()
    logical_lines: list[str] = []
    buffer = ""
    for raw_line in raw_lines:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.endswith("\\"):
            buffer += line[:-1].rstrip() + " "
            continue
        combined = (buffer + line).strip()
        buffer = ""
        if combined:
            logical_lines.append(combined)
    if buffer:
        raise OracleError(
            "lock_invalid",
            f"dangling line continuation in {path}",
            path=str(path),
        )

    dependencies: list[LockedDependency] = []
    seen: set[str] = set()
    for logical in logical_lines:
        match = _REQUIREMENT_RE.match(logical)
        if not match:
            raise OracleError(
                "lock_invalid",
                f"requirement must be exact-pinned: {logical}",
                path=str(path),
            )
        name, version, rest = match.groups()
        hashes = tuple(_HASH_RE.findall(rest))
        leftover = _HASH_RE.sub("", rest).strip()
        if not hashes or leftover:
            raise OracleError(
                "lock_invalid",
                f"requirement lacks valid sha256 hashes: {name}=={version}",
                path=str(path),
            )
        canonical = canonicalize_name(name)
        if canonical in seen:
            raise OracleError(
                "lock_invalid",
                f"duplicate requirement in lock: {name}",
                path=str(path),
            )
        seen.add(canonical)
        dependencies.append(
            LockedDependency(
                name=name,
                version=version,
                hashes=hashes,
            )
        )
    if not dependencies:
        raise OracleError(
            "lock_invalid",
            f"requirements lock contains no dependencies: {path}",
            path=str(path),
        )
    return tuple(dependencies)


def compare_installed_versions(
    dependencies: tuple[LockedDependency, ...],
    version_getter: Callable[[str], str] = importlib.metadata.version,
) -> list[dict]:
    """Compare locked dependency versions against installed distributions.

    Args:
        dependencies: Locked dependencies.
        version_getter: Callable returning an installed version for a name.

    Returns:
        Structured version mismatch or missing-package errors.
    """
    errors: list[dict] = []
    for dependency in dependencies:
        try:
            installed = version_getter(dependency.name)
        except importlib.metadata.PackageNotFoundError:
            errors.append(
                error_record(
                    "package_missing",
                    (
                        f"pinned distribution not installed: "
                        f"{dependency.name}=={dependency.version}"
                    ),
                    package=dependency.name,
                    expected=dependency.version,
                )
            )
            continue
        if installed != dependency.version:
            errors.append(
                error_record(
                    "version_mismatch",
                    (
                        f"{dependency.name} is {installed}; "
                        f"expected {dependency.version}"
                    ),
                    package=dependency.name,
                    expected=dependency.version,
                    actual=installed,
                )
            )
    return errors


def _display_path(file_path: str | None, repo_root: Path) -> str | None:
    """Render a module path relative to the repository when possible."""
    if not file_path:
        return None
    resolved = Path(file_path).resolve()
    try:
        return resolved.relative_to(repo_root).as_posix()
    except ValueError:
        return str(resolved)


def _import_check(
    module_name: str,
    repo_root: Path,
    errors: list[dict],
) -> tuple[dict, object | None]:
    """Import a module and build its report entry."""
    try:
        module = importlib.import_module(module_name)
    except Exception as exc:  # noqa: BLE001 - report any import failure
        errors.append(
            error_record(
                "import_failed",
                f"cannot import {module_name}: {exc}",
                module=module_name,
            )
        )
        return {"imported": False, "version": None, "file": None}, None
    version = getattr(module, "__version__", None)
    entry = {
        "imported": True,
        "version": version,
        "file": _display_path(getattr(module, "__file__", None), repo_root),
    }
    return entry, module


def check_environment(repo_root: Path | None = None) -> dict:
    """Verify Python version, exact pins, and oracle imports.

    Args:
        repo_root: Repository root containing the lock and snapshots.
            Defaults to the installed package's repository root.

    Returns:
        A deterministic environment report with an ``errors`` list.
    """
    root = (repo_root or paths.installed_repo_root()).resolve()
    errors: list[dict] = []
    python_version = "%d.%d.%d" % sys.version_info[:3]
    if sys.version_info[:2] < (3, 11):
        errors.append(
            error_record(
                "python_version_mismatch",
                (
                    f"Python {python_version} is too old; "
                    "the oracle requires Python 3.11+"
                ),
                expected=">=3.11",
                actual=python_version,
            )
        )

    lock_path = root / "compat" / "requirements.lock"
    pins: dict[str, str] = {}
    try:
        dependencies = parse_requirements_lock(lock_path)
    except OracleError as exc:
        errors.append(exc.to_record())
        dependencies = ()
    for dependency in dependencies:
        pins[canonicalize_name(dependency.name)] = dependency.version
    pins = dict(sorted(pins.items()))

    gdtoolkit_pin = pins.get("gdtoolkit")
    if gdtoolkit_pin is not None and gdtoolkit_pin != paths.GDTOOLKIT_PIN:
        errors.append(
            error_record(
                "pin_mismatch",
                (
                    f"lock pins gdtoolkit {gdtoolkit_pin}; "
                    f"expected {paths.GDTOOLKIT_PIN}"
                ),
                package="gdtoolkit",
                expected=paths.GDTOOLKIT_PIN,
                actual=gdtoolkit_pin,
            )
        )
    elif gdtoolkit_pin is None and dependencies:
        errors.append(
            error_record(
                "pin_missing",
                "requirements lock does not pin gdtoolkit",
                package="gdtoolkit",
            )
        )

    errors.extend(compare_installed_versions(dependencies))

    gdtoolkit_entry, _ = _import_check("gdtoolkit", root, errors)
    gdtoolkit_version = None
    try:
        gdtoolkit_version = importlib.metadata.version("gdtoolkit")
    except importlib.metadata.PackageNotFoundError:
        pass
    if gdtoolkit_entry["imported"]:
        gdtoolkit_entry["version"] = gdtoolkit_version
        if gdtoolkit_version != paths.GDTOOLKIT_PIN:
            errors.append(
                error_record(
                    "gdtoolkit_version_mismatch",
                    (
                        f"imported gdtoolkit is {gdtoolkit_version}; "
                        f"expected {paths.GDTOOLKIT_PIN}"
                    ),
                    package="gdtoolkit",
                    expected=paths.GDTOOLKIT_PIN,
                    actual=gdtoolkit_version,
                )
            )

    gd_tools_entry, gd_tools_module = _import_check(
        "gd_tools", root, errors
    )
    if gd_tools_module is not None:
        expected_prefix = (root / "gd-tools" / "src").resolve()
        module_file = getattr(gd_tools_module, "__file__", None)
        if module_file is None:
            errors.append(
                error_record(
                    "snapshot_path_mismatch",
                    "gd_tools module has no file path",
                    expected=str(expected_prefix),
                )
            )
        else:
            resolved = Path(module_file).resolve()
            if not resolved.is_relative_to(expected_prefix):
                errors.append(
                    error_record(
                        "snapshot_path_mismatch",
                        (
                            "gd_tools must import from the read-only "
                            "snapshot under gd-tools/src"
                        ),
                        expected=str(expected_prefix),
                        actual=str(resolved),
                    )
                )

    oracle_entry, _ = _import_check("gdtools_oracle", root, errors)

    return {
        "status": "ok" if not errors else "error",
        "python": {"required": ">=3.11", "version": python_version},
        "pins": pins,
        "imports": {
            "gdtoolkit": gdtoolkit_entry,
            "gd_tools": gd_tools_entry,
            "gdtools_oracle": oracle_entry,
        },
        "errors": sort_errors(errors),
    }
