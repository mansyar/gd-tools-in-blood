"""Exact additive oracle diagnostic vectors for parser issues #1-#4.

The vectors live in ``compat/fixtures/parser/diagnostic_vectors.json`` and the
matching ``.gd`` files under ``compat/fixtures/parser/vectors/``. They are
additive: the committed 499-check parser baseline stays byte-stable.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Sequence

from gdtoolkit.parser import parser

from gdtools_oracle import paths
from gdtools_oracle.diagnostics import describe_error
from gdtools_oracle.parser_compare import _run_probe

VECTOR_DOCUMENT = Path(
    "compat/fixtures/parser/diagnostic_vectors.json"
)
DEFAULT_TIMEOUT_SECONDS = 120


def repository_root() -> Path:
    """Return the repository root for the installed oracle package."""
    return paths.installed_repo_root()


def load_vector_document(root: Path | None = None) -> dict[str, Any]:
    """Load the exact diagnostic vector document.

    Args:
        root: Repository root; defaults to the installed oracle root.

    Returns:
        Parsed vector document dictionary.
    """
    base = root if root is not None else repository_root()
    path = base / VECTOR_DOCUMENT
    return json.loads(path.read_text(encoding="utf-8"))


def oracle_error(content: str) -> dict[str, Any]:
    """Return the pinned oracle diagnostic record for rejected input.

    Args:
        content: GDScript source expected to be rejected by the oracle.

    Returns:
        Canonical structured oracle error record.
    """
    try:
        parser.parse(content)
    except Exception as exc:
        return describe_error(exc)
    raise AssertionError("oracle unexpectedly accepted input")


def _sha256(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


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


def _run_vector_probe(
    binary: Path | Sequence[str],
    input_paths: list[Path],
    timeout: int,
) -> dict[str, dict[str, Any]]:
    """Run a probe path or explicit command list and return observations."""
    if isinstance(binary, Path):
        return _run_probe(binary.resolve(), input_paths, timeout)
    argv = [str(part) for part in binary]
    env = os.environ.copy()
    env.update(
        {
            "GD_TOOLS_NO_UPDATE_CHECK": "1",
            "NO_COLOR": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    completed = subprocess.run(
        [*argv, "--batch", *(str(path) for path in input_paths)],
        cwd=str(Path(argv[0]).parent),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=timeout,
    )
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()
        raise AssertionError(f"probe exited with status {completed.returncode}: {detail}")
    payload = json.loads(completed.stdout.decode("utf-8"))
    if not isinstance(payload, dict) or not isinstance(
        payload.get("inputs"), list
    ):
        raise AssertionError("probe output must be an object with an inputs list")
    return {
        item["path"]: item
        for item in payload["inputs"]
        if isinstance(item, dict) and isinstance(item.get("path"), str)
    }


def compare_vector_observations(
    binary: Path | Sequence[str],
    root: Path | None = None,
    *,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Compare native probe observations against exact oracle vectors.

    Args:
        binary: Path to the native parser probe executable, or an explicit
            command list for interpreters (portable on Windows).
        root: Repository root; defaults to the installed oracle root.
        timeout: Probe subprocess timeout in seconds.

    Returns:
        Deterministic report with ``checked`` and ``mismatches`` fields.
    """
    base = root if root is not None else repository_root()
    document = load_vector_document(base)
    vectors = document["vectors"]
    input_paths = [
        (base / vector["fixture"]).resolve() for vector in vectors
    ]
    observations = _run_vector_probe(binary, input_paths, timeout)
    mismatches: list[dict[str, Any]] = []
    for vector, path in zip(vectors, input_paths):
        observation = observations.get(str(path))
        if observation is None:
            mismatches.append(
                _mismatch(vector["id"], "observation", "present", "missing")
            )
            continue
        if observation.get("status") != vector["expected_status"]:
            mismatches.append(
                _mismatch(
                    vector["id"],
                    "status",
                    vector["expected_status"],
                    observation.get("status"),
                )
            )
        if observation.get("error") != vector["expected_error"]:
            mismatches.append(
                _mismatch(
                    vector["id"],
                    "error",
                    vector["expected_error"],
                    observation.get("error"),
                )
            )
    return {
        "command": "compare-diagnostic-vectors",
        "status": "ok" if not mismatches else "mismatch",
        "binary": str(binary),
        "checked": len(vectors),
        "mismatches": mismatches,
    }


