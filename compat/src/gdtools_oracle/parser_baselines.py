"""Deterministic parser diagnostic baseline observations."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from gdtoolkit.parser import parser

from gdtools_oracle import paths
from gdtools_oracle.diagnostics import describe_error
from gdtools_oracle.formatter_baselines import iter_corpus_entries

PARSER_EDGE_INPUTS: tuple[tuple[str, str], ...] = (
    ("empty", ""),
    ("whitespace_only", "   \n\t\n"),
    ("missing_final_newline", "extends Node"),
    (
        "crlf_line_endings",
        "extends Node\r\nfunc _ready():\r\n\tpass\r\n",
    ),
    ("non_ascii_utf8", "var greeting = \"héllo ✓\"\n"),
    ("unterminated_string", "var x = \"abc\n"),
    (
        "unclosed_parenthesis",
        "func f():\n\tvar x = (1 + 2\n",
    ),
    ("invalid_character", "var x = `abc`\n"),
    (
        "invalid_indentation",
        "func f():\n\tpass\n  pass\n",
    ),
    ("keyword_token", "func f(:\n\tpass\n"),
    ("bad_node_path", "var x = $`weird`\n"),
    ("nul_byte", "var x = 1\x00\n"),
)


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


def _parse_edge_input(
    edge_id: str,
    content: str,
) -> dict[str, Any]:
    """Capture parse status or structured failure for one edge input."""
    data = content.encode("utf-8")
    record: dict[str, Any] = {
        "id": edge_id,
        "content": content,
        "content_sha256": _sha256_bytes(data),
        "content_size": len(data),
    }
    try:
        parser.parse(content)
    except Exception as exc:
        record["status"] = "error"
        record["error"] = describe_error(exc)
    else:
        record["status"] = "ok"
    return record


def build_parser_golden_files(
    root: Path,
    manifest: dict[str, Any],
) -> dict[str, bytes]:
    """Build parser diagnostic golden files keyed by repo-relative path.

    Args:
        root: Repository root containing corpus inputs and goldens.
        manifest: Loaded corpus manifest.

    Returns:
        Mapping of repo-relative golden path to exact UTF-8 bytes.
    """
    corpus_errors: list[dict[str, Any]] = []
    corpus_ok = 0
    corpus_total = 0
    for source_id, entry in iter_corpus_entries(manifest):
        corpus_total += 1
        corpus_path = entry["path"]
        code = (root / corpus_path).read_bytes().decode("utf-8")
        try:
            parser.parse(code)
        except Exception as exc:
            corpus_errors.append(
                {
                    "source": source_id,
                    "path": corpus_path,
                    "error": describe_error(exc),
                }
            )
        else:
            corpus_ok += 1
    edge_records = [
        _parse_edge_input(edge_id, content)
        for edge_id, content in PARSER_EDGE_INPUTS
    ]
    edge_errors = sum(
        1 for record in edge_records if record["status"] == "error"
    )
    baseline = {
        "schema_version": 1,
        "oracle": {
            "gdtoolkit": paths.GDTOOLKIT_PIN,
            "gdtoolkit_commit": paths.GDTOOLKIT_COMMIT,
            "parser_api": "gdtoolkit.parser.parser.parse",
        },
        "ordering": (
            "corpus_errors: manifest source order (gd-tools, "
            "upstream-gdtoolkit-4.8.0) then manifest file order; "
            "edge_inputs: declared order in PARSER_EDGE_INPUTS"
        ),
        "normalization": {
            "message": (
                "Messages are rendered deterministically from exception "
                "fields; expected/allowed set members are sorted."
            ),
            "fields": [
                "expected (sorted)",
                "allowed (sorted)",
                "previous_tokens (history order preserved)",
            ],
            "volatile_fields": [],
        },
        "summary": {
            "corpus_total": corpus_total,
            "corpus_ok": corpus_ok,
            "corpus_errors": len(corpus_errors),
            "edge_total": len(edge_records),
            "edge_ok": len(edge_records) - edge_errors,
            "edge_errors": edge_errors,
        },
        "corpus_errors": corpus_errors,
        "edge_inputs": edge_records,
    }
    baseline_rel = (
        paths.PARSER_GOLDEN_DIR / "baseline.json"
    ).as_posix()
    return {baseline_rel: _serialize_json(baseline)}
