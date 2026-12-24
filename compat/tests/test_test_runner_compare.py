"""Tests for the dev-only compare-native-test-runner command."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.test_runner_baselines import (
    TEST_RUNNER_BASELINE_FILE,
    TEST_RUNNER_SCHEMA_VERSION,
    normalize_runner_output,
)
from gdtools_oracle.test_runner_compare import (
    ADDON_VERSION_MARKER,
    ADDON_VERSION_RELATIVE_PATH,
    COVERAGE_ADDON_SNAPSHOT_RELATIVE_DIR,
    COVERAGE_ADDON_VERSION_RELATIVE_PATH,
    addon_expectations,
    compare_installed_addons,
    load_test_runner_baseline,
)
from gdtools_oracle.errors import OracleError

try:
    from .test_cli import run_cli
except ImportError:
    from test_cli import run_cli

_ADDON_CONTENT = "addon bytes\n"
_ADDON_SHA = hashlib.sha256(_ADDON_CONTENT.encode("utf-8")).hexdigest()
_ADDON_SIZE = len(_ADDON_CONTENT.encode("utf-8"))

_COVERAGE_ADDON_CONTENTS = {
    "coverage.gd": "coverage addon bytes\n",
    "coverage_core.gd": "coverage core addon bytes\n",
}
_COVERAGE_ADDON_RECORDS = {
    f"addons/gd-tools-coverage/{name}": {
        "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
        "size": len(content.encode("utf-8")),
    }
    for name, content in _COVERAGE_ADDON_CONTENTS.items()
}

# The Blood runtime stamps the Blood package version, which the upstream
# golden entry for `_version.txt` in the tiny baseline does not carry.
_ADDON_VERSION = "0.1.0\n"


def _tiny_baseline() -> dict:
    """Return a tiny valid test-runner baseline."""
    return {
        "schema_version": TEST_RUNNER_SCHEMA_VERSION,
        "addon_files": {
            "addons/gd-tools-test/gd_tools_test.gd": {
                "sha256": _ADDON_SHA,
                "size": _ADDON_SIZE,
            }
        },
        "cli_vectors": [
            {
                "id": "vector_one",
                "category": "runner",
                "description": "tiny vector",
                "fixture": {
                    "files": {
                        "project/project.godot": "[application]\n",
                        "project/data.txt": "data\n",
                    },
                    "dirs": ["project/empty"],
                    "executables": ["project/run-tool"],
                },
                "cwd": "project",
                "argv": ["run"],
                "compare": {"stdout": "exact", "stderr": "exact"},
                "expected": {
                    "exit_code": 0,
                    "stdout": "ok\n",
                    "stderr": "",
                },
                "expected_files": {"project/out.txt": "out\n"},
                "verify_addon": True,
            }
        ],
    }


def _write_tiny_runner_root(root: Path) -> None:
    """Write the tiny baseline and coverage snapshot to a temp root."""
    baseline_path = (
        root / paths.TEST_RUNNER_GOLDEN_DIR / TEST_RUNNER_BASELINE_FILE
    )
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(
        json.dumps(_tiny_baseline(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    snapshot_dir = root / COVERAGE_ADDON_SNAPSHOT_RELATIVE_DIR
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    for name, content in _COVERAGE_ADDON_CONTENTS.items():
        (snapshot_dir / name).write_text(content, encoding="utf-8")


def _write_dummy_binary(root: Path, mode: str) -> Path:
    """Write an executable Python dummy native binary."""
    script = f"""#!{sys.executable}
import sys
from pathlib import Path

cwd = Path.cwd()
mode = {mode!r}
addon_dir = cwd / "addons/gd-tools-test"
coverage_dir = cwd / "addons/gd-tools-coverage"


def write_file(directory, name, content):
    directory.mkdir(parents=True, exist_ok=True)
    (directory / name).write_text(content, encoding="utf-8")


def write_test_addon(content={_ADDON_CONTENT!r}, version={_ADDON_VERSION!r}):
    write_file(addon_dir, "gd_tools_test.gd", content)
    write_file(addon_dir, "_version.txt", version)


def write_coverage_addon(version={_ADDON_VERSION!r}):
    for name, content in {_COVERAGE_ADDON_CONTENTS!r}.items():
        write_file(coverage_dir, name, content)
    write_file(coverage_dir, "_version.txt", version)


def write_all_addons():
    write_test_addon()
    write_coverage_addon()


if not (cwd / "data.txt").is_file():
    sys.stderr.write("fixture missing\\n")
    sys.exit(9)
