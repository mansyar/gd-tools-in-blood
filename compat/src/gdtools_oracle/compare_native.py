"""Dev-only comparison of committed CLI contract vectors to a native binary.

The native binary is executed once per committed vector in an isolated
temporary fixture. Strict surfaces (exit code, selected stdout/stderr, and
expected files) are compared byte-exact after documented temporary path
normalization; human output marked ``exit_only`` or ``ignore`` is checked
by exit code only.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.contract_baselines import (
    CONSOLE_COLUMNS,
    CONTRACT_BASELINE_FILE,
    CONTRACT_SCHEMA_VERSION,
    materialize_fixture,
    normalize_output,
)
from gdtools_oracle.errors import OracleError

_ALLOWED_STRICTNESS = {"exact", "exit_only", "ignore"}
_DEFAULT_TIMEOUT_SECONDS = 60


def load_contract_baseline(root: Path) -> dict[str, Any]:
    """Load and minimally validate the committed contract baseline.

    Args:
        root: Repository root or ``GDTOOLS_ORACLE_ROOT`` override.

    Returns:
        Parsed baseline dictionary containing ``cli_vectors``.

    Raises:
        OracleError: If the baseline is missing, malformed, or has an
            unsupported schema version or vector surface strictness.
    """
    path = root / paths.CONTRACT_GOLDEN_DIR / CONTRACT_BASELINE_FILE
    if not path.is_file():
        raise OracleError(
            "contract_baseline_missing",
            f"contract baseline missing: {path}",
            path=str(path),
        )
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OracleError(
            "contract_baseline_invalid",
            f"cannot read contract baseline {path}: {exc}",
            path=str(path),
        ) from exc
    if not isinstance(baseline, dict):
        raise OracleError(
            "contract_baseline_invalid",
            "contract baseline must be a JSON object",
            path=str(path),
        )
    version = baseline.get("schema_version")
    if version != CONTRACT_SCHEMA_VERSION:
        raise OracleError(
            "contract_baseline_invalid",
            (
                f"unsupported contract baseline schema_version: "
                f"{version!r}; expected {CONTRACT_SCHEMA_VERSION}"
            ),
            path=str(path),
        )
    vectors = baseline.get("cli_vectors")
    if not isinstance(vectors, list):
        raise OracleError(
            "contract_baseline_invalid",
            "contract baseline cli_vectors must be a list",
            path=str(path),
        )
    for vector in vectors:
        _validate_vector(vector, path)
    return baseline


def _validate_vector(vector: Any, baseline_path: Path) -> None:
    """Validate one stored CLI vector enough to execute it safely."""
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
            "contract_baseline_invalid",
            "contract vector is missing required fields",
            path=str(baseline_path),
        )
    compare = vector["compare"]
    if not isinstance(compare, dict):
        raise OracleError(
            "contract_baseline_invalid",
            f"contract vector {vector['id']!r} has invalid compare",
            path=str(baseline_path),
        )
    for surface in ("stdout", "stderr"):
        value = compare.get(surface)
        if value not in _ALLOWED_STRICTNESS:
            raise OracleError(
                "contract_baseline_invalid",
                (
                    f"contract vector {vector['id']!r} has invalid "
                    f"{surface} strictness: {value!r}"
                ),
                path=str(baseline_path),
            )
    expected = vector["expected"]
    if not isinstance(expected, dict):
        raise OracleError(
            "contract_baseline_invalid",
            f"contract vector {vector['id']!r} has invalid expected",
            path=str(baseline_path),
        )
    for field in ("exit_code", "stdout", "stderr"):
        if field not in expected:
            raise OracleError(
                "contract_baseline_invalid",
                (
                    f"contract vector {vector['id']!r} expected lacks "
                    f"{field}"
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


def _run_vector(
    binary: Path,
    vector: dict[str, Any],
    timeout: int,
) -> list[dict[str, Any]]:
    """Execute one vector against the native binary and compare surfaces."""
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
                    normalize_output(str(exc).encode("utf-8"), temp_base),
                )
            ]
        actual = {
            "exit_code": completed.returncode,
            "stdout": normalize_output(completed.stdout, temp_base),
            "stderr": normalize_output(completed.stderr, temp_base),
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
                actual_text = normalize_output(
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
        return mismatches


def compare_native(
    binary: Path,
    root: Path,
    *,
    timeout: int = _DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Compare committed contract vectors against a native binary.

    Args:
        binary: Path to the native executable.
        root: Repository root containing the committed contract baseline.
        timeout: Per-vector subprocess timeout in seconds.

    Returns:
        Deterministic report with ``checked`` and ``mismatches`` fields.
        ``status`` is ``"ok"`` when there are no mismatches, otherwise
        ``"mismatch"``.

    Raises:
        OracleError: If the baseline is invalid or the binary is missing
            or not executable.
    """
    baseline = load_contract_baseline(root)
    _validate_binary(binary)
    resolved_binary = binary.resolve()
    checked = 0
    mismatches: list[dict[str, Any]] = []
    for vector in baseline["cli_vectors"]:
        checked += 1
        mismatches.extend(_run_vector(resolved_binary, vector, timeout))
    return {
        "command": "compare-native",
        "status": "ok" if not mismatches else "mismatch",
        "binary": str(binary),
        "checked": checked,
        "mismatches": mismatches,
    }
