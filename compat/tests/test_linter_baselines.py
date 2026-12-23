"""Tests for deterministic linter and runner baseline observations."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from gdtoolkit.linter import DEFAULT_CONFIG, lint_code

from gdtools_oracle import paths
from gdtools_oracle.linter_baselines import (
    LINTER_CONFIG_OVERRIDES,
    LINTER_EDGE_INPUTS,
    RUNNER_FIXTURES,
    observe_linter_code,
    resolve_linter_config,
)
from gdtools_oracle.manifest import (
    load_manifest,
    write_manifest,
)
from gdtools_oracle.pipeline import generate_goldens, verify_goldens

try:
    from .support import make_corpus
except ImportError:
    from support import make_corpus


def _linter_baseline_path(root: Path) -> Path:
    """Return the linter baseline path under a temp repo root."""
    return root / paths.LINTER_GOLDEN_DIR / "baseline.json"


def _load_linter_baseline(root: Path) -> dict:
    """Load the generated linter baseline JSON."""
    return json.loads(
        _linter_baseline_path(root).read_text(encoding="utf-8")
    )


def _run_verify_cli(root: Path) -> subprocess.CompletedProcess[str]:
    """Run the oracle verify command against a temp root."""
    repo_root = paths.installed_repo_root()
    env = os.environ.copy()
    env[paths.ROOT_ENV_VAR] = str(root)
    return subprocess.run(
        [sys.executable, "-m", "gdtools_oracle", "verify"],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


class LinterObservationTests(unittest.TestCase):
    """Direct lint_code baselines preserve exact ordered observations."""

    def test_corpus_and_edge_observations_and_configs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            extra_path = (
                "compat/corpus/upstream-gdtoolkit-4.8.0/tests/"
                "lint_order.gd"
            )
            extra_content = (
                "func BadName():\n"
                "\tvar long_value = \"" + ("a" * 70) + "\"\n"
            )
            target = root / extra_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(extra_content, encoding="utf-8")
            manifest = write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline = _load_linter_baseline(root)

            self.assertEqual(baseline["schema_version"], 1)
            self.assertEqual(
                baseline["oracle"]["linter_api"],
                "gdtoolkit.linter.lint_code",
            )
            self.assertEqual(
                [config["id"] for config in baseline["configs"]],
                ["default", "configured"],
            )
            self.assertEqual(
                baseline["configs"][0]["overrides"], {}
            )
            for config in baseline["configs"]:
                overrides = config["overrides"]
                self.assertLessEqual(
                    set(overrides), set(DEFAULT_CONFIG)
                )
            configured_overrides = baseline["configs"][1]["overrides"]
            self.assertTrue(configured_overrides)
            self.assertIn("disable", configured_overrides)
            self.assertGreater(
                len(configured_overrides["disable"]), 0
            )
            self.assertEqual(
                resolve_linter_config({}),
                DEFAULT_CONFIG,
            )
            resolved = resolve_linter_config(configured_overrides)
            self.assertEqual(
                resolved["max-line-length"],
                configured_overrides["max-line-length"],
            )

            expected_paths = []
            expected_sources = []
            for source_id in (
                paths.GDTOOLS_SNAPSHOT["id"],
                paths.UPSTREAM_GDTOOLKIT["id"],
            ):
                source = manifest["sources"][source_id]
                for entry in source["files"]:
                    expected_paths.append(entry["path"])
                    expected_sources.append(source_id)
            self.assertEqual(
                [record["path"] for record in baseline["corpus"]],
                expected_paths,
            )
            self.assertEqual(
                [record["source"] for record in baseline["corpus"]],
                expected_sources,
            )
            self.assertEqual(
                baseline["summary"]["corpus_total"],
                len(expected_paths),
            )

            records = {
                record["path"]: record
                for record in baseline["corpus"]
            }
            for record in baseline["corpus"]:
                data = (root / record["path"]).read_bytes()
                self.assertEqual(
                    record["content_sha256"],
                    hashlib.sha256(data).hexdigest(),
                )
                self.assertEqual(record["content_size"], len(data))
                code = data.decode("utf-8")
                self.assertEqual(
                    [obs["config"] for obs in record["observations"]],
                    ["default", "configured"],
                )
                for observation, (_config_id, overrides) in zip(
                    record["observations"],
                    LINTER_CONFIG_OVERRIDES,
                ):
                    expected = observe_linter_code(
                        code, resolve_linter_config(overrides)
                    )
                    actual = {
                        key: value
                        for key, value in observation.items()
                        if key != "config"
                    }
                    self.assertEqual(actual, expected)
                    for issue in observation["issues"]:
                        self.assertEqual(
                            set(issue),
                            {
                                "line",
                                "column",
                                "rule",
                                "message",
                                "severity",
                            },
                        )
                        self.assertIsInstance(issue["line"], int)
                        self.assertIsInstance(issue["column"], int)
                        self.assertEqual(issue["severity"], "error")

            extra_observations = {
                obs["config"]: obs
                for obs in records[extra_path]["observations"]
            }
            self.assertEqual(
                [issue["rule"] for issue in extra_observations[
                    "default"
                ]["issues"]],
                ["function-name", "unused-variable"],
            )
            configured_rules = [
                issue["rule"]
                for issue in extra_observations["configured"]["issues"]
            ]
            self.assertIn("max-line-length", configured_rules)
            self.assertNotIn("function-name", configured_rules)
            self.assertNotIn(
                "unused-variable", configured_rules
            )

            edges = {
                edge["id"]: edge
                for edge in baseline["edge_inputs"]
            }
            self.assertEqual(
                [edge["id"] for edge in baseline["edge_inputs"]],
                [edge_id for edge_id, _content in LINTER_EDGE_INPUTS],
            )
            for edge in baseline["edge_inputs"]:
                self.assertEqual(
                    [obs["config"] for obs in edge["observations"]],
                    ["default", "configured"],
                )
            observations = {
                edge_id: {
                    obs["config"]: obs
                    for obs in edge["observations"]
                }
                for edge_id, edge in edges.items()
            }
            self.assertEqual(
                [
                    issue["rule"]
                    for issue in observations["function_name_issue"][
                        "default"
                    ]["issues"]
                ],
                ["function-name"],
            )
            self.assertEqual(
                observations["function_name_issue"]["configured"][
                    "issues"
                ],
                [],
            )
            self.assertEqual(
                [
                    issue["rule"]
                    for issue in observations["unused_variable_issue"][
                        "default"
                    ]["issues"]
                ],
                ["unused-variable"],
            )
            self.assertEqual(
                observations["unused_variable_issue"]["configured"][
                    "issues"
                ],
                [],
            )
            self.assertEqual(
                [
                    issue["rule"]
                    for issue in observations["long_line_issue"][
                        "configured"
                    ]["issues"]
                ],
                ["max-line-length"],
            )
            self.assertEqual(
                observations["long_line_issue"]["configured"][
                    "issues"
                ][0]["message"],
                "Max allowed line length (80) exceeded",
            )
            configured_threshold_issues = observations[
                "configured_thresholds"
            ]["configured"]["issues"]
            self.assertEqual(
                [issue["rule"] for issue in configured_threshold_issues],
                ["max-returns", "function-arguments-number"],
            )
            self.assertEqual(
                [issue["line"] for issue in configured_threshold_issues],
                [8, 1],
            )
            self.assertEqual(
                observations["configured_thresholds"]["default"][
                    "issues"
                ],
                [],
            )
            for config_id in ("default", "configured"):
                syntax_error = observations[
                    "syntax_error_dedent"
                ][config_id]
                self.assertEqual(
                    syntax_error["status"], "syntax_error"
                )
                self.assertEqual(syntax_error["issues"], [])
                self.assertEqual(
                    syntax_error["error"]["error_kind"],
                    "DedentError",
                )
                self.assertEqual(
                    syntax_error["error"]["message"],
                    (
                        "Unexpected dedent to column 2. "
                        "Expected dedent to 0"
                    ),
                )

            for config_id in ("default", "configured"):
                observations_for_config = [
                    obs
                    for record in baseline["corpus"]
                    for obs in record["observations"]
                    if obs["config"] == config_id
                ]
                summary = baseline["summary"]["configs"][config_id]
                self.assertEqual(
                    summary["syntax_errors"],
                    sum(
                        1
                        for obs in observations_for_config
                        if obs["status"] == "syntax_error"
                    ),
                )
                self.assertEqual(
                    summary["ok"],
                    sum(
                        1
                        for obs in observations_for_config
                        if obs["status"] == "ok"
                    ),
                )
                self.assertEqual(
                    summary["issues"],
                    sum(
                        len(obs["issues"])
                        for obs in observations_for_config
                    ),
                )

    def test_rejects_unknown_linter_config_key(self) -> None:
        with self.assertRaises(ValueError):
            resolve_linter_config({"not-a-real-key": 1})
        self.assertEqual(
            resolve_linter_config({"max-line-length": 80})[
                "max-line-length"
            ],
            80,
        )
        self.assertEqual(
            lint_code("extends Node\n", DEFAULT_CONFIG), []
        )


class LinterRunnerObservationTests(unittest.TestCase):
    """Runner result and renderer outputs are captured deterministically."""

    def test_runner_renderer_observations_and_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline = _load_linter_baseline(root)
            runner = baseline["runner"]

            self.assertEqual(
                runner["entrypoint"],
                "gd_tools.lint_runner.run_lint",
            )
            self.assertEqual(runner["config"]["jobs"], 1)
            self.assertIs(runner["config"]["use_cache"], False)
            self.assertIn(
                "DEFAULT_CONFIG", runner["config"]["lint_config_source"]
            )
            self.assertTrue(
                runner["config"]["cache_dir"].startswith(
                    "<TEMP_DIR>"
                )
            )
            self.assertEqual(
                [
                    fixture["name"]
                    for fixture in runner["fixtures"]
                ],
                [name for name, _content in RUNNER_FIXTURES],
            )
            self.assertEqual(
                runner["config"]["paths"],
                [
                    f"<TEMP_DIR>/work/{name}"
                    for name, _content in RUNNER_FIXTURES
                ],
            )

            self.assertEqual(
                runner["result"]["files_checked"], 3
            )
            self.assertEqual(runner["result"]["warnings"], [])
            errors = runner["result"]["errors"]
            self.assertEqual(
                [issue["rule"] for issue in errors],
                [
                    "function-name",
                    "unused-argument",
                    "unused-variable",
                    "SYNTAX_ERROR",
                ],
            )
            for issue in errors:
                self.assertEqual(
                    set(issue),
                    {
                        "file",
                        "line",
                        "column",
                        "rule",
                        "message",
                        "severity",
                    },
                )
                self.assertTrue(
                    issue["file"].startswith("<TEMP_DIR>/work/")
                )
                self.assertEqual(issue["severity"], "error")
            syntax_issue = errors[-1]
            self.assertEqual(syntax_issue["line"], 0)
            self.assertEqual(syntax_issue["column"], 0)
            self.assertEqual(
                syntax_issue["message"],
                "Unexpected dedent to column 2. Expected dedent to 0",
            )

            formats = runner["formats"]
            self.assertEqual(
                set(formats),
                {"json", "sarif", "github_actions", "text"},
            )
            self.assertEqual(
                formats["text"]["return_type"], "None"
            )
            for name, record in formats.items():
                self.assertEqual(
                    record["api"],
                    f"gd_tools.lint_runner.format_lint_{name}",
                )
                self.assertTrue(record["capture"])
                self.assertIn(
                    "<TEMP_DIR>/work/", record["output"]
                )
                self.assertNotIn("/tmp/", record["output"])

            json_output = json.loads(formats["json"]["output"])
            self.assertEqual(json_output["files_checked"], 3)
            self.assertEqual(json_output["warnings"], [])
            self.assertEqual(
                [issue["rule"] for issue in json_output["errors"]],
                [issue["rule"] for issue in errors],
            )
            sarif_output = json.loads(formats["sarif"]["output"])
            self.assertEqual(sarif_output["version"], "2.1.0")
            results = sarif_output["runs"][0]["results"]
            self.assertEqual(len(results), 4)
            github_lines = formats["github_actions"]["output"].splitlines()
            self.assertEqual(len(github_lines), 4)
            self.assertTrue(
                github_lines[0].startswith(
                    "::error file=<TEMP_DIR>/work/invalid_indent.gd"
                )
            )
            text_lines = formats["text"]["output"].splitlines()
            self.assertTrue(
                text_lines[0].startswith(
                    "<TEMP_DIR>/work/invalid_indent.gd"
                )
            )
            self.assertIn(
                "4 errors, 0 warnings, 3 files checked",
                formats["text"]["output"],
            )
            self.assertEqual(
                baseline["summary"]["runner"]["formats"],
                ["github_actions", "json", "sarif", "text"],
            )
            self.assertTrue(runner["unavailable_surfaces"])
            self.assertTrue(runner["limitations"])
            self.assertEqual(runner["stdout"], "")
            self.assertEqual(runner["stderr"], "")


class LinterDeterminismTests(unittest.TestCase):
    """Linter goldens normalize volatile paths and detect drift."""

    def test_repeat_generation_cross_root_and_normalization(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp_one:
            with tempfile.TemporaryDirectory() as tmp_two:
                root_one = Path(tmp_one)
                root_two = Path(tmp_two)
                make_corpus(root_one)
                make_corpus(root_two)
                write_manifest(root_one)
                write_manifest(root_two)
                first = generate_goldens(root_one)
                self.assertEqual(first["status"], "ok")
                baseline_one = _linter_baseline_path(
                    root_one
                ).read_bytes()
                second = generate_goldens(root_one)
                self.assertEqual(second["status"], "ok")
                self.assertEqual(second["written"], 0)
                self.assertEqual(
                    _linter_baseline_path(root_one).read_bytes(),
                    baseline_one,
                )
                generate_goldens(root_two)
                baseline_two = _linter_baseline_path(
                    root_two
                ).read_bytes()
                self.assertEqual(baseline_one, baseline_two)

                baseline_text = baseline_one.decode("utf-8")
                self.assertNotIn(str(root_one), baseline_text)
                self.assertNotIn(str(root_two), baseline_text)
                self.assertNotIn(
                    tempfile.gettempdir() + os.sep, baseline_text
                )
                self.assertIn("<TEMP_DIR>/work/", baseline_text)
                baseline = json.loads(baseline_text)
                self.assertEqual(
                    baseline["normalization"]["rules"],
                    ["checkout-root", "temp-paths"],
                )
                self.assertEqual(
                    baseline["normalization"]["placeholders"],
                    {
                        "checkout_root": "<CHECKOUT_ROOT>",
                        "temp_dir": "<TEMP_DIR>",
                    },
                )
                self.assertTrue(
                    baseline["normalization"]["volatile_fields"]
                )
                self.assertEqual(
                    baseline["runner"]["config"]["cache_dir"],
                    "<TEMP_DIR>/cache",
                )
                verify = verify_goldens(root_one)
                self.assertEqual(verify["status"], "ok")
                self.assertEqual(verify["mismatches"], [])

    def test_linter_golden_drift_missing_altered_unexpected(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline_path = _linter_baseline_path(root)

            baseline_path.unlink()
            missing = verify_goldens(root)
            self.assertEqual(missing["status"], "error")
            missing_codes = {
                item["code"] for item in missing["mismatches"]
            }
            self.assertIn("golden_missing", missing_codes)
            missing_cli = _run_verify_cli(root)
            self.assertNotEqual(missing_cli.returncode, 0)
            missing_payload = json.loads(missing_cli.stdout)
            self.assertEqual(missing_payload["status"], "error")
            self.assertIn(
                "golden_missing",
                {
                    item["code"]
                    for item in missing_payload["mismatches"]
                },
            )

            generate_goldens(root)
            baseline_path.write_bytes(
                baseline_path.read_bytes() + b"\n"
            )
            altered = verify_goldens(root)
            self.assertEqual(altered["status"], "error")
            altered_codes = {
                item["code"] for item in altered["mismatches"]
            }
            self.assertIn("golden_altered", altered_codes)
            altered_cli = _run_verify_cli(root)
            self.assertNotEqual(altered_cli.returncode, 0)
            altered_payload = json.loads(altered_cli.stdout)
            self.assertIn(
                "golden_altered",
                {
                    item["code"]
                    for item in altered_payload["mismatches"]
                },
            )

            generate_goldens(root)
            extra = (
                root
                / paths.LINTER_GOLDEN_DIR
                / "extra.json"
            )
            extra.write_text("{}\n", encoding="utf-8")
            unexpected = verify_goldens(root)
            self.assertEqual(unexpected["status"], "error")
            unexpected_codes = {
                item["code"]
                for item in unexpected["mismatches"]
            }
            self.assertIn("golden_unexpected", unexpected_codes)
            unexpected_cli = _run_verify_cli(root)
            self.assertNotEqual(unexpected_cli.returncode, 0)
            unexpected_payload = json.loads(
                unexpected_cli.stdout
            )
            self.assertIn(
                "golden_unexpected",
                {
                    item["code"]
                    for item in unexpected_payload["mismatches"]
                },
            )

    def test_ordering_follows_manifest_and_issue_return_order(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            manifest = write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline = _load_linter_baseline(root)
            expected_order = []
            for source_id in (
                paths.GDTOOLS_SNAPSHOT["id"],
                paths.UPSTREAM_GDTOOLKIT["id"],
            ):
                for entry in manifest["sources"][source_id]["files"]:
                    expected_order.append(entry["path"])
            self.assertEqual(
                [record["path"] for record in baseline["corpus"]],
                expected_order,
            )
            edges = {
                edge["id"]: edge
                for edge in baseline["edge_inputs"]
            }
            configured_issues = [
                observation
                for observation in edges["configured_thresholds"][
                    "observations"
                ]
                if observation["config"] == "configured"
            ][0]["issues"]
            self.assertEqual(
                [issue["rule"] for issue in configured_issues],
                ["max-returns", "function-arguments-number"],
            )
            default_observations = [
                observation
                for record in baseline["corpus"]
                for observation in record["observations"]
                if observation["config"] == "default"
            ]
            for observation in default_observations:
                self.assertEqual(
                    observation["status"]
                    in ("ok", "syntax_error"),
                    True,
                )


if __name__ == "__main__":
    unittest.main()
