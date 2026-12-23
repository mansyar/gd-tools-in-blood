"""Tests for deterministic full-matrix contract goldens."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from gd_tools.config import GdToolsConfig, format_config_json
from gd_tools.schema import generate_schema_text

from gdtools_oracle import paths
from gdtools_oracle.contract_baselines import (
    CONTRACT_BASELINE_FILE,
    CONTRACT_SCHEMA_FILE,
    CONTRACT_SCHEMA_VERSION,
)
from gdtools_oracle.manifest import write_manifest
from gdtools_oracle.pipeline import generate_goldens, verify_goldens

try:
    from .support import make_corpus
except ImportError:
    from support import make_corpus


def _committed_baseline() -> dict:
    """Load the committed contract baseline from the repository."""
    path = (
        paths.installed_repo_root()
        / paths.CONTRACT_GOLDEN_DIR
        / CONTRACT_BASELINE_FILE
    )
    return json.loads(path.read_text(encoding="utf-8"))


class ContractGoldenTests(unittest.TestCase):
    """Contract goldens cover the full matrix and detect drift."""

    def test_committed_baseline_covers_full_matrix(self) -> None:
        root = paths.installed_repo_root()
        baseline_dir = root / paths.CONTRACT_GOLDEN_DIR
        baseline_path = baseline_dir / CONTRACT_BASELINE_FILE
        schema_path = baseline_dir / CONTRACT_SCHEMA_FILE
        baseline = _committed_baseline()

        self.assertEqual(
            baseline["schema_version"], CONTRACT_SCHEMA_VERSION
        )
        schema_bytes = generate_schema_text().encode("utf-8")
        self.assertEqual(schema_path.read_bytes(), schema_bytes)
        self.assertEqual(
            baseline["schema"]["bytes"], len(schema_bytes)
        )
        self.assertEqual(
            baseline["schema"]["sha256"],
            hashlib.sha256(schema_bytes).hexdigest(),
        )
        self.assertEqual(
            baseline["summary"]["schema_bytes"], len(schema_bytes)
        )
        self.assertEqual(
            baseline["summary"]["schema_sha256"],
            hashlib.sha256(schema_bytes).hexdigest(),
        )

        vectors = baseline["cli_vectors"]
        vector_ids = [vector["id"] for vector in vectors]
        self.assertEqual(len(vector_ids), len(set(vector_ids)))
        summary = baseline["summary"]["cli_vectors"]
        self.assertEqual(summary["total"], len(vectors))
        categories = {
            vector["category"] for vector in vectors
        }
        self.assertEqual(
            categories,
            {
                "config_show",
                "config_validate",
                "config_schema",
                "root_cli",
            },
        )
        by_category: dict[str, int] = {}
        for vector in vectors:
            category = vector["category"]
            by_category[category] = by_category.get(category, 0) + 1
            compare = vector["compare"]
            self.assertEqual(compare["exit_code"], "exact")
            self.assertIn(
                compare["stdout"],
                baseline["vector_strictness"]["allowed_values"],
            )
            self.assertIn(
                compare["stderr"],
                baseline["vector_strictness"]["allowed_values"],
            )
        self.assertEqual(summary["by_category"], by_category)
        self.assertEqual(summary["strict_stdout"], 73)
        self.assertEqual(summary["exit_only_stdout"], 25)
        self.assertEqual(summary["with_expected_files"], 4)

        self.assertEqual(baseline["summary"]["config_cases"], 32)
        self.assertEqual(baseline["summary"]["discovery_cases"], 20)
        self.assertEqual(
            baseline["summary"]["project_root_cases"], 6
        )

        text = baseline_path.read_text(encoding="utf-8")
        self.assertIn("<TEMP_DIR>", text)
        self.assertNotIn("/tmp/", text)

    def test_contract_exact_bytes_and_normalization(self) -> None:
        baseline = _committed_baseline()
        vectors = {
            vector["id"]: vector
            for vector in baseline["cli_vectors"]
        }
        schema_vector = vectors["config_schema_stdout"]
        self.assertEqual(
            schema_vector["expected"]["stdout"],
            generate_schema_text() + "\n",
        )
        nested = vectors["config_schema_output_nested"]
        self.assertEqual(
            nested["expected_files"]["out/nested/schema.json"],
            generate_schema_text(),
        )
        unicode_vector = vectors[
            "config_validate_unicode_warning_root_json"
        ]
        stdout = unicode_vector["expected"]["stdout"]
        self.assertIn("tëst_✓", stdout)
        self.assertNotIn("\\u", stdout)
        self.assertNotIn("\n", stdout[:-1])
        self.assertTrue(stdout.endswith("\n"))
        missing = vectors["config_validate_missing_config_root_json"]
        self.assertIn(
            "<TEMP_DIR>/work/project/gd-tools.toml",
            missing["expected"]["stdout"],
        )

        config_cases = {
            case["id"]: case for case in baseline["config"]
        }
        self.assertEqual(
            config_cases["format_json_defaults"]["output"],
            format_config_json(GdToolsConfig()),
        )
        self.assertFalse(
            config_cases["format_json_defaults"]["output"].endswith(
                "\n"
            )
        )

    def test_contract_library_cases_cover_edge_rules(self) -> None:
        baseline = _committed_baseline()
        config_cases = {
            case["id"]: case for case in baseline["config"]
        }
        gut = config_cases["load_runtime_gut"]
        self.assertEqual(gut["status"], "error")
        self.assertEqual(gut["error"]["exit_code"], 2)
        self.assertIn(
            'test.runtime = "gut"', gut["error"]["message"]
        )
        self.assertIn(
            "GUT runtime support was removed",
            gut["error"]["message"],
        )
        self.assertEqual(
            config_cases["load_coverage_invalid_format"]["status"],
            "error",
        )
        self.assertEqual(
            config_cases["load_coverage_min_percent_low"]["status"],
            "error",
        )
        self.assertEqual(
            config_cases["load_coverage_min_percent_high"]["status"],
            "error",
        )
        self.assertEqual(
            config_cases["load_unknown_top_level_key"]["status"],
            "error",
        )
        schema_key = config_cases["load_schema_key_allowed"]
        self.assertEqual(schema_key["status"], "ok")
        coercion = config_cases["load_type_coercions_valid"]
        self.assertEqual(coercion["status"], "ok")
        self.assertEqual(
            coercion["config"]["test"]["timeout_seconds"], 3.0
        )
        self.assertEqual(coercion["config"]["test"]["retries"], 2)
        self.assertEqual(coercion["config"]["test"]["parallel"], 2)
        self.assertTrue(coercion["config"]["coverage"]["enabled"])
        self.assertEqual(
            config_cases["load_fractional_int_rejected"]["status"],
            "error",
        )
        bool_coerced = config_cases["load_bool_for_int_coerced"]
        self.assertEqual(bool_coerced["status"], "ok")
        self.assertEqual(bool_coerced["config"]["test"]["retries"], 1)
        self.assertEqual(
            config_cases["load_tags_string_rejected"]["status"],
            "error",
        )
        mixed_warnings = config_cases[
            "validate_paths_mixed_missing"
        ]["warnings"]
        self.assertEqual(
            mixed_warnings,
            [
                (
                    "test.test_dirs: directory 'missing_tests' "
                    "does not exist"
                ),
                "godot.binary: file 'godot' does not exist",
                (
                    "coverage.output_dir: parent directory of "
                    "'missing_parent/coverage' does not exist"
                ),
                (
                    "lint.exclude: directory 'missing_lint' "
                    "does not exist"
                ),
                (
                    "format.exclude: directory 'missing_format' "
                    "does not exist"
                ),
                (
                    "coverage.exclude: directory 'missing_cov' "
                    "does not exist"
                ),
            ],
        )
        self.assertEqual(
            config_cases["validate_paths_clean"]["warnings"], []
        )
        runtime_python = config_cases["load_runtime_python_rejected"]
        self.assertIn("test.runtime", runtime_python["error"]["message"])
        self.assertIn(
            "Input should be 'native'", runtime_python["error"]["message"]
        )
        self.assertIn("literal_error", runtime_python["error"]["message"])
        runtime_int = config_cases["load_runtime_int_rejected"]
        self.assertIn(
            "input_value=5, input_type=int",
            runtime_int["error"]["message"],
        )
        non_tables = config_cases["load_non_table_sections"]
        self.assertIn(
            "5 validation errors for GdToolsConfig",
            non_tables["error"]["message"],
        )
        self.assertIn(
            "instance of CoverageConfig", non_tables["error"]["message"]
        )
        repr_case = config_cases["load_repr_quotes_controls"]
        self.assertIn(
            "input_value='a\\'b\"c\\\\d\\ne\\rf\\tg\\x08h\\x0ci\\x01j'",
            repr_case["error"]["message"],
        )
        self.assertEqual(
            config_cases["validate_paths_symlinked_clean"]["warnings"], []
        )
        self.assertIn(
            '"prefix": "a\\"b\\\\c\\nd\\re\\tf\\bg\\fh\\u0001i"',
            config_cases["format_json_escapes_control"]["output"],
        )
        self.assertIn(
            'prefix = "a\\"b\\\\c\\nd\\re\tf\\bg\\fh\\u0001i"',
            config_cases["format_toml_escapes_control"]["output"],
        )
        self.assertIn(
            '"test_dirs": [\n      "t\\u00ebst_\\u2713"\n    ]',
            config_cases["format_json_unicode"]["output"],
        )
        self.assertIn(
            '"tëst_✓"',
            config_cases["format_toml_unicode"]["output"],
        )

        project_cases = {
            case["id"]: case for case in baseline["project_root"]
        }
        self.assertEqual(
            project_cases["upward_from_nested_cwd"]["root"],
            "<TEMP_DIR>/work/project",
        )
        self.assertEqual(
            project_cases["explicit_valid_overrides_cwd"]["root"],
            "<TEMP_DIR>/work/project",
        )
        self.assertEqual(
            project_cases["cwd_outside_project"]["status"], "error"
        )
        self.assertIn(
            "project.godot not found in any parent directory",
            project_cases["cwd_outside_project"]["error"]["message"],
        )
        self.assertEqual(
            project_cases["explicit_missing_project_godot"]["status"],
            "error",
        )
        self.assertEqual(
            project_cases["upward_symlinked_project_godot"]["root"],
            "<TEMP_DIR>/work/project",
        )
        self.assertEqual(
            project_cases["explicit_symlinked_project_godot"]["root"],
            "<TEMP_DIR>/work/project",
        )

        discovery = {
            case["id"]: case for case in baseline["discovery"]
        }
        self.assertEqual(
            discovery["bare_name_any_depth"]["files"],
            ["search/keep/root.gd", "search/nested/keep.gd"],
        )
        self.assertEqual(
            sorted(discovery["path_prefix_relative_search_root"]["files"]),
            [
                "search/main.gd",
                "search/src/vendor/d.gd",
                "search/vendor/a.gd",
                "search/vendorx/c.gd",
            ],
        )
        self.assertNotIn(
            "search/vendor/deep/b.gd",
            discovery["path_prefix_mixed_separators"]["files"],
        )
        self.assertIn(
            "search/vendor/a.gd",
            discovery["path_prefix_mixed_separators"]["files"],
        )
        self.assertEqual(
            len(discovery["case_insensitive_gd"]["files"]), 3
        )
        self.assertEqual(
            sorted(discovery["hidden_paths_included"]["files"]),
            [
                "search/.dotfile.gd",
                "search/.hidden/inside.gd",
                "search/visible.gd",
            ],
        )
        self.assertEqual(
            sorted(discovery["hidden_dir_excluded_when_listed"]["files"]),
            ["search/.dotfile.gd", "search/visible.gd"],
        )
        self.assertIn(
            "search/ignored.gd",
            discovery["gitignore_contents_ignored"]["files"],
        )
        self.assertIn(
            "search/ignored_dir/x.gd",
            discovery["gitignore_contents_ignored"]["files"],
        )
        self.assertEqual(
            discovery["symlinked_directories_not_followed"]["files"],
            ["search/main.gd", "search/real/target.gd"],
        )
        self.assertEqual(
            discovery["single_file_bare_parent_allowed"]["files"],
            ["vendor/a.gd"],
        )
        self.assertEqual(
            discovery["single_file_uppercase_gd"]["files"],
            ["SCENE.GD"],
        )
        self.assertEqual(
            discovery[
                "single_file_absolute_outside_cwd_not_excluded"
            ]["files"],
            [
                (
                    "<TEMP_DIR>/work/single/vendor/deep/a.gd"
                )
            ],
        )
        self.assertEqual(
            discovery["many_first_seen_dedup"]["files"],
            [
                "search/a.gd",
                "search/sub/deep.gd",
                "other/b.gd",
            ],
        )

    def test_contract_generation_is_repeat_clean_and_detects_drift(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            first = generate_goldens(root)
            self.assertEqual(first["status"], "ok")
            baseline_path = (
                root
                / paths.CONTRACT_GOLDEN_DIR
                / CONTRACT_BASELINE_FILE
            )
            schema_path = (
                root
                / paths.CONTRACT_GOLDEN_DIR
                / CONTRACT_SCHEMA_FILE
            )
            self.assertTrue(baseline_path.is_file())
            self.assertTrue(schema_path.is_file())
            contract_before = {
                baseline_path: baseline_path.read_bytes(),
                schema_path: schema_path.read_bytes(),
            }
            second = generate_goldens(root)
            self.assertEqual(second["status"], "ok")
            self.assertEqual(second["written"], 0)
            for path, data in contract_before.items():
                self.assertEqual(path.read_bytes(), data)
            verify = verify_goldens(root)
            self.assertEqual(verify["status"], "ok")
            self.assertEqual(verify["mismatches"], [])

            baseline_path.unlink()
            missing = verify_goldens(root)
            self.assertEqual(missing["status"], "error")
            self.assertTrue(
                any(
                    mismatch["code"] == "golden_missing"
                    and mismatch.get("path")
                    == (
                        paths.CONTRACT_GOLDEN_DIR
                        / CONTRACT_BASELINE_FILE
                    ).as_posix()
                    for mismatch in missing["mismatches"]
                )
            )
            generate_goldens(root)

            baseline_path.write_bytes(
                baseline_path.read_bytes() + b"\n"
            )
            altered = verify_goldens(root)
            self.assertEqual(altered["status"], "error")
            self.assertTrue(
                any(
                    mismatch["code"] == "golden_altered"
                    and mismatch.get("path")
                    == (
                        paths.CONTRACT_GOLDEN_DIR
                        / CONTRACT_BASELINE_FILE
                    ).as_posix()
                    for mismatch in altered["mismatches"]
                )
            )
            generate_goldens(root)

            extra = (
                root
                / paths.CONTRACT_GOLDEN_DIR
                / "unexpected.json"
            )
            extra.write_text("{}\n", encoding="utf-8")
            unexpected = verify_goldens(root)
            self.assertEqual(unexpected["status"], "error")
            self.assertTrue(
                any(
                    mismatch["code"] == "golden_unexpected"
                    and mismatch.get("path")
                    == extra.relative_to(root).as_posix()
                    for mismatch in unexpected["mismatches"]
                )
            )


if __name__ == "__main__":
    unittest.main()