class ParserDiagnosticVectorsTests(unittest.TestCase):
    """Additive exact oracle vectors are stable, exact, and comparable."""

    def test_baseline_is_byte_stable(self) -> None:
        """The committed 499-check baseline digest is unchanged."""
        document = load_vector_document()
        baseline = document["baseline"]
        path = repository_root() / baseline["path"]
        self.assertEqual(_sha256(path.read_bytes()), baseline["sha256"])
        self.assertEqual(baseline["checks"], 499)

    def test_all_vectors_match_pinned_oracle_and_fixtures(self) -> None:
        """Each fixture byte string reproduces its exact oracle error."""
        document = load_vector_document()
        vectors = document["vectors"]
        self.assertEqual(len(vectors), 7)
        ids = [vector["id"] for vector in vectors]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual({vector["issue"] for vector in vectors}, {1, 2, 3, 4})
        self.assertEqual(
            {vector["finding"] for vector in vectors},
            {"F12", "F13", "F14", "F15"},
        )
        for vector in vectors:
            with self.subTest(vector=vector["id"]):
                data = (repository_root() / vector["fixture"]).read_bytes()
                content = vector["content"]
                self.assertEqual(data, content.encode("utf-8"))
                self.assertEqual(_sha256(data), vector["content_sha256"])
                self.assertEqual(len(data), vector["content_size"])
                self.assertEqual(vector["expected_status"], "error")
                self.assertEqual(
                    oracle_error(content), vector["expected_error"]
                )

    def _by_id(self) -> dict[str, dict[str, Any]]:
        """Return vectors indexed by their identifier."""
        return {
            vector["id"]: vector
            for vector in load_vector_document()["vectors"]
        }

    def test_issue_1_and_2_expect_dedent_nl(self) -> None:
        """Semicolon expression/return cases expect _DEDENT, _NL."""
        vectors = self._by_id()
        expected = {
            "issue1_semicolon_expr": {
                "line": 2,
                "column": 12,
                "token": {"type": "EQUAL", "value": "="},
                "expected": ["_DEDENT", "_NL"],
            },
            "issue1_semicolon_return_expr": {
                "line": 2,
                "column": 19,
                "token": {"type": "EQUAL", "value": "="},
                "expected": ["_DEDENT", "_NL"],
            },
            "issue2_semicolon_return_and": {
                "line": 2,
                "column": 15,
                "token": {"type": "AND", "value": "and"},
                "expected": ["_DEDENT", "_NL"],
            },
        }
        for vector_id, fields in expected.items():
            with self.subTest(vector=vector_id):
                error = vectors[vector_id]["expected_error"]
                for key, value in fields.items():
                    self.assertEqual(error[key], value)
                self.assertEqual(error["error_kind"], "UnexpectedToken")

    def test_issue_3_inline_lambda_exact_diagnostics(self) -> None:
        """Inline lambda vectors assert exact token, location, and names."""
        vectors = self._by_id()
        if_case = vectors["issue3_inline_lambda_return_if"][
            "expected_error"
        ]
        self.assertEqual(if_case["token"], {"type": "_NL", "value": "\n"})
        self.assertEqual((if_case["line"], if_case["column"]), (1, 26))
        self.assertEqual(len(if_case["expected"]), 24)
        self.assertEqual(
            if_case["message"],
            (
                "Unexpected token Token('_NL', '\\n') at line 1, column 26. "
                "Expected one of: AMPERSAND, AWAIT, BANG, BIN, CIRCUMFLEX, "
                "DOLLAR, FUNC, GET, HEX, LBRACE, LONG_RSTRING, LONG_STRING, "
                "LPAR, LSQB, MINUS, NAME, NOT, NUMBER, PERCENT, PLUS, "
                "REGULAR_RSTRING, REGULAR_STRING, SET, TILDE."
            ),
        )
        assign_case = vectors[
            "issue3_inline_lambda_return_if_assign"
        ]["expected_error"]
        self.assertEqual(
            assign_case["token"], {"type": "EQUAL", "value": "="}
        )
        self.assertEqual(
            (assign_case["line"], assign_case["column"]), (1, 27)
        )
        self.assertEqual(
            assign_case["previous_tokens"],
            [{"type": "IF", "value": "if"}],
        )
        self.assertEqual(len(assign_case["expected"]), 20)
        self.assertIn("_NL", assign_case["expected"])

    def test_issue_4_pattern_exact_expected_sets(self) -> None:
        """Comparison and dot patterns assert exact expected sets."""
        vectors = self._by_id()
        compare = vectors["issue4_pattern_compare"]["expected_error"]
        self.assertEqual(len(compare["expected"]), 20)
        self.assertIn("PLUS", compare["expected"])
        self.assertIn("MINUS", compare["expected"])
        self.assertNotIn("BANG", compare["expected"])
        self.assertEqual(
            compare["previous_tokens"],
            [{"type": "LESSTHAN", "value": "<"}],
        )
        dot = vectors["issue4_pattern_dot"]["expected_error"]
        self.assertEqual(len(dot["expected"]), 17)
        self.assertNotIn("TILDE", dot["expected"])
        self.assertEqual(
            dot["previous_tokens"], [{"type": "DOT", "value": "."}]
        )

    def test_vector_comparator_reports_exact_drift(self) -> None:
        """The vector comparator detects per-field diagnostic drift."""
        document = load_vector_document()
        vectors = document["vectors"]
        errors = {
            vector["id"]: vector["expected_error"] for vector in vectors
        }
        probe_script = (
            "import json\n"
            "import os\n"
            "import sys\n"
            "from pathlib import Path\n"
            "args = sys.argv[1:]\n"
            "assert args and args[0] == '--batch'\n"
            "errors = json.loads(os.environ['VECTOR_ERRORS'])\n"
            "inputs = []\n"
            "for path in args[1:]:\n"
            "    vector = Path(path).stem\n"
            "    inputs.append({\n"
            "        'path': path,\n"
            "        'status': 'error',\n"
            "        'diagnostic_count': 1,\n"
            "        'roundtrip_ok': True,\n"
            "        'lossless_ok': True,\n"
            "        'error': errors[vector],\n"
            "    })\n"
            "sys.stdout.write(json.dumps({'inputs': inputs}))\n"
        )
        original = os.environ.get("VECTOR_ERRORS")
        os.environ["VECTOR_ERRORS"] = json.dumps(errors)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                probe = Path(tmp) / "dummy_probe.py"
                probe.write_text(probe_script, encoding="utf-8")
                command = [sys.executable, str(probe)]
                result = compare_vector_observations(
                    command, repository_root(), timeout=30
                )
                self.assertEqual(result["status"], "ok")
                self.assertEqual(result["checked"], len(vectors))
                self.assertEqual(result["mismatches"], [])
                errors["issue2_semicolon_return_and"] = dict(
                    errors["issue2_semicolon_return_and"]
                )
                errors["issue2_semicolon_return_and"]["expected"] = ["_NL"]
                os.environ["VECTOR_ERRORS"] = json.dumps(errors)
                drifted = compare_vector_observations(
                    command, repository_root(), timeout=30
                )
                self.assertEqual(drifted["status"], "mismatch")
                self.assertEqual(
                    [
                        item["id"]
                        for item in drifted["mismatches"]
                        if item["surface"] == "error"
                    ],
                    ["issue2_semicolon_return_and"],
                )
        finally:
            if original is None:
                os.environ.pop("VECTOR_ERRORS", None)
            else:
                os.environ["VECTOR_ERRORS"] = original


if __name__ == "__main__":
    unittest.main()
