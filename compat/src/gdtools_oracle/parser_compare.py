"""Dev-only comparison of native parser observations to parser goldens.

The probe binary is invoked once with all materialized inputs. Each input's
parse status, exact strict diagnostic record, and accepted-input round-trip
flags are compared against the committed parser baseline. Edge inputs come
from ``PARSER_EDGE_INPUTS`` and are materialized preserving their exact bytes.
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
from gdtools_oracle.errors import OracleError
from gdtools_oracle.formatter_baselines import iter_corpus_entries
from gdtools_oracle.manifest import load_manifest
from gdtools_oracle.parser_baselines import PARSER_EDGE_INPUTS

PARSER_SCHEMA_VERSION = 1
PARSER_BASELINE_FILE = "baseline.json"
_DEFAULT_TIMEOUT_SECONDS = 120


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def load_parser_baseline(root: Path) -> dict[str, Any]:
    """Load and validate the committed parser baseline document.

    Args:
        root: Repository root or ``GDTOOLS_ORACLE_ROOT`` override.

    Returns:
        Parsed parser baseline dictionary.

    Raises:
        OracleError: If the baseline is missing, malformed, or incompatible.
    """
    path = root / paths.PARSER_GOLDEN_DIR / PARSER_BASELINE_FILE
    if not path.is_file():
        raise OracleError(
            "parser_baseline_missing",
            f"parser baseline missing: {path}",
            path=str(path),
        )
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OracleError(
            "parser_baseline_invalid",
            f"cannot read parser baseline {path}: {exc}",
            path=str(path),
        ) from exc
    if not isinstance(baseline, dict):
        raise OracleError(
            "parser_baseline_invalid",
            "parser baseline must be a JSON object",
            path=str(path),
        )
    version = baseline.get("schema_version")
    if version != PARSER_SCHEMA_VERSION:
        raise OracleError(
            "parser_baseline_invalid",
            (
                f"unsupported parser baseline schema_version: "
                f"{version!r}; expected {PARSER_SCHEMA_VERSION}"
            ),
            path=str(path),
        )
    for field in ("summary", "corpus_errors", "edge_inputs"):
        if not isinstance(baseline.get(field), (dict, list)):
            raise OracleError(
                "parser_baseline_invalid",
                f"parser baseline {field} is missing or malformed",
                path=str(path),
            )
    if not isinstance(baseline["summary"], dict):
        raise OracleError(
            "parser_baseline_invalid",
            "parser baseline summary must be an object",
            path=str(path),
        )
    if not isinstance(baseline["corpus_errors"], list):
        raise OracleError(
            "parser_baseline_invalid",
            "parser baseline corpus_errors must be a list",
            path=str(path),
        )
    if not isinstance(baseline["edge_inputs"], list):
        raise OracleError(
            "parser_baseline_invalid",
            "parser baseline edge_inputs must be a list",
            path=str(path),
        )
    return baseline


def _validate_binary(binary: Path) -> None:
    """Ensure the supplied probe binary is an executable file."""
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


def _subprocess_env() -> dict[str, str]:
    """Return the sanitized environment for probe execution."""
    env = os.environ.copy()
    env.update(
        {
            "GD_TOOLS_NO_UPDATE_CHECK": "1",
            "NO_COLOR": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    return env


def _mismatch(
    input_id: str,
    surface: str,
    expected: Any,
    actual: Any,
) -> dict[str, Any]:
    """Build one deterministic mismatch record."""
    return {
        "id": input_id,
        "surface": surface,
        "expected": expected,
        "actual": actual,
    }


def _expected_corpus(
    root: Path,
    manifest: dict[str, Any],
    baseline: dict[str, Any],
) -> list[dict[str, Any]]:
    """Build ordered corpus expectations from manifest and baseline."""
    errors_by_path: dict[str, dict[str, Any]] = {}
    for record in baseline["corpus_errors"]:
        if (
            not isinstance(record, dict)
            or not isinstance(record.get("path"), str)
            or not isinstance(record.get("error"), dict)
        ):
            raise OracleError(
                "parser_baseline_invalid",
                "parser baseline corpus error record is malformed",
            )
        errors_by_path[record["path"]] = record["error"]
    inputs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for _source_id, entry in iter_corpus_entries(manifest):
        relative = entry["path"]
        if relative in seen:
            raise OracleError(
                "manifest_invalid",
                f"duplicate manifest path: {relative}",
                path=relative,
            )
        seen.add(relative)
        error = errors_by_path.get(relative)
        inputs.append(
            {
                "id": relative,
                "path": (root / relative).resolve(),
                "expected_status": "error" if error is not None else "ok",
                "expected_error": error,
            }
        )
    unknown = sorted(set(errors_by_path) - seen)
    if unknown:
        raise OracleError(
            "parser_baseline_invalid",
            (
                "parser baseline corpus error path is not in manifest: "
                f"{unknown[0]}"
            ),
        )
    summary = baseline["summary"]
    if summary.get("corpus_total") != len(inputs):
        raise OracleError(
            "parser_baseline_invalid",
            (
                "parser baseline corpus_total does not match manifest: "
                f"{summary.get('corpus_total')!r} != {len(inputs)}"
            ),
        )
    if summary.get("corpus_errors") != len(errors_by_path):
        raise OracleError(
            "parser_baseline_invalid",
            "parser baseline corpus_errors count does not match summary",
        )
    if summary.get("corpus_ok") != len(inputs) - len(errors_by_path):
        raise OracleError(
            "parser_baseline_invalid",
            "parser baseline corpus_ok count does not match summary",
        )
    return inputs


def _expected_edges(
    baseline: dict[str, Any],
) -> list[dict[str, Any]]:
    """Build ordered edge expectations from declared inputs and baseline."""
    stored = baseline["edge_inputs"]
    if len(stored) != len(PARSER_EDGE_INPUTS):
        raise OracleError(
            "parser_baseline_invalid",
            (
                "parser baseline edge count does not match "
                f"PARSER_EDGE_INPUTS: {len(stored)} != "
                f"{len(PARSER_EDGE_INPUTS)}"
            ),
        )
    stored_by_id: dict[str, dict[str, Any]] = {}
    for record in stored:
        if (
            not isinstance(record, dict)
            or not isinstance(record.get("id"), str)
        ):
            raise OracleError(
                "parser_baseline_invalid",
                "parser baseline edge record is malformed",
            )
        stored_by_id[record["id"]] = record
    inputs: list[dict[str, Any]] = []
    for edge_id, content in PARSER_EDGE_INPUTS:
        record = stored_by_id.get(edge_id)
        if record is None:
            raise OracleError(
                "parser_baseline_invalid",
                f"parser baseline missing edge input: {edge_id}",
            )
        data = content.encode("utf-8")
        if (
            record.get("content_sha256") != _sha256_bytes(data)
            or record.get("content_size") != len(data)
        ):
            raise OracleError(
                "parser_baseline_invalid",
                f"parser baseline edge content mismatch: {edge_id}",
            )
        status = record.get("status")
        if status not in {"ok", "error"}:
            raise OracleError(
                "parser_baseline_invalid",
                f"parser baseline edge status invalid: {edge_id}",
            )
        error = record.get("error") if status == "error" else None
        if status == "error" and not isinstance(error, dict):
            raise OracleError(
                "parser_baseline_invalid",
                f"parser baseline edge error missing: {edge_id}",
            )
        inputs.append(
            {
                "id": f"edge:{edge_id}",
                "edge_id": edge_id,
                "content": data,
                "expected_status": status,
                "expected_error": error,
            }
        )
    summary = baseline["summary"]
    if summary.get("edge_total") != len(inputs):
        raise OracleError(
            "parser_baseline_invalid",
            "parser baseline edge_total does not match edge_inputs",
        )
    error_count = sum(
        1 for item in inputs if item["expected_status"] == "error"
    )
    if summary.get("edge_errors") != error_count:
        raise OracleError(
            "parser_baseline_invalid",
            "parser baseline edge_errors does not match edge_inputs",
        )
    if summary.get("edge_ok") != len(inputs) - error_count:
        raise OracleError(
            "parser_baseline_invalid",
            "parser baseline edge_ok does not match edge_inputs",
        )
    return inputs


def _run_probe(
    binary: Path,
    input_paths: list[Path],
    timeout: int,
) -> dict[str, dict[str, Any]]:
    """Run the probe once and return observations keyed by path."""
    try:
        completed = subprocess.run(
            [str(binary), "--batch", *(str(path) for path in input_paths)],
            cwd=str(binary.parent),
            env=_subprocess_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise OracleError(
            "native_parser_probe_failed",
            f"probe timed out after {timeout}s",
            path=str(binary),
        ) from exc
    except OSError as exc:
        raise OracleError(
            "native_parser_probe_failed",
            f"cannot start probe: {exc}",
            path=str(binary),
        ) from exc
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        raise OracleError(
            "native_parser_probe_failed",
            (
                f"probe exited with status {completed.returncode}"
                + (f": {detail}" if detail else "")
            ),
            path=str(binary),
        )
    try:
        payload = json.loads(completed.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise OracleError(
            "native_parser_probe_invalid",
            f"probe output is not valid JSON: {exc}",
            path=str(binary),
        ) from exc
    if not isinstance(payload, dict) or not isinstance(
        payload.get("inputs"), list
    ):
        raise OracleError(
            "native_parser_probe_invalid",
            "probe output must be an object with an inputs list",
            path=str(binary),
        )
    observations: dict[str, dict[str, Any]] = {}
    for item in payload["inputs"]:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            raise OracleError(
                "native_parser_probe_invalid",
                "probe input observation is malformed",
                path=str(binary),
            )
        observations[item["path"]] = item
    return observations


def compare_native_parser(
    binary: Path,
    root: Path,
    *,
    timeout: int = _DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Compare native parser observations against the parser baseline.

    Args:
        binary: Path to the native probe executable.
        root: Repository root containing manifest and parser baseline.
        timeout: Probe subprocess timeout in seconds.

    Returns:
        Deterministic report with ``checked`` and ``mismatches`` fields.
        ``status`` is ``"ok"`` when there are no mismatches, otherwise
        ``"mismatch"``.

    Raises:
        OracleError: If baseline, manifest, or binary is invalid.
    """
    baseline = load_parser_baseline(root)
    manifest = load_manifest(root)
    _validate_binary(binary)
    corpus_inputs = _expected_corpus(root, manifest, baseline)
    edge_inputs = _expected_edges(baseline)
    resolved_binary = binary.resolve()
    mismatches: list[dict[str, Any]] = []
    checked = 0
    with tempfile.TemporaryDirectory() as tmp:
        temp_dir = Path(tmp).resolve()
        request_paths: list[Path] = []
        for item in corpus_inputs:
            request_paths.append(item["path"])
        for item in edge_inputs:
            edge_path = temp_dir / f"{item['edge_id']}.gd"
            edge_path.write_bytes(item["content"])
            item["path"] = edge_path
            request_paths.append(edge_path)
        observations = _run_probe(resolved_binary, request_paths, timeout)
        for item in [*corpus_inputs, *edge_inputs]:
            checked += 1
            input_id = item["id"]
            observation = observations.get(str(item["path"]))
            if observation is None:
                mismatches.append(
                    _mismatch(
                        input_id,
                        "observation",
                        "present",
                        "missing",
                    )
                )
                continue
            expected_status = item["expected_status"]
            actual_status = observation.get("status")
            if actual_status != expected_status:
                mismatches.append(
                    _mismatch(
                        input_id,
                        "status",
                        expected_status,
                        actual_status,
                    )
                )
            if expected_status == "ok":
                if observation.get("roundtrip_ok") is not True:
                    mismatches.append(
                        _mismatch(
                            input_id,
                            "roundtrip_ok",
                            True,
                            observation.get("roundtrip_ok"),
                        )
                    )
                if observation.get("lossless_ok") is not True:
                    mismatches.append(
                        _mismatch(
                            input_id,
                            "lossless_ok",
                            True,
                            observation.get("lossless_ok"),
                        )
                    )
                if observation.get("error") is not None:
                    mismatches.append(
                        _mismatch(
                            input_id,
                            "error",
                            None,
                            observation.get("error"),
                        )
                    )
            else:
                expected_error = item["expected_error"]
                actual_error = observation.get("error")
                if actual_error != expected_error:
                    mismatches.append(
                        _mismatch(
                            input_id,
                            "error",
                            expected_error,
                            actual_error,
                        )
                    )
    return {
        "command": "compare-native-parser",
        "status": "ok" if not mismatches else "mismatch",
        "binary": str(binary),
        "checked": checked,
        "mismatches": mismatches,
    }
