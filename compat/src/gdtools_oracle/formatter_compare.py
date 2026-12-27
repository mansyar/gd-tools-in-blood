"""Dev-only comparison of the native formatter to pinned formatter goldens.

The pure-Blood probe is invoked once over the manifest corpus. Direct
observations (exact UTF-8 formatted text or canonical structured errors) are
compared strictly against the committed formatter baseline. The native
``gdtools format`` CLI is then executed over materialized runner fixtures for
format/check/diff modes, comparing normalized structured results, stderr,
resulting files, and no-write behavior.
"""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.errors import OracleError
from gdtools_oracle.formatter_baselines import (
    MAX_LINE_LENGTH,
    RUNNER_FIXTURES,
    _output_relative_path,
    iter_corpus_entries,
)
from gdtools_oracle.manifest import load_manifest
from gdtools_oracle.normalization import normalize_text

FORMATTER_SCHEMA_VERSION = 1
FORMATTER_BASELINE_FILE = "baseline.json"
_DEFAULT_TIMEOUT_SECONDS = 300
_RUNNER_MODES = ("format", "check", "diff")
_PREVIEW_LINES = 12


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def load_formatter_baseline(root: Path) -> dict[str, Any]:
    """Load and validate the committed formatter baseline document.

    Args:
        root: Repository root or ``GDTOOLS_ORACLE_ROOT`` override.

    Returns:
        Parsed formatter baseline dictionary.

    Raises:
        OracleError: If the baseline is missing, malformed, or incompatible.
    """
    path = root / paths.FORMATTER_GOLDEN_DIR / FORMATTER_BASELINE_FILE
    if not path.is_file():
        raise OracleError(
            "formatter_baseline_missing",
            f"formatter baseline missing: {path}",
            path=str(path),
        )
    try:
        baseline = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OracleError(
            "formatter_baseline_invalid",
            f"cannot read formatter baseline {path}: {exc}",
            path=str(path),
        ) from exc
    if not isinstance(baseline, dict):
        raise OracleError(
            "formatter_baseline_invalid",
            "formatter baseline must be a JSON object",
            path=str(path),
        )
    version = baseline.get("schema_version")
    if version != FORMATTER_SCHEMA_VERSION:
        raise OracleError(
            "formatter_baseline_invalid",
            (
                "unsupported formatter baseline schema_version: "
                f"{version!r}; expected {FORMATTER_SCHEMA_VERSION}"
            ),
            path=str(path),
        )
    for field in ("corpus", "runner"):
        if not isinstance(baseline.get(field), (list, dict)):
            raise OracleError(
                "formatter_baseline_invalid",
                f"formatter baseline {field} is missing or malformed",
                path=str(path),
            )
    if not isinstance(baseline.get("corpus"), list):
        raise OracleError(
            "formatter_baseline_invalid",
            "formatter baseline corpus must be a list",
            path=str(path),
        )
    for field in ("summary", "normalization", "oracle"):
        if not isinstance(baseline.get(field), dict):
            raise OracleError(
                "formatter_baseline_invalid",
                f"formatter baseline {field} is missing or malformed",
                path=str(path),
            )
    oracle = baseline["oracle"]
    if (
        oracle.get("formatter_api") != "gdtoolkit.formatter.format_code"
        or oracle.get("max_line_length") != MAX_LINE_LENGTH
        or oracle.get("spaces_for_indent") is not None
        or oracle.get("indent_character") != "\t"
    ):
        raise OracleError(
            "formatter_baseline_invalid",
            "formatter baseline oracle configuration does not match",
            path=str(path),
        )
    summary = baseline["summary"]
    if summary.get("corpus_total") != len(baseline["corpus"]):
        raise OracleError(
            "formatter_baseline_invalid",
            "formatter baseline corpus_total does not match corpus length",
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


def _text_summary(text: str) -> dict[str, Any]:
    """Build a compact deterministic fingerprint for formatted output."""
    data = text.encode("utf-8")
    lines = text.splitlines()
    return {
        "sha256": _sha256_bytes(data),
        "size": len(data),
        "lines": len(lines),
        "preview": "\n".join(lines[:_PREVIEW_LINES]),
    }


def _output_diff(expected: str, actual: str) -> list[str]:
    """Return a bounded unified diff excerpt between two outputs."""
    diff = list(
        difflib.unified_diff(
            expected.splitlines(),
            actual.splitlines(),
            fromfile="expected",
            tofile="actual",
            lineterm="",
        )
    )
    if len(diff) > _PREVIEW_LINES * 2:
        return diff[: _PREVIEW_LINES * 2] + ["..."]
    return diff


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
            or record.get("status") not in ("ok", "error")
        ):
            raise OracleError(
                "formatter_baseline_invalid",
                "formatter baseline corpus record is malformed",
            )
        if record["path"] in stored_by_path:
            raise OracleError(
                "formatter_baseline_invalid",
                f"duplicate formatter baseline corpus path: {record['path']}",
            )
        stored_by_path[record["path"]] = record

    inputs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for source_id, entry in iter_corpus_entries(manifest):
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
                "formatter_baseline_invalid",
                f"formatter baseline missing corpus record: {relative}",
            )
        path = (root / relative).resolve()
        if not path.is_file():
            raise OracleError(
                "manifest_invalid",
                f"manifest file missing: {relative}",
                path=relative,
            )
        if record["status"] == "ok":
            expected_output = record.get("output_path")
            if expected_output != _output_relative_path(
                source_id, relative
            ):
                raise OracleError(
                    "formatter_baseline_invalid",
                    f"formatter baseline output_path mismatch: {relative}",
                )
            golden = root / paths.FORMATTER_GOLDEN_DIR / expected_output
            if not golden.is_file():
                raise OracleError(
                    "formatter_baseline_invalid",
                    f"formatter golden output missing: {expected_output}",
                    path=expected_output,
                )
            data = golden.read_bytes()
            if (
                record.get("output_sha256") != _sha256_bytes(data)
                or record.get("output_size") != len(data)
            ):
                raise OracleError(
                    "formatter_baseline_invalid",
                    f"formatter golden output content mismatch: {expected_output}",
                    path=expected_output,
                )
            expected: dict[str, Any] = {
                "status": "ok",
                "output": data.decode("utf-8"),
                "sha256": record["output_sha256"],
            }
        else:
            if not isinstance(record.get("error"), dict):
                raise OracleError(
                    "formatter_baseline_invalid",
                    f"formatter baseline error is malformed: {relative}",
                )
            expected = {
                "status": "error",
                "error": _canonical_error(record["error"]),
            }
        inputs.append(
            {
                "id": relative,
                "path": path,
                "expected": expected,
            }
        )
    unknown = sorted(set(stored_by_path) - seen)
    if unknown:
        raise OracleError(
            "formatter_baseline_invalid",
            (
                "formatter baseline corpus path is not in manifest: "
                f"{unknown[0]}"
            ),
        )
    summary = baseline["summary"]
    if (
        summary.get("ok") != sum(
            1 for item in inputs if item["expected"]["status"] == "ok"
        )
        or summary.get("errors") != sum(
            1 for item in inputs if item["expected"]["status"] == "error"
        )
        or summary.get("output_files") != summary.get("ok")
    ):
        raise OracleError(
            "formatter_baseline_invalid",
            "formatter baseline summary counts do not match corpus",
        )
    return inputs


