"""Tests for committed native test-runner baselines."""

from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.test_runner_baselines import (
    TEST_RUNNER_BASELINE_FILE,
    TEST_RUNNER_JUNIT_DIR,
    TEST_RUNNER_SCHEMA_VERSION,
    build_test_runner_golden_files,
)


def _committed_baseline() -> dict:
    """Load the committed test-runner baseline."""
    path = (
        paths.installed_repo_root()
        / paths.TEST_RUNNER_GOLDEN_DIR
        / TEST_RUNNER_BASELINE_FILE
    )
    return json.loads(path.read_text(encoding="utf-8"))


class TestRunnerBaselineTests(unittest.TestCase):
    """Test-runner baselines are complete, normalized, and exact."""

    def test_committed_baseline_structure_and_coverage(self) -> None:
        root = paths.installed_repo_root()
        baseline = _committed_baseline()
        self.assertEqual(
            baseline["schema_version"], TEST_RUNNER_SCHEMA_VERSION
        )
        self.assertEqual(
            baseline["oracle"]["gd_tools_commit"],
            paths.GDTOOLS_SNAPSHOT["commit"],
        )
        vectors = baseline["cli_vectors"]
        vector_ids = [vector["id"] for vector in vectors]
        self.assertEqual(len(vector_ids), len(set(vector_ids)))
        self.assertGreaterEqual(len(vectors), 16)
        categories = {vector["category"] for vector in vectors}
        self.assertEqual(
            categories,
            {
                "runner",
                "discovery",
                "gut_migration",
                "godot_version",
                "import",
                "preflight",
                "flag_validation",
                "addon_files",
            },
        )
        for vector in vectors:
            self.assertEqual(
                vector["compare"],
                {"stdout": "exact", "stderr": "exact"},
            )
            self.assertIn("exit_code", vector["expected"])
            self.assertIsInstance(vector["fixture"]["files"], dict)
            if "expected_files" in vector:
                self.assertTrue(vector["expected_files"])
            if "divergence" in vector:
                self.assertIsInstance(vector["divergence"], str)
                self.assertTrue(vector["divergence"])
        addon_vector = next(
            vector
            for vector in vectors
            if vector["id"] == "cli_test_deploys_native_addon"
        )
        self.assertTrue(addon_vector["verify_addon"])
        self.assertEqual(addon_vector["expected"]["exit_code"], 0)

        expectations = {
            "cli_test_json_pass_junit": (0, {"passed": 2}),
            "cli_test_json_fail": (1, {"failed": 1}),
            "cli_test_json_skip_flaky_junit": (0, {"skipped": 1}),
            "cli_test_no_exit_code_failure": (
                0,
                {"status": "failed"},
            ),
            "cli_test_suite_filter": (0, {"total": 2}),
            "cli_test_deploys_native_addon": (0, {"passed": 2}),
            "cli_test_error_suite_status": (2, {"status": "error"}),
            "cli_test_error_no_suites": (2, {}),
            "cli_test_tag_filter_no_match": (2, {"status": "error"}),
            "cli_test_error_gut_runtime_flag": (2, {"status": "error"}),
            "cli_test_error_gut_runtime_config": (
                2,
                {"status": "error"},
            ),
            "cli_test_error_unsupported_godot": (
                2,
                {"status": "error"},
            ),
            "cli_test_error_import_failure": (2, {"status": "error"}),
            "cli_test_error_preflight": (2, {"status": "error"}),
        }
        by_id = {vector["id"]: vector for vector in vectors}
        for vector_id, (exit_code, data_subset) in expectations.items():
            with self.subTest(vector_id=vector_id):
                vector = by_id[vector_id]
                self.assertEqual(
                    vector["expected"]["exit_code"], exit_code
                )
                envelope = json.loads(vector["expected"]["stdout"])
                self.assertEqual(
                    envelope["exit_code"], exit_code
                )
                for key, value in data_subset.items():
                    self.assertEqual(envelope["data"][key], value)

        deferred_flags = (
            "cli_test_flag_base_unknown",
            "cli_test_flag_watch_unknown",
            "cli_test_flag_shard_unknown",
        )
        for vector_id in deferred_flags:
            with self.subTest(vector_id=vector_id):
                vector = by_id[vector_id]
                self.assertEqual(vector["expected"]["exit_code"], 2)
                envelope = json.loads(vector["expected"]["stdout"])
                self.assertEqual(envelope["data"], {})
                self.assertEqual(len(envelope["errors"]), 1)
                self.assertEqual(
                    envelope["errors"][0]["code"], "NoSuchOption"
                )
                self.assertIn(
                    "No such option", envelope["errors"][0]["message"]
                )

        parallel_range = by_id["cli_test_flag_parallel_unknown"]
        self.assertEqual(parallel_range["expected"]["exit_code"], 2)
        self.assertEqual(
            parallel_range["expected"]["stderr"],
            "Error: must be an integer between 1 and 32.\n",
        )
        parallel_envelope = json.loads(parallel_range["expected"]["stdout"])
        self.assertEqual(parallel_envelope["errors"][0]["code"], "BadParameter")
        self.assertEqual(
            parallel_envelope["errors"][0]["message"],
            "must be an integer between 1 and 32.",
        )

        compact = by_id["cli_test_flag_compact_unknown"]
        self.assertEqual(compact["expected"]["exit_code"], 2)
        compact_envelope = json.loads(compact["expected"]["stdout"])
        self.assertEqual(compact_envelope["errors"][0]["code"], "ConfigError")
        self.assertEqual(
            compact_envelope["errors"][0]["message"],
            "No test suites were found. Add a suite extending GdToolsTest.",
        )

        discovery = baseline["discovery"]
        discovery_by_id = {
            record["id"]: record for record in discovery
        }
        self.assertEqual(
            discovery_by_id["discover_tags_and_order"]["status"], "ok"
        )
        self.assertEqual(
            [
                suite["name"]
                for suite in discovery_by_id[
                    "discover_tags_and_order"
                ]["suites"]
            ],
            ["ASuite"],
        )
        self.assertEqual(
            [
                suite["name"]
                for suite in discovery_by_id[
                    "discover_isolated_flag"
                ]["suites"]
            ],
            ["IsolatedSuite", "PlainSuite"],
        )
        isolated = {
            suite["name"]: suite["isolated"]
            for suite in discovery_by_id[
                "discover_isolated_flag"
            ]["suites"]
        }
        self.assertEqual(
            isolated,
            {"IsolatedSuite": True, "PlainSuite": False},
        )
        self.assertEqual(
            discovery_by_id["discover_gut_rejected"]["status"],
            "error",
        )
        self.assertIn(
            "GUT runtime support was removed",
            discovery_by_id["discover_gut_rejected"]["error"][
                "message"
            ],
        )
        self.assertEqual(
            discovery_by_id["discover_parameterized_selector"][
                "suites"
            ][0]["tests"][0]["name"],
            "test_ranked[1-admin]",
        )

        godot = baseline["godot"]
        versions = {
            record["id"]: record
            for record in godot["version_parse"]
        }
        self.assertEqual(
            versions["version_release"]["version"], "4.8.0"
        )
        self.assertEqual(
            versions["version_three_parts"]["version"], "4.5.1"
        )
        self.assertEqual(
            versions["version_two_parts"]["version"], "4.4.0"
        )
        self.assertEqual(
            versions["version_nonzero_exit"]["status"], "error"
        )
        self.assertEqual(
            versions["version_unparseable"]["status"], "error"
        )
        compat = {
            record["version"]: record["compatible"]
            for record in godot["version_compatible"]
        }
        self.assertFalse(compat["4.4.9"])
        self.assertTrue(compat["4.5.0"])
        self.assertTrue(compat["4.8.0"])
        self.assertFalse(compat["unknown"])
        resolution = {
            record["id"]: record
            for record in godot["resolution"]
        }
        self.assertTrue(resolution["find_config_binary"]["is_valid"])
        self.assertFalse(
            resolution["find_unsupported_version"]["is_valid"]
        )
        self.assertEqual(
            resolution["find_env_priority"]["path"],
            "<TEMP_DIR>/env_godot",
        )

        payloads = baseline["result_payloads"]
        self.assertEqual(
            sorted(payloads["result_payload"]),
            [
                "artifact_index_path",
                "coverage_data_path",
                "duration",
                "failed",
                "failures",
                "junit_xml_path",
                "passed",
                "skipped",
                "status",
                "total",
            ],
        )
        self.assertEqual(
            payloads["error_payload"],
            {
                "status": "error",
                "total": 0,
                "passed": 0,
                "failed": 0,
                "skipped": 0,
                "duration": 0.0,
                "failures": [],
            },
        )
        self.assertEqual(
            [item["test"] for item in payloads["compact_failures"]],
            ["test_fail"],
        )
        self.assertEqual(len(payloads["compact_lines"]), 1)
        self.assertIn(
            "expected 2, got 1", payloads["compact_lines"][0]
        )

        self.assertEqual(len(baseline["addon_files"]), 10)
        self.assertIn(
            "addons/gd-tools-test/_version.txt",
            baseline["addon_files"],
        )
        self.assertEqual(
            baseline["addon_files"][
                "addons/gd-tools-test/_version.txt"
            ]["size"],
            6,
        )

        junit = baseline["junit"]
        self.assertEqual(
            sorted(junit),
            [
                "pass_fail_skip_flaky.xml",
                "with_artifact_index.xml",
            ],
        )
        for name, record in junit.items():
            path = root / record["path"]
            self.assertTrue(path.is_file())
            data = path.read_bytes()
            self.assertEqual(record["bytes"], len(data))
            self.assertEqual(
                record["sha256"],
                hashlib.sha256(data).hexdigest(),
            )

        self.assertEqual(
            baseline["summary"],
            {
                "addon_files": 10,
                "cli_vectors": len(vectors),
                "config_validation_cases": 7,
                "discovery_cases": 6,
                "godot_compatibility_cases": 6,
                "godot_resolution_cases": 3,
                "godot_version_parse_cases": 5,
                "junit_files": 2,
            },
        )

    def test_committed_baseline_is_normalized_and_path_free(self) -> None:
        root = paths.installed_repo_root()
        baseline_path = (
            root
            / paths.TEST_RUNNER_GOLDEN_DIR
            / TEST_RUNNER_BASELINE_FILE
        )
        text = baseline_path.read_text(encoding="utf-8")
        self.assertIn("<TEMP_DIR>", text)
        self.assertIn("<RUN_ID>", text)
        self.assertNotIn(str(root), text)
        self.assertNotIn("/tmp/", text)
        junit_dir = (
            root / paths.TEST_RUNNER_GOLDEN_DIR / TEST_RUNNER_JUNIT_DIR
        )
        for path in junit_dir.iterdir():
            self.assertIsInstance(path, Path)
            self.assertNotIn(str(root), path.read_text(encoding="utf-8"))

    def test_artifact_index_divergence_is_retired(self) -> None:
        """All 20 pinned vectors assert exact upstream artifact-index parity."""
        baseline = _committed_baseline()
        by_id = {
            vector["id"]: vector for vector in baseline["cli_vectors"]
        }
        formerly_divergent = (
            "cli_test_json_pass_junit",
            "cli_test_json_fail",
            "cli_test_json_skip_flaky_junit",
            "cli_test_no_exit_code_failure",
            "cli_test_suite_filter",
            "cli_test_error_suite_status",
            "cli_test_deploys_native_addon",
        )
        for vector_id, vector in by_id.items():
            with self.subTest(vector_id=vector_id):
                self.assertNotIn("divergence", vector)
        for vector_id in formerly_divergent:
            with self.subTest(vector_id=vector_id):
                vector = by_id[vector_id]
                self.assertTrue(
                    vector["expected"]["stderr"].startswith(
                        "Run artifacts: <TEMP_DIR>/"
                    )
                )
                payload = json.loads(vector["expected"]["stdout"])
                if "artifact_index_path" in payload["data"]:
                    self.assertIn(
                        "<RUN_ID>/artifacts.json",
                        payload["data"]["artifact_index_path"],
                    )
                for text in vector.get("expected_files", {}).values():
                    self.assertIn(
                        '<property name="artifact_index" value="', text
                    )

    def test_capture_is_deterministic_across_runs(self) -> None:
        root = paths.installed_repo_root()
        first = build_test_runner_golden_files(root, None)
        second = build_test_runner_golden_files(root, None)
        self.assertEqual(first, second)
        baseline_rel = (
            paths.TEST_RUNNER_GOLDEN_DIR / TEST_RUNNER_BASELINE_FILE
        ).as_posix()
        committed = (
            root / baseline_rel
        ).read_bytes()
        self.assertEqual(first[baseline_rel], committed)


if __name__ == "__main__":
    unittest.main()
