"""Tests for the compare-native-lifecycle CLI command."""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from gdtools_oracle import paths
from gdtools_oracle.errors import OracleError
from gdtools_oracle.lifecycle_baselines import (
    LIFECYCLE_SCHEMA_VERSION,
    load_lifecycle_baseline,
)
from gdtools_oracle.lifecycle_compare import (
    compare_native_lifecycle,
    parse_lifecycle_suite,
)

try:
    from .test_cli import run_cli
except ImportError:
    from test_cli import run_cli


def _tiny_baseline() -> dict:
    """Return a small lifecycle baseline for dummy-executable tests."""
    return {
        "schema_version": LIFECYCLE_SCHEMA_VERSION,
        "suites": ["version", "doctor"],
        "sources": {},
        "normalization": {},
        "expectations": {
            "version-json": {
                "description": "native version keys",
                "surface": "stdout",
            },
        },
        "fixtures": {
            "empty": {"files": {"project.godot": ""}},
        },
        "vectors": [
            {
                "id": "version_json_native",
                "suite": "version",
                "fixture": "empty",
                "cwd": ".",
                "argv": ["--json", "version"],
                "env": {},
                "compare": {"stdout": "exact", "stderr": "ignore"},
                "expectation": "version-json",
                "expected_files": "__all__",
            },
            {
                "id": "doctor_exit_only",
                "suite": "doctor",
                "fixture": "empty",
                "cwd": ".",
                "argv": ["--json", "doctor"],
                "env": {},
                "compare": {"stdout": "exit_only", "stderr": "exact"},
                "expectation": None,
                "expected_files": [],
            },
            {
                "id": "doctor_writes_file",
                "suite": "doctor",
                "fixture": "empty",
                "cwd": ".",
                "argv": ["--json", "doctor", "--fix"],
                "env": {},
                "compare": {"stdout": "ignore", "stderr": "ignore"},
                "expectation": None,
                "expected_files": {"report.txt": "ok\n"},
            },
        ],
        "captures": {
            "version_json_native": {
                "exit_code": 0,
                "stdout": (
                    '{"data": {"versions": '
                    '{"gd-tools": "1.0.0", "godot": "4.8.0"}}}\n'
                ),
                "stderr": "",
                "expected_files": {"project.godot": ""},
            },
            "doctor_exit_only": {
                "exit_code": 1,
                "stdout": "ignored stdout\n",
                "stderr": "doctor warning\n",
                "expected_files": {},
            },
            "doctor_writes_file": {
                "exit_code": 0,
                "stdout": "",
                "stderr": "",
                "expected_files": {"report.txt": "ok\n"},
            },
        },
    }


def _write_tiny_root(root: Path) -> None:
    """Write a tiny lifecycle baseline under a temporary repo root."""
    path = root / paths.LIFECYCLE_GOLDEN_DIR / "baseline.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_tiny_baseline(), indent=2) + "\n",
        encoding="utf-8",
    )


def _write_dummy_binary(root: Path, mode: str) -> Path:
    """Write an executable Python dummy native binary."""
    script = f"""#!{sys.executable}
import os
import sys

args = sys.argv[1:]
mode = {mode!r}
if args == ["--json", "version"]:
    sys.stdout.write(
        '{{"data": {{"versions": '
        '{{"gd-tools": "0.1.0", "godot": "4.8.0"}}}}}}\\n'
        if mode == "pass" else
        '{{"data": {{"versions": '
        '{{"gd-tools": "9.9.9", "godot": "4.8.0"}}}}}}\\n'
    )
    sys.exit(0)
if args == ["--json", "doctor"]:
    sys.stderr.write('doctor warning\\n')
    sys.exit(1 if mode == "pass" else 2)
if args == ["--json", "doctor", "--fix"]:
    data = 'wrong\\n' if mode == "mismatch" else 'ok\\n'
    with open('report.txt', 'w', encoding='utf-8') as handle:
        handle.write(data)
    if mode == "extra":
        with open('unexpected.txt', 'w', encoding='utf-8') as handle:
            handle.write('surprise\\n')
    sys.exit(0)
sys.exit(3)
"""
    path = root / "dummy-native"
    path.write_text(script, encoding="utf-8")
    os.chmod(path, 0o755)
    return path