if mode == "pass":
    write_file(cwd, "out.txt", "out\\n")
    write_all_addons()
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "stdout":
    write_file(cwd, "out.txt", "out\\n")
    write_all_addons()
    sys.stdout.write("wrong\\n")
    sys.exit(0)
if mode == "stderr":
    write_file(cwd, "out.txt", "out\\n")
    write_all_addons()
    sys.stdout.write("ok\\n")
    sys.stderr.write("noise\\n")
    sys.exit(0)
if mode == "exit":
    write_file(cwd, "out.txt", "out\\n")
    write_all_addons()
    sys.stdout.write("ok\\n")
    sys.exit(3)
if mode == "file":
    write_file(cwd, "out.txt", "different\\n")
    write_all_addons()
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "addon":
    write_file(cwd, "out.txt", "out\\n")
    write_test_addon(content="tampered\\n")
    write_coverage_addon()
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "version":
    write_file(cwd, "out.txt", "out\\n")
    write_test_addon(version="9.9.9\\n")
    write_coverage_addon()
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "coverage_missing":
    write_file(cwd, "out.txt", "out\\n")
    write_all_addons()
    (coverage_dir / "coverage.gd").unlink()
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "coverage_tampered":
    write_file(cwd, "out.txt", "out\\n")
    write_all_addons()
    write_file(coverage_dir, "coverage_core.gd", "tampered coverage\\n")
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "coverage_version":
    write_file(cwd, "out.txt", "out\\n")
    write_all_addons()
    write_file(coverage_dir, "_version.txt", "9.9.9\\n")
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "missing_addon":
    write_file(cwd, "out.txt", "out\\n")
    sys.stdout.write("ok\\n")
    sys.exit(0)
