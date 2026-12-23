"""Deterministic formatter and gd-tools runner baseline observations."""

from __future__ import annotations

import hashlib
import io
import json
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

from gdtoolkit.formatter import format_code

from gdtools_oracle import paths
from gdtools_oracle.diagnostics import describe_error
from gdtools_oracle.normalization import normalize_text

MAX_LINE_LENGTH = 100

RUNNER_FIXTURES: tuple[tuple[str, str], ...] = (
    (
        "already_formatted.gd",
        "extends Node\n\n\nfunc _ready():\n\tpass\n",
    ),
    (
        "needs_format.gd",
        "extends Node\nfunc _ready():\n    pass\n",
    ),
    (
        "invalid_syntax.gd",
        "extends Node\n\nfunc ():\n\tpass\n",
    ),
)

SOURCE_ORDER: tuple[str, ...] = (
    paths.GDTOOLS_SNAPSHOT["id"],
    paths.UPSTREAM_GDTOOLKIT["id"],
)

_SOURCE_ROOTS: dict[str, str] = {
    paths.GDTOOLS_SNAPSHOT["id"]: paths.GDTOOLS_SNAPSHOT["root"],
    paths.UPSTREAM_GDTOOLKIT["id"]: paths.UPSTREAM_GDTOOLKIT["root"],
}


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def _serialize_json(data: Any) -> bytes:
    """Serialize a golden document deterministically as UTF-8 bytes."""
    text = json.dumps(
        data,
        indent=2,
        sort_keys=True,
        ensure_ascii=False,
    ) + "\n"
    return text.encode("utf-8")


def iter_corpus_entries(
    manifest: dict[str, Any],
) -> list[tuple[str, dict[str, Any]]]:
    """Return corpus entries in stable source and manifest order.

    Args:
        manifest: Loaded corpus manifest.

    Returns:
        List of ``(source_id, file_record)`` pairs.
    """
    entries: list[tuple[str, dict[str, Any]]] = []
    for source_id in SOURCE_ORDER:
        source = manifest["sources"][source_id]
        for record in source["files"]:
            entries.append((source_id, record))
    return entries


def _output_relative_path(source_id: str, corpus_path: str) -> str:
    """Map a corpus input path to a golden output-relative path."""
    root = _SOURCE_ROOTS[source_id].rstrip("/")
    prefix = f"{root}/"
    suffix = corpus_path
    if corpus_path.startswith(prefix):
        suffix = corpus_path[len(prefix):]
    return f"outputs/{source_id}/{suffix}"


def _run_mode(
    root: Path,
    config: Any,
    mode: str,
) -> dict[str, Any]:
    """Capture one gd-tools format runner mode on synthetic fixtures."""
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        work = base / "work"
        work.mkdir()
        cache = base / "cache"
        for name, content in RUNNER_FIXTURES:
            (work / name).write_bytes(content.encode("utf-8"))
        stderr = io.StringIO()
        stdout = io.StringIO()
        try:
            with redirect_stderr(stderr), redirect_stdout(stdout):
                result = config_runner(
                    config,
                    work,
                    mode,
                    cache,
                )
        except Exception as exc:
            normalized_stderr = normalize_text(
                stderr.getvalue(),
                checkout_root=root,
                temp_dirs=(base,),
            )
            return {
                "status": "error",
                "error": describe_error(exc),
                "stderr": normalized_stderr,
            }
        normalized_paths = [
            normalize_text(
                item,
                checkout_root=root,
                temp_dirs=(base,),
            )
            for item in result.files_needing_format_paths
        ]
        normalized_diffs = [
            normalize_text(
                diff,
                checkout_root=root,
                temp_dirs=(base,),
            )
            for diff in result.diffs
        ]
        mode_record: dict[str, Any] = {
            "status": "ok",
            "result": {
                "files_checked": result.files_checked,
                "files_formatted": result.files_formatted,
                "files_needing_format": result.files_needing_format,
                "files_needing_format_paths": normalized_paths,
                "files_skipped": result.files_skipped,
                "diffs": normalized_diffs,
            },
            "stderr": normalize_text(
                stderr.getvalue(),
                checkout_root=root,
                temp_dirs=(base,),
            ),
        }
        if mode == "format":
            files_after: dict[str, dict[str, Any]] = {}
            for name, _content in RUNNER_FIXTURES:
                data = (work / name).read_bytes()
                files_after[name] = {
                    "content": data.decode("utf-8"),
                    "sha256": _sha256_bytes(data),
                    "size": len(data),
                }
            mode_record["files_after"] = files_after
        return mode_record


def config_runner(
    config: Any,
    work: Path,
    mode: str,
    cache: Path,
) -> Any:
    """Invoke the pinned gd-tools format runner for one mode."""
    from gd_tools.format_runner import run_format

    return run_format(
        config,
        paths=[str(work)],
        check=mode == "check",
        diff=mode == "diff",
        jobs=1,
        use_cache=False,
        cache_dir=cache,
    )


