"""Tests for the deterministic real-Godot fixture project."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from gd_tools.native_test.discovery import discover_native_suites

from gdtools_oracle import paths

try:
    from .support import NATIVE_TEST_FIXTURE, copy_native_test_project
except ImportError:
    from support import NATIVE_TEST_FIXTURE, copy_native_test_project


class NativeTestProjectFixtureTests(unittest.TestCase):
    """Fixture layout is clean, self-contained, and discoverable."""

    def test_committed_fixture_has_no_generated_artifacts(self) -> None:
        fixture = paths.installed_repo_root() / NATIVE_TEST_FIXTURE
        self.assertTrue((fixture / "project.godot").is_file())
        self.assertTrue((fixture / "gd-tools.toml").is_file())
        names = {path.name for path in fixture.rglob("*")}
        for generated in (
            ".gd-tools",
            ".godot",
            "addons",
            "lifecycle.log",
            ".flaky_attempt",
            "results.xml",
        ):
            self.assertNotIn(generated, names)
        suites = sorted(
            path.name
            for path in (fixture / "test").glob("*.gd")
        )
        self.assertEqual(
            suites,
            [
                "lifecycle_suite.gd",
                "ordering_a_suite.gd",
                "ordering_b_suite.gd",
                "parameterize_suite.gd",
                "pass_fail_skip_suite.gd",
                "retry_flaky_suite.gd",
                "tag_gated_suite.gd",
                "timeout_suite.gd",
            ],
        )

    def test_copy_to_temp_and_discovery_cover_required_scenarios(
        self,
    ) -> None:
        repo_root = paths.installed_repo_root()
        with tempfile.TemporaryDirectory() as tmp:
            project = copy_native_test_project(
                repo_root, Path(tmp) / "project"
            )
            suites = discover_native_suites(
                project,
                ["test"],
                timeout_seconds=0.5,
                retries=1,
            )
            by_name = {suite.name: suite for suite in suites}
            self.assertEqual(
                sorted(by_name),
                [
                    "LifecycleHooksSuite",
                    "OrderingAlphaSuite",
                    "OrderingBetaSuite",
                    "ParameterizedSelectorSuite",
                    "PassFailSkipSuite",
                    "PerTestTimeoutSuite",
                    "RetryFlakySuite",
                    "TagGatedSuite",
                ],
            )
            pass_fail = by_name["PassFailSkipSuite"]
            self.assertEqual(
                pass_fail.tags, ["smoke", "unit"]
            )
            self.assertEqual(
                [test.name for test in pass_fail.tests],
                [
                    "test_passes",
                    "test_fails",
                    "test_skips",
                    "test_pending",
                ],
            )
            ordered = [
                suite.name
                for suite in suites
                if suite.name.startswith("Ordering")
            ]
            self.assertEqual(
                ordered,
                ["OrderingAlphaSuite", "OrderingBetaSuite"],
            )
            lifecycle = by_name["LifecycleHooksSuite"]
            self.assertEqual(
                lifecycle.path, "res://test/lifecycle_suite.gd"
            )
            for suite in suites:
                for test in suite.tests:
                    self.assertEqual(test.timeout_seconds, 0.5)
                    self.assertEqual(test.retries, 1)

            selected = discover_native_suites(
                project,
                ["test"],
                test="test_ranked[1-admin]",
                timeout_seconds=0.5,
                retries=1,
            )
            self.assertEqual(len(selected), 1)
            self.assertEqual(
                [test.name for test in selected[0].tests],
                ["test_ranked[1-admin]"],
            )
            tagged = discover_native_suites(
                project,
                ["test"],
                tags=["extended"],
                timeout_seconds=0.5,
                retries=1,
            )
            self.assertEqual(
                [suite.name for suite in tagged], ["TagGatedSuite"]
            )
            self.assertFalse(
                (project / ".gd-tools").exists(),
                "discovery must not write into the copied project",
            )


if __name__ == "__main__":
    unittest.main()
