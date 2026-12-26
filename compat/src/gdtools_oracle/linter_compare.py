"""Dev-only comparison of the native linter to pinned linter goldens.

The pure-Blood probe is invoked once per declared linter configuration
over the manifest corpus and the declared edge inputs. Direct observations
(ordered issues and structured syntax errors) are compared strictly against
the committed linter baseline with canonical error normalization. The native
``gdtools lint`` CLI is then executed over the materialized runner fixtures
for all four report formats, comparing normalized report bytes, result
counts, exit codes, and root ``--json`` envelope behavior.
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
from gdtools_oracle.linter_baselines import (
    LINTER_CONFIG_OVERRIDES,
    LINTER_EDGE_INPUTS,
    RUNNER_FIXTURES,
)
from gdtools_oracle.manifest import load_manifest
from gdtools_oracle.normalization import normalize_text

LINTER_SCHEMA_VERSION = 1
LINTER_BASELINE_FILE = "baseline.json"
_DEFAULT_TIMEOUT_SECONDS = 120

_FORMAT_ORDER = ("text", "json", "sarif", "github_actions")
_CLI_FORMATS = {
    "text": "text",
    "json": "json",
    "sarif": "sarif",
    "github_actions": "github-actions",
}
_FORMAT_SUFFIX = {
    "text": "",
    "json": "\n",
    "sarif": "\n",
    "github_actions": "",
}
_ENVELOPE_KEY_ORDER = [
    "schema_version",
    "command",
    "ok",
    "exit_code",
    "data",
    "warnings",
    "errors",
]
_DATA_KEY_ORDER = [
    "files_checked",
    "error_count",
    "warning_count",
    "errors",
    "warnings",
]
_ISSUE_KEY_ORDER = [
    "file",
    "line",
    "column",
    "rule",
    "message",
    "severity",
]
_ENVELOPE_ERROR_KEY_ORDER = ["code", "message", "hint"]


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def load_linter_baseline(root: Path) -> dict[str, Any]:
    """Load and validate the committed linter baseline document.

    Args:
        root: Repository root or ``GDTOOLS_ORACLE_ROOT`` override.

    Returns:
        Parsed linter baseline dictionary.

    Raises:
        OracleError: If the baseline is missing, malformed, or incompatible.
    """
    path = root / paths.LINTER_GOLDEN_DIR / LINTER_BASELINE_FILE
    if not path.is_file():
        raise OracleError(
            "linter_baseline_missing",
            f"linter baseline missing: {path}",
            path=str(path),
        )
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OracleError(
            "linter_baseline_invalid",
            f"cannot read linter baseline {path}: {exc}",
            path=str(path),
        ) from exc
    if not isinstance(baseline, dict):
        raise OracleError(
            "linter_baseline_invalid",
            "linter baseline must be a JSON object",
            path=str(path),
        )
    version = baseline.get("schema_version")
    if version != LINTER_SCHEMA_VERSION:
        raise OracleError(
            "linter_baseline_invalid",
            (
                "unsupported linter baseline schema_version: "
                f"{version!r}; expected {LINTER_SCHEMA_VERSION}"
            ),
            path=str(path),
        )
    for field in ("configs", "corpus", "edge_inputs"):
        if not isinstance(baseline.get(field), list):
            raise OracleError(
                "linter_baseline_invalid",
                f"linter baseline {field} is missing or malformed",
                path=str(path),
            )
    for field in ("summary", "runner"):
        if not isinstance(baseline.get(field), dict):
            raise OracleError(
                "linter_baseline_invalid",
                f"linter baseline {field} is missing or malformed",
                path=str(path),
            )
    configs = baseline["configs"]
    declared_ids = [config_id for config_id, _ in LINTER_CONFIG_OVERRIDES]
    stored_ids = [
        item.get("id") if isinstance(item, dict) else None
        for item in configs
    ]
    if stored_ids != declared_ids:
        raise OracleError(
            "linter_baseline_invalid",
            "linter baseline configs do not match declared config order",
            path=str(path),
        )
    return baseline


def _validate_binary(binary: Path, label: str) -> None:
    """Ensure the supplied executable is an executable file."""
    if not binary.exists():
        raise OracleError(
            "native_binary_missing",
            f"native {label} binary does not exist: {binary}",
            path=str(binary),
        )
    if not binary.is_file():
        raise OracleError(
            "native_binary_not_executable",
            f"native {label} binary is not a file: {binary}",
            path=str(binary),
        )
    if not os.access(binary, os.X_OK):
        raise OracleError(
            "native_binary_not_executable",
            f"native {label} binary is not executable: {binary}",
            path=str(binary),
        )


def _subprocess_env() -> dict[str, str]:
    """Return the sanitized environment for native execution."""
    env = os.environ.copy()
    env.update(
        {
            "GD_TOOLS_NO_UPDATE_CHECK": "1",
            "COLUMNS": "10000",
            "NO_COLOR": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    return env


def _mismatch(
    item_id: str,
    surface: str,
    expected: Any,
    actual: Any,
) -> dict[str, Any]:
    """Build one deterministic mismatch record."""
    return {
        "id": item_id,
        "surface": surface,
        "expected": expected,
        "actual": actual,
    }


def _config_yaml(overrides: dict[str, Any]) -> str:
    """Serialize one linter config override mapping as simple YAML."""
    if not overrides:
        return "{}\n"
    lines: list[str] = []
    for key in sorted(overrides):
        value = overrides[key]
        if isinstance(value, list):
            lines.append(f"{key}:")
            for item in value:
                lines.append(f"  - {item}")
        elif isinstance(value, bool):
            lines.append(f"{key}: {'true' if value else 'false'}")
        else:
            lines.append(f"{key}: {value}")
    return "\n".join(lines) + "\n"


def _canonical_error(error: Any) -> Any:
    """Canonicalize structured syntax error fields for comparison."""
    if not isinstance(error, dict):
        return error
    normalized = dict(error)
    for key in ("expected", "allowed"):
        value = normalized.get(key)
        if isinstance(value, list):
            try:
                normalized[key] = sorted(value)
            except TypeError:
                pass
    for key in ("expected", "allowed", "previous_tokens"):
        if key in normalized and normalized[key] in ([], None):
            normalized.pop(key)
    for key in ("token", "char"):
        if key in normalized and normalized[key] is None:
            normalized.pop(key)
    return normalized


def _expected_observations(
    record: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """Index one stored record's observations by config id."""
    observations = record.get("observations")
    if not isinstance(observations, list):
        raise OracleError(
            "linter_baseline_invalid",
            "linter baseline record observations must be a list",
        )
    expected: dict[str, dict[str, Any]] = {}
    for observation in observations:
        if (
            not isinstance(observation, dict)
            or not isinstance(observation.get("config"), str)
        ):
            raise OracleError(
                "linter_baseline_invalid",
                "linter baseline observation is malformed",
            )
        config_id = observation["config"]
        if config_id in expected:
            raise OracleError(
                "linter_baseline_invalid",
                f"duplicate linter baseline observation: {config_id}",
            )
        expected[config_id] = observation
    declared_ids = [config_id for config_id, _ in LINTER_CONFIG_OVERRIDES]
    if sorted(expected) != sorted(declared_ids):
        raise OracleError(
            "linter_baseline_invalid",
            "linter baseline observation configs do not match declarations",
        )
    return expected


