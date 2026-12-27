"""Compare committed lifecycle golden vectors against a native binary.

Each vector is executed once in an isolated temporary fixture with the
same deterministic environment used to capture the Python oracle baseline.
Exit codes, selected stdout/stderr surfaces, and generated file bytes are
compared after documented normalization; documented native divergences are
applied through expectation transforms.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from gdtools_oracle.contract_baselines import (
    CONSOLE_COLUMNS,
    materialize_fixture,
)
from gdtools_oracle.errors import OracleError
from gdtools_oracle.lifecycle_baselines import (
    LIFECYCLE_SUITES,
    _collect_files,
    apply_lifecycle_expectations,
    load_lifecycle_baseline,
    normalize_lifecycle_output,
    validate_lifecycle_baseline,
)

_ALLOWED_STRICTNESS = {"exact", "exit_only", "ignore"}
_ALLOWED_PROFILES = {"native", "python"}
_DEFAULT_TIMEOUT_SECONDS = 60


def parse_lifecycle_suite(suite: str | None) -> tuple[str, ...]:
    """Parse and validate a comma-separated lifecycle suite selection.

    Args:
        suite: Comma-separated suite names, or ``None`` for all suites.

    Returns:
        Ordered tuple of unique suite names in canonical suite order.

    Raises:
        OracleError: If the selection contains an unknown or empty name.
    """
    if suite is None or not suite.strip():
        return LIFECYCLE_SUITES
    requested = [part.strip() for part in suite.split(",")]
    unknown = [
        name for name in requested if name not in LIFECYCLE_SUITES
    ]
    if unknown:
        raise OracleError(
            "invalid_suite",
            "unknown lifecycle suite(s): " + ", ".join(sorted(set(unknown))),
            suites=list(LIFECYCLE_SUITES),
        )
    selected = set(requested)
    return tuple(name for name in LIFECYCLE_SUITES if name in selected)


def _validate_binary(binary: Path) -> None:
    """Ensure the supplied native binary is an executable file."""
    if not binary.exists():
        raise OracleError(
            "native_binary_missing",
            f"native binary does not exist: {binary}",
            path=str(binary),
        )
    if not binary.is_file() or not os.access(binary, os.X_OK):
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


def _subprocess_env(vector: dict[str, Any]) -> dict[str, str]:
    """Return the sanitized deterministic environment for one vector."""
    env = {
        "GD_TOOLS_NO_UPDATE_CHECK": "1",
        "COLUMNS": CONSOLE_COLUMNS,
        "NO_COLOR": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "GODOT_BIN": "./fake_godot",
        "PATH": "/usr/bin:/bin",
    }
    env.update(vector.get("env", {}))
    return env


def _run_vector(
    binary: Path,
    vector: dict[str, Any],
    fixture: dict[str, Any],
    expected: dict[str, Any],
    timeout: int,
) -> list[dict[str, Any]]:
    """Execute one vector against the native binary and compare surfaces."""
    vector_id = str(vector["id"])
    with tempfile.TemporaryDirectory(prefix="gdtools-lifecycle-") as tmp:
        temp_base = Path(tmp).resolve()
        work = temp_base / "work"
        work.mkdir()
        materialize_fixture(work, fixture)
        preexisting_files = {
            rel: normalize_lifecycle_output(data, temp_base)
            for rel, data in sorted(_collect_files(work).items())
        }
        cwd_rel = vector.get("cwd", ".")
        cwd = work if cwd_rel == "." else work / cwd_rel
        try:
            completed = subprocess.run(
                [str(binary), *vector["argv"]],
                cwd=str(cwd),
                env=_subprocess_env(vector),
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
                    normalize_lifecycle_output(
                        str(exc).encode("utf-8"), temp_base
                    ),
                )
            ]
        actual = {
            "exit_code": completed.returncode,
            "stdout": normalize_lifecycle_output(
                completed.stdout, temp_base
            ),
            "stderr": normalize_lifecycle_output(
                completed.stderr, temp_base
            ),
        }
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
            strictness = compare.get(surface, "ignore")
            if strictness not in _ALLOWED_STRICTNESS:
                raise OracleError(
                    "lifecycle_vector_invalid",
                    f"invalid {surface} strictness in vector {vector_id!r}",
                )
            if strictness != "exact":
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
        actual_files = {
            rel: normalize_lifecycle_output(data, temp_base)
            for rel, data in sorted(_collect_files(work).items())
        }
        selection_all = vector.get("expected_files") == "__all__"
        expected_files = dict(expected.get("expected_files", {}))
        untouched_files = {} if selection_all else preexisting_files
        all_rels = set(expected_files) | set(actual_files) | set(untouched_files)
        for rel in sorted(all_rels):
            if rel in expected_files:
                expected_text = expected_files[rel]
            else:
                expected_text = untouched_files.get(rel)
            actual_text = actual_files.get(rel)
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


def compare_native_lifecycle(
    binary: Path,
    root: Path,
    *,
    suite: str | None = None,
    profile: str = "native",
    timeout: int = _DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Compare lifecycle golden vectors against a native binary.

    Args:
        binary: Path to the native executable.
        root: Repository root containing the committed lifecycle baseline.
        suite: Optional comma-separated subset of suites to compare.
        profile: ``native`` applies documented divergence expectations;
            ``python`` compares raw pinned Python oracle output.
        timeout: Per-vector subprocess timeout in seconds.

    Returns:
        Deterministic report with ``command``, ``status``, ``binary``,
        ``profile``, ``suites``, ``checked``, and ``mismatches``.

    Raises:
        OracleError: If the baseline is invalid, the profile or suite is
            unknown, or the binary is missing or not executable.
    """
    if profile not in _ALLOWED_PROFILES:
        raise OracleError(
            "invalid_profile",
            f"unknown lifecycle comparison profile: {profile}",
        )
    selected = parse_lifecycle_suite(suite)
    baseline = load_lifecycle_baseline(root)
    validate_lifecycle_baseline(baseline)
    _validate_binary(binary)
    resolved_binary = binary.resolve()
    checked = 0
    mismatches: list[dict[str, Any]] = []
    for vector in baseline["vectors"]:
        if vector["suite"] not in selected:
            continue
        checked += 1
        expected = apply_lifecycle_expectations(
            vector,
            baseline["captures"][vector["id"]],
            profile=profile,
        )
        mismatches.extend(
            _run_vector(
                resolved_binary,
                vector,
                baseline["fixtures"][vector["fixture"]],
                expected,
                timeout,
            )
        )
    return {
        "command": "compare-native-lifecycle",
        "status": "ok" if not mismatches else "mismatch",
        "binary": str(binary),
        "profile": profile,
        "suites": list(selected),
        "checked": checked,
        "mismatches": sorted(
            mismatches,
            key=lambda item: (item["id"], item["surface"]),
        ),
    }