class LifecycleCompareTests(unittest.TestCase):
    """compare-native-lifecycle filters suites and reports mismatches."""

    def test_parse_lifecycle_suite(self) -> None:
        self.assertEqual(
            parse_lifecycle_suite(None),
            (
                "version",
                "doctor",
                "init",
                "addons",
                "clean",
                "install-hooks",
                "completion",
            ),
        )
        self.assertEqual(
            parse_lifecycle_suite("clean,version,clean"),
            ("version", "clean"),
        )
        with self.assertRaises(OracleError) as raised:
            parse_lifecycle_suite("version,bogus")
        self.assertEqual(raised.exception.code, "invalid_suite")

    def test_dummy_binary_pass_with_suite_filtering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_root(root)
            binary = _write_dummy_binary(root, "pass")
            result = run_cli(
                [
                    "compare-native-lifecycle",
                    "--binary",
                    str(binary),
                    "--suite",
                    "version",
                    "--json",
                ],
                env_root=root,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(
                payload["command"], "compare-native-lifecycle"
            )
            self.assertEqual(payload["status"], "ok")
            self.assertEqual(payload["suites"], ["version"])
            self.assertEqual(payload["checked"], 1)
            self.assertEqual(payload["mismatches"], [])

            full = run_cli(
                ["compare-native-lifecycle", "--binary", str(binary)],
                env_root=root,
            )
            self.assertEqual(full.returncode, 0, full.stderr)
            full_payload = json.loads(full.stdout)
            self.assertEqual(full_payload["checked"], 3)
            self.assertEqual(full_payload["mismatches"], [])

    def test_dummy_binary_mismatch_surfaces(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_root(root)
            binary = _write_dummy_binary(root, "mismatch")
            result = run_cli(
                ["compare-native-lifecycle", "--binary", str(binary)],
                env_root=root,
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "mismatch")
            self.assertEqual(payload["checked"], 3)
            surfaces = {
                (item["id"], item["surface"])
                for item in payload["mismatches"]
            }
            self.assertEqual(
                surfaces,
                {
                    ("version_json_native", "stdout"),
                    ("doctor_exit_only", "exit_code"),
                    ("doctor_writes_file", "file:report.txt"),
                },
            )

    def test_extra_file_mismatch_reported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_root(root)
            binary = _write_dummy_binary(root, "extra")
            result = run_cli(
                [
                    "compare-native-lifecycle",
                    "--binary",
                    str(binary),
                    "--suite",
                    "doctor",
                ],
                env_root=root,
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "mismatch")
            self.assertIn(
                {
                    "id": "doctor_writes_file",
                    "surface": "file:unexpected.txt",
                    "expected": None,
                    "actual": "surprise\n",
                },
                payload["mismatches"],
            )
            self.assertNotIn("file:project.godot", {
                item["surface"] for item in payload["mismatches"]
            })

    def test_python_profile_keeps_raw_expectations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_root(root)
            binary = _write_dummy_binary(root, "pass")
            result = run_cli(
                [
                    "compare-native-lifecycle",
                    "--binary",
                    str(binary),
                    "--suite",
                    "version",
                    "--profile",
                    "python",
                ],
                env_root=root,
            )
            self.assertEqual(result.returncode, 1)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["profile"], "python")
            self.assertEqual(
                payload["mismatches"][0]["surface"], "stdout"
            )

    def test_invalid_suite_profile_and_binary_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_tiny_root(root)
            binary = _write_dummy_binary(root, "pass")
            bad_suite = run_cli(
                [
                    "compare-native-lifecycle",
                    "--binary",
                    str(binary),
                    "--suite",
                    "bogus",
                ],
                env_root=root,
            )
            self.assertEqual(bad_suite.returncode, 1)
            self.assertEqual(
                json.loads(bad_suite.stdout)["errors"][0]["code"],
                "invalid_suite",
            )
            bad_profile = run_cli(
                [
                    "compare-native-lifecycle",
                    "--binary",
                    str(binary),
                    "--profile",
                    "bogus",
                ],
                env_root=root,
            )
            self.assertEqual(bad_profile.returncode, 1)
            self.assertEqual(
                json.loads(bad_profile.stdout)["errors"][0]["code"],
                "invalid_profile",
            )
            missing = run_cli(
                [
                    "compare-native-lifecycle",
                    "--binary",
                    str(root / "missing"),
                ],
                env_root=root,
            )
            self.assertEqual(missing.returncode, 1)
            self.assertEqual(
                json.loads(missing.stdout)["errors"][0]["code"],
                "native_binary_missing",
            )
            non_exec = root / "non-exec"
            non_exec.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            os.chmod(non_exec, 0o644)
            denied = run_cli(
                [
                    "compare-native-lifecycle",
                    "--binary",
                    str(non_exec),
                ],
                env_root=root,
            )
            self.assertEqual(denied.returncode, 1)
            self.assertEqual(
                json.loads(denied.stdout)["errors"][0]["code"],
                "native_binary_not_executable",
            )
            self.assertEqual(
                stat.S_IMODE(non_exec.stat().st_mode) & stat.S_IXUSR,
                0,
            )

    def test_committed_baseline_self_verifies_against_python_oracle(
        self,
    ) -> None:
        root = paths.installed_repo_root()
        baseline = load_lifecycle_baseline(root)
        venv_bin = root / "compat" / ".venv" / "bin"
        python = venv_bin / "python"
        if not python.exists():
            self.skipTest("pinned compat/.venv python is unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            wrapper = Path(tmp) / "gdtools-oracle"
            wrapper.write_text(
                "#!/bin/sh\n"
                f'PATH="{venv_bin}:/usr/bin:/bin"\n'
                "export PATH\n"
                f'exec "{python}" -m gd_tools "$@"\n',
                encoding="utf-8",
            )
            os.chmod(wrapper, 0o755)
            report = compare_native_lifecycle(
                wrapper, root, profile="python"
            )
            self.assertEqual(report["status"], "ok", report["mismatches"])
            self.assertEqual(report["checked"], len(baseline["vectors"]))
            self.assertEqual(report["mismatches"], [])


if __name__ == "__main__":
    unittest.main()