def _expected_corpus(
    root: Path,
    manifest: dict[str, Any],
    baseline: dict[str, Any],
) -> list[dict[str, Any]]:
    """Build ordered corpus expectations from manifest and baseline."""
    stored_by_path: dict[str, dict[str, Any]] = {}
    for record in baseline["corpus"]:
        if (
            not isinstance(record, dict)
            or not isinstance(record.get("path"), str)
        ):
            raise OracleError(
                "linter_baseline_invalid",
                "linter baseline corpus record is malformed",
            )
        if record["path"] in stored_by_path:
            raise OracleError(
                "linter_baseline_invalid",
                f"duplicate linter baseline corpus path: {record['path']}",
            )
        stored_by_path[record["path"]] = record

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
        record = stored_by_path.get(relative)
        if record is None:
            raise OracleError(
                "linter_baseline_invalid",
                f"linter baseline missing corpus record: {relative}",
            )
        path = (root / relative).resolve()
        if not path.is_file():
            raise OracleError(
                "manifest_invalid",
                f"manifest file missing: {relative}",
                path=relative,
            )
        data = path.read_bytes()
        if (
            record.get("content_sha256") != _sha256_bytes(data)
            or record.get("content_size") != len(data)
        ):
            raise OracleError(
                "linter_baseline_invalid",
                f"linter baseline corpus content mismatch: {relative}",
            )
        inputs.append(
            {
                "id": relative,
                "path": path,
                "expected": _expected_observations(record),
            }
        )
    unknown = sorted(set(stored_by_path) - seen)
    if unknown:
        raise OracleError(
            "linter_baseline_invalid",
            (
                "linter baseline corpus path is not in manifest: "
                f"{unknown[0]}"
            ),
        )
    summary = baseline["summary"]
    if summary.get("corpus_total") != len(inputs):
        raise OracleError(
            "linter_baseline_invalid",
            (
                "linter baseline corpus_total does not match manifest: "
                f"{summary.get('corpus_total')!r} != {len(inputs)}"
            ),
        )
    return inputs