sys.exit(8)
"""
    path = root / "dummy-native"
    path.write_text(script, encoding="utf-8")
    os.chmod(path, 0o755)
    return path


class CompareNativeRunnerTests(unittest.TestCase):
    """Comparator passes, reports drift surfaces, and rejects bad input."""

    def test_dummy_binary_pass_reports_checked_and_zero_mismatches(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_runner_root(root)
            binary = _write_dummy_binary(root, "pass")
            result = run_cli(
                [
                    "compare-native-test-runner",
                    "--binary",
                    str(binary),
                    "--json",
                ],
                env_root=root,
            )
            self.assertEqual(result.returncode, 0, result.stdout)
            payload = json.loads(result.stdout)
            self.assertEqual(
                payload["command"], "compare-native-test-runner"
            )
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(payload["checked"], 1)
            self.assertEqual(payload["mismatches"], [])

    def test_mismatch_surfaces_are_strict_and_deterministic(self) -> None:
        expectations = {
            "stdout": "stdout",
            "stderr": "stderr",
            "exit": "exit_code",
            "file": "file:project/out.txt",
            "addon": "addon:addons/gd-tools-test/gd_tools_test.gd",
            "missing_addon": (
                "addon:addons/gd-tools-test/gd_tools_test.gd"
            ),
            "version": "addon:addons/gd-tools-test/_version.txt",
            "coverage_missing": (
                "addon:addons/gd-tools-coverage/coverage.gd"
            ),
            "coverage_tampered": (
                "addon:addons/gd-tools-coverage/coverage_core.gd"
            ),
            "coverage_version": (
                "addon:addons/gd-tools-coverage/_version.txt"
            ),
        }
        for mode, surface in expectations.items():
            with self.subTest(mode=mode):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    _write_tiny_runner_root(root)
                    binary = _write_dummy_binary(root, mode)
                    first = run_cli(
                        [
                            "compare-native-test-runner",
                            "--binary",
                            str(binary),
                        ],
                        env_root=root,
                    )
                    second = run_cli(
                        [
                            "compare-native-test-runner",
                            "--binary",
                            str(binary),
                        ],
                        env_root=root,
                    )
                    self.assertEqual(first.returncode, 1)
                    payload = json.loads(first.stdout)
                    self.assertEqual(payload["status"], "mismatch")
                    self.assertEqual(payload["checked"], 1)
                    self.assertIn(
                        surface,
                        {
                            item["surface"]
                            for item in payload["mismatches"]
                        },
                    )
                    self.assertEqual(first.stdout, second.stdout)

    def test_execution_failure_is_reported_as_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_runner_root(root)
            binary = _write_dummy_binary(root, "unused")
            baseline_path = (
                root
                / paths.TEST_RUNNER_GOLDEN_DIR
                / TEST_RUNNER_BASELINE_FILE
            )
            data = json.loads(baseline_path.read_text(encoding="utf-8"))
            data["cli_vectors"][0]["argv"] = ["unused"]
            baseline_path.write_text(
                json.dumps(data), encoding="utf-8"
            )
            script = (
                f"#!{sys.executable}\n"
                "import sys\n"
                "sys.exit(7)\n"
            )
            broken = root / "broken-native"
            broken.write_text(script, encoding="utf-8")
            os.chmod(broken, 0o755)
            result = run_cli(
                [
                    "compare-native-test-runner",
                    "--binary",
                    str(broken),
                ],
                env_root=root,
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            surfaces = {
                item["surface"] for item in payload["mismatches"]
            }
            self.assertIn("exit_code", surfaces)

    def test_missing_and_non_executable_binary_fail_nonzero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_runner_root(root)
            missing = root / "missing-native"
            result = run_cli(
                [
                    "compare-native-test-runner",
                    "--binary",
                    str(missing),
                ],
                env_root=root,
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "error")
            self.assertEqual(
                payload["errors"][0]["code"],
                "native_binary_missing",
            )

            non_exec = root / "non-exec-native"
            non_exec.write_text(
                "#!/bin/sh\nexit 0\n", encoding="utf-8"
            )
            os.chmod(non_exec, 0o644)
            denied = run_cli(
                [
                    "compare-native-test-runner",
                    "--binary",
                    str(non_exec),
                ],
                env_root=root,
            )
            self.assertEqual(denied.returncode, 1)
            denied_payload = json.loads(denied.stdout)
            self.assertEqual(
                denied_payload["errors"][0]["code"],
                "native_binary_not_executable",
            )
            self.assertEqual(
                stat.S_IMODE(non_exec.stat().st_mode) & stat.S_IXUSR,
                0,
            )

    def test_invalid_baseline_reports_structured_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            baseline_path = (
                root
                / paths.TEST_RUNNER_GOLDEN_DIR
                / TEST_RUNNER_BASELINE_FILE
            )
            baseline_path.parent.mkdir(parents=True, exist_ok=True)
            baseline_path.write_text(
                json.dumps(
                    {
                        "schema_version": TEST_RUNNER_SCHEMA_VERSION,
                        "addon_files": {},
                        "cli_vectors": [
                            {
                                "id": "bad",
                                "fixture": {},
                                "cwd": ".",
                                "argv": [],
                                "compare": {
                                    "stdout": "bogus",
                                    "stderr": "exact",
                                },
                                "expected": {},
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            binary = _write_dummy_binary(root, "pass")
            result = run_cli(
                [
                    "compare-native-test-runner",
                    "--binary",
                    str(binary),
                ],
                env_root=root,
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "error")
            self.assertEqual(
                payload["errors"][0]["code"],
                "test_runner_baseline_invalid",
            )
            with self.assertRaises(OracleError):
                load_test_runner_baseline(root)

    def test_missing_baseline_reports_structured_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            binary = _write_dummy_binary(root, "pass")
            result = run_cli(
                [
                    "compare-native-test-runner",
                    "--binary",
                    str(binary),
                ],
                env_root=root,
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "error")
            self.assertEqual(
                payload["errors"][0]["code"],
                "test_runner_baseline_missing",
            )

    def test_addon_expectations_skip_the_version_marker(self) -> None:
        """Only the eleven upstream ``.gd`` files come from the oracle."""
        root = paths.installed_repo_root()
        baseline_path = (
            root
            / paths.TEST_RUNNER_GOLDEN_DIR
            / TEST_RUNNER_BASELINE_FILE
        )
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        expected = addon_expectations(baseline["addon_files"], root)
        self.assertEqual(len(baseline["addon_files"]), 10)
        self.assertEqual(len(expected), 11)
        self.assertTrue(
            all(rel.endswith(".gd") for rel in expected), expected
        )
        self.assertNotIn(ADDON_VERSION_RELATIVE_PATH, expected)
        self.assertNotIn(COVERAGE_ADDON_VERSION_RELATIVE_PATH, expected)
        self.assertEqual(
            expected["addons/gd-tools-coverage/coverage.gd"],
            {
                "sha256": (
                    "4c991eb3035c85e6dcb010a9502a0b2f1a13e4f1be12d922"
                    "fb7fffd9fc24d237"
                ),
                "size": 21634,
            },
        )
        self.assertEqual(
            expected["addons/gd-tools-coverage/coverage_core.gd"],
            {
                "sha256": (
                    "227aece5e13b9bfd7696588ac1212ee22bc31d571c1a3628"
                    "13c218c882c35914"
                ),
                "size": 22301,
            },
        )

    def test_installed_marker_is_pinned_to_the_blood_version(self) -> None:
        """Both ``_version.txt`` markers use the Blood package version."""
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            addon = work / "addons/gd-tools-test/gd_tools_test.gd"
            addon.parent.mkdir(parents=True)
            addon.write_text(_ADDON_CONTENT, encoding="utf-8")
            coverage_dir = work / "addons/gd-tools-coverage"
            coverage_dir.mkdir(parents=True)
            for name, content in _COVERAGE_ADDON_CONTENTS.items():
                (coverage_dir / name).write_text(content, encoding="utf-8")
            expected = {
                "addons/gd-tools-test/gd_tools_test.gd": {
                    "sha256": _ADDON_SHA,
                    "size": _ADDON_SIZE,
                },
                **_COVERAGE_ADDON_RECORDS,
            }
            marker = work / ADDON_VERSION_RELATIVE_PATH
            coverage_marker = work / COVERAGE_ADDON_VERSION_RELATIVE_PATH

            missing = compare_installed_addons(
                "vector_one", work, expected
            )
            self.assertEqual(
                [item["surface"] for item in missing],
                [
                    f"addon:{ADDON_VERSION_RELATIVE_PATH}",
                    f"addon:{COVERAGE_ADDON_VERSION_RELATIVE_PATH}",
                ],
            )
            self.assertEqual(missing[0]["expected"], ADDON_VERSION_MARKER)
            self.assertEqual(missing[1]["expected"], ADDON_VERSION_MARKER)
            self.assertIsNone(missing[0]["actual"])
            self.assertIsNone(missing[1]["actual"])

            marker.write_text(ADDON_VERSION_MARKER, encoding="utf-8")
            coverage_marker.write_text(ADDON_VERSION_MARKER, encoding="utf-8")
            self.assertEqual(
                compare_installed_addons("vector_one", work, expected), []
            )

            marker.write_text("9.9.9\n", encoding="utf-8")
            stale = compare_installed_addons("vector_one", work, expected)
            self.assertEqual(
                [item["surface"] for item in stale],
                [f"addon:{ADDON_VERSION_RELATIVE_PATH}"],
            )
            self.assertEqual(stale[0]["actual"], "9.9.9\n")

            marker.write_text(ADDON_VERSION_MARKER, encoding="utf-8")
            coverage_marker.write_text("9.9.9\n", encoding="utf-8")
            stale_coverage = compare_installed_addons(
                "vector_one", work, expected
            )
            self.assertEqual(
                [item["surface"] for item in stale_coverage],
                [f"addon:{COVERAGE_ADDON_VERSION_RELATIVE_PATH}"],
            )
            self.assertEqual(stale_coverage[0]["actual"], "9.9.9\n")

            coverage_marker.write_text(ADDON_VERSION_MARKER, encoding="utf-8")
            self.assertEqual(
                compare_installed_addons("vector_one", work, expected), []
            )

            addon.write_text("tampered\n", encoding="utf-8")
            drifted = compare_installed_addons(
                "vector_one", work, expected
            )
            self.assertEqual(
                [item["surface"] for item in drifted],
                ["addon:addons/gd-tools-test/gd_tools_test.gd"],
            )
            self.assertNotEqual(
                drifted[0]["actual"]["sha256"], _ADDON_SHA
            )
            self.assertEqual(
                drifted[0]["actual"]["size"],
                len("tampered\n".encode("utf-8")),
            )

            addon.write_text(_ADDON_CONTENT, encoding="utf-8")
            (coverage_dir / "coverage_core.gd").write_text(
                "tampered coverage\n", encoding="utf-8"
            )
            coverage_drifted = compare_installed_addons(
                "vector_one", work, expected
            )
            self.assertEqual(
                [item["surface"] for item in coverage_drifted],
                ["addon:addons/gd-tools-coverage/coverage_core.gd"],
            )
            self.assertEqual(
                coverage_drifted[0]["actual"]["size"],
                len("tampered coverage\n".encode("utf-8")),
            )
            self.assertNotEqual(
                coverage_drifted[0]["actual"]["sha256"],
                _COVERAGE_ADDON_RECORDS[
                    "addons/gd-tools-coverage/coverage_core.gd"
                ]["sha256"],
            )

    def test_normalization_handles_temp_paths_and_run_ids(self) -> None:
        raw = (
            b"/tmp/example/work/project/.gd-tools/artifacts/"
            b"0123456789abcdef0123456789abcdef/artifacts.json\n"
        )
        normalized = normalize_runner_output(raw, Path("/tmp/example"))
        self.assertEqual(
            normalized,
            "<TEMP_DIR>/work/project/.gd-tools/artifacts/"
            "<RUN_ID>/artifacts.json\n",
        )


if __name__ == "__main__":
    unittest.main()
