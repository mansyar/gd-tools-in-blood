"""Dev-only comparison of native test-runner vectors to goldens.

Vectors use fake-Godot fixtures so version probing, imports, preflight,
runner results, JUnit XML, addon hashes, flag validation, and exit codes
can be compared deterministically and offline.

Addon comparison reproduces all eleven upstream ``.gd`` files byte for byte
(nine test-addon files and two coverage-addon files) and, separately, pins
both ``_version.txt`` markers to the Blood ``gdtools`` package version: the
port deliberately stamps its own package version instead of the version of the
upstream Python installer.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.contract_baselines import (
    CONSOLE_COLUMNS,
    materialize_fixture,
)
from gdtools_oracle.errors import OracleError
from gdtools_oracle.test_runner_baselines import (
    TEST_RUNNER_BASELINE_FILE,
    TEST_RUNNER_SCHEMA_VERSION,
    normalize_runner_output,
)

_ALLOWED_STRICTNESS = {"exact", "exit_only", "ignore"}
_DEFAULT_TIMEOUT_SECONDS = 60

# The Blood runtime stamps the Blood ``gdtools`` package version rather than
# the upstream Python installer version (spec FR-13, plan P3.T1.2), so both
# addons' ``_version.txt`` markers are checked against this pin instead of the
# upstream golden entry in ``baseline["addon_files"]``. The eleven ``.gd``
# files below are still compared byte for byte against the golden and the
# coverage snapshot.
ADDON_VERSION_MARKER = "0.1.0\n"
ADDON_VERSION_RELATIVE_PATH = "addons/gd-tools-test/_version.txt"
COVERAGE_ADDON_VERSION_RELATIVE_PATH = "addons/gd-tools-coverage/_version.txt"
ADDON_VERSION_RELATIVE_PATHS = (
    ADDON_VERSION_RELATIVE_PATH,
    COVERAGE_ADDON_VERSION_RELATIVE_PATH,
)
COVERAGE_ADDON_SNAPSHOT_RELATIVE_DIR = (
    Path("gd-tools") / "src" / "gd_tools" / "addons" / "gd-tools-coverage"
)
COVERAGE_ADDON_INSTALL_RELATIVE_DIR = Path("addons") / "gd-tools-coverage"
COVERAGE_ADDON_FILES = ("coverage.gd", "coverage_core.gd")


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def load_test_runner_baseline(root: Path) -> dict[str, Any]:
    """Load and validate the committed test-runner baseline.

    Args:
        root: Repository root containing the golden baseline.

    Returns:
        Parsed baseline dictionary.

    Raises:
        OracleError: If the baseline is missing, malformed, or has an
            incompatible schema version or vector shape.
    """
    path = root / paths.TEST_RUNNER_GOLDEN_DIR / TEST_RUNNER_BASELINE_FILE
    if not path.is_file():
        raise OracleError(
            "test_runner_baseline_missing",
            f"test-runner baseline missing: {path}",
            path=str(path),
        )
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OracleError(
            "test_runner_baseline_invalid",
            f"cannot read test-runner baseline {path}: {exc}",
            path=str(path),
        ) from exc
    if not isinstance(baseline, dict):
        raise OracleError(
            "test_runner_baseline_invalid",
            "test-runner baseline must be a JSON object",
            path=str(path),
        )
    version = baseline.get("schema_version")
    if version != TEST_RUNNER_SCHEMA_VERSION:
        raise OracleError(
            "test_runner_baseline_invalid",
            (
                "unsupported test-runner baseline schema_version: "
                f"{version!r}; expected {TEST_RUNNER_SCHEMA_VERSION}"
            ),
            path=str(path),
        )
    vectors = baseline.get("cli_vectors")
    if not isinstance(vectors, list):
        raise OracleError(
            "test_runner_baseline_invalid",
            "test-runner baseline cli_vectors must be a list",
            path=str(path),
        )
    addons = baseline.get("addon_files")
    if not isinstance(addons, dict):
        raise OracleError(
            "test_runner_baseline_invalid",
            "test-runner baseline addon_files must be an object",
            path=str(path),
        )
    for vector in vectors:
        _validate_vector(vector, path)
    return baseline


def _validate_vector(vector: Any, baseline_path: Path) -> None:
    """Validate one stored test-runner vector."""
    required = {
        "id",
        "fixture",
        "cwd",
        "argv",
        "compare",
        "expected",
    }
    if not isinstance(vector, dict) or not required.issubset(vector):
        raise OracleError(
            "test_runner_baseline_invalid",
            "test-runner vector is missing required fields",
            path=str(baseline_path),
        )
    compare = vector["compare"]
    if not isinstance(compare, dict):
        raise OracleError(
            "test_runner_baseline_invalid",
            (
                f"test-runner vector {vector['id']!r} has invalid "
                "compare"
            ),
            path=str(baseline_path),
        )
    for surface in ("stdout", "stderr"):
        value = compare.get(surface)
        if value not in _ALLOWED_STRICTNESS:
            raise OracleError(
                "test_runner_baseline_invalid",
                (
                    f"test-runner vector {vector['id']!r} has invalid "
                    f"{surface} strictness: {value!r}"
                ),
                path=str(baseline_path),
            )
    expected = vector["expected"]
    if not isinstance(expected, dict):
        raise OracleError(
            "test_runner_baseline_invalid",
            f"test-runner vector {vector['id']!r} has invalid expected",
            path=str(baseline_path),
        )
    for field in ("exit_code", "stdout", "stderr"):
        if field not in expected:
            raise OracleError(
                "test_runner_baseline_invalid",
                (
                    f"test-runner vector {vector['id']!r} expected "
                    f"lacks {field}"
                ),
                path=str(baseline_path),
            )


def _validate_binary(binary: Path) -> None:
    """Ensure the supplied native binary is an executable file."""
    if not binary.exists():
        raise OracleError(
            "native_binary_missing",
            f"native binary does not exist: {binary}",
            path=str(binary),
        )
    if not binary.is_file():
        raise OracleError(
            "native_binary_not_executable",
            f"native binary is not a file: {binary}",
            path=str(binary),
        )
    if not os.access(binary, os.X_OK):
        raise OracleError(
            "native_binary_not_executable",
            f"native binary is not executable: {binary}",
            path=str(binary),
        )


def _mismatch(
    vector_id: str,
    surface: str,
    expected: Any,
    actual: Any,
) -> dict[str, Any]:
    """Build one deterministic mismatch record."""
    return {
        "id": vector_id,
        "surface": surface,
        "expected": expected,
        "actual": actual,
    }


def _subprocess_env() -> dict[str, str]:
    """Return the sanitized environment for native binary execution."""
    env = os.environ.copy()
    env.update(
        {
            "GD_TOOLS_NO_UPDATE_CHECK": "1",
            "COLUMNS": CONSOLE_COLUMNS,
            "NO_COLOR": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    return env


def coverage_addon_expectations(root: Path) -> dict[str, Any]:
    """Return installed coverage-addon expectations from the snapshot.

    Args:
        root: Repository root containing the read-only ``gd-tools/`` snapshot.

    Returns:
        Mapping of installed coverage-addon relative paths to SHA-256/size
        expectations computed from the pinned snapshot files.

    Raises:
        OracleError: If a pinned coverage snapshot file is missing.
    """
    source_dir = root / COVERAGE_ADDON_SNAPSHOT_RELATIVE_DIR
    expectations: dict[str, Any] = {}
    for name in COVERAGE_ADDON_FILES:
        source = source_dir / name
        if not source.is_file():
            raise OracleError(
                "coverage_addon_snapshot_missing",
                f"coverage addon snapshot file missing: {source}",
                path=str(source),
            )
        data = source.read_bytes()
        relative = (COVERAGE_ADDON_INSTALL_RELATIVE_DIR / name).as_posix()
        expectations[relative] = {
            "sha256": _sha256_bytes(data),
            "size": len(data),
        }
    return expectations


def addon_expectations(
    addons: dict[str, Any],
    root: Path,
) -> dict[str, Any]:
    """Return the upstream addon entries the runtime must reproduce.

    Args:
        addons: ``baseline["addon_files"]`` from the committed golden.
        root: Repository root containing the coverage-addon snapshot.

    Returns:
        The eleven ``.gd`` entries: the nine test-addon files from the golden
        plus the two coverage-addon files from the pinned snapshot. Both
        ``_version.txt`` markers are excluded because the Blood runtime stamps
        its own package version; they are checked separately by
        :func:`compare_installed_addons`.
    """
    test_addons = {
        rel: record
        for rel, record in addons.items()
        if rel.endswith(".gd")
    }
    return {
        **test_addons,
        **coverage_addon_expectations(root),
    }


def compare_installed_addons(
    vector_id: str,
    work: Path,
    expected_addons: dict[str, Any],
) -> list[dict[str, Any]]:
    """Compare installed addon files by hash, size, and marker.

    The eleven ``.gd`` files (nine test addon plus two coverage addon) must
    match the expected SHA-256 and byte size. Both
    ``addons/gd-tools-test/_version.txt`` and
    ``addons/gd-tools-coverage/_version.txt`` are deliberate divergences and
    must equal :data:`ADDON_VERSION_MARKER` exactly.

    Args:
        vector_id: Vector id recorded in mismatch records.
        work: Directory the native binary ran in.
        expected_addons: Expected ``.gd`` file entries.

    Returns:
        Deterministic mismatch records, empty when the deployment matches.
    """
    mismatches: list[dict[str, Any]] = []
    for rel, expected in sorted(expected_addons.items()):
        path = work / rel
        if not path.is_file():
            actual = None
        else:
            data = path.read_bytes()
            actual = {
                "sha256": _sha256_bytes(data),
                "size": len(data),
            }
        if actual != expected:
            mismatches.append(
                _mismatch(
                    vector_id,
                    f"addon:{rel}",
                    expected,
                    actual,
                )
            )
    for relative in ADDON_VERSION_RELATIVE_PATHS:
        marker = work / relative
        installed_marker = (
            marker.read_text(encoding="utf-8") if marker.is_file() else None
        )
        if installed_marker != ADDON_VERSION_MARKER:
            mismatches.append(
                _mismatch(
                    vector_id,
                    f"addon:{relative}",
                    ADDON_VERSION_MARKER,
                    installed_marker,
                )
            )
    return mismatches


def _run_vector(
    binary: Path,
    vector: dict[str, Any],
    expected_addons: dict[str, Any],
    timeout: int,
) -> list[dict[str, Any]]:
    """Execute one vector against the native binary and compare."""
    vector_id = str(vector["id"])
    with tempfile.TemporaryDirectory() as tmp:
        temp_base = Path(tmp).resolve()
        work = temp_base / "work"
        work.mkdir()
        materialize_fixture(work, vector.get("fixture", {}))
        cwd_rel = vector.get("cwd", ".")
        cwd = work if cwd_rel == "." else work / cwd_rel
        try:
            completed = subprocess.run(
                [str(binary), *vector["argv"]],
                cwd=str(cwd),
                env=_subprocess_env(),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return [
                _mismatch(
                    vector_id,
                    "execution",
                    "process exits",
                    f"timeout after {timeout}s",
                )
            ]
        except OSError as exc:
            return [
                _mismatch(
                    vector_id,
                    "execution",
                    "process starts",
                    normalize_runner_output(
                        str(exc).encode("utf-8"), temp_base
                    ),
                )
            ]
        actual = {
            "exit_code": completed.returncode,
            "stdout": normalize_runner_output(
                completed.stdout, temp_base
            ),
            "stderr": normalize_runner_output(
                completed.stderr, temp_base
            ),
        }
        expected = vector["expected"]
        compare = vector["compare"]
        mismatches: list[dict[str, Any]] = []
        if actual["exit_code"] != expected["exit_code"]:
            mismatches.append(
                _mismatch(
                    vector_id,
                    "exit_code",
                    expected["exit_code"],
                    actual["exit_code"],
                )
            )
        for surface in ("stdout", "stderr"):
            if compare.get(surface) != "exact":
                continue
            if actual[surface] != expected[surface]:
                mismatches.append(
                    _mismatch(
                        vector_id,
                        surface,
                        expected[surface],
                        actual[surface],
                    )
                )
        for rel, expected_text in sorted(
            vector.get("expected_files", {}).items()
        ):
            path = work / rel
            if path.is_file():
                actual_text = normalize_runner_output(
                    path.read_bytes(), temp_base
                )
            else:
                actual_text = None
            if actual_text != expected_text:
                mismatches.append(
                    _mismatch(
                        vector_id,
                        f"file:{rel}",
                        expected_text,
                        actual_text,
                    )
                )
        if vector.get("verify_addon"):
            mismatches.extend(
                compare_installed_addons(
                    vector_id, cwd, expected_addons
                )
            )
        return mismatches


def compare_native_runner(
    binary: Path,
    root: Path,
    *,
    timeout: int = _DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Compare native test-runner vectors against a native binary.

    Args:
        binary: Path to the native executable.
        root: Repository root containing the committed baseline.
        timeout: Per-vector subprocess timeout in seconds.

    Returns:
        Deterministic report with ``checked`` and ``mismatches`` fields.

    Raises:
        OracleError: If the baseline or binary is invalid.
    """
    baseline = load_test_runner_baseline(root)
    _validate_binary(binary)
    resolved_binary = binary.resolve()
    expected_addons = addon_expectations(
        baseline["addon_files"], root
    )
    checked = 0
    mismatches: list[dict[str, Any]] = []
    for vector in baseline["cli_vectors"]:
        checked += 1
        mismatches.extend(
            _run_vector(
                resolved_binary,
                vector,
                expected_addons,
                timeout,
            )
        )
    return {
        "command": "compare-native-test-runner",
        "status": "ok" if not mismatches else "mismatch",
        "binary": str(binary),
        "checked": checked,
        "mismatches": mismatches,
    }