def _expected_edges(
    baseline: dict[str, Any],
) -> list[dict[str, Any]]:
    """Build ordered edge expectations from declared inputs and baseline."""
    stored = baseline["edge_inputs"]
    if len(stored) != len(LINTER_EDGE_INPUTS):
        raise OracleError(
            "linter_baseline_invalid",
            (
                "linter baseline edge count does not match "
                f"LINTER_EDGE_INPUTS: {len(stored)} != "
                f"{len(LINTER_EDGE_INPUTS)}"
            ),
        )
    stored_by_id: dict[str, dict[str, Any]] = {}
    for record in stored:
        if (
            not isinstance(record, dict)
            or not isinstance(record.get("id"), str)
        ):
            raise OracleError(
                "linter_baseline_invalid",
                "linter baseline edge record is malformed",
            )
        stored_by_id[record["id"]] = record
    inputs: list[dict[str, Any]] = []
    for edge_id, content in LINTER_EDGE_INPUTS:
        record = stored_by_id.get(edge_id)
        if record is None:
            raise OracleError(
                "linter_baseline_invalid",
                f"linter baseline missing edge input: {edge_id}",
            )
        data = content.encode("utf-8")
        if (
            record.get("content") != content
            or record.get("content_sha256") != _sha256_bytes(data)
            or record.get("content_size") != len(data)
        ):
            raise OracleError(
                "linter_baseline_invalid",
                f"linter baseline edge content mismatch: {edge_id}",
            )
        inputs.append(
            {
                "id": f"edge:{edge_id}",
                "edge_id": edge_id,
                "content": data,
                "expected": _expected_observations(record),
            }
        )
    return inputs


def _run_probe(
    binary: Path,
    config_path: Path,
    input_paths: list[Path],
    timeout: int,
) -> dict[str, dict[str, Any]]:
    """Run the probe once for one config and return records keyed by path."""
    try:
        completed = subprocess.run(
            [
                str(binary),
                "--batch",
                str(config_path),
                *(str(path) for path in input_paths),
            ],
            cwd=str(binary.parent),
            env=_subprocess_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise OracleError(
            "native_linter_probe_failed",
            f"probe timed out after {timeout}s",
            path=str(binary),
        ) from exc
    except OSError as exc:
        raise OracleError(
            "native_linter_probe_failed",
            f"cannot start probe: {exc}",
            path=str(binary),
        ) from exc
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        raise OracleError(
            "native_linter_probe_failed",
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
            "native_linter_probe_invalid",
            f"probe output is not valid JSON: {exc}",
            path=str(binary),
        ) from exc
    if not isinstance(payload, dict) or not isinstance(
        payload.get("inputs"), list
    ):
        raise OracleError(
            "native_linter_probe_invalid",
            "probe output must be an object with an inputs list",
            path=str(binary),
        )
    observations: dict[str, dict[str, Any]] = {}
    for item in payload["inputs"]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("path"), str)
            or not isinstance(item.get("status"), str)
            or not isinstance(item.get("issues"), list)
        ):
            raise OracleError(
                "native_linter_probe_invalid",
                "probe input observation is malformed",
                path=str(binary),
            )
        observations[item["path"]] = item
    return observations


def _compare_direct_observation(
    item_id: str,
    expected: dict[str, Any],
    actual: dict[str, Any],
) -> list[dict[str, Any]]:
    """Compare one direct linter observation and return mismatches."""
    mismatches: list[dict[str, Any]] = []
    expected_status = expected.get("status")
    actual_status = actual.get("status")
    if actual_status != expected_status:
        mismatches.append(
            _mismatch(item_id, "status", expected_status, actual_status)
        )
    expected_issues = expected.get("issues")
    if actual.get("issues") != expected_issues:
        mismatches.append(
            _mismatch(
                item_id,
                "issues",
                expected_issues,
                actual.get("issues"),
            )
        )
    expected_error = None
    if expected_status == "syntax_error":
        expected_error = _canonical_error(expected.get("error"))
    actual_error = actual.get("error")
    if expected_error is not None:
        actual_error = _canonical_error(actual_error)
    else:
        actual_error = actual.get("error")
    if actual_error != expected_error:
        mismatches.append(
            _mismatch(item_id, "error", expected_error, actual_error)
        )
    if expected_status == "ok" and actual.get("error") is not None:
        # Already reported through the error surface above.
        pass
    return mismatches