def _run_probe(
    binary: Path,
    input_paths: list[Path],
    timeout: int,
) -> dict[str, dict[str, Any]]:
    """Run the probe once over the corpus and return records keyed by path."""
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
            "native_formatter_probe_failed",
            f"probe timed out after {timeout}s",
            path=str(binary),
        ) from exc
    except OSError as exc:
        raise OracleError(
            "native_formatter_probe_failed",
            f"cannot start probe: {exc}",
            path=str(binary),
        ) from exc
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        raise OracleError(
            "native_formatter_probe_failed",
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
            "native_formatter_probe_invalid",
            f"probe output is not valid JSON: {exc}",
            path=str(binary),
        ) from exc
    if (
        not isinstance(payload, dict)
        or payload.get("schema_version") != FORMATTER_SCHEMA_VERSION
        or not isinstance(payload.get("inputs"), list)
    ):
        raise OracleError(
            "native_formatter_probe_invalid",
            "probe output must be an object with schema_version 1 and inputs list",
            path=str(binary),
        )
    observations: dict[str, dict[str, Any]] = {}
    for item in payload["inputs"]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("path"), str)
            or item.get("status") not in ("ok", "error")
        ):
            raise OracleError(
                "native_formatter_probe_invalid",
                "probe input observation is malformed",
                path=str(binary),
            )
        if item["status"] == "ok" and not isinstance(item.get("code"), str):
            raise OracleError(
                "native_formatter_probe_invalid",
                "probe ok observation is missing string code",
                path=str(binary),
            )
        if item["status"] == "error" and not isinstance(
            item.get("error"), dict
        ):
            raise OracleError(
                "native_formatter_probe_invalid",
                "probe error observation is missing error object",
                path=str(binary),
            )
        if item["path"] in observations:
            raise OracleError(
                "native_formatter_probe_invalid",
                f"probe emitted duplicate observation: {item['path']}",
                path=str(binary),
            )
        observations[item["path"]] = item
    return observations


