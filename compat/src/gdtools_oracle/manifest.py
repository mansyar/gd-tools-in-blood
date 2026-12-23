"""Corpus manifest generation and validation for pinned fixtures."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any

from gdtools_oracle import paths
from gdtools_oracle.errors import OracleError, error_record, sort_errors

MANIFEST_SCHEMA_VERSION = 1
MANIFEST_DESCRIPTION = (
    "Pinned gdtoolkit 4.8.0 compatibility corpus manifest"
)


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


def _file_record(root: Path, relative_path: str) -> dict[str, Any]:
    """Build a manifest record for one corpus file."""
    data = (root / relative_path).read_bytes()
    return {
        "path": relative_path,
        "sha256": _sha256_bytes(data),
        "size": len(data),
    }


def _scan_gd_files(root: Path, relative_dir: str) -> list[dict[str, Any]]:
    """Scan ``*.gd`` files under a corpus directory in stable order."""
    base = root / relative_dir
    if not base.is_dir():
        raise OracleError(
            "corpus_missing",
            f"corpus directory missing: {relative_dir}",
            path=relative_dir,
        )
    records: list[dict[str, Any]] = []
    for path in sorted(base.rglob("*.gd")):
        if not path.is_file():
            continue
        relative_path = path.relative_to(root).as_posix()
        records.append(_file_record(root, relative_path))
    return records


def _require_hash(root: Path, relative_path: str, code: str) -> str:
    """Return the hash of a required provenance file."""
    path = root / relative_path
    if not path.is_file():
        raise OracleError(
            code,
            f"required provenance file missing: {relative_path}",
            path=relative_path,
        )
    return _sha256_bytes(path.read_bytes())


def _build_source(
    root: Path,
    spec: dict[str, Any],
) -> dict[str, Any]:
    """Build one source section from a provenance spec and disk scan."""
    source = dict(spec)
    files = _scan_gd_files(root, spec["root"])
    source["file_count"] = len(files)
    source["files"] = files
    if "license_path" in spec:
        source["license_sha256"] = _require_hash(
            root, spec["license_path"], "license_missing"
        )
    if "notice_path" in spec:
        source["notice_sha256"] = _require_hash(
            root, spec["notice_path"], "notice_missing"
        )
    return source


def build_manifest(root: Path) -> dict[str, Any]:
    """Build the corpus manifest from provenance specs and disk files.

    Args:
        root: Repository root containing the corpus trees.

    Returns:
        Manifest dictionary with per-file SHA-256 hashes.
    """
    gd_tools_source = _build_source(root, paths.GDTOOLS_SNAPSHOT)
    upstream_source = _build_source(root, paths.UPSTREAM_GDTOOLKIT)
    total = gd_tools_source["file_count"] + upstream_source["file_count"]
    return {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "description": MANIFEST_DESCRIPTION,
        "sources": {
            paths.GDTOOLS_SNAPSHOT["id"]: gd_tools_source,
            paths.UPSTREAM_GDTOOLKIT["id"]: upstream_source,
        },
        "totals": {
            paths.GDTOOLS_SNAPSHOT["id"]: gd_tools_source["file_count"],
            paths.UPSTREAM_GDTOOLKIT["id"]: upstream_source["file_count"],
            "files": total,
        },
    }


def serialize_manifest(manifest: dict[str, Any]) -> str:
    """Serialize a manifest deterministically."""
    return json.dumps(
        manifest,
        indent=2,
        sort_keys=True,
        ensure_ascii=False,
    ) + "\n"


def write_manifest(root: Path) -> dict[str, Any]:
    """Generate and write ``compat/corpus/manifest.json``.

    Args:
        root: Repository root.

    Returns:
        The written manifest dictionary.
    """
    manifest = build_manifest(root)
    manifest_path = root / paths.MANIFEST_PATH
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        serialize_manifest(manifest), encoding="utf-8"
    )
    return manifest


def load_manifest(root: Path) -> dict[str, Any]:
    """Load the committed corpus manifest.

    Args:
        root: Repository root.

    Returns:
        Parsed manifest dictionary.

    Raises:
        OracleError: If the manifest is missing, unreadable, or malformed.
    """
    manifest_path = root / paths.MANIFEST_PATH
    relative = paths.MANIFEST_PATH.as_posix()
    if not manifest_path.is_file():
        raise OracleError(
            "manifest_missing",
            f"manifest missing: {relative}",
            path=relative,
        )
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise OracleError(
            "manifest_invalid",
            f"manifest is not valid JSON: {relative}: {exc}",
            path=relative,
        ) from exc
    if not isinstance(data, dict):
        raise OracleError(
            "manifest_invalid",
            f"manifest root must be an object: {relative}",
            path=relative,
        )
    if data.get("schema_version") != MANIFEST_SCHEMA_VERSION:
        raise OracleError(
            "manifest_invalid",
            (
                f"unsupported manifest schema version: "
                f"{data.get('schema_version')!r}"
            ),
            path=relative,
        )
    if not isinstance(data.get("sources"), dict):
        raise OracleError(
            "manifest_invalid",
            f"manifest sources must be an object: {relative}",
            path=relative,
        )
    return data


def _metadata_view(manifest: dict[str, Any]) -> dict[str, Any]:
    """Return manifest metadata without derived counts or file entries."""
    view: dict[str, Any] = {
        key: value
        for key, value in manifest.items()
        if key not in {"sources", "totals"}
    }
    sources: dict[str, Any] = {}
    raw_sources = manifest.get("sources", {})
    if isinstance(raw_sources, dict):
        for source_id, source in raw_sources.items():
            if isinstance(source, dict):
                sources[source_id] = {
                    key: value
                    for key, value in source.items()
                    if key not in {"files", "file_count"}
                }
            else:
                sources[source_id] = source
    view["sources"] = sources
    return view


def _validate_manifest_counts(
    manifest: dict[str, Any],
    errors: list[dict],
) -> None:
    """Check that manifest file counts and totals are internally consistent."""
    manifest_relative = paths.MANIFEST_PATH.as_posix()
    sources = manifest.get("sources", {})
    if not isinstance(sources, dict):
        return
    counted: dict[str, int] = {}
    for source_id, source in sources.items():
        if not isinstance(source, dict):
            continue
        files = source.get("files")
        count = len(files) if isinstance(files, list) else 0
        counted[source_id] = count
        if source.get("file_count") != count:
            errors.append(
                error_record(
                    "manifest_drift",
                    (
                        f"manifest file_count mismatch for {source_id}: "
                        f"{source.get('file_count')!r} != {count}"
                    ),
                    path=manifest_relative,
                    source=source_id,
                )
            )
    totals = manifest.get("totals")
    if not isinstance(totals, dict):
        errors.append(
            error_record(
                "manifest_invalid",
                "manifest totals must be an object",
                path=manifest_relative,
            )
        )
        return
    for source_id, count in sorted(counted.items()):
        if totals.get(source_id) != count:
            errors.append(
                error_record(
                    "manifest_drift",
                    (
                        f"manifest total mismatch for {source_id}: "
                        f"{totals.get(source_id)!r} != {count}"
                    ),
                    path=manifest_relative,
                    source=source_id,
                )
            )
    expected_total = sum(counted.values())
    if totals.get("files") != expected_total:
        errors.append(
            error_record(
                "manifest_drift",
                (
                    "manifest total file count mismatch: "
                    f"{totals.get('files')!r} != {expected_total}"
                ),
                path=manifest_relative,
            )
        )


def _entry_within_source_root(path: str, source_root: str) -> bool:
    """Return whether a manifest entry path is inside its source root.

    Args:
        path: Repo-relative manifest entry path.
        source_root: Repo-relative source root directory.

    Returns:
        True when ``path`` is a relative path strictly under ``source_root``
        without parent traversal.
    """
    pure_path = PurePosixPath(path)
    root = PurePosixPath(source_root)
    if pure_path.is_absolute() or ".." in pure_path.parts:
        return False
    if pure_path == root:
        return False
    try:
        pure_path.relative_to(root)
    except ValueError:
        return False
    return True


def _validate_manifest_files(
    root: Path,
    manifest: dict[str, Any],
    source_id: str,
    source_root: str,
    expected_files: dict[str, dict[str, Any]],
    errors: list[dict],
) -> None:
    """Validate one source's manifest file entries against disk."""
    sources = manifest.get("sources", {})
    source = sources.get(source_id) if isinstance(sources, dict) else None
    if not isinstance(source, dict):
        errors.append(
            error_record(
                "manifest_drift",
                f"manifest missing source section: {source_id}",
                path=paths.MANIFEST_PATH.as_posix(),
                source=source_id,
            )
        )
        return
    raw_files = source.get("files")
    if not isinstance(raw_files, list):
        errors.append(
            error_record(
                "manifest_invalid",
                f"manifest source files must be a list: {source_id}",
                path=paths.MANIFEST_PATH.as_posix(),
                source=source_id,
            )
        )
        return

    listed: dict[str, dict[str, Any]] = {}
    for entry in raw_files:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("path"), str)
            or not isinstance(entry.get("sha256"), str)
            or not isinstance(entry.get("size"), int)
        ):
            errors.append(
                error_record(
                    "manifest_invalid",
                    f"malformed manifest file entry in {source_id}",
                    path=paths.MANIFEST_PATH.as_posix(),
                    source=source_id,
                )
            )
            continue
        path = entry["path"]
        if path in listed:
            errors.append(
                error_record(
                    "manifest_invalid",
                    f"duplicate manifest entry for {path}",
                    path=path,
                    source=source_id,
                )
            )
            continue
        listed[path] = entry

    for path in sorted(expected_files):
        if path not in listed:
            errors.append(
                error_record(
                    "manifest_missing_entry",
                    (
                        "corpus file exists on disk but is not in "
                        f"manifest: {path}"
                    ),
                    path=path,
                    source=source_id,
                )
            )

    for path in sorted(listed):
        entry = listed[path]
        if not _entry_within_source_root(path, source_root):
            errors.append(
                error_record(
                    "manifest_invalid",
                    (
                        "manifest entry is outside source root "
                        f"{source_root}: {path}"
                    ),
                    path=path,
                    source=source_id,
                )
            )
            continue
        disk_path = root / path
        if path not in expected_files and disk_path.is_file():
            errors.append(
                error_record(
                    "manifest_drift",
                    (
                        "manifest entry is not an expected corpus file: "
                        f"{path}"
                    ),
                    path=path,
                    source=source_id,
                )
            )
            continue
        if not disk_path.is_file():
            errors.append(
                error_record(
                    "missing_file",
                    f"manifest file missing on disk: {path}",
                    path=path,
                    source=source_id,
                )
            )
            continue
        data = disk_path.read_bytes()
        actual_sha = _sha256_bytes(data)
        if entry["sha256"] != actual_sha:
            errors.append(
                error_record(
                    "hash_mismatch",
                    f"manifest hash mismatch for {path}",
                    path=path,
                    source=source_id,
                    expected=entry["sha256"],
                    actual=actual_sha,
                )
            )
        elif entry["size"] != len(data):
            errors.append(
                error_record(
                    "hash_mismatch",
                    f"manifest size mismatch for {path}",
                    path=path,
                    source=source_id,
                    expected=entry["size"],
                    actual=len(data),
                )
            )


