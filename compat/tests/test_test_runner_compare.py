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
    """Write the tiny baseline to a temporary repository root."""
    baseline_path = (
        root / paths.TEST_RUNNER_GOLDEN_DIR / TEST_RUNNER_BASELINE_FILE
    )
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text(
        json.dumps(_tiny_baseline(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _write_dummy_binary(root: Path, mode: str) -> Path:
    """Write an executable Python dummy native binary."""
    script = f"""#!{sys.executable}
import sys
from pathlib import Path

cwd = Path.cwd()
mode = {mode!r}
addon_dir = cwd / "addons/gd-tools-test"


def write_addon(name, content):
    addon_dir.mkdir(parents=True, exist_ok=True)
    (addon_dir / name).write_text(content, encoding="utf-8")


if not (cwd / "data.txt").is_file():
    sys.stderr.write("fixture missing\\n")
    sys.exit(9)
if mode == "pass":
    (cwd / "out.txt").write_text("out\\n", encoding="utf-8")
    write_addon("gd_tools_test.gd", {_ADDON_CONTENT!r})
    write_addon("_version.txt", {_ADDON_VERSION!r})
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "stdout":
    (cwd / "out.txt").write_text("out\\n", encoding="utf-8")
    write_addon("gd_tools_test.gd", {_ADDON_CONTENT!r})
    write_addon("_version.txt", {_ADDON_VERSION!r})
    sys.stdout.write("wrong\\n")
    sys.exit(0)
if mode == "stderr":
    (cwd / "out.txt").write_text("out\\n", encoding="utf-8")
    write_addon("gd_tools_test.gd", {_ADDON_CONTENT!r})
    write_addon("_version.txt", {_ADDON_VERSION!r})
    sys.stdout.write("ok\\n")
    sys.stderr.write("noise\\n")
    sys.exit(0)
if mode == "exit":
    (cwd / "out.txt").write_text("out\\n", encoding="utf-8")
    write_addon("gd_tools_test.gd", {_ADDON_CONTENT!r})
    write_addon("_version.txt", {_ADDON_VERSION!r})
    sys.stdout.write("ok\\n")
    sys.exit(3)
if mode == "file":
    (cwd / "out.txt").write_text("different\\n", encoding="utf-8")
    write_addon("gd_tools_test.gd", {_ADDON_CONTENT!r})
    write_addon("_version.txt", {_ADDON_VERSION!r})
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "addon":
    (cwd / "out.txt").write_text("out\\n", encoding="utf-8")
    write_addon("gd_tools_test.gd", "tampered\\n")
    write_addon("_version.txt", {_ADDON_VERSION!r})
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "version":
    (cwd / "out.txt").write_text("out\\n", encoding="utf-8")
    write_addon("gd_tools_test.gd", {_ADDON_CONTENT!r})
    write_addon("_version.txt", "9.9.9\\n")
    sys.stdout.write("ok\\n")
    sys.exit(0)
if mode == "missing_addon":
    (cwd / "out.txt").write_text("out\\n", encoding="utf-8")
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
        """Only the nine upstream ``.gd`` files come from the golden."""
        baseline_path = (
            paths.installed_repo_root()
            / paths.TEST_RUNNER_GOLDEN_DIR
            / TEST_RUNNER_BASELINE_FILE
        )
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        expected = addon_expectations(baseline["addon_files"])
        self.assertEqual(len(baseline["addon_files"]), 10)
        self.assertEqual(len(expected), 9)
        self.assertTrue(
            all(rel.endswith(".gd") for rel in expected), expected
        )
        self.assertNotIn(ADDON_VERSION_RELATIVE_PATH, expected)

    def test_installed_marker_is_pinned_to_the_blood_version(self) -> None:
        """``_version.txt`` is checked against the Blood package version."""
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            addon = work / "addons/gd-tools-test/gd_tools_test.gd"
            addon.parent.mkdir(parents=True)
            addon.write_text(_ADDON_CONTENT, encoding="utf-8")
            expected = {
                "addons/gd-tools-test/gd_tools_test.gd": {
                    "sha256": _ADDON_SHA,
                    "size": _ADDON_SIZE,
                }
            }
            marker = work / ADDON_VERSION_RELATIVE_PATH

            missing = compare_installed_addons(
                "vector_one", work, expected
            )
            self.assertEqual(
                [item["surface"] for item in missing],
                [f"addon:{ADDON_VERSION_RELATIVE_PATH}"],
            )
            self.assertEqual(missing[0]["expected"], ADDON_VERSION_MARKER)
            self.assertIsNone(missing[0]["actual"])

            marker.write_text("9.9.9\n", encoding="utf-8")
            stale = compare_installed_addons("vector_one", work, expected)
            self.assertEqual(
                [item["surface"] for item in stale],
                [f"addon:{ADDON_VERSION_RELATIVE_PATH}"],
            )
            self.assertEqual(stale[0]["actual"], "9.9.9\n")

            marker.write_text(ADDON_VERSION_MARKER, encoding="utf-8")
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
