"""Tests for deterministic lifecycle golden vectors and expectations."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.lifecycle_baselines import (
    LIFECYCLE_EXPECTATIONS,
    LIFECYCLE_SUITES,
    apply_lifecycle_expectations,
    build_lifecycle_baseline,
    build_lifecycle_golden_files,
    load_lifecycle_baseline,
    normalize_lifecycle_output,
    normalize_lifecycle_text,
    validate_lifecycle_baseline,
)
from gdtools_oracle.normalization import (
    NORMALIZATION_RULES,
    describe_rules,
)


class LifecycleBaselineTests(unittest.TestCase):
    """Lifecycle goldens are deterministic and capture all required suites."""

    def test_committed_baseline_matches_fresh_generation(self) -> None:
        root = paths.installed_repo_root()
        committed = load_lifecycle_baseline(root)
        validate_lifecycle_baseline(committed)
        generated = build_lifecycle_baseline(root)
        self.assertEqual(committed, generated)
        self.assertEqual(
            set(build_lifecycle_golden_files(root, None)),
            {str(paths.LIFECYCLE_GOLDEN_DIR / "baseline.json")},
        )

    def test_suites_and_command_families_cover_success_and_errors(
        self,
    ) -> None:
        baseline = load_lifecycle_baseline(paths.installed_repo_root())
        self.assertEqual(baseline["suites"], list(LIFECYCLE_SUITES))
        by_suite: dict[str, list[dict]] = {
            suite: [
                v for v in baseline["vectors"] if v["suite"] == suite
            ]
            for suite in LIFECYCLE_SUITES
        }
        for suite, vectors in by_suite.items():
            with self.subTest(suite=suite):
                self.assertTrue(vectors)
                exits = {
                    baseline["captures"][v["id"]]["exit_code"]
                    for v in vectors
                }
                self.assertIn(0, exits, f"{suite} has no success vector")
        for suite, expected_commands in {
            "version": {"version"},
            "doctor": {"doctor"},
            "init": {"init"},
            "addons": {"addons"},
            "clean": {"clean"},
            "install-hooks": {"install-hooks"},
            "completion": {"completion"},
        }.items():
            with self.subTest(suite=suite):
                commands = {
                    v["argv"][v["argv"].index("--json") + 1]
                    for v in by_suite[suite]
                    if "--json" in v["argv"]
                }
                self.assertEqual(commands, expected_commands)
        self.assertIn(
            1,
            {
                baseline["captures"][v["id"]]["exit_code"]
                for v in by_suite["doctor"]
            },
        )
        self.assertIn(
            2,
            {
                baseline["captures"][v["id"]]["exit_code"]
                for v in by_suite["install-hooks"]
            },
        )
        self.assertIn(
            2,
            {
                baseline["captures"][v["id"]]["exit_code"]
                for v in by_suite["completion"]
            },
        )
        self.assertEqual(
            len(baseline["vectors"]),
            len({v["id"] for v in baseline["vectors"]}),
        )

    def test_fixtures_and_captures_are_deterministic(self) -> None:
        baseline = load_lifecycle_baseline(paths.installed_repo_root())
        self.assertEqual(
            sorted(baseline["fixtures"]),
            sorted({v["fixture"] for v in baseline["vectors"]}),
        )
        for name, fixture in baseline["fixtures"].items():
            with self.subTest(fixture=name):
                blob = json.dumps(fixture, sort_keys=True)
                self.assertNotIn("/tmp/", blob)
                self.assertNotIn("/home/", blob)
                self.assertNotIn("2030-", blob)
                self.assertIn("files", fixture)
        for vector_id, capture in baseline["captures"].items():
            with self.subTest(vector=vector_id):
                blob = json.dumps(capture, sort_keys=True)
                self.assertNotIn("/tmp/", blob)
                self.assertNotIn("/home/", blob)
                self.assertNotIn("Python 3.", blob)

    def test_normalization_rules_and_temp_path_stripping(self) -> None:
        self.assertEqual(describe_rules(), list(NORMALIZATION_RULES))
        rule_ids = {rule["id"] for rule in NORMALIZATION_RULES}
        self.assertIn("lifecycle-python-version", rule_ids)
        self.assertIn("lifecycle-native-divergences", rule_ids)
        self.assertEqual(
            normalize_lifecycle_text("Python 3.11.18"),
            "Python <PYTHON_VERSION>",
        )
        self.assertEqual(
            normalize_lifecycle_output(
                b"temp: /tmp/gdtools-lifecycle-abc/work\n",
                Path("/tmp/gdtools-lifecycle-abc"),
            ),
            "temp: <TEMP_DIR>/work\n",
        )

    def test_expectations_transform_native_divergences(self) -> None:
        baseline = load_lifecycle_baseline(paths.installed_repo_root())
        by_id = {v["id"]: v for v in baseline["vectors"]}
        self.assertEqual(
            apply_lifecycle_expectations(
                by_id["version_json"],
                baseline["captures"]["version_json"],
                profile="python",
            ),
            baseline["captures"]["version_json"],
        )

        version = apply_lifecycle_expectations(
            by_id["version_json"],
            baseline["captures"]["version_json"],
            profile="native",
        )
        versions = json.loads(version["stdout"])["data"]["versions"]
        self.assertEqual(set(versions), {"gd-tools", "godot"})
        self.assertEqual(versions["gd-tools"], "0.1.0")

        human = apply_lifecycle_expectations(
            by_id["version_human"],
            baseline["captures"]["version_human"],
            profile="native",
        )
        self.assertIn("0.1.0", human["stdout"])
        self.assertNotIn("gdtoolkit", human["stdout"])
        self.assertNotIn("Python", human["stdout"])

        flag = apply_lifecycle_expectations(
            by_id["version_root_flag"],
            baseline["captures"]["version_root_flag"],
            profile="native",
        )
        self.assertEqual(flag["stdout"], "gd-tools 0.1.0\n")

        doctor = apply_lifecycle_expectations(
            by_id["doctor_json_healthy"],
            baseline["captures"]["doctor_json_healthy"],
            profile="native",
        )
        checks = json.loads(doctor["stdout"])["data"]["checks"]
        self.assertNotIn(
            "GD Toolkit", [check["name"] for check in checks]
        )
        self.assertEqual(len(checks), 8)

        table = apply_lifecycle_expectations(
            by_id["doctor_human_healthy"],
            baseline["captures"]["doctor_human_healthy"],
            profile="native",
        )
        self.assertNotIn("GD Toolkit", table["stdout"])
        self.assertIn("8/8 checks passed", table["stdout"])

        fixed = apply_lifecycle_expectations(
            by_id["doctor_json_fix"],
            baseline["captures"]["doctor_json_fix"],
            profile="native",
        )
        self.assertIn("(v0.1.0)", fixed["stdout"])
        self.assertEqual(
            fixed["expected_files"][
                "addons/gd-tools-test/_version.txt"
            ],
            "0.1.0\n",
        )

        init = apply_lifecycle_expectations(
            by_id["init_non_interactive"],
            baseline["captures"]["init_non_interactive"],
            profile="native",
        )
        self.assertIn("(v0.1.0)", init["stderr"])
        self.assertEqual(
            init["expected_files"][
                "addons/gd-tools-coverage/_version.txt"
            ],
            "0.1.0\n",
        )

        addons = apply_lifecycle_expectations(
            by_id["addons_status_unparseable"],
            baseline["captures"]["addons_status_unparseable"],
            profile="native",
        )
        payload = json.loads(addons["stdout"])["data"]
        self.assertEqual(payload["cli_version"], "0.1.0")
        self.assertTrue(
            all(
                item["cli_version"] == "0.1.0"
                for item in payload["addons"]
            )
        )

        self.assertIn("doctor-fix-json", LIFECYCLE_EXPECTATIONS)
        self.assertIn("cli-version", LIFECYCLE_EXPECTATIONS)
        self.assertIn("init-output", LIFECYCLE_EXPECTATIONS)
        self.assertIn("addon-version-files", LIFECYCLE_EXPECTATIONS)


if __name__ == "__main__":
    unittest.main()
