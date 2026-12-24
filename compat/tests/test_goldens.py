"""Tests for deterministic formatter and parser golden baselines."""

from __future__ import annotations

import json
import os
import stat
import tempfile
import unittest
from pathlib import Path

from gdtoolkit.formatter import format_code

from gdtools_oracle import paths
from gdtools_oracle.goldens import (
    build_golden_files,
    write_golden_files,
)
from gdtools_oracle.manifest import write_manifest
from gdtools_oracle.parser_baselines import PARSER_EDGE_INPUTS
from gdtools_oracle.pipeline import generate_goldens, verify_goldens

try:
    from .support import make_corpus
except ImportError:
    from support import make_corpus


def _golden_tree(root: Path) -> dict[str, bytes]:
    """Return all files under ``compat/goldens`` keyed by relative path."""
    base = root / "compat/goldens"
    if not base.is_dir():
        return {}
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(base.rglob("*"))
        if path.is_file()
    }


def _load_json(path: Path) -> dict:
    """Load and return a JSON document."""
    return json.loads(path.read_text(encoding="utf-8"))


class GoldenGenerationTests(unittest.TestCase):
    """Golden generation is deterministic and preserves exact bytes."""

    def test_repeat_generation_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            first = generate_goldens(root)
            self.assertEqual(first["status"], "ok")
            self.assertGreater(first["written"], 0)
            before = _golden_tree(root)
            second = generate_goldens(root)
            self.assertEqual(second["status"], "ok")
            self.assertEqual(second["written"], 0)
            self.assertEqual(second["goldens"], first["goldens"])
            self.assertEqual(_golden_tree(root), before)
            verify = verify_goldens(root)
            self.assertEqual(verify["status"], "ok")
            self.assertEqual(verify["mismatches"], [])
            self.assertEqual(verify["checked"], first["total"])

    def test_exact_formatted_bytes_and_utf8_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            extra_path = (
                "compat/corpus/upstream-gdtoolkit-4.8.0/tests/"
                "utf8_crlf.gd"
            )
            content = (
                "extends Node\r\n"
                "var label = \"héllo ✓\"\r\n"
            )
            target = root / extra_path
            target.write_bytes(content.encode("utf-8"))
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline = _load_json(
                root / paths.FORMATTER_GOLDEN_DIR / "baseline.json"
            )
            records = {
                record["path"]: record
                for record in baseline["corpus"]
            }
            record = records[extra_path]
            self.assertEqual(record["status"], "ok")
            output_path = (
                root / paths.FORMATTER_GOLDEN_DIR / record["output_path"]
            )
            expected = format_code(
                content, max_line_length=100
            ).encode("utf-8")
            self.assertEqual(output_path.read_bytes(), expected)
            self.assertEqual(record["output_size"], len(expected))
            parser = _load_json(
                root / paths.PARSER_GOLDEN_DIR / "baseline.json"
            )
            edges = {
                edge["id"]: edge
                for edge in parser["edge_inputs"]
            }
            self.assertEqual(
                edges["crlf_line_endings"]["content"],
                "extends Node\r\nfunc _ready():\r\n\tpass\r\n",
            )
            self.assertEqual(
                edges["non_ascii_utf8"]["content"],
                "var greeting = \"héllo ✓\"\n",
            )

    def test_invalid_input_coverage_structured_failures(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            formatter = _load_json(
                root / paths.FORMATTER_GOLDEN_DIR / "baseline.json"
            )
            formatter_errors = {
                record["path"]: record["error"]
                for record in formatter["corpus"]
                if record["status"] == "error"
            }
            bad_path = "gd-tools/tests/fixtures/bad.gd"
            self.assertIn(bad_path, formatter_errors)
            formatter_error = formatter_errors[bad_path]
            self.assertEqual(
                formatter_error["error_kind"],
                "UnexpectedToken",
            )
            self.assertIsInstance(formatter_error["line"], int)
            self.assertIsInstance(formatter_error["column"], int)
            self.assertIsInstance(formatter_error["offset"], int)
            self.assertTrue(formatter_error["message"])
            parser = _load_json(
                root / paths.PARSER_GOLDEN_DIR / "baseline.json"
            )
            parser_errors = {
                record["path"]: record["error"]
                for record in parser["corpus_errors"]
            }
            self.assertIn(bad_path, parser_errors)
            parser_error = parser_errors[bad_path]
            self.assertEqual(
                parser_error["error_kind"],
                "UnexpectedToken",
            )
            self.assertIsInstance(parser_error["line"], int)
            self.assertIsInstance(parser_error["column"], int)
            self.assertIsInstance(parser_error["offset"], int)
            self.assertEqual(
                parser["summary"]["corpus_total"],
                len(formatter["corpus"]),
            )
            self.assertEqual(
                [edge["id"] for edge in parser["edge_inputs"]],
                [edge_id for edge_id, _content in PARSER_EDGE_INPUTS],
            )
            edges = {
                edge["id"]: edge
                for edge in parser["edge_inputs"]
            }
            for edge_id in (
                "empty",
                "whitespace_only",
                "missing_final_newline",
                "crlf_line_endings",
                "non_ascii_utf8",
            ):
                self.assertEqual(edges[edge_id]["status"], "ok")
            self.assertEqual(
                edges["invalid_character"]["error"]["error_kind"],
                "UnexpectedCharacters",
            )
            self.assertEqual(
                edges["invalid_character"]["error"]["allowed"],
                sorted(
                    edges["invalid_character"]["error"]["allowed"]
                ),
            )
            self.assertEqual(
                edges["keyword_token"]["error"]["error_kind"],
                "UnexpectedToken",
            )
            self.assertEqual(
                edges["invalid_indentation"]["error"]["error_kind"],
                "DedentError",
            )
            self.assertEqual(
                edges["nul_byte"]["status"],
                "error",
            )
            self.assertEqual(
                parser["normalization"]["volatile_fields"],
                [],
            )

    def test_runner_observations_normalize_temp_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline_path = (
                root / paths.FORMATTER_GOLDEN_DIR / "baseline.json"
            )
            baseline = _load_json(baseline_path)
            runner = baseline["runner"]
            self.assertEqual(
                runner["entrypoint"],
                "gd_tools.format_runner.run_format",
            )
            self.assertTrue(runner["unavailable_surfaces"])
            self.assertTrue(runner["limitations"])
            modes = runner["modes"]
            self.assertEqual(
                set(modes),
                {"format", "check", "diff"},
            )
            for mode in modes.values():
                self.assertEqual(mode["status"], "ok")
            check_paths = modes["check"]["result"][
                "files_needing_format_paths"
            ]
            self.assertTrue(check_paths)
            for path in check_paths:
                self.assertTrue(path.startswith("<TEMP_DIR>/work/"))
            diffs = modes["diff"]["result"]["diffs"]
            self.assertTrue(diffs)
            for diff in diffs:
                self.assertIn("<TEMP_DIR>/work/", diff)
                self.assertNotIn("/tmp/", diff)
            self.assertIn(
                "<TEMP_DIR>/work/invalid_syntax.gd",
                modes["check"]["stderr"],
            )
            self.assertIn(
                "files_after",
                modes["format"],
            )
            self.assertGreater(
                modes["format"]["result"]["files_formatted"],
                0,
            )
            self.assertEqual(
                modes["format"]["result"]["files_skipped"],
                1,
            )
            baseline_text = baseline_path.read_text(encoding="utf-8")
            self.assertNotIn(str(root), baseline_text)

    def test_golden_drift_detects_missing_altered_and_unexpected(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            output_rel = (
                paths.FORMATTER_GOLDEN_DIR
                / "outputs/gd-tools/src/gd_tools/addons/clean.gd"
            )
            output_path = root / output_rel
            self.assertTrue(output_path.is_file())
            output_path.unlink()
            missing = verify_goldens(root)
            self.assertEqual(missing["status"], "error")
            codes = {
                item["code"] for item in missing["mismatches"]
            }
            self.assertIn("golden_missing", codes)
            generate_goldens(root)
            baseline_path = (
                root / paths.FORMATTER_GOLDEN_DIR / "baseline.json"
            )
            baseline_path.write_bytes(
                baseline_path.read_bytes() + b"\n"
            )
            altered = verify_goldens(root)
            self.assertEqual(altered["status"], "error")
            codes = {
                item["code"] for item in altered["mismatches"]
            }
            self.assertIn("golden_altered", codes)
            generate_goldens(root)
            extra = (
                root
                / paths.PARSER_GOLDEN_DIR
                / "unexpected.json"
            )
            extra.write_text("{}\n", encoding="utf-8")
            unexpected = verify_goldens(root)
            self.assertEqual(unexpected["status"], "error")
            codes = {
                item["code"]
                for item in unexpected["mismatches"]
            }
            self.assertIn("golden_unexpected", codes)

    def test_write_failure_leaves_existing_golden_tree_unchanged(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            unexpected = (
                root / paths.PARSER_GOLDEN_DIR / "keep.json"
            )
            unexpected.write_text("{}\n", encoding="utf-8")
            before = _golden_tree(root)
            files = build_golden_files(root)
            changed = {
                rel: data + b"\n" for rel, data in files.items()
            }
            target_rel = sorted(changed)[-1]
            changed[target_rel] = None  # type: ignore[assignment]
            with self.assertRaises(TypeError):
                write_golden_files(root, changed)
            self.assertEqual(_golden_tree(root), before)
            self.assertTrue(unexpected.is_file())

    def test_replacement_preserves_existing_golden_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            target_rel = sorted(build_golden_files(root))[0]
            target = root / target_rel
            os.chmod(target, 0o640)
            files = build_golden_files(root)
            files[target_rel] = files[target_rel] + b"\n"
            written = write_golden_files(root, files)
            self.assertEqual(written, 1)
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o640)
            self.assertEqual(target.read_bytes(), files[target_rel])

    def test_new_golden_respects_current_umask(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            target_rel = (
                paths.FORMATTER_GOLDEN_DIR / "new_mode_check.txt"
            ).as_posix()
            target = root / target_rel
            self.assertFalse(target.exists())
            files = build_golden_files(root)
            files[target_rel] = b"mode\n"
            previous_umask = os.umask(0o027)
            try:
                written = write_golden_files(root, files)
            finally:
                os.umask(previous_umask)
            self.assertEqual(written, 1)
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o640)

    def test_verify_reports_all_built_goldens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            files = build_golden_files(root)
            self.assertIn(
                (
                    paths.FORMATTER_GOLDEN_DIR / "baseline.json"
                ).as_posix(),
                files,
            )
            self.assertIn(
                (paths.PARSER_GOLDEN_DIR / "baseline.json").as_posix(),
                files,
            )
            self.assertIn(
                (paths.LINTER_GOLDEN_DIR / "baseline.json").as_posix(),
                files,
            )
            self.assertIn(
                (paths.COVERAGE_GOLDEN_DIR / "baseline.json").as_posix(),
                files,
            )
            self.assertIn(
                (paths.CONTRACT_GOLDEN_DIR / "baseline.json").as_posix(),
                files,
            )
            self.assertIn(
                (paths.CONTRACT_GOLDEN_DIR / "schema.json").as_posix(),
                files,
            )
            self.assertIn(
                (
                    paths.TEST_RUNNER_GOLDEN_DIR / "baseline.json"
                ).as_posix(),
                files,
            )
            self.assertIn(
                (
                    paths.TEST_RUNNER_GOLDEN_DIR
                    / "junit/pass_fail_skip_flaky.xml"
                ).as_posix(),
                files,
            )
            self.assertEqual(len(files), len(set(files)))


if __name__ == "__main__":
    unittest.main()