def _run_cli(
    binary: Path,
    argv: list[str],
    cwd: Path,
    timeout: int,
) -> subprocess.CompletedProcess[bytes]:
    """Run the native CLI and return its completed process."""
    try:
        completed = subprocess.run(
            [str(binary), *argv],
            cwd=str(cwd),
            env=_subprocess_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise OracleError(
            "native_linter_cli_failed",
            f"CLI timed out after {timeout}s",
            path=str(binary),
        ) from exc
    except OSError as exc:
        raise OracleError(
            "native_linter_cli_failed",
            f"cannot start CLI: {exc}",
            path=str(binary),
        ) from exc
    if completed.returncode < 0 or completed.returncode > 2:
        detail = completed.stderr.decode(
            "utf-8", errors="replace"
        ).strip()
        raise OracleError(
            "native_linter_cli_failed",
            (
                f"CLI exited with status {completed.returncode}"
                + (f": {detail}" if detail else "")
            ),
            path=str(binary),
        )
    return completed


def _decode_normalized(
    data: bytes,
    root: Path,
    base: Path,
) -> str:
    """Decode child bytes and apply documented path normalization."""
    text = data.decode("utf-8", errors="surrogateescape")
    return normalize_text(
        text,
        checkout_root=root,
        temp_dirs=(base,),
    )


def _expected_envelope(
    runner: dict[str, Any],
) -> dict[str, Any]:
    """Build the expected root v1 lint envelope from runner baseline."""
    result = runner["result"]
    errors = result["errors"]
    warnings = result["warnings"]
    exit_code = 1 if errors else 0
    data = {
        "files_checked": result["files_checked"],
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }
    envelope_errors: list[dict[str, Any]] = []
    if exit_code != 0:
        envelope_errors.append(
            {
                "code": "CommandError",
                "message": (
                    f"Command 'lint' exited with status {exit_code}."
                ),
                "hint": None,
            }
        )
    return {
        "schema_version": 1,
        "command": "lint",
        "ok": exit_code == 0,
        "exit_code": exit_code,
        "data": data,
        "warnings": [],
        "errors": envelope_errors,
    }


def _check_key_order(
    item_id: str,
    surface: str,
    expected_order: list[str],
    actual: Any,
    mismatches: list[dict[str, Any]],
) -> None:
    """Record a mismatch when a JSON object's key order differs."""
    if not isinstance(actual, dict):
        return
    actual_order = list(actual.keys())
    if actual_order != expected_order:
        mismatches.append(
            _mismatch(item_id, surface, expected_order, actual_order)
        )


def _compare_runner(
    root: Path,
    baseline: dict[str, Any],
    binary: Path,
    timeout: int,
) -> tuple[int, list[dict[str, Any]]]:
    """Run CLI runner fixtures and compare all formats and envelopes."""
    runner = baseline["runner"]
    formats = runner.get("formats")
    if not isinstance(formats, dict):
        raise OracleError(
            "linter_baseline_invalid",
            "linter baseline runner formats must be an object",
        )
    stored_fixtures = runner.get("fixtures")
    if not isinstance(stored_fixtures, list) or len(
        stored_fixtures
    ) != len(RUNNER_FIXTURES):
        raise OracleError(
            "linter_baseline_invalid",
            "linter baseline runner fixtures are malformed",
        )
    expected_fixtures = dict(RUNNER_FIXTURES)
    for record in stored_fixtures:
        if (
            not isinstance(record, dict)
            or not isinstance(record.get("name"), str)
        ):
            raise OracleError(
                "linter_baseline_invalid",
                "linter baseline runner fixture is malformed",
            )
        content = expected_fixtures.get(record["name"])
        data = content.encode("utf-8") if content is not None else b""
        if (
            content is None
            or record.get("content") != content
            or record.get("sha256") != _sha256_bytes(data)
            or record.get("size") != len(data)
        ):
            raise OracleError(
                "linter_baseline_invalid",
                f"linter baseline fixture mismatch: {record['name']}",
            )
    result = runner.get("result")
    if not isinstance(result, dict):
        raise OracleError(
            "linter_baseline_invalid",
            "linter baseline runner result is malformed",
        )
    config = runner.get("config")
    if not isinstance(config, dict):
        raise OracleError(
            "linter_baseline_invalid",
            "linter baseline runner config is malformed",
        )
    stored_paths = config.get("paths")
    fixture_records = stored_fixtures
    if not isinstance(stored_paths, list) or len(stored_paths) != len(
        fixture_records
    ):
        raise OracleError(
            "linter_baseline_invalid",
            "linter baseline runner paths do not match fixtures",
        )
    expected_paths = [
        f"<TEMP_DIR>/work/{record['name']}"
        for record in fixture_records
    ]
    if stored_paths != expected_paths:
        raise OracleError(
            "linter_baseline_invalid",
            "linter baseline runner paths are not in fixture order",
        )

    mismatches: list[dict[str, Any]] = []
    checked = 0
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        work = base / "work"
        work.mkdir()
        fixture_paths: list[Path] = []
        for record in fixture_records:
            fixture_path = work / record["name"]
            fixture_path.write_bytes(record["content"].encode("utf-8"))
            fixture_paths.append(fixture_path)
        path_args = [str(path) for path in fixture_paths]
        expected_result_errors = result["errors"]
        expected_warnings = result["warnings"]
        expected_exit = 1 if expected_result_errors else 0
        expected_envelope = _expected_envelope(runner)

        for format_name in _FORMAT_ORDER:
            if format_name not in formats:
                raise OracleError(
                    "linter_baseline_invalid",
                    (
                        "linter baseline runner missing format: "
                        f"{format_name}"
                    ),
                )
            format_record = formats[format_name]
            if not isinstance(format_record, dict) or not isinstance(
                format_record.get("output"), str
            ):
                raise OracleError(
                    "linter_baseline_invalid",
                    (
                        "linter baseline runner format is malformed: "
                        f"{format_name}"
                    ),
                )
            expected_output = (
                format_record["output"] + _FORMAT_SUFFIX[format_name]
            )
            item_id = f"runner:{format_name}"
            checked += 1
            completed = _run_cli(
                binary,
                [
                    "lint",
                    "--no-cache",
                    "-j",
                    "1",
                    "--report-format",
                    _CLI_FORMATS[format_name],
                    *path_args,
                ],
                work,
                timeout,
            )
            if completed.returncode != expected_exit:
                mismatches.append(
                    _mismatch(
                        item_id,
                        "exit_code",
                        expected_exit,
                        completed.returncode,
                    )
                )
            stdout = _decode_normalized(completed.stdout, root, base)
            stderr = _decode_normalized(completed.stderr, root, base)
            if stdout != expected_output:
                mismatches.append(
                    _mismatch(
                        item_id, "stdout", expected_output, stdout
                    )
                )
            if stderr != runner.get("stderr", ""):
                mismatches.append(
                    _mismatch(
                        item_id,
                        "stderr",
                        runner.get("stderr", ""),
                        stderr,
                    )
                )
            if format_name == "json":
                try:
                    parsed_result = json.loads(stdout)
                except json.JSONDecodeError as exc:
                    raise OracleError(
                        "native_linter_cli_invalid",
                        f"CLI JSON report is not valid JSON: {exc}",
                        path=str(binary),
                    ) from exc
                if not isinstance(parsed_result, dict):
                    raise OracleError(
                        "native_linter_cli_invalid",
                        "CLI JSON report must be a JSON object",
                        path=str(binary),
                    )
                for key in (
                    "files_checked",
                    "errors",
                    "warnings",
                ):
                    expected_value = (
                        expected_result_errors
                        if key == "errors"
                        else (
                            expected_warnings
                            if key == "warnings"
                            else result[key]
                        )
                    )
                    if parsed_result.get(key) != expected_value:
                        mismatches.append(
                            _mismatch(
                                f"runner:result.{key}",
                                key,
                                expected_value,
                                parsed_result.get(key),
                            )
                        )

            root_id = f"runner-root-json:{format_name}"
            checked += 1
            root_run = _run_cli(
                binary,
                [
                    "--json",
                    "lint",
                    "--no-cache",
                    "-j",
                    "1",
                    "--report-format",
                    _CLI_FORMATS[format_name],
                    *path_args,
                ],
                work,
                timeout,
            )
            if root_run.returncode != expected_exit:
                mismatches.append(
                    _mismatch(
                        root_id,
                        "exit_code",
                        expected_exit,
                        root_run.returncode,
                    )
                )
            root_stderr = _decode_normalized(
                root_run.stderr, root, base
            )
            if root_stderr != expected_output:
                mismatches.append(
                    _mismatch(
                        root_id,
                        "stderr",
                        expected_output,
                        root_stderr,
                    )
                )
            root_stdout = _decode_normalized(
                root_run.stdout, root, base
            )
            try:
                actual_envelope = json.loads(root_stdout)
            except json.JSONDecodeError as exc:
                raise OracleError(
                    "native_linter_cli_invalid",
                    (
                        "CLI root JSON envelope is not valid JSON: "
                        f"{exc}"
                    ),
                    path=str(binary),
                ) from exc
            if actual_envelope != expected_envelope:
                mismatches.append(
                    _mismatch(
                        root_id,
                        "envelope",
                        expected_envelope,
                        actual_envelope,
                    )
                )
            _check_key_order(
                root_id,
                "envelope_key_order",
                _ENVELOPE_KEY_ORDER,
                actual_envelope,
                mismatches,
            )
            if isinstance(actual_envelope, dict):
                data = actual_envelope.get("data")
                _check_key_order(
                    root_id,
                    "data_key_order",
                    _DATA_KEY_ORDER,
                    data,
                    mismatches,
                )
                if isinstance(data, dict):
                    for field in ("errors", "warnings"):
                        issues = data.get(field)
                        if isinstance(issues, list):
                            for issue in issues:
                                _check_key_order(
                                    root_id,
                                    "issue_key_order",
                                    _ISSUE_KEY_ORDER,
                                    issue,
                                    mismatches,
                                )
                envelope_errors = actual_envelope.get("errors")
                if isinstance(envelope_errors, list):
                    for error in envelope_errors:
                        _check_key_order(
                            root_id,
                            "error_key_order",
                            _ENVELOPE_ERROR_KEY_ORDER,
                            error,
                            mismatches,
                        )
    return checked, mismatches


def compare_native_linter(
    probe: Path,
    binary: Path,
    root: Path,
    *,
    timeout: int = _DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Compare native linter observations and CLI runner parity.

    Args:
        probe: Path to the native lint probe executable.
        binary: Path to the native ``gdtools`` executable.
        root: Repository root containing manifest and linter baseline.
        timeout: Subprocess timeout in seconds for each invocation.

    Returns:
        Deterministic report with normalizer-stable ``mismatches``. Status
        is ``"ok"`` when there are no mismatches, otherwise
        ``"mismatch"``.

    Raises:
        OracleError: If baseline, manifest, or either binary is invalid,
            or a probe/CLI child fails or emits malformed output.
    """
    baseline = load_linter_baseline(root)
    manifest = load_manifest(root)
    _validate_binary(probe, "probe")
    _validate_binary(binary, "CLI")
    resolved_probe = probe.resolve()
    resolved_binary = binary.resolve()
    corpus_inputs = _expected_corpus(root, manifest, baseline)
    edge_inputs = _expected_edges(baseline)
    mismatches: list[dict[str, Any]] = []
    checked = 0

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        edge_dir = base / "edges"
        edge_dir.mkdir()
        request_paths: list[Path] = []
        for item in corpus_inputs:
            request_paths.append(item["path"])
        for item in edge_inputs:
            edge_path = edge_dir / f"{item['edge_id']}.gd"
            edge_path.write_bytes(item["content"])
            item["path"] = edge_path
            request_paths.append(edge_path)
        all_items = [*corpus_inputs, *edge_inputs]
        for config_id, overrides in LINTER_CONFIG_OVERRIDES:
            config_path = base / f"config-{config_id}.yaml"
            config_path.write_text(
                _config_yaml(overrides), encoding="utf-8"
            )
            observations = _run_probe(
                resolved_probe, config_path, request_paths, timeout
            )
            for item in all_items:
                checked += 1
                item_id = f"{item['id']}:{config_id}"
                observation = observations.get(str(item["path"]))
                if observation is None:
                    mismatches.append(
                        _mismatch(
                            item_id,
                            "observation",
                            "present",
                            "missing",
                        )
                    )
                    continue
                expected = item["expected"][config_id]
                mismatches.extend(
                    _compare_direct_observation(
                        item_id, expected, observation
                    )
                )

    runner_checked, runner_mismatches = _compare_runner(
        root, baseline, resolved_binary, timeout
    )
    checked += runner_checked
    mismatches.extend(runner_mismatches)
    return {
        "command": "compare-native-linter",
        "status": "ok" if not mismatches else "mismatch",
        "probe": str(probe),
        "binary": str(binary),
        "checked": checked,
        "mismatches": mismatches,
    }