def capture_runner_observations(root: Path) -> dict[str, Any]:
    """Capture gd-tools format/check/diff runner observations.

    Args:
        root: Repository root used for path normalization context.

    Returns:
        Deterministic runner observation dictionary.
    """
    from gd_tools.config import GdToolsConfig

    config = GdToolsConfig()
    fixtures = []
    for name, content in RUNNER_FIXTURES:
        data = content.encode("utf-8")
        fixtures.append(
            {
                "name": name,
                "content": content,
                "sha256": _sha256_bytes(data),
                "size": len(data),
            }
        )
    modes = {
        mode: _run_mode(root, config, mode)
        for mode in ("format", "check", "diff")
    }
    return {
        "entrypoint": "gd_tools.format_runner.run_format",
        "config": {
            "max_line_length": config.format.max_line_length,
            "exclude": list(config.format.exclude),
            "jobs": 1,
            "use_cache": False,
        },
        "fixtures": fixtures,
        "modes": modes,
        "unavailable_surfaces": [
            {
                "surface": "Godot-dependent project/test execution",
                "reason": (
                    "Out of scope for the compatibility harness; "
                    "format_runner format/check/diff modes are pure "
                    "Python and require no Godot runtime."
                ),
            }
        ],
        "limitations": [
            (
                "Runner observations pass explicit temp paths and "
                "disable the format cache (use_cache=False, isolated "
                "cache_dir) to avoid ambient project state."
            ),
            (
                "Default project-root discovery (paths=None) and "
                "persistent cache hits are not captured because they "
                "depend on ambient project layout."
            ),
            (
                "CLI terminal/JSON rendering is not part of these "
                "runner-level observations."
            ),
        ],
    }


def build_formatter_golden_files(
    root: Path,
    manifest: dict[str, Any],
) -> dict[str, bytes]:
    """Build formatter golden files keyed by repo-relative path.

    Args:
        root: Repository root containing corpus inputs and goldens.
        manifest: Loaded corpus manifest.

    Returns:
        Mapping of repo-relative golden path to exact UTF-8 bytes.
    """
    files: dict[str, bytes] = {}
    corpus_records: list[dict[str, Any]] = []
    ok_count = 0
    error_count = 0
    for source_id, entry in iter_corpus_entries(manifest):
        corpus_path = entry["path"]
        data = (root / corpus_path).read_bytes()
        code = data.decode("utf-8")
        try:
            formatted = format_code(code, max_line_length=MAX_LINE_LENGTH)
        except Exception as exc:
            error_count += 1
            corpus_records.append(
                {
                    "source": source_id,
                    "path": corpus_path,
                    "status": "error",
                    "error": describe_error(exc),
                }
            )
            continue
        output_bytes = formatted.encode("utf-8")
        output_rel = _output_relative_path(source_id, corpus_path)
        golden_rel = (
            paths.FORMATTER_GOLDEN_DIR / output_rel
        ).as_posix()
        files[golden_rel] = output_bytes
        ok_count += 1
        corpus_records.append(
            {
                "source": source_id,
                "path": corpus_path,
                "status": "ok",
                "output_path": output_rel,
                "output_sha256": _sha256_bytes(output_bytes),
                "output_size": len(output_bytes),
            }
        )
    runner = capture_runner_observations(root)
    baseline = {
        "schema_version": 1,
        "oracle": {
            "gdtoolkit": paths.GDTOOLKIT_PIN,
            "gdtoolkit_commit": paths.GDTOOLKIT_COMMIT,
            "gd_tools_commit": paths.GDTOOLS_SNAPSHOT["commit"],
            "formatter_api": "gdtoolkit.formatter.format_code",
            "max_line_length": MAX_LINE_LENGTH,
            "spaces_for_indent": None,
            "indent_character": "\t",
        },
        "ordering": (
            "manifest source order (gd-tools, "
            "upstream-gdtoolkit-4.8.0) then manifest file order"
        ),
        "summary": {
            "corpus_total": len(corpus_records),
            "ok": ok_count,
            "errors": error_count,
            "output_files": ok_count,
        },
        "corpus": corpus_records,
        "runner": runner,
        "normalization": {
            "applied_to": [
                "runner.modes.*.result.files_needing_format_paths",
                "runner.modes.*.result.diffs",
                "runner.modes.*.stderr",
            ],
            "rules": ["checkout-root", "temp-paths"],
            "placeholders": {
                "checkout_root": "<CHECKOUT_ROOT>",
                "temp_dir": "<TEMP_DIR>",
            },
            "corpus_outputs": (
                "Exact UTF-8 bytes preserved without normalization."
            ),
        },
    }
    baseline_rel = (
        paths.FORMATTER_GOLDEN_DIR / "baseline.json"
    ).as_posix()
    files[baseline_rel] = _serialize_json(baseline)
    return files