def _compare_direct_observation(
    item_id: str,
    expected: dict[str, Any],
    actual: dict[str, Any],
) -> list[dict[str, Any]]:
    """Compare one direct formatter observation and return mismatches."""
    mismatches: list[dict[str, Any]] = []
    expected_status = expected["status"]
    actual_status = actual["status"]
    if actual_status != expected_status:
        mismatches.append(
            _mismatch(item_id, "status", expected_status, actual_status)
        )
        return mismatches
    if expected_status == "ok":
        expected_output = expected["output"]
        actual_output = actual["code"]
        if actual_output != expected_output:
            mismatches.append(
                _mismatch(
                    item_id,
                    "output",
                    {**_text_summary(expected_output), "sha256": expected["sha256"]},
                    _text_summary(actual_output),
                )
            )
            diff = _output_diff(expected_output, actual_output)
            if diff:
                mismatches.append(
                    _mismatch(item_id, "output_diff", [], diff)
                )
    else:
        expected_error = expected["error"]
        actual_error = _canonical_error(actual["error"])
        if actual_error != expected_error:
            mismatches.append(
                _mismatch(item_id, "error", expected_error, actual_error)
            )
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
            "native_formatter_cli_failed",
            f"CLI timed out after {timeout}s",
            path=str(binary),
        ) from exc
    except OSError as exc:
        raise OracleError(
            "native_formatter_cli_failed",
            f"cannot start CLI: {exc}",
            path=str(binary),
        ) from exc
    if completed.returncode < 0 or completed.returncode > 2:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        raise OracleError(
            "native_formatter_cli_failed",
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


def _materialize_fixtures(work: Path) -> None:
    """Write the pinned runner fixtures into ``work``."""
    work.mkdir()
    for name, content in RUNNER_FIXTURES:
        (work / name).write_bytes(content.encode("utf-8"))


def _compare_runner(
    root: Path,
    baseline: dict[str, Any],
    binary: Path,
    timeout: int,
) -> tuple[int, list[dict[str, Any]]]:
    """Run CLI runner fixtures across format/check/diff modes."""
    runner = baseline["runner"]
    modes = runner.get("modes")
    if not isinstance(modes, dict):
        raise OracleError(
            "formatter_baseline_invalid",
            "formatter baseline runner modes must be an object",
        )
    config = runner.get("config")
    if not isinstance(config, dict):
        raise OracleError(
            "formatter_baseline_invalid",
            "formatter baseline runner config is malformed",
        )
    if (
        config.get("max_line_length") != MAX_LINE_LENGTH
        or config.get("jobs") != 1
        or config.get("use_cache") is not False
        or config.get("exclude")
        != ["addons", ".godot", ".gd-tools", ".git"]
    ):
        raise OracleError(
            "formatter_baseline_invalid",
            "formatter baseline runner config does not match declared config",
        )
    stored_fixtures = runner.get("fixtures")
    if (
        not isinstance(stored_fixtures, list)
        or len(stored_fixtures) != len(RUNNER_FIXTURES)
    ):
        raise OracleError(
            "formatter_baseline_invalid",
            "formatter baseline runner fixtures are malformed",
        )
    expected_fixtures = dict(RUNNER_FIXTURES)
    for record in stored_fixtures:
        if (
            not isinstance(record, dict)
            or not isinstance(record.get("name"), str)
        ):
            raise OracleError(
                "formatter_baseline_invalid",
                "formatter baseline runner fixture is malformed",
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
                "formatter_baseline_invalid",
                f"formatter baseline fixture mismatch: {record['name']}",
            )

    mismatches: list[dict[str, Any]] = []
    checked = 0
    for mode in _RUNNER_MODES:
        if mode not in modes:
            raise OracleError(
                "formatter_baseline_invalid",
                f"formatter baseline runner missing mode: {mode}",
            )
        mode_record = modes[mode]
        if (
            not isinstance(mode_record, dict)
            or mode_record.get("status") != "ok"
            or not isinstance(mode_record.get("result"), dict)
            or not isinstance(mode_record.get("stderr"), str)
        ):
            raise OracleError(
                "formatter_baseline_invalid",
                f"formatter baseline runner mode is malformed: {mode}",
            )
        expected_result = mode_record["result"]
        expected_stderr = mode_record["stderr"]
        expected_exit = (
            1
            if expected_result.get("files_skipped", 0) > 0
            or (mode == "check" and expected_result.get("files_needing_format", 0) > 0)
            else 0
        )
        mode_flag = f"--{mode}" if mode != "format" else None
        item_id = f"runner:{mode}"
        checked += 1

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            work = base / "work"
            (base / "project.godot").write_text(
                "config_version=5\n", encoding="utf-8"
            )
            _materialize_fixtures(work)
            argv = ["format", "--no-cache", "-j", "1"]
            if mode_flag is not None:
                argv.append(mode_flag)
            argv.append(str(work))
            completed = _run_cli(binary, argv, work, timeout)
            stderr = _decode_normalized(completed.stderr, root, base)
            if completed.returncode != expected_exit:
                mismatches.append(
                    _mismatch(
                        item_id,
                        "exit_code",
                        expected_exit,
                        completed.returncode,
                    )
                )
            if stderr != expected_stderr:
                mismatches.append(
                    _mismatch(item_id, "stderr", expected_stderr, stderr)
                )
            files_after = {
                name: (work / name).read_bytes()
                for name, _ in RUNNER_FIXTURES
            }

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            work = base / "work"
            (base / "project.godot").write_text(
                "config_version=5\n", encoding="utf-8"
            )
            _materialize_fixtures(work)
            argv = ["--json", "format", "--no-cache", "-j", "1"]
            if mode_flag is not None:
                argv.append(mode_flag)
            argv.append(str(work))
            completed = _run_cli(binary, argv, work, timeout)
            stdout = _decode_normalized(completed.stdout, root, base)
            try:
                envelope = json.loads(stdout)
            except json.JSONDecodeError as exc:
                raise OracleError(
                    "native_formatter_cli_invalid",
                    f"CLI JSON envelope is not valid JSON: {exc}",
                    path=str(binary),
                ) from exc
            if not isinstance(envelope, dict) or not isinstance(
                envelope.get("data"), dict
            ):
                raise OracleError(
                    "native_formatter_cli_invalid",
                    "CLI JSON envelope must be an object with a data object",
                    path=str(binary),
                )
            data = envelope["data"]
            if completed.returncode != expected_exit:
                mismatches.append(
                    _mismatch(
                        f"{item_id}:json",
                        "exit_code",
                        expected_exit,
                        completed.returncode,
                    )
                )
            for key in (
                "files_checked",
                "files_formatted",
                "files_needing_format",
                "files_needing_format_paths",
                "files_skipped",
                "diffs",
            ):
                expected_value = expected_result.get(key)
                actual_value = data.get(key)
                if isinstance(actual_value, list):
                    actual_value = [
                        normalize_text(
                            item,
                            checkout_root=root,
                            temp_dirs=(base,),
                        )
                        if isinstance(item, str)
                        else item
                        for item in actual_value
                    ]
                if actual_value != expected_value:
                    mismatches.append(
                        _mismatch(
                            item_id,
                            f"result.{key}",
                            expected_value,
                            actual_value,
                        )
                    )
            if "files_after" in mode_record:
                expected_after = mode_record["files_after"]
                if not isinstance(expected_after, dict):
                    raise OracleError(
                        "formatter_baseline_invalid",
                        "formatter baseline files_after is malformed",
                    )
                observed_after = {
                    name: (work / name).read_bytes()
                    for name, _ in RUNNER_FIXTURES
                }
                for name in sorted(expected_after):
                    record = expected_after[name]
                    expected_content = record["content"].encode("utf-8")
                    observed_content = observed_after.get(name)
                    if (
                        observed_content != expected_content
                        or record.get("sha256")
                        != _sha256_bytes(expected_content)
                        or record.get("size") != len(expected_content)
                    ):
                        mismatches.append(
                            _mismatch(
                                item_id,
                                f"files_after.{name}",
                                _text_summary(record["content"]),
                                _text_summary(
                                    observed_content.decode(
                                        "utf-8", errors="replace"
                                    )
                                )
                                if observed_content is not None
                                else None,
                            )
                        )
            else:
                for name, content in RUNNER_FIXTURES:
                    expected_bytes = content.encode("utf-8")
                    observed_bytes = files_after.get(name)
                    if observed_bytes != expected_bytes:
                        mismatches.append(
                            _mismatch(
                                item_id,
                                f"no_write.{name}",
                                _text_summary(content),
                                _text_summary(
                                    observed_bytes.decode(
                                        "utf-8", errors="replace"
                                    )
                                )
                                if observed_bytes is not None
                                else None,
                            )
                        )
    return checked, mismatches


def compare_native_formatter(
    probe: Path,
    binary: Path,
    root: Path,
    *,
    timeout: int = _DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Compare native formatter observations and CLI runner parity.

    Args:
        probe: Path to the native format probe executable.
        binary: Path to the native ``gdtools`` executable.
        root: Repository root containing manifest and formatter baseline.
        timeout: Subprocess timeout in seconds for each invocation.

    Returns:
        Deterministic report with normalizer-stable ``mismatches``. Status
        is ``"ok"`` when there are no mismatches, otherwise
        ``"mismatch"``.

    Raises:
        OracleError: If baseline, manifest, or either binary is invalid,
            or a probe/CLI child fails or emits malformed output.
    """
    baseline = load_formatter_baseline(root)
    manifest = load_manifest(root)
    _validate_binary(probe, "probe")
    _validate_binary(binary, "CLI")
    resolved_probe = probe.resolve()
    resolved_binary = binary.resolve()
    corpus_inputs = _expected_corpus(root, manifest, baseline)
    mismatches: list[dict[str, Any]] = []
    checked = 0

    observations = _run_probe(
        resolved_probe,
        [item["path"] for item in corpus_inputs],
        timeout,
    )
    for item in corpus_inputs:
        checked += 1
        item_id = item["id"]
        observation = observations.get(str(item["path"]))
        if observation is None:
            mismatches.append(
                _mismatch(item_id, "observation", "present", "missing")
            )
            continue
        mismatches.extend(
            _compare_direct_observation(
                item_id, item["expected"], observation
            )
        )

    runner_checked, runner_mismatches = _compare_runner(
        root, baseline, resolved_binary, timeout
    )
    checked += runner_checked
    mismatches.extend(runner_mismatches)
    return {
        "command": "compare-native-formatter",
        "status": "ok" if not mismatches else "mismatch",
        "probe": str(probe),
        "binary": str(binary),
        "checked": checked,
        "mismatches": mismatches,
    }
