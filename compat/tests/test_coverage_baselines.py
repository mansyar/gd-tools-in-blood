"""Tests for deterministic coverage-plan golden baselines."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from gd_tools.coverage.plan_generator import (
    PLAN_VERSION,
    generate_plan,
    write_plan_json,
)

from gdtools_oracle import paths
from gdtools_oracle.coverage_baselines import (
    COVERAGE_FIXTURE_NAMES,
    SNAPSHOT_FIXTURES_DIR,
    SNAPSHOT_PLANS_DIR,
)
from gdtools_oracle.goldens import build_golden_files
from gdtools_oracle.manifest import write_manifest
from gdtools_oracle.pipeline import generate_goldens, verify_goldens

try:
    from .support import make_corpus
except ImportError:
    from support import make_corpus


def _coverage_dir(root: Path) -> Path:
    """Return the coverage golden directory under a repo root."""
    return root / paths.COVERAGE_GOLDEN_DIR


def _baseline_path(root: Path) -> Path:
    """Return the coverage baseline path under a repo root."""
    return _coverage_dir(root) / "baseline.json"


def _load_baseline(root: Path) -> dict:
    """Load the generated coverage baseline JSON."""
    return json.loads(
        _baseline_path(root).read_text(encoding="utf-8")
    )


def _coverage_tree(root: Path) -> dict[str, bytes]:
    """Return all coverage golden files keyed by relative path."""
    base = _coverage_dir(root)
    if not base.is_dir():
        return {}
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(base.rglob("*"))
        if path.is_file()
    }


def _copy_snapshot_file(
    source_root: Path,
    root: Path,
    relative: str,
) -> None:
    """Copy one snapshot fixture file into a temp repo root."""
    target = root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes((source_root / relative).read_bytes())


def _copy_fixture(
    root: Path,
    name: str,
    *,
    include_expected: bool = True,
) -> None:
    """Copy one snapshot planner fixture into a temp repo root."""
    source_root = paths.installed_repo_root()
    _copy_snapshot_file(
        source_root,
        root,
        f"{SNAPSHOT_FIXTURES_DIR}/{name}.gd",
    )
    if include_expected:
        _copy_snapshot_file(
            source_root,
            root,
            f"{SNAPSHOT_PLANS_DIR}/{name}.expected.json",
        )


def _copy_all_fixtures(root: Path) -> None:
    """Copy all snapshot planner fixtures into a temp repo root."""
    for name in COVERAGE_FIXTURE_NAMES:
        _copy_fixture(root, name)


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


def _sha256_bytes(data: bytes) -> str:
    """Return the SHA-256 hex digest of bytes."""
    return hashlib.sha256(data).hexdigest()


class CoverageFixtureTests(unittest.TestCase):
    """Snapshot planner fixtures and cross-checks are captured."""

    def test_fixture_coverage_exact_plans_and_cross_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            _copy_all_fixtures(root)
            write_manifest(root)

            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline = _load_baseline(root)

            self.assertEqual(baseline["schema_version"], 1)
            self.assertEqual(
                baseline["oracle"]["planner_api"],
                "gd_tools.coverage.plan_generator.generate_plan",
            )
            self.assertEqual(
                baseline["oracle"]["plan_writer"],
                "gd_tools.coverage.plan_generator.write_plan_json",
            )
            self.assertEqual(
                baseline["oracle"]["plan_reader"],
                "gd_tools.coverage.plan_generator.read_plan_json",
            )
            self.assertEqual(
                baseline["oracle"]["plan_version"],
                PLAN_VERSION,
            )
            self.assertEqual(
                baseline["capture_settings"]["console_columns"],
                "10000",
            )

            fixtures = baseline["fixtures"]
            self.assertEqual(
                [item["fixture_name"] for item in fixtures],
                list(COVERAGE_FIXTURE_NAMES),
            )
            self.assertEqual(
                baseline["summary"]["fixtures"],
                {
                    "total": 8,
                    "ok": 8,
                    "errors": 0,
                    "missing_source": 0,
                    "cross_check_compared": 8,
                    "cross_check_semantic_matches": 8,
                    "cross_check_semantic_mismatches": 0,
                },
            )
            self.assertEqual(
                baseline["summary"]["plan_files"],
                12,
            )

            for fixture in fixtures:
                name = fixture["fixture_name"]
                self.assertEqual(fixture["status"], "ok")
                self.assertEqual(fixture["files"], 1)
                self.assertEqual(
                    fixture["generated_by"], "gd-tools"
                )
                self.assertEqual(
                    fixture["plan_version"], PLAN_VERSION
                )
                self.assertEqual(
                    fixture["expected_status"], "present"
                )
                self.assertEqual(
                    fixture["cross_check"]["status"], "compared"
                )
                self.assertEqual(
                    fixture["cross_check"]["method"],
                    "json_semantic_equality",
                )
                self.assertIs(
                    fixture["cross_check"]["semantic_equal"], True
                )
                self.assertIs(
                    fixture["cross_check"]["bytes_equal"], False
                )
                self.assertEqual(fixture["stdout"], "")
                self.assertEqual(fixture["stderr"], "")

                source_path = root / fixture["source_path"]
                plan_path = (
                    _coverage_dir(root) / fixture["plan_file"]
                )
                expected_path = (
                    root / fixture["expected_plan_path"]
                )
                source_bytes = source_path.read_bytes()
                plan_bytes = plan_path.read_bytes()
                expected_bytes = expected_path.read_bytes()
                self.assertEqual(
                    fixture["source_sha256"],
                    _sha256_bytes(source_bytes),
                )
                self.assertEqual(
                    fixture["source_size"], len(source_bytes)
                )
                self.assertEqual(
                    fixture["plan_sha256"],
                    _sha256_bytes(plan_bytes),
                )
                self.assertEqual(
                    fixture["plan_size"], len(plan_bytes)
                )
                self.assertEqual(
                    fixture["expected_sha256"],
                    _sha256_bytes(expected_bytes),
                )
                self.assertEqual(
                    fixture["expected_size"],
                    len(expected_bytes),
                )
                self.assertEqual(
                    json.loads(plan_bytes.decode("utf-8")),
                    json.loads(expected_bytes.decode("utf-8")),
                )

                with tempfile.TemporaryDirectory() as repro_tmp:
                    project = Path(repro_tmp) / "project"
                    project.mkdir()
                    (project / f"{name}.gd").write_bytes(
                        source_bytes
                    )
                    plan = generate_plan(str(project), jobs=1)
                    output = Path(repro_tmp) / "plan.json"
                    write_plan_json(plan, str(output))
                    self.assertEqual(
                        plan_bytes, output.read_bytes()
                    )

            self.assertEqual(
                [item["id"] for item in baseline["observations"]],
                [
                    "malformed_gdscript",
                    "no_trackable_points",
                    "empty_project",
                    "missing_project",
                    "invalid_jobs",
                    "read_plan_missing_file",
                    "read_plan_invalid_json",
                    "read_plan_outdated_version",
                ],
            )
            verify = verify_goldens(root)
            self.assertEqual(verify["status"], "ok")
            self.assertEqual(verify["mismatches"], [])

    def test_missing_fixture_and_expected_records(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline = _load_baseline(root)
            self.assertEqual(
                baseline["summary"]["fixtures"]["missing_source"],
                8,
            )
            for fixture in baseline["fixtures"]:
                self.assertEqual(
                    fixture["status"], "missing_source"
                )
                self.assertEqual(
                    fixture["expected_status"], "missing"
                )
                self.assertEqual(
                    fixture["cross_check"]["status"],
                    "not_run_missing_source",
                )
                self.assertIsNone(
                    fixture["cross_check"]["semantic_equal"]
                )
                plan_path = (
                    _coverage_dir(root)
                    / "plans"
                    / f"{fixture['fixture_name']}.json"
                )
                self.assertFalse(plan_path.exists())

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            _copy_fixture(
                root, "simple", include_expected=False
            )
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline = _load_baseline(root)
            fixtures = {
                item["fixture_name"]: item
                for item in baseline["fixtures"]
            }
            simple = fixtures["simple"]
            self.assertEqual(simple["status"], "ok")
            self.assertEqual(simple["expected_status"], "missing")
            self.assertEqual(
                simple["cross_check"]["status"],
                "missing_expected_plan",
            )
            self.assertIsNone(
                simple["cross_check"]["semantic_equal"]
            )
            self.assertIsNone(simple["cross_check"]["bytes_equal"])
            plan_path = _coverage_dir(root) / simple["plan_file"]
            self.assertTrue(plan_path.is_file())
            plan = json.loads(
                plan_path.read_text(encoding="utf-8")
            )
            self.assertEqual(plan["version"], PLAN_VERSION)
            self.assertEqual(plan["files"][0]["path"], "res://simple.gd")


class CoverageFailureObservationTests(unittest.TestCase):
    """Malformed and missing planner inputs produce structured observations."""

    def test_failure_observations_and_normalization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline = _load_baseline(root)
            observations = {
                item["id"]: item
                for item in baseline["observations"]
            }

            malformed = observations["malformed_gdscript"]
            self.assertEqual(malformed["status"], "ok")
            self.assertEqual(malformed["files"], 0)
            self.assertEqual(
                malformed["stdout"],
                (
                    "Warning: Skipping "
                    "'<TEMP_DIR>/work/malformed_project/broken.gd' "
                    "\u2014 syntax error prevents coverage parsing.\n"
                ),
            )
            self.assertEqual(malformed["stderr"], "")
            malformed_plan = _coverage_dir(root) / malformed[
                "plan_file"
            ]
            self.assertEqual(
                json.loads(
                    malformed_plan.read_text(encoding="utf-8")
                ),
                {
                    "version": PLAN_VERSION,
                    "generated_by": "gd-tools",
                    "files": [],
                },
            )

            no_points = observations["no_trackable_points"]
            self.assertEqual(no_points["status"], "ok")
            self.assertEqual(no_points["files"], 0)
            self.assertEqual(
                no_points["stdout"],
                (
                    "Warning: Skipping "
                    "'<TEMP_DIR>/work/no_points_project/"
                    "declarations.gd' \u2014 no trackable coverage "
                    "points.\n"
                ),
            )

            for observation_id, project_kind in (
                ("empty_project", "isolated_empty_temp_directory"),
                ("missing_project", "nonexistent_temp_path"),
            ):
                observation = observations[observation_id]
                self.assertEqual(observation["status"], "ok")
                self.assertEqual(observation["files"], 0)
                self.assertEqual(observation["stdout"], "")
                self.assertEqual(observation["stderr"], "")
                self.assertEqual(
                    observation["project_kind"], project_kind
                )
                plan_path = (
                    _coverage_dir(root) / observation["plan_file"]
                )
                plan = json.loads(
                    plan_path.read_text(encoding="utf-8")
                )
                self.assertEqual(plan["files"], [])

            invalid_jobs = observations["invalid_jobs"]
            self.assertEqual(invalid_jobs["status"], "error")
            self.assertEqual(
                invalid_jobs["error"],
                {
                    "error_kind": "ValueError",
                    "message": "jobs must be at least 1",
                },
            )
            self.assertNotIn("plan_file", invalid_jobs)

            missing_plan = observations["read_plan_missing_file"]
            self.assertEqual(missing_plan["status"], "error")
            self.assertEqual(
                missing_plan["error"],
                {
                    "error_kind": "CoveragePlanError",
                    "exit_code": 2,
                    "message": (
                        "Plan file not found: "
                        "<TEMP_DIR>/work/missing_plan.json"
                    ),
                },
            )

            invalid_json = observations["read_plan_invalid_json"]
            self.assertEqual(invalid_json["status"], "error")
            self.assertEqual(
                invalid_json["error"]["error_kind"],
                "CoveragePlanError",
            )
            self.assertEqual(
                invalid_json["error"]["exit_code"], 2
            )
            self.assertTrue(
                invalid_json["error"]["message"].startswith(
                    "Invalid JSON in plan file: "
                )
            )

            outdated = observations[
                "read_plan_outdated_version"
            ]
            self.assertEqual(outdated["status"], "error")
            self.assertEqual(
                outdated["error"]["error_kind"],
                "CoveragePlanError",
            )
            self.assertEqual(
                outdated["error"]["exit_code"], 2
            )
            self.assertEqual(
                outdated["error"]["message"],
                (
                    "Unsupported plan version: 1 (expected 10). "
                    "Delete this plan file or re-run gd-tools to "
                    "regenerate it."
                ),
            )

            baseline_text = _baseline_path(root).read_text(
                encoding="utf-8"
            )
            self.assertNotIn(str(root), baseline_text)
            self.assertNotIn(tempfile.gettempdir(), baseline_text)
            self.assertIn(
                "<TEMP_DIR>/work/malformed_project/broken.gd",
                baseline_text,
            )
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


class CoverageDeterminismTests(unittest.TestCase):
    """Coverage goldens regenerate deterministically and detect drift."""

    def test_repeat_and_cross_root_generation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_one:
            with tempfile.TemporaryDirectory() as tmp_two:
                root_one = Path(tmp_one)
                root_two = Path(tmp_two)
                for root in (root_one, root_two):
                    make_corpus(root)
                    _copy_all_fixtures(root)
                    write_manifest(root)

                first = generate_goldens(root_one)
                self.assertEqual(first["status"], "ok")
                tree_one = _coverage_tree(root_one)
                self.assertEqual(
                    len(tree_one),
                    13,
                )
                second = generate_goldens(root_one)
                self.assertEqual(second["status"], "ok")
                self.assertEqual(second["written"], 0)
                self.assertEqual(
                    _coverage_tree(root_one), tree_one
                )

                generate_goldens(root_two)
                tree_two = _coverage_tree(root_two)
                self.assertEqual(tree_one, tree_two)
                baseline_text = tree_one[
                    (
                        paths.COVERAGE_GOLDEN_DIR / "baseline.json"
                    ).as_posix()
                ].decode("utf-8")
                self.assertNotIn(str(root_one), baseline_text)
                self.assertNotIn(str(root_two), baseline_text)
                self.assertNotIn(
                    tempfile.gettempdir(), baseline_text
                )
                self.assertIn(
                    "<TEMP_DIR>/work/", baseline_text
                )
                verify = verify_goldens(root_one)
                self.assertEqual(verify["status"], "ok")
                self.assertEqual(verify["mismatches"], [])

    def test_coverage_golden_drift_missing_altered_unexpected(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            result = generate_goldens(root)
            self.assertEqual(result["status"], "ok")
            baseline_path = _baseline_path(root)
            plan_path = (
                _coverage_dir(root)
                / "plans"
                / "malformed_gdscript.json"
            )

            baseline_path.unlink()
            plan_path.unlink()
            missing = verify_goldens(root)
            self.assertEqual(missing["status"], "error")
            missing_codes = {
                item["code"] for item in missing["mismatches"]
            }
            self.assertIn("golden_missing", missing_codes)
            missing_paths = {
                item["path"] for item in missing["mismatches"]
            }
            self.assertIn(
                (
                    paths.COVERAGE_GOLDEN_DIR / "baseline.json"
                ).as_posix(),
                missing_paths,
            )
            self.assertIn(
                (
                    paths.COVERAGE_GOLDEN_DIR
                    / "plans"
                    / "malformed_gdscript.json"
                ).as_posix(),
                missing_paths,
            )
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
            plan_path.write_bytes(
                plan_path.read_bytes() + b"\n"
            )
            altered = verify_goldens(root)
            self.assertEqual(altered["status"], "error")
            self.assertIn(
                "golden_altered",
                {
                    item["code"]
                    for item in altered["mismatches"]
                },
            )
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
            extra = _coverage_dir(root) / "unexpected.json"
            extra.write_text("{}\n", encoding="utf-8")
            unexpected = verify_goldens(root)
            self.assertEqual(unexpected["status"], "error")
            self.assertIn(
                "golden_unexpected",
                {
                    item["code"]
                    for item in unexpected["mismatches"]
                },
            )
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

            regenerated = generate_goldens(root)
            self.assertEqual(regenerated["status"], "ok")
            self.assertFalse(extra.exists())
            verify = verify_goldens(root)
            self.assertEqual(verify["status"], "ok")

    def test_build_golden_files_includes_coverage_plans(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            make_corpus(root)
            write_manifest(root)
            files = build_golden_files(root)
            prefix = (
                paths.COVERAGE_GOLDEN_DIR / "plans"
            ).as_posix() + "/"
            plan_files = sorted(
                rel
                for rel in files
                if rel.startswith(prefix)
            )
            self.assertEqual(
                plan_files,
                [
                    f"{prefix}empty_project.json",
                    f"{prefix}malformed_gdscript.json",
                    f"{prefix}missing_project.json",
                    f"{prefix}no_trackable_points.json",
                ],
            )
            self.assertIn(
                (
                    paths.COVERAGE_GOLDEN_DIR / "baseline.json"
                ).as_posix(),
                files,
            )


if __name__ == "__main__":
    unittest.main()