def check_manifest(root: Path) -> list[dict]:
    """Validate manifest hashes, provenance, and completeness.

    Args:
        root: Repository root.

    Returns:
        Sorted list of structured errors; empty means the manifest is valid.
    """
    manifest_relative = paths.MANIFEST_PATH.as_posix()
    try:
        manifest = load_manifest(root)
        expected = build_manifest(root)
    except OracleError as exc:
        return [exc.to_record()]

    errors: list[dict] = []
    if _metadata_view(expected) != _metadata_view(manifest):
        errors.append(
            error_record(
                "manifest_drift",
                "manifest metadata or provenance differs from corpus",
                path=manifest_relative,
            )
        )
    _validate_manifest_counts(manifest, errors)

    for source_id, expected_source in expected["sources"].items():
        expected_files = {
            record["path"]: record
            for record in expected_source["files"]
        }
        _validate_manifest_files(
            root,
            manifest,
            source_id,
            expected_source["root"],
            expected_files,
            errors,
        )

    return sort_errors(errors)


def manifest_counts(manifest: dict[str, Any]) -> dict[str, int]:
    """Return normalized manifest totals for CLI output."""
    totals = manifest.get("totals", {})
    return {
        paths.GDTOOLS_SNAPSHOT["id"]: int(
            totals.get(paths.GDTOOLS_SNAPSHOT["id"], 0)
        ),
        paths.UPSTREAM_GDTOOLKIT["id"]: int(
            totals.get(paths.UPSTREAM_GDTOOLKIT["id"], 0)
        ),
        "total": int(totals.get("files", 0)),
    }
